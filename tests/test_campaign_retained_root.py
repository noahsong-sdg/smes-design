"""Unmarked retained data and physical aliases are never campaign workspaces."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from smes.campaigns.aster_paths import (claim_output, publication, validate_output,
                                        validate_working_directory)

ROOT = Path(__file__).resolve().parents[1]


class CampaignRetainedRootTest(unittest.TestCase):
    def test_direct_apis_reject_unmarked_root_and_alias_before_allocating(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            retained = home / 'omega-data'; retained.mkdir()
            alias = home / 'alias'; alias.symlink_to(retained, target_is_directory=True)
            run = home / 'run'; run.mkdir()
            case_alias = home / 'OMEGA-DATA'
            parents = [retained, alias]
            if case_alias.exists() and case_alias.samefile(retained):
                parents.append(case_alias)
            with patch('pathlib.Path.home', return_value=home):
                for parent in parents:
                    for operation in ('validation', 'claim', 'publication'):
                        target = parent / operation / 'new'
                        with self.subTest(parent=parent, operation=operation), self.assertRaises(ValueError):
                            if operation == 'validation':
                                validate_output(run, target, analysis=True)
                            elif operation == 'claim':
                                with claim_output(target):
                                    self.fail('retained claim accepted')
                            else:
                                with publication(target):
                                    self.fail('retained publication accepted')
                        self.assertFalse(target.parent.exists())
                    with self.assertRaises(ValueError):
                        validate_working_directory(parent)
            self.assertEqual(list(retained.iterdir()), [])
            with patch('pathlib.Path.home', return_value=home):
                with self.assertRaisesRegex(ValueError, 'parent traversal'):
                    with publication(home / 'new' / '..' / 'escaped'):
                        self.fail('parent traversal accepted')
            self.assertFalse((home / 'new').exists())

    def test_generation_and_docker_reject_aliases_without_native_import_or_launch(self):
        probe = '''import builtins, runpy, sys
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name in ('gmsh', 'magpylib'):
        raise AssertionError('NATIVE_IMPORT_BEFORE_BOUNDARY')
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
script = sys.argv[1]
sys.argv = [script, *sys.argv[2:]]
runpy.run_path(script, run_name='__main__')
'''
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            retained = home / 'omega-data'; retained.mkdir()
            (retained / 'design.json').write_bytes((ROOT / 'data/catalog/phaseB3_power/design.json').read_bytes())
            (retained / 'mu0.export').write_text('original export')
            alias = home / 'alias'; alias.symlink_to(retained, target_is_directory=True)
            capture = home / 'docker-called'
            fake = home / 'docker'; fake.write_text('#!/bin/sh\ntouch "$DOCKER_CAPTURE"\n'); fake.chmod(0o755)
            environment = {**os.environ, 'HOME': str(home), 'PATH': str(home) + os.pathsep + os.environ['PATH'],
                           'PYTHON': sys.executable, 'DOCKER_CAPTURE': str(capture)}
            for selected in (retained, alias):
                result = subprocess.run([sys.executable, '-c', probe,
                    str(ROOT / 'src/smes/campaigns/power_cli.py'), 'B3', 'mesh',
                    '--run-dir', str(selected)], env=environment, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('NATIVE_IMPORT_BEFORE_BOUNDARY', result.stderr)
                self.assertIn('retained', result.stderr.lower())
                result = subprocess.run(['bash', str(ROOT / 'sim/run_power.sh'),
                    str(ROOT / 'sim/phaseB3_power'), str(selected), 'mu0.export'],
                    env=environment, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('retained', result.stderr.lower())
                self.assertFalse(capture.exists())
            self.assertEqual({p.name for p in retained.iterdir()}, {'design.json', 'mu0.export'})
