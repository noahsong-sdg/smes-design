"""Installed code must select its scientific resources explicitly."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstalledProjectTests(unittest.TestCase):
    def test_pure_numerical_modules_do_not_require_a_resource_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / 'site-packages'
            shutil.copytree(ROOT / 'src/smes', site / 'smes',
                            ignore=shutil.ignore_patterns('__pycache__'))
            environment = dict(os.environ, PYTHONPATH=str(site), PYTHONDONTWRITEBYTECODE='1')
            environment.pop('SMES_PROJECT_ROOT', None)
            result = subprocess.run([sys.executable, '-c', '''
import sys
from smes.integrated.architectures.axisym import coil, field
from smes.integrated.economics.converter_summary import summarize
import numpy as np
br, bz = field([coil(.9, 1.1, -.1, .1, 1., 4)], np.array([0.]), np.array([0.]))
assert abs(br[0]) < 1e-20 and bz[0] > 0
assert summarize([dict(variant='v', sc_case='c', mf=1, diff=1, smes=2, sc=1)], ['v'], ['c'])['v|c']['breakeven'] == 0
assert 'smes.paths' not in sys.modules
'''], cwd=root, env=environment, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_unrelated_location_requires_explicit_resources_and_preserves_case_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / 'site-packages'
            shutil.copytree(ROOT / 'src/smes', site / 'smes',
                            ignore=shutil.ignore_patterns('__pycache__'))
            environment = dict(os.environ, PYTHONPATH=str(site))
            environment.pop('SMES_PROJECT_ROOT', None)
            def run(*args):
                return subprocess.run([sys.executable, '-m', 'smes', *args], cwd=root,
                                      env=environment, capture_output=True, text=True)
            self.assertEqual(run('--help').returncode, 0)
            missing = run('release', '--verify-source')
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn('Installed SMES requires --project-root', missing.stderr)
            selected = ('--project-root', str(ROOT))
            release = run(*selected, 'release', '--verify-source')
            self.assertEqual(release.returncode, 0, release.stderr)
            case = root / 'case'
            result = run(*selected, 'engineering', 'create', '--run-dir', str(case))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('inputs', json.loads((case / 'params.json').read_text()))
            self.assertFalse((site / 'studies').exists())
