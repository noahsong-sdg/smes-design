"""Architecture reports derive complete editions before their single publication."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from functools import partial
from types import SimpleNamespace
from smes.integrated.parameters import DEFAULTS, replace
from smes import results

ROOT = Path(__file__).resolve().parents[1]
from smes.integrated.architectures import compete
from smes.integrated.architectures import axisym


def row(kind='A', duty='selected'):
    return dict(kind=kind, duty=duty, cond='NbTi_4K', struct='steel', n_units=1,
                seed=1, basis='split', s_min=.5, feasible=True, feasible_fine=True,
                tco_musd=10., tco_fine_musd=10., cost_musd={'structure': 1.},
                info={}, prices={})


class ArchitecturePublicationTest(unittest.TestCase):
    def stale_snapshot(self):
        return dict(duties={'selected': {'E_u_MJ': 12.}}, rows=[row()],
                    brackets=[row('F')], empirical_optimised=[row('B')])

    def test_stale_saved_duties_complete_all_groups_without_mutation(self):
        snapshot = self.stale_snapshot()
        original = copy.deepcopy(snapshot)
        with patch.object(compete, 'duty', side_effect=AssertionError('must use saved duties')):
            complete = compete.complete_results(snapshot)
        self.assertEqual(snapshot, original)
        self.assertEqual(complete['rows'][0]['info']['E_MJ'], 16.)
        self.assertEqual(complete['brackets'][0]['info']['E_MJ'], 16.)
        for group in ('rows', 'brackets', 'empirical_optimised'):
            self.assertIn('empirical', complete[group][0])
            self.assertIsNot(complete[group][0], snapshot[group][0])
        self.assertIn('green_E_musd', complete['rows'][0]['empirical'])

    def test_check_is_read_only_even_for_stale_results(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'compete.json'
            original = json.dumps(self.stale_snapshot(), indent=2).encode()
            path.write_bytes(original)
            with patch.object(compete, 'DUTIES', {'selected': {}}), \
                 patch.object(compete, 'duty', side_effect=AssertionError('no recomputation')), \
                 patch.object(compete, 'run', side_effect=AssertionError('no optimization')), \
                 patch.object(compete, 'toroid', side_effect=AssertionError('no optimization')), \
                 patch.object(compete, 'differential_evolution', side_effect=AssertionError('no optimization')), \
                 contextlib.redirect_stdout(io.StringIO()) as report:
                compete.check(path)
            self.assertIn('Green-E', report.getvalue())
            self.assertEqual(path.read_bytes(), original)

    def test_main_publishes_once_with_complete_rows_before_reporting(self):
        published = []
        selected = replace(DEFAULTS, YEARS=7, DISC=.11, MULT=2., ME=2.,
                           TAPE_USD_PER_M=37., STRUCT_USD_PER_KG=125.)
        test = self

        class Report(io.StringIO):
            def write(self, value):
                if value.startswith('== '):
                    test.assertEqual(len(published), 1)
                return super().write(value)

        class FakePool:
            def __init__(self, *arguments):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *arguments):
                pass

            def map(self, function, jobs, **options):
                test.assertIsInstance(function, partial)
                test.assertEqual(function.keywords, {'settings': selected})
                target = function.func
                # Job definitions are exercised, but no optimization is performed.
                results = []
                for job in jobs:
                    result = row(job[0], job[1])
                    if target is compete.run:
                        result.update(cond=job[2], struct=job[3], n_units=job[4],
                                      seed=job[5], prices=job[6], basis=job[7])
                    else:
                        result['basis'] = job[5]
                        factor = 1. if job[0] == 'A' else compete.A.FBC_COND
                        test.assertEqual(job[2], selected.TAPE_USD_PER_M * factor)
                    results.append(result)
                return results

        def publish(snapshot, path):
            self.assertEqual(path, output.resolve() / 'compete.json')
            self.assertEqual(snapshot['settings']['YEARS'], selected.YEARS)
            self.assertEqual(snapshot['prices']['tape_usd_m'], selected.tape_usd_m)
            for group in ('rows', 'brackets', 'empirical_optimised'):
                self.assertTrue(snapshot[group])
                self.assertTrue(all('empirical' in item for item in snapshot[group]))
            self.assertTrue(all(item['info']['E_MJ'] == 16.
                                for item in snapshot['rows'] if item['kind'] in ('A', 'F')))
            published.append(copy.deepcopy(snapshot))

        with tempfile.TemporaryDirectory() as directory, \
             patch.object(compete, 'DUTIES', {'selected': {}}), \
             patch.object(compete, 'SEEDS', [1]), \
             patch.object(compete, 'Pool', FakePool), \
             patch.object(compete, 'duty', return_value={'E_u': 12e6, 'P': 2e6, 'grid_pp5_MW': 1}) as duties, \
             patch.object(axisym, 'selftest', return_value={'fixture': True}), \
             patch.object(compete, 'publish_results', side_effect=publish) as publisher, \
             patch.object(compete, 'check', side_effect=AssertionError('no post-publication completion')), \
             patch.object(compete, 'differential_evolution', side_effect=AssertionError('no optimization')), \
             contextlib.redirect_stdout(Report()):
            output = Path(directory) / 'explicit-output'
            compete.main(output_dir=output, settings=selected)
            self.assertTrue(all(call.kwargs == {'settings': selected} for call in duties.call_args_list))
        self.assertEqual(publisher.call_count, 1)
        self.assertEqual(len(published), 1)

    def test_publish_results_writes_the_complete_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'compete.json'
            complete = compete.complete_results(self.stale_snapshot())
            compete.publish_results(complete, path)
            self.assertEqual(json.loads(path.read_text()), complete)


class ArchitectureSettingsTest(unittest.TestCase):
    def test_duty_cache_distinguishes_the_complete_settings_value(self):
        compete.duty.cache_clear()
        selected = replace(DEFAULTS, ME=2.3, YEARS=7)
        with patch.object(compete.C, 'duty', side_effect=lambda fc, settings: {'settings': settings}) as make:
            first = compete.duty('central', settings=DEFAULTS)
            other = compete.duty('central', settings=selected)
            again = compete.duty('central', settings=DEFAULTS)
        self.assertIs(first, again)
        self.assertEqual(other['settings'], selected)
        self.assertEqual(make.call_count, 2)
        compete.duty.cache_clear()

    def test_run_preserves_selected_context_and_applies_only_job_overrides(self):
        selected = replace(DEFAULTS, YEARS=7, ME=2.3, tape_usd_m=39.)
        returned = dict(s_min=.5, tco_musd=10., feasible=True, cost_musd={'structure': 1.},
                        capex_musd=3., wallplug_kW=2., constraints={'fixture': 1.}, E_MJ=16.)
        job = ('B', 'central', 'NbTi_4K', 'steel', 1, 1,
               {'nbti_usd_m_mm2': 2.8}, 'whole')
        with patch.object(compete, 'duty', return_value={'fixture': True}) as duty, \
             patch.object(compete, '_eval', return_value=returned) as evaluate, \
             patch.object(compete, 'differential_evolution',
                          return_value=SimpleNamespace(x=[1.] * len(compete.A.SOL_VARS))):
            compete.run(job, settings=selected)
        expected = replace(selected, PCS_BASIS='whole', nbti_usd_m_mm2=2.8)
        self.assertEqual(duty.call_args.kwargs, {'settings': expected})
        self.assertTrue(all(call.kwargs['settings'] == expected for call in evaluate.call_args_list))

    def test_toroid_threads_context_through_duty_and_model_inputs(self):
        selected = replace(DEFAULTS, YEARS=7, ME=2.3, TAU_COUPLING=.02,
                           STRUCT_USD_PER_KG=125.)
        returned = dict(s_min=.5, tco_musd=10., feasible=True, x={}, cost_musd={},
                        capex_musd=3., wallplug_kW=2., E_MJ=16., B_peak_T=2.,
                        tape_km=4., struct_t=5., ac_loss_W=6.)
        with patch.object(compete, 'duty', return_value={'d': {'fixture': True}}) as duty, \
             patch.object(compete.AS, 'smes_in', return_value=(1, 2, 3, 4)) as inputs, \
             patch.object(compete.AS, 'smes_opt', return_value=returned) as optimize:
            compete.toroid(('A', 'central', 37., 2., 1, 'whole'), settings=selected)
        expected = replace(selected, STRUCT_USD_PER_KG=250., PCS_BASIS='whole')
        self.assertEqual(duty.call_args.kwargs, {'settings': expected})
        self.assertEqual(inputs.call_args.kwargs, {'settings': expected})
        self.assertEqual(optimize.call_args.kwargs, {'settings': expected})
        self.assertEqual(optimize.call_args.args[0][1], selected.TAU_COUPLING)

    def test_saved_settings_drive_empirical_reporting_without_current_defaults(self):
        from dataclasses import asdict
        snapshot = ArchitecturePublicationTest().stale_snapshot()
        selected = replace(DEFAULTS, MULT=2., YEARS=7, DISC=.11)
        snapshot['settings'] = asdict(selected)
        actual = compete.complete_results(snapshot)
        completed = copy.deepcopy(snapshot['rows'][0]); completed['info']['E_MJ'] = 16.
        self.assertEqual(actual['rows'][0]['empirical'], compete.empirical(completed, settings=selected))
        self.assertEqual(actual['rows'][0]['empirical']['bottom_up_musd'], 2.)


class ScientificResultBoundaries(unittest.TestCase):
    def test_source_retained_and_symlink_outputs_rejected_before_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = ROOT / 'must-not-create-architecture-output'
            retained = root / 'retained'; retained.mkdir()
            (retained / '.retained-campaign').touch()
            (root / 'source-alias').symlink_to(ROOT, target_is_directory=True)
            attempts = [source / 'compete.json', retained / 'new/compete.json',
                        root / 'source-alias/must-not-create-architecture-output/compete.json',
                        root / 'unused/../escape/compete.json']
            for path in attempts:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    results.publish({path: '{}'})
            self.assertFalse(source.exists())
            self.assertFalse((retained / 'new').exists())
            self.assertFalse((root / 'unused').exists())
            self.assertFalse((root / 'escape').exists())

    def test_main_rejects_protected_outputs_before_pool_or_calculation(self):
        with patch.object(compete, 'Pool', side_effect=AssertionError('started pool')), \
             patch.object(compete, 'duty', side_effect=AssertionError('calculated duty')):
            with self.assertRaises(ValueError): compete.main(output_dir=ROOT / 'must-not-create')

    def test_atomic_replacement_preserves_original_when_staging_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'compete.json'; path.write_text('original')
            with patch.object(results.os, 'fsync', side_effect=OSError('interrupted')):
                with self.assertRaises(OSError): results.publish({path: 'replacement'})
            self.assertEqual(path.read_text(), 'original')
            self.assertEqual(list(path.parent.iterdir()), [path])
