"""Measured trace selection and cache admission, without a scientific campaign."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

from smes.integrated.economics import traces as T
from smes.integrated.economics import cli
from smes.integrated.parameters import DEFAULTS, replace


class TraceBoundaryTest(unittest.TestCase):
    def test_interleaved_scales_use_explicit_duties_without_global_cache(self):
        scales = []
        def scale(unit, how):
            scales.append(how)
            return unit * {'sync': 1, 'jitter': 2, 'indep': 3}[how]
        def duty(*, trace, settings, **kw):
            self.assertEqual(settings.trace_scale, scales[-1])
            value = float(trace.sum())
            return dict(E_range_MJ=value, P_peak_MW=value, thru_GWh_yr=value)
        def smes(job, *, duty, settings):
            self.assertEqual(job[2].split('#')[-1], settings.trace_scale)
            return dict(smes=duty['E_range_MJ'])
        def sc(duty, *args, settings):
            return dict(tco_musd=duty['E_range_MJ'])
        with patch.object(T.MS, 'scale', scale), patch.object(T.AS, 'make_duty', duty), \
             patch.object(T.G, 'one', smes), patch.object(T.AS, 'supercap', sc), \
             patch.dict(T.G.D0, {'a.csv#True': {'poison': True}}, clear=True), \
             patch.dict('os.environ', {'SMES_TRACE_SCALE': 'indep'}):
            job = ('a.csv', True, np.array([.5, 1.]))
            a = T.job(job, settings=replace(DEFAULTS, trace_scale='sync'))
            b = T.job(job, settings=replace(DEFAULTS, trace_scale='jitter'))
            again = T.job(job, settings=replace(DEFAULTS, trace_scale='sync'))
            self.assertEqual(a, again)
            self.assertEqual(b['E_MJ'], 2*a['E_MJ'])
            self.assertEqual(T.G.D0, {'a.csv#True': {'poison': True}})
        self.assertEqual(scales, ['sync', 'jitter', 'sync'])

    def test_cache_binds_exact_root_inputs_and_resampling_producer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'raw'; root.mkdir()
            source = root/'a.csv'; source.write_text('selected CSV bytes')
            cache = Path(tmp)/'cache/units.npz'
            with patch.object(T.MS, 'load', return_value=([], [])), \
                 patch.object(T.MS, 'unit_trace', return_value=(np.array([.5, 1.]), [])):
                first = T.units(root, cache)
            before = cache.read_bytes()
            with patch.object(T.MS, 'load', side_effect=AssertionError('cache should be read')):
                second = T.units(root, cache)
            np.testing.assert_array_equal(first['a.csv'], second['a.csv'])
            source.write_text('changed CSV bytes')
            with self.assertRaisesRegex(ValueError, 'exact inputs or producer'):
                T.units(root, cache)
            self.assertEqual(cache.read_bytes(), before)
            # Pre-migration NPZs have no source-binding receipt: refuse adoption.
            old = Path(tmp)/'legacy.npz'; old.write_bytes(before)
            with self.assertRaisesRegex(ValueError, 'complete source-bound receipt'):
                T.units(root, old)
            self.assertEqual(old.read_bytes(), before)

    def test_cache_rejects_semantically_incompatible_data_with_valid_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'raw'; root.mkdir(); (root/'a.csv').write_text('csv')
            cache = Path(tmp)/'units.npz'
            with patch.object(T.MS, 'load', return_value=([], [])), \
                 patch.object(T.MS, 'unit_trace', return_value=(np.array([1.]), [])):
                T.units(root, cache)
            np.savez_compressed(cache, wrong=np.array([1.]))
            receipt = cache.with_name(cache.name+'.json')
            spec = json.loads(receipt.read_text())
            spec['cache_sha256'] = hashlib.sha256(cache.read_bytes()).hexdigest()
            receipt.write_text(json.dumps(spec))
            with self.assertRaisesRegex(ValueError, 'exactly the selected CSVs'):
                T.units(root, cache)

    def test_cli_requires_trace_paths_before_import_or_output_creation(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()), \
             patch.object(cli, 'import_module', side_effect=AssertionError('engine import')):
            output = Path(tmp)/'new-run'
            with self.assertRaises(SystemExit):
                cli.main(['run', 'traces', '--output-dir', str(output)])
            self.assertFalse(output.exists())

    def test_cli_selects_explicit_trace_scale_and_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'raw'; root.mkdir()
            cache = Path(tmp)/'cache.npz'; output = Path(tmp)/'run'
            module = Mock()
            with patch.object(cli, 'import_module', return_value=module):
                cli.main(['run', 'traces', '--output-dir', str(output),
                          '--trace-root', str(root), '--trace-cache', str(cache), '--trace-scale', 'jitter'])
            kwargs = module.main.call_args.kwargs
            self.assertEqual((kwargs['trace_root'], kwargs['trace_cache']), (root, cache))
            self.assertEqual(kwargs['settings'].trace_scale, 'jitter')


if __name__ == '__main__':
    unittest.main()
