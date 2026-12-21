"""Exploration execution owns a fresh run and one selected input edition."""
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from smes.exploration import cli, files
from smes.paths import PROJECT_ROOT


class ExplorationPaths(unittest.TestCase):
    def test_inputs_are_read_only_and_outputs_cannot_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'inputs'; source.mkdir()
            (source / 'case.json').write_text('{"recorded":true}')
            run = root / 'run'; run.mkdir()
            with patch.dict(os.environ, SMES_EXPLORATION_INPUTS=str(source),
                            SMES_EXPLORATION_RUN_DIR=str(run.resolve())):
                with files.open_input('case.json') as stream:
                    self.assertEqual(json.load(stream), {'recorded': True})
                with self.assertRaises(ValueError): files.open_input('case.json', 'w')
                with self.assertRaises(ValueError): files.open_output('../case.json')
                (run / 'escape').symlink_to(source, target_is_directory=True)
                with self.assertRaises(ValueError): files.open_output('escape/case.json')
                self.assertEqual((source / 'case.json').read_text(), '{"recorded":true}')

    def test_stale_existing_source_retained_and_overlapping_runs_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'inputs'; source.mkdir()
            stale = root / 'stale'; stale.mkdir()
            with self.assertRaises(FileExistsError): files.validate_run(source, stale)
            with self.assertRaises(ValueError): files.validate_run(source, source / 'run')
            with self.assertRaises(ValueError): files.validate_run(source, PROJECT_ROOT / 'bad-run')
            retained = root / 'retained'; retained.mkdir()
            (retained / '.retained-campaign').touch()
            with self.assertRaises(ValueError): files.validate_run(source, retained / 'new')
            (root / 'alias').symlink_to(retained, target_is_directory=True)
            with self.assertRaises(ValueError): files.validate_run(source, root / 'alias/new')
            self.assertFalse((retained / 'new').exists())

    def test_cli_passes_explicit_editions_without_starting_an_optimizer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'inputs'; source.mkdir()
            run = root / 'new'
            with patch.object(subprocess, 'run') as execute:
                cli.main(['cable', '--inputs', str(source), '--run-dir', str(run)])
            args, kwargs = execute.call_args
            self.assertEqual(args[0], [sys.executable, '-m', 'smes.exploration.cable'])
            self.assertEqual(kwargs['env']['SMES_EXPLORATION_INPUTS'], str(source.resolve()))
            self.assertEqual(kwargs['env']['SMES_EXPLORATION_RUN_DIR'], str(run.resolve()))
            self.assertEqual(kwargs['cwd'], run.resolve())
            self.assertEqual(json.loads((run / 'run.json').read_text())['algorithm'], 'cable')

    def test_workflow_preserves_the_three_distinct_algorithms(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'inputs'; source.mkdir()
            run = root / 'workflow'
            with patch.object(cli, 'run', side_effect=lambda a, i, o, args: o) as execute:
                cli.main(['freeform-workflow', '--inputs', str(source), '--run-dir', str(run)])
            calls = execute.call_args_list
            self.assertEqual([c.args[0] for c in calls], ['freeform', 'freeform2', 'freeform3'])
            self.assertEqual(calls[1].args[1], run.resolve() / 'freeform')
            self.assertEqual(calls[2].args[1], run.resolve() / 'freeform2')


class ExplorationImports(unittest.TestCase):
    def test_all_algorithms_import_without_calculation_or_writes(self):
        # Separate interpreter prevents earlier tests masking import side effects.
        script = '''
import importlib
from unittest.mock import patch
from smes.exploration.cli import ALGORITHMS
with patch('scipy.optimize.differential_evolution', side_effect=AssertionError('optimizer at import')), \\
     patch('scipy.optimize.minimize', side_effect=AssertionError('optimizer at import')), \\
     patch('pathlib.Path.write_text', side_effect=AssertionError('write at import')), \\
     patch('smes.exploration.files.open_output', side_effect=AssertionError('output at import')):
    for name in ALGORITHMS:
        importlib.import_module('smes.exploration.' + name)
'''
        subprocess.run([sys.executable, '-c', script], check=True, capture_output=True, text=True)

    def test_preserved_evidence_hashes(self):
        import hashlib
        study = PROJECT_ROOT / 'studies/exploration'
        for entry in json.loads((study / 'evidence-manifest.json').read_text()):
            path = study / entry['preservedAt']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), entry['sha256'])


class ExplorationParity(unittest.TestCase):
    def test_recorded_solenoid_evaluation_and_uncertainty_accounting(self):
        import numpy as np
        from smes.exploration import solfast, lim_uncert, duty_map
        fixture = json.loads((PROJECT_ROOT / 'tests/fixtures/exploration-parity.json').read_text())
        x = np.array([[1.], [1.3], [.5], [8.], [20.], [2.], [5.], [.6]])
        actual = solfast.evaluate(x, 20e6, 10e6, 1e5, .1)
        self.assertEqual(set(actual), set(fixture['evaluate']))
        for key, expected in fixture['evaluate'].items():
            np.testing.assert_allclose(actual[key], expected, rtol=1e-13, atol=1e-13,
                                       err_msg=key)
        z = dict(mult=1.56, pcs=1., e=.1, om=.02, closs=1., u=.5,
                 scp=12000., sck=1.5, scn=1e6)
        # The recorded driver selected matched converter loss before importing duty_map.
        with patch.object(duty_map, 'DCDC', duty_map.M.CHOP_LOSS * 1.5):
            before = duty_map.total, duty_map.conv, duty_map.a_, duty_map.sd
            first = lim_uncert.comp(1e6, .03, 1e4, z)
            lim_uncert.comp(1e6, .03, 1e4, {**z, 'pcs': 1.5, 'closs': .6})
            repeated = lim_uncert.comp(1e6, .03, 1e4, z)
            self.assertEqual(first, repeated)
            self.assertEqual(before, (duty_map.total, duty_map.conv, duty_map.a_, duty_map.sd))
        for key, expected in fixture['comp'].items():
            self.assertAlmostEqual(first[key], expected, delta=abs(expected) * 1e-13)
        design = json.loads((PROJECT_ROOT / 'studies/exploration/evidence/lim_design.json').read_text())['T']['A T central 800']
        recorded = fixture['built']
        before = duty_map.a_, duty_map.sd
        value = lim_uncert.smes(design, 1e8, 3, 1e8, recorded['z'], 'T', True, recorded['fit'])
        self.assertAlmostEqual(value, recorded['value'], delta=abs(value) * 1e-13)
        self.assertEqual(before, (duty_map.a_, duty_map.sd))

    def test_missing_surrogate_does_not_start_a_field_solve(self):
        from smes.exploration import solfast
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(solfast, 'CACHE', Path(directory) / 'missing.npz'), \
                 patch.object(solfast, 'shape', side_effect=AssertionError('unexpected field solve')):
                with self.assertRaises(FileNotFoundError): solfast.table()

    def test_freeform_density_is_explicit_without_module_mutation(self):
        import numpy as np
        from smes.exploration import freeform
        import casadi as ca
        fixture = json.loads((PROJECT_ROOT / 'tests/fixtures/freeform-parity.json').read_text())
        co = np.array(fixture['co'])
        original = freeform.J0
        for text, expected in fixture['values'].items():
            result = freeform.Model(1, 8).expr([ca.DM(co)], [1.], current_density=float(text))
            for key, value in expected.items():
                numeric = np.asarray(ca.Function('value', [], [result[key]])()['o0'])
                np.testing.assert_allclose(numeric, value, rtol=1e-13, atol=1e-13)
            self.assertEqual(freeform.J0, original)
