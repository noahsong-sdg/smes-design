"""Project inputs and regenerable caches must not depend on an old agent session."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectPathsTest(unittest.TestCase):
    def test_cable_reads_the_project_sweep_without_external_cache(self):
        # Exercise the real cable calculation, but keep its generated output temporary.
        bootstrap = '''
import builtins, pathlib, runpy, sys
script = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(script.parent))
original_open = builtins.open
def project_open(path, *args, **kwargs):
    if '/Library/Caches/smes-run/' in str(path):
        raise AssertionError('external sweep cache is unavailable')
    return original_open(path, *args, **kwargs)
builtins.open = project_open
runpy.run_path(str(script), run_name='__main__')
'''
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)
            shutil.copy2(ROOT / 'explore/duty_map_same.json', destination)
            subprocess.run([sys.executable, '-c', bootstrap, str(ROOT / 'explore/cable.py')],
                           cwd=destination, check=True, capture_output=True, text=True)
            result = json.loads((destination / 'cable.json').read_text())
            sweep = ROOT / 'integrated/economics/wide_band.jsonl'
            self.assertEqual(result['sweep']['n'], len(sweep.read_text().splitlines()))
            self.assertGreater(len(result['rows']), 0)

    def test_seam_cache_is_project_owned_and_honors_explicit_override(self):
        # Stop at the missing geometry input, before any matrix assembly or solve.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'project/sim/phaseB7_ring'
            project.mkdir(parents=True)
            script = project / 'ss_dual.py'
            shutil.copy2(ROOT / 'sim/phaseB7_ring/ss_dual.py', script)
            shutil.copy2(ROOT / 'sim/aster_paths.py', project.parent / 'aster_paths.py')
            environment = dict(os.environ)
            environment.pop('SCR', None)
            for override in (None, root / 'explicit/cache'):
                with self.subTest(override=override):
                    if override is not None:
                        environment['SCR'] = str(override)
                    result = subprocess.run([sys.executable, str(script)], cwd=root,
                                            env=environment, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('ss_geom.json', result.stderr)
                    cache = override if override is not None else root / '.cache'
                    self.assertTrue(cache.is_dir())
                    self.assertFalse((cache / 'ss_H.npz').exists())


if __name__ == '__main__':
    unittest.main()
