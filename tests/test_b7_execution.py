"""B7 command imports are inert; selected raw inputs own derived editions."""
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'sim/phaseB7_ring'


def load_source(name):
    spec = importlib.util.spec_from_file_location('b7_fixture_' + name, SOURCE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def selected_run(root, name, scale=1):
    """Actual B7 arrays with gross seam, bolt and leg contact nodes; no solver."""
    run = root / name
    run.mkdir()
    design = json.loads((ROOT / 'data/catalog/phaseB7_ring/design.json').read_text())
    design['fixture_run'] = name
    (run / 'design.json').write_text(json.dumps(design))
    r, a, pr, pa, ct, db = (design[k] for k in
                            ('R_m', 'a_m', 'pr_m', 'pa_m', 't_case_m', 'bolt_d_m'))
    inner, outer = a - pr / 2 - ct / 2, a + pr / 2 + ct / 2
    points = []
    for rho in (inner, outer):
        nbolt = max(1, round(math.pi * rho / (5 * db)))
        pitch = math.pi / nbolt
        for psi in (pitch / 2, pitch, math.pi / 2, math.pi - pitch):
            points.append([r + rho * math.cos(psi), pa / 2, rho * math.sin(psi)])
    # Include the cylindrical nose/bucking contact surface used by post7.
    rb = r - a - pr / 2 - ct - 0.015
    points.extend([[rb, 0, 0.01], [r + a, 0, a], [r + a - pr / 2, -pa / 2, 0.2]])
    xyz = np.asarray(points)
    n = len(xyz)
    stress = np.tile(np.array([12, 6, 3, 1, 0.5, 0.25]) * 1e6 * scale, (n, 1))
    arrays = {'xyz': xyz, 'u_3': xyz * 1e-5 * scale,
              'u_4': xyz * 0.25e-5 * scale,
              'rn_3': np.tile([10e3, 5e3, 2e3], (n, 1)) * scale,
              'rn_4': np.tile([2.5e3, 1.25e3, 0.5e3], (n, 1)) * scale}
    for group in ('CHAN', 'COVER', 'PLUGU', 'PLUGL', 'NOSE', 'BUCK', 'B0', 'B1'):
        arrays['m_' + group] = np.ones(n, dtype=bool)
        arrays['vm_' + group + '_3'] = np.full(n, 15e6 * scale)
        arrays['s_' + group + '_3'] = stress
        arrays['s_' + group + '_4'] = stress * 0.25
    np.savez(run / 'out_mu0.npz', **arrays)
    (run / 'springs.json').write_text('{}')
    return run


# A red regression must never damage the protected location it is testing.
GENERATION_PROBE = r"""
import builtins, pathlib, runpy, sys
script = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(script.parent))
sys.argv[:] = [str(script)]
original_open = builtins.open
def protected_open(path, mode='r', *args, **kwargs):
    if any(flag in mode for flag in 'wax+'):
        raise AssertionError('protected write attempted before authorization')
    return original_open(path, mode, *args, **kwargs)
builtins.open = protected_open
runpy.run_path(str(script), run_name='__main__')
"""


class B7ExecutionTest(unittest.TestCase):
    def test_every_command_import_is_inert_from_unrelated_cwd(self):
        bootstrap = '''
import importlib.util, pathlib, sys
source = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(source))
sys.argv[:] = ['unrelated-import', '--not-a-real-option']
for path in sorted(source.glob('*.py')):
    spec = importlib.util.spec_from_file_location('probe_' + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / 'cache'
            result = subprocess.run([sys.executable, '-c', bootstrap, str(SOURCE)], cwd=root,
                                    env={**os.environ, 'SCR': str(cache)},
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(cache.exists(), 'an import initialized solver cache')
            self.assertEqual(list(root.iterdir()), [], 'an import created command artifacts')

    def test_geometry_import_does_not_consume_stale_ambient_design(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'selected')
            stale = root / 'design.json'
            stale.write_text('{invalid pre-migration ambient design')
            previous = Path.cwd()
            try:
                os.chdir(root)
                geometry = load_source('geom3')
                values = geometry.load_geometry(run / 'design.json')
            finally:
                os.chdir(previous)
            expected = json.loads((run / 'design.json').read_text())
            self.assertEqual(values['D'], expected)
            self.assertEqual(values['R'], expected['R_m'])
            self.assertGreater(len(values['bolt_psi'](values['RHO_BI'])), 0)
            self.assertEqual(stale.read_text(), '{invalid pre-migration ambient design')

    def test_direct_generation_rejects_retained_descendant_before_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.retained-campaign').touch()
            run = selected_run(root, 'nested')
            before = {p.name: p.read_bytes() for p in run.iterdir()}
            result = subprocess.run([sys.executable, '-c', GENERATION_PROBE, str(SOURCE / 'make_cases.py')],
                                    cwd=run, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained', result.stderr)
            self.assertNotIn('protected write attempted', result.stderr)
            self.assertEqual({p.name: p.read_bytes() for p in run.iterdir()}, before)

    def test_direct_generation_rejects_sibling_source_before_writes(self):
        sibling = ROOT / 'sim/phaseB4_navy'
        before = {p.name for p in sibling.iterdir()}
        result = subprocess.run([sys.executable, '-c', GENERATION_PROBE, str(SOURCE / 'make_ss.py')],
                                cwd=sibling, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('source', result.stderr)
        self.assertNotIn('protected write attempted', result.stderr)
        self.assertEqual({p.name for p in sibling.iterdir()}, before)

    def test_seam_scratch_override_cannot_mutate_source_or_retained_evidence(self):
        # Trap even an attempted mkdir/read so a red test never writes into source.
        bootstrap = r"""
import builtins, pathlib, runpy, sys
import meshio, numpy, scipy.sparse, scipy.sparse.linalg, scipy.linalg
script = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(script.parent))
sys.argv[:] = [str(script)]
original_open = builtins.open
def protected_open(path, mode='r', *args, **kwargs):
    if pathlib.Path(path).name == 'ss_geom.json':
        raise AssertionError('solver input read before scratch authorization')
    if any(flag in mode for flag in 'wax+'):
        raise AssertionError('protected cache write attempted')
    return original_open(path, mode, *args, **kwargs)
def protected_mkdir(*args, **kwargs):
    raise AssertionError('protected cache mkdir attempted')
builtins.open = protected_open
pathlib.Path.mkdir = protected_mkdir
runpy.run_path(str(script), run_name='__main__')
"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run, retained = root / 'work', root / 'retained'
            run.mkdir()
            retained.mkdir()
            marker = retained / '.retained-campaign'
            marker.write_text('immutable evidence')
            alias = root / 'retained-alias'
            alias.symlink_to(retained, target_is_directory=True)
            cases = ((ROOT / 'sim/phaseB4_navy' / 'unexpected-scratch', 'source'),
                     (retained, 'retained'),
                     (retained / 'nested/cache', 'retained'),
                     (alias / 'nested/cache', 'retained'))
            for scratch, boundary in cases:
                with self.subTest(scratch=scratch):
                    result = subprocess.run(
                        [sys.executable, '-c', bootstrap, str(SOURCE / 'ss_dual.py')],
                        cwd=run, env={**os.environ, 'SCR': str(scratch)},
                        capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(boundary, result.stderr)
                    self.assertNotIn('protected cache', result.stderr)
                    self.assertNotIn('solver input read before scratch authorization', result.stderr)
            self.assertEqual(marker.read_text(), 'immutable evidence')
            self.assertEqual([p.name for p in retained.iterdir()], ['.retained-campaign'])
            self.assertEqual(list(run.iterdir()), [])

    def test_stale_completed_analysis_is_not_reused_or_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'new-selected-run', scale=2)
            old = root / 'old-edition'
            old.mkdir()
            sentinel = b'{"bolts":{"per_bolt":[{"shear_I0_kN":999999}]}}'
            (old / 'results_mu0.json').write_bytes(sentinel)
            for script in ('calib.py', 'seam_nominal.py'):
                with self.subTest(script=script):
                    result = subprocess.run([sys.executable, str(SOURCE / 'campaign.py'),
                                             '--run-dir', str(run), script, '--output-dir', str(old)],
                                            capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('already exists', result.stderr)
            self.assertEqual((old / 'results_mu0.json').read_bytes(), sentinel)
            self.assertEqual([p.name for p in old.iterdir()], ['results_mu0.json'])

    def test_calibration_and_seam_recompute_selected_bolt_forces(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'new-selected-run', scale=2)
            # Explicit selected raw arrays provide the expected intermediate.
            bootstrap = '''
import pathlib, sys
sys.path.insert(0, sys.argv[1])
from post7 import compute
import json
print(json.dumps(compute(pathlib.Path(sys.argv[2]))))
'''
            expected = subprocess.run([sys.executable, '-c', bootstrap, str(SOURCE), str(run)],
                                      capture_output=True, text=True)
            self.assertEqual(expected.returncode, 0, expected.stderr)
            bolts = json.loads(expected.stdout)['bolts']['per_bolt']
            maximum = max(p['shear_I0_kN'] for p in bolts)
            for script, filename in (('calib.py', 'calib.json'),
                                     ('seam_nominal.py', 'seam_nominal.json')):
                with self.subTest(script=script):
                    output = root / script.removesuffix('.py')
                    result = subprocess.run([sys.executable, str(SOURCE / 'campaign.py'),
                                             '--run-dir', str(run), script, '--output-dir', str(output)],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    actual = json.loads((output / filename).read_text())
                    if script == 'calib.py':
                        self.assertAlmostEqual(actual['seam_shear']['V_max_kN'], maximum)
                    else:
                        design = json.loads((run / 'design.json').read_text())
                        self.assertAlmostEqual(actual['seam_shear_flow']['q_max_kN_per_m'],
                                               maximum / (5 * design['bolt_d_m']))


if __name__ == '__main__':
    unittest.main()
