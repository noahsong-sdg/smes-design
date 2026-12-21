"""The Git hook uses the scientific gate and preserves its rejection status."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class VerificationGateTests(unittest.TestCase):
    def test_hook_propagates_scientific_gate_failure_without_a_cad_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(['git', 'init', '-q', directory], check=True)
            gate = root / 'rebuild.sh'
            gate.write_text('#!/bin/sh\n[ "$1" = quick ] || exit 97\nexit 23\n')
            gate.chmod(0o755)
            result = subprocess.run(['sh', str(ROOT / 'hooks/pre-commit')], cwd=root,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 23, result.stderr)
            self.assertFalse((root / '.venv').exists())

class NumericalAcceptanceTests(unittest.TestCase):
    def test_anchor_gate_uses_explicit_bare_fit_and_preserves_failed_report(self):
        import contextlib
        import io
        import json
        from unittest import mock
        from smes.integrated import check, model
        original = model.evaluate
        for value, accepted in ((8800.0, True), (8801.0, False), (float('nan'), False)):
            seen = []
            def evaluate(x, app, *, settings):
                seen.append(settings)
                row = original(x, app, settings=settings)
                if x.get('I_kA') == 20:
                    row['pack_mm'] = [value, 1.0]
                return row
            with tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / 'checks.json'
                with mock.patch.object(model, 'evaluate', side_effect=evaluate), contextlib.redirect_stdout(io.StringIO()):
                    status = check.main(['--output', str(output)])
                report = json.loads(output.read_text())
                self.assertEqual(status, 0 if accepted else 1)
                self.assertEqual(report['checks'][0]['pass'], accepted)
                self.assertEqual(report['settings']['STRESS_MARGIN'], 1.0)
                self.assertEqual(len(seen), 6)
                self.assertTrue(all(s.STRESS_MARGIN == 1.0 for s in seen))

    def test_anchor_cli_failure_exit_is_nonzero(self):
        import os
        import sys
        code = '''from smes.integrated import model
original = model.evaluate
def bad(*args, **kwargs):
 row = original(*args, **kwargs)
 row['case_sigma_MPa'] = float('nan')
 return row
model.evaluate = bad
import runpy
runpy.run_module('smes.integrated.check', run_name='__main__')
'''
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'failed.json'
            result = subprocess.run([sys.executable, '-c', code, '--output', str(output)],
                                    env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')),
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertTrue(output.is_file())

    def test_solenoid_requires_explicit_accuracy_tolerance(self):
        import os
        import sys
        script = ROOT / 'sim/phaseD_solenoid/fe.py'
        for flags, status in ((['--verify'], 2), (['--verify', '--verify-tolerance', '1'], 0),
                              (['--verify', '--verify-tolerance', '0'], 1),
                              (['--diagnostic'], 0)):
            result = subprocess.run([sys.executable, str(script), *flags],
                                    env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')),
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, status, result.stderr)
            if flags == ['--diagnostic']:
                self.assertIn('DIAGNOSTIC ONLY', result.stdout)


class AnchorOutputPreflightTests(unittest.TestCase):
    def test_protected_and_aliased_outputs_rejected_before_model_import(self):
        import builtins
        import contextlib
        import io
        import os
        from unittest import mock
        from smes.integrated import check, stress_fit_cv
        original_import = builtins.__import__
        def guarded(name, *args, **kwargs):
            if name == 'smes.integrated' and 'model' in (kwargs.get('fromlist') or (args[2] if len(args) > 2 else ())):
                raise AssertionError('model imported before output preflight')
            return original_import(name, *args, **kwargs)
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            protected = home / 'omega-evidence'
            protected.mkdir()
            sentinel = protected / 'old.json'
            sentinel.write_text('sealed')
            parent_alias = home / 'aliased-parent'
            parent_alias.symlink_to(protected, target_is_directory=True)
            file_alias = home / 'aliased-file.json'
            file_alias.symlink_to(sentinel)
            hard_alias = home / 'hard-alias.json'
            os.link(sentinel, hard_alias)
            missing_alias = home / 'dangling.json'
            missing_alias.symlink_to(home / 'absent.json')
            outputs = (protected / 'new.json', sentinel, home / 'omega-data' / 'new.json',
                       parent_alias / 'new.json', file_alias, hard_alias, missing_alias)
            for reporter, output in ((reporter, output) for reporter in (check, stress_fit_cv) for output in outputs):
                with self.subTest(reporter=reporter.__name__, output=output), mock.patch('pathlib.Path.home', return_value=home), \
                     mock.patch('builtins.__import__', side_effect=guarded), contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        reporter.main(['--output', str(output)])
                    self.assertEqual(raised.exception.code, 2)
            self.assertEqual(sentinel.read_text(), 'sealed')
            self.assertFalse((protected / 'new.json').exists())
            self.assertFalse((home / 'omega-data').exists())
            self.assertFalse((home / 'absent.json').exists())
