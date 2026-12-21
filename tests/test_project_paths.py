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
    def test_cable_reads_the_selected_sweep_without_external_cache(self):
        # Cable uses exactly the selected edition, with output separate from inputs.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs = root / 'inputs'; inputs.mkdir()
            shutil.copy2(ROOT / 'studies/exploration/evidence/duty_map_same.json', inputs)
            sweep = ROOT / 'studies/economics/evidence/wide_band.jsonl'
            shutil.copy2(sweep, inputs)
            output = root / 'new-run'
            subprocess.run([sys.executable, '-m', 'smes', 'exploration', 'cable',
                            '--inputs', str(inputs), '--run-dir', str(output)],
                           cwd=ROOT, check=True, capture_output=True, text=True)
            result = json.loads((output / 'cable.json').read_text())
            self.assertEqual(result['sweep']['n'], len(sweep.read_text().splitlines()))
            self.assertGreater(len(result['rows']), 0)
            fixture = json.loads((ROOT / 'tests/fixtures/cable-parity.json').read_text())
            self.assertEqual(result, fixture['result'])
            self.assertFalse((inputs / 'cable.json').exists())

    def test_seam_cache_is_project_owned_and_honors_explicit_override(self):
        # Stop at the missing geometry input, before any matrix assembly or solve.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'project/sim/phaseB7_ring'
            project.mkdir(parents=True)
            script = project / 'ss_dual.py'
            shutil.copy2(ROOT / 'sim/phaseB7_ring/ss_dual.py', script)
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
