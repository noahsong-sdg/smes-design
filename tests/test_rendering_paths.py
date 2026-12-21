"""Rendering inputs are selected explicitly and recorded inputs stay unchanged."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from smes.engineering.paths import PROJECT_ROOT, REFERENCE_ROOT
from smes.rendering.inputs import selected_inputs


class RenderingPathsTest(unittest.TestCase):
    def test_default_inputs_select_exact_recorded_evidence(self):
        inputs = selected_inputs(['blender', '--', '--still', '20'])
        self.assertEqual(inputs.params, REFERENCE_ROOT / 'params.json')
        self.assertEqual(inputs.reel, PROJECT_ROOT / 'studies/rendering/evidence/reel_data.json')
        self.assertEqual(inputs.motion, PROJECT_ROOT / 'studies/engineering/evidence/mujoco_track.json')
        for path in (inputs.params, inputs.reel, inputs.motion):
            self.assertTrue(path.is_file(), path)

    def test_explicit_case_never_falls_back_to_recorded_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            case = Path(directory).resolve()
            inputs = selected_inputs(['blender', '--', '--run-dir', str(case)])
            self.assertEqual(inputs.params, case / 'params.json')
            self.assertEqual(inputs.reel, case / 'render/reel_data.json')
            self.assertEqual(inputs.motion, case / 'out/mujoco_track.json')
            self.assertFalse(inputs.params.exists())

    def test_explicit_evidence_overrides_are_exact(self):
        inputs = selected_inputs(['blender', '--', '--reel-data', '/selected/reel.json',
                                  '--architecture-results', '/selected/competition.json'])
        self.assertEqual(inputs.reel, Path('/selected/reel.json'))
        self.assertEqual(inputs.architectures, Path('/selected/competition.json'))

    def test_recorded_relocation_matches_all_evidence_hashes(self):
        receipt = json.loads((PROJECT_ROOT / 'studies/rendering/relocation.json').read_text())
        evidence = [row for row in receipt['files'] if '/evidence/' in row['new']]
        self.assertEqual(len(evidence), 35)
        for row in evidence:
            payload = (PROJECT_ROOT / row['new']).read_bytes()
            self.assertEqual(len(payload), row['bytes'])
            self.assertEqual(hashlib.sha256(payload).hexdigest(), row['sha256'])

    def test_prep_help_and_invalid_source_case_stop_before_analysis(self):
        code = '''import builtins,sys
real_import=builtins.__import__
def guard(name,*args,**kwargs):
 if name in ('magpylib','bpy','skfem'):
  raise AssertionError('native calculation before argument validation')
 return real_import(name,*args,**kwargs)
builtins.__import__=guard
from smes.rendering.prep_reel import main
main(sys.argv[1:])
'''
        env = dict(os.environ, PYTHONPATH=str(PROJECT_ROOT / 'src'))
        subprocess.run([sys.executable, '-c', code, '--help'], env=env, check=True,
                       capture_output=True)
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, '-c', code, '--run-dir', str(PROJECT_ROOT),
                                     '--output-dir', directory], env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('fresh output', result.stderr)
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == '__main__':
    unittest.main()
