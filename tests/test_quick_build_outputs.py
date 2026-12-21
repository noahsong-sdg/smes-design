"""The saved-input quick gate must not regenerate active study results."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class QuickBuildOutputsTest(unittest.TestCase):
    def test_quick_routes_reports_and_release_without_running_saved_result_producers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            shutil.copyfile(ROOT / 'rebuild.sh', root / 'rebuild.sh')
            commands = root / 'commands.jsonl'
            fakebin = root / 'bin'
            fakebin.mkdir()
            python = root / '.venv-scientific/bin/python'
            python.parent.mkdir(parents=True)
            code = '#!' + sys.executable + '\n' + '''import json, os, pathlib, sys
with open(os.environ['COMMAND_LOG'], 'a') as stream:
    stream.write(json.dumps([pathlib.Path(sys.argv[0]).name, *sys.argv[1:]]) + '\\n')
if '--output' in sys.argv:
    pathlib.Path(sys.argv[sys.argv.index('--output') + 1]).write_text('isolated report')
'''
            python.write_text(code)
            python.chmod(0o755)
            node = fakebin / 'uv'
            node.write_text(code)
            node.chmod(0o755)
            live = root / 'integrated'
            live.mkdir()
            (live / 'check.json').write_text('active report')
            (live / 'stress_fit_cv.json').write_text('active calibration')
            output = root / 'isolated-site'
            environment = {**os.environ, 'PATH': str(fakebin) + os.pathsep + os.environ['PATH'],
                           'COMMAND_LOG': str(commands), 'SMES_SITE_OUTPUT_DIR': str(output)}
            environment.pop('SMES_SCIENTIFIC_PYTHON', None)
            result = subprocess.run(['sh', str(root / 'rebuild.sh'), 'quick'], env=environment,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            calls = [json.loads(line) for line in commands.read_text().splitlines()]
            arguments = [call[1:] for call in calls]
            self.assertFalse(any('integrated/magnet_cost/fit.py' in args or
                                 'integrated/magnet_cost/apply.py' in args or
                                 'compete.py' in args for args in arguments))
            for script in ('smes.integrated.check', 'smes.integrated.stress_fit_cv'):
                args = next(args for args in arguments if args[:2] == ['-m', script])
                self.assertEqual(args[2], '--output')
                self.assertFalse(Path(args[3]).is_relative_to(root))
                self.assertFalse(Path(args[3]).exists())  # owned temporary reports cleaned on exit
            self.assertIn(['-m', 'smes', 'release', '--verify-source'], arguments)
            self.assertFalse(any('site/build.cjs' in args for args in arguments))
            self.assertEqual((live / 'check.json').read_text(), 'active report')
            self.assertEqual((live / 'stress_fit_cv.json').read_text(), 'active calibration')
