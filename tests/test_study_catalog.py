"""Discovery and measured-input dispatch do not launch scientific work."""
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from smes.integrated.economics import cli
from smes.study_catalog import STUDIES

ROOT = Path(__file__).resolve().parents[1]


class StudyDiscoveryTests(unittest.TestCase):
    def test_discovery_needs_no_scientific_imports_or_resources(self):
        script = '''
import builtins
original = builtins.__import__
def importing(name, *args, **kwargs):
    if name.split('.')[0] in ('numpy', 'scipy', 'cadquery') or name == 'smes.paths':
        raise AssertionError('discovery imported ' + name)
    return original(name, *args, **kwargs)
builtins.__import__ = importing
from smes.cli import main
main(['discover'])
main(['discover', 'wide-band'])
'''
        result = subprocess.run([sys.executable, '-c', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Recorded NbTi study', result.stdout)
        self.assertIn('--summarize-only', result.stdout)
        for entry in STUDIES.values():
            self.assertTrue((ROOT / entry[2]).is_file(), entry[2])

    def test_measured_commands_receive_selected_files_and_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            trace = root / 'selected.csv'
            trace.write_text('external test input')
            base = root / 'selected-measured.json'
            base.write_text('[]')
            for study in ('measured', 'measured_nbti'):
                function = Mock()
                output = root / study
                arguments = ['run', study, '--trace-files', str(trace), '--output-dir', str(output)]
                if study == 'measured_nbti':
                    arguments += ['--measured-results', str(base)]
                with patch.object(cli, 'import_module', return_value=SimpleNamespace(main=function)), \
                     patch.dict('os.environ', {'SMES_YEARS': '37'}):
                    cli.main(arguments)
                self.assertEqual(function.call_args.args, ([trace],))
                staging = function.call_args.kwargs['output_dir']
                self.assertEqual(staging.parent, output.resolve().parent)
                self.assertTrue(staging.name.startswith('.' + study + '.pending-'))
                self.assertTrue((output / 'completion.json').is_file())
                self.assertFalse(staging.exists())
                self.assertEqual(function.call_args.kwargs['settings'].YEARS, 37)
                if study == 'measured_nbti':
                    self.assertEqual(function.call_args.kwargs['measured_results'], base)

    def test_stale_missing_or_irrelevant_inputs_fail_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            trace = root / 'selected.csv'
            trace.write_text('external test input')
            cases = [
                ['measured'],
                ['measured', '--trace-files', str(root / 'missing.csv')],
                ['measured_nbti', '--trace-files', str(trace)],
                ['measured_nbti', '--trace-files', str(trace), '--measured-results', str(root / 'missing.json')],
                ['crossover', '--trace-files', str(trace)],
                ['measured', '--trace-files', str(trace), '--measured-results', str(trace)],
                ['measured', '--trace-files', str(trace), '--trace-scale', 'sync'],
            ]
            for number, arguments in enumerate(cases):
                output = root / f'new-{number}'
                with patch.object(cli, 'import_module') as importing, contextlib.redirect_stderr(io.StringIO()), \
                     self.assertRaises(SystemExit):
                    cli.main(['run', *arguments, '--output-dir', str(output)])
                self.assertFalse(output.exists())
                importing.assert_not_called()

    def test_nbti_requires_selected_comparison_instead_of_checkout_fallback(self):
        from smes.integrated.economics import measured_nbti
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.object(measured_nbti, 'Pool') as pool, self.assertRaises(FileNotFoundError):
                measured_nbti.main([], output_dir=root, measured_results=root / 'absent-old-edition.json')
            pool.assert_not_called()


if __name__ == '__main__':
    unittest.main()
