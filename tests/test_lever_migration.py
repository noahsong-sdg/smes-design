"""Retained lever inputs and explicit output selection survive package migration."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
from smes.integrated.levers.L03_tapestructure.ring import ring


class LeverMigrationTests(unittest.TestCase):
    def test_ring_matches_pre_migration_bonded_and_dry_cases(self):
        cases = json.loads((PROJECT_ROOT / 'tests/fixtures/lever-ring-premigration.json').read_text())
        for case in cases:
            got = ring(*case['args'], bonded=case['bonded'])
            self.assertEqual(set(got), set(case['expected']))
            for name, value in case['expected'].items():
                self.assertAlmostEqual(got[name], value, delta=max(1e-12, abs(value) * 1e-13))

    def test_preserved_evidence_hashes(self):
        receipt = json.loads((PROJECT_ROOT / 'studies/levers/evidence-receipt.json').read_text())
        self.assertEqual(len(receipt), 73)
        for record in receipt:
            self.assertEqual(hashlib.sha256((PROJECT_ROOT / record['path']).read_bytes()).hexdigest(), record['sha256'])

    def test_output_selection_is_required_and_retained_source_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, 'Select a fresh'):
                output_path('new.json')
        with patch.dict(os.environ, {'SMES_LEVER_RUN': str(PROJECT_ROOT / 'studies/levers')}):
            with self.assertRaisesRegex(ValueError, 'outside source'):
                output_path('new.json')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.dict(os.environ, {'SMES_LEVER_RUN': str(root)}):
                self.assertEqual(output_path('new.json'), root.resolve() / 'new.json')
                (root / '.retained-campaign').touch()
                with self.assertRaisesRegex(ValueError, '[Rr]etained'):
                    output_path('new.json')

    def test_stale_symlink_output_cannot_alias_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'input.json'; source.write_text('recorded')
            run = root / 'run'; run.mkdir(); (run / 'result.json').symlink_to(source)
            with patch.dict(os.environ, {'SMES_LEVER_RUN': str(run)}):
                with self.assertRaisesRegex(ValueError, 'symlink'):
                    output_path('result.json')
            self.assertEqual(source.read_text(), 'recorded')

    def test_selected_input_edition_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {'SMES_LEVER_INPUTS': directory}):
                self.assertEqual(evidence_dir('L01_weldfree'), Path(directory).resolve() / 'L01_weldfree/evidence')

    def test_every_lever_import_avoids_optimizers_fitting_and_writes(self):
        import subprocess
        import sys
        code = '''
import importlib
from pathlib import Path
from unittest.mock import patch
import matplotlib
from smes.paths import PROJECT_ROOT
modules = sorted('.'.join(p.relative_to(PROJECT_ROOT / 'src').with_suffix('').parts)
                 for p in (PROJECT_ROOT / 'src/smes/integrated/levers').glob('*/*.py')
                 if p.name != '__init__.py')
with patch('scipy.optimize.differential_evolution', side_effect=AssertionError('optimizer at import')), \\
     patch('scipy.optimize.curve_fit', side_effect=AssertionError('fit at import')), \\
     patch.object(Path, 'write_text', side_effect=AssertionError('write at import')):
    for module in modules:
        importlib.import_module(module)
print(len(modules))
'''
        result = subprocess.run([sys.executable, '-c', code], check=True, capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), '26')

    def test_cli_passes_legacy_experiment_arguments_after_explicit_options(self):
        from types import SimpleNamespace
        from smes.integrated.levers.cli import main
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory).resolve() / 'fresh'
            with patch('subprocess.run', return_value=SimpleNamespace(returncode=17)) as child:
                result = main(['L01_weldfree', 'sensitivity', '--inputs',
                               str(PROJECT_ROOT / 'studies/levers'), '--run-dir', str(run),
                               'orbital_dc', 'ring_rt', '2.0'])
            self.assertEqual(result, 17)
            self.assertEqual(child.call_args.args[0][-3:], ['orbital_dc', 'ring_rt', '2.0'])
            self.assertEqual(child.call_args.kwargs['cwd'], run)
            with self.assertRaises(FileExistsError):
                main(['L01_weldfree', 'sensitivity', '--inputs',
                      str(PROJECT_ROOT / 'studies/levers'), '--run-dir', str(run)])
