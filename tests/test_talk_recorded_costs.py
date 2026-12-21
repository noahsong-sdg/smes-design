"""Recorded talk costs remain explicit and independent of current model outputs."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TALK = ROOT / 'talks/spinor'
sys.path.insert(0, str(TALK))
import recorded_costs as costs


class RecordedTalkTests(unittest.TestCase):
    def test_recorded_inputs_are_not_excluded_from_source_distribution(self):
        for name in costs.PINS:
            with self.subTest(name=name):
                result = subprocess.run(
                    ['git', 'check-ignore', '--no-index', '-q', '--',
                     f'talks/spinor/edition/{name}'], cwd=ROOT, check=False)
                self.assertEqual(result.returncode, 1, 'recorded input must be available to a fresh checkout')

    def setUp(self):
        self.eco = TALK / 'edition'
        self.log = (self.eco / 'traces_20.log').read_text()
        self.identities = (self.eco / 'traces_20.json').read_text()

    def test_original_cost_arrays_and_totals(self):
        rows, sm, sc, sm_total, sc_total, provenance = costs.load_recorded_costs(self.eco)
        self.assertEqual(rows, [('Llama-1B', 9.87, 10.87, 9.87), ('Llama-3B', 9.98, 11.23, 9.44),
                                ('Llama-8B z3', 9.75, 10.80, 8.92), ('Llama-8B z2', 12.65, 13.64, 11.48)])
        self.assertEqual(sm, [3.39, 8.21, .73, 5.32, 3.95, -2.76])
        self.assertEqual(sc, [2.30, 7.58, .39, 5.02, 4.49, -2.75])
        self.assertEqual((sm_total, sc_total), (18.84, 17.03))
        self.assertEqual(provenance['inputs'], costs.PINS)

    def test_json_costs_are_never_used(self):
        metadata = json.loads(self.identities)
        for row in metadata['rows']:
            for key in list(row):
                if key not in ('name', 'rack', 'E_MJ', 'P_MW'):
                    row[key] = 'not a current cost'
        self.assertEqual(costs.trace_rows(self.log, json.dumps(metadata)), costs.trace_rows(self.log, self.identities))

    def test_missing_duplicate_wrong_mode_and_order_refused(self):
        metadata = json.loads(self.identities)
        cases = []
        missing = json.loads(self.identities); missing['rows'].pop(); cases.append(missing)
        duplicate = json.loads(self.identities); duplicate['rows'][1] = duplicate['rows'][0]; cases.append(duplicate)
        mode = json.loads(self.identities); mode['rows'][0]['rack'] = not mode['rows'][0]['rack']; cases.append(mode)
        order = json.loads(self.identities); order['rows'][0], order['rows'][1] = order['rows'][1], order['rows'][0]; cases.append(order)
        metadata['years'] = 10; cases.append(metadata)
        for candidate in cases:
            with self.subTest(candidate=candidate['rows'][0]['name']):
                with self.assertRaises(ValueError):
                    costs.trace_rows(self.log, json.dumps(candidate))

    def test_missing_required_full_identity_refused(self):
        metadata = json.loads(self.identities)
        suffix = costs.TRACE_CASES[0][1]
        for row in metadata['rows']:
            if row['name'].endswith('/' + suffix):
                row['name'] = row['name'].replace('/Model_Size/', '/another_directory/')
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            costs.trace_rows(self.log, json.dumps(metadata))

    def test_unreconciled_decomposition_refused(self):
        log = (self.eco / 'decomp.log').read_text()
        for candidate in (log.replace('TCO 18.84', 'TCO 18.90'), log.replace('capex 12.33', 'capex 12.50'), log + log):
            with self.assertRaises(ValueError):
                costs.decomposition(candidate)

    def test_stale_and_missing_inputs_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            for name in costs.PINS:
                shutil.copyfile(self.eco / name, dest / name)
            for name in costs.PINS:
                original = (dest / name).read_bytes()
                (dest / name).write_bytes(original + b'\n')
                with self.assertRaisesRegex(ValueError, 'Stale or mixed'):
                    costs.load_recorded_costs(dest)
                (dest / name).write_bytes(original)
            (dest / 'decomp.log').unlink()
            with self.assertRaises(FileNotFoundError):
                costs.load_recorded_costs(dest)

    def test_plot_import_is_inert_and_stale_generation_writes_nothing(self):
        spec = importlib.util.spec_from_file_location('talk_plots_test', TALK / 'plots.py')
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'matplotlib': None, 'ai_smoothing': None}):
            spec.loader.exec_module(module)
            with tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / 'not-created'
                with patch.object(module, 'load_recorded_costs', side_effect=ValueError('stale')):
                    with self.assertRaisesRegex(ValueError, 'stale'):
                        module.generate(output)
                self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
