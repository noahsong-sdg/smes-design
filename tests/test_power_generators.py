"""Phase-local generator contracts without native meshing or field solvers."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PHASES = ('phaseB3_power', 'phaseB4_navy', 'phaseB5_orbital', 'phaseB6_deeppack')
sys.path.insert(0, str(ROOT / 'sim'))


class GmshFixture(ModuleType):
    def __init__(self):
        super().__init__('gmsh')
        self.trace = []
        self.counter = 0
        self.option = SimpleNamespace(setNumber=self.record('option'))
        self.model = SimpleNamespace(
            occ=self, mesh=SimpleNamespace(
                field=SimpleNamespace(add=self.record('field.add', 1),
                    setNumbers=self.record('field.numbers'), setNumber=self.record('field.number'),
                    setAsBackgroundMesh=self.record('field.background')),
                generate=self.record('generate'), setOrder=self.record('order'),
                getElementsByType=lambda _: ([1, 2, 3], []), getNodes=lambda: ([1, 2, 3, 4], [], [])),
            addPhysicalGroup=self.record('physical'),
            getParametrizationBounds=lambda *_: ([0, 0], [1, 1]),
            getValue=lambda *_: [0, 0, 0],
            getBoundary=lambda values, **_: [(2, tag) for _, tag in values],
            getBoundingBox=lambda *_: (0, 0, 0, 0, 0, 0), getEntities=lambda _: [])

    def record(self, name, result=None):
        def call(*args, **kwargs):
            self.trace.append((name, args, kwargs))
            return result
        return call

    def initialize(self): self.trace.append(('initialize',))
    def finalize(self): self.trace.append(('finalize',))
    def synchronize(self): pass
    def addCylinder(self, *args, **kwargs): return self.solid('cylinder', args, kwargs)
    def addBox(self, *args, **kwargs): return self.solid('box', args, kwargs)
    def solid(self, name, args, kwargs):
        self.counter += 1
        self.trace.append((name, args, kwargs))
        return self.counter
    def cut(self, objects, tools):
        self.trace.append(('cut', objects, tools))
        return objects, [[item] for item in objects]
    def intersect(self, objects, tools):
        self.trace.append(('intersect', objects, tools))
        return objects, [[item] for item in objects]
    def fragment(self, objects, tools):
        self.trace.append(('fragment', objects, tools))
        return objects, [[item] for item in objects]
    def getCenterOfMass(self, *args): return (0, 0, 0)
    def write(self, filename): Path(filename).write_bytes(b'fixture mesh')


class Circle:
    def __init__(self, **kwargs): pass
    def rotate_from_angax(self, *args, **kwargs): pass
    def move(self, *args): pass


def generator_result(phase, name, output, *, legacy=None, run_dir=None):
    design = ROOT / 'data/catalog' / phase / 'design.json'
    args = SimpleNamespace(run_dir=run_dir or design.parent, output_dir=output, size=.016,
                           mesh_path=output / 'b3.msh', stats_path=output / 'b3_stats.json')
    gmsh = GmshFixture()
    magpy = ModuleType('magpylib')
    magpy.current = SimpleNamespace(Circle=Circle)
    magpy.Collection = lambda *items: None
    magpy.getB = lambda _, points: np.broadcast_to([.2, .3, .4], points.shape).copy()
    from smes.campaigns.power_cli import execute
    action = {'make_cases': 'cases', 'mesh_b3': 'mesh', 'lorentz3': 'lorentz'}[name]
    with patch.dict(sys.modules, {'gmsh': gmsh, 'magpylib': magpy}), contextlib.redirect_stdout(io.StringIO()):
        execute(phase[5:7], action, args)
    result = {}
    for path in sorted(output.iterdir()):
        if path.suffix == '.npz':
            with np.load(path) as arrays:
                result[path.name] = {key: {'shape': list(arrays[key].shape), 'sha256': hashlib.sha256(arrays[key].tobytes()).hexdigest()} for key in arrays.files}
        else:
            result[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if name == 'mesh_b3':
        result['gmsh_trace'] = hashlib.sha256(json.dumps(gmsh.trace).encode()).hexdigest()
    return result


class PowerGeneratorsTest(unittest.TestCase):
    def test_geometry_profiles_preserve_fixed_b3_and_selected_pack_rules(self):
        from smes.campaigns.power_cli import geometry_loader
        with tempfile.TemporaryDirectory() as directory:
            design_path = Path(directory) / 'design.json'
            selected = json.loads((ROOT / 'data/catalog/phaseB3_power/design.json').read_text())
            selected.update(n=24, pr_m=.035, pa_m=.25, t_case_m=.03)
            design_path.write_text(json.dumps(selected))
            fixed = geometry_loader('B3')(design_path)
            self.assertEqual((fixed['n'], fixed['pr'], fixed['pa'], fixed['ct']),
                             (18, .02, .4, .02))
            for phase in ('B4', 'B5', 'B6'):
                with self.subTest(phase=phase):
                    geometry = geometry_loader(phase)(design_path)
                    self.assertEqual((geometry['n'], geometry['pr'], geometry['pa'], geometry['ct']),
                                     (24, .035, .25, .03))
                    self.assertEqual(geometry['NI'], selected['turns'] * selected['I_op_kA'] * 1e3 / 24)
            with self.assertRaises(KeyError):
                geometry_loader('unknown')

    def test_all_phase_artifacts_match_pre_extraction_generators(self):
        expected = json.loads((Path(__file__).parent / 'fixtures/power-generators.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            for phase in PHASES:
                for name in ('make_cases', 'mesh_b3', 'lorentz3'):
                    with self.subTest(phase=phase, name=name):
                        output = Path(directory) / phase / name
                        output.mkdir(parents=True)
                        self.assertEqual(generator_result(phase, name, output), expected[phase][name])

    def test_generators_reject_retained_and_missing_selected_design_before_native_import(self):
        probe = '''import builtins, runpy, sys
script = sys.argv[1]
sys.path.insert(0, str(__import__('pathlib').Path(script).parent))
sys.argv = [script, *sys.argv[2:]]
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name in ('gmsh', 'magpylib'):
        raise AssertionError('NATIVE_IMPORT_BEFORE_VALIDATION')
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
runpy.run_path(script, run_name='__main__')
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            missing = root / 'missing'; missing.mkdir()
            retained = root / 'retained'; retained.mkdir()
            (retained / '.retained-campaign').write_text('sealed')
            (retained / 'design.json').write_bytes((ROOT / 'data/catalog/phaseB3_power/design.json').read_bytes())
            alias = root / 'alias'; alias.symlink_to(retained, target_is_directory=True)
            for phase in PHASES:
                for name in ('make_cases', 'mesh_b3', 'lorentz3'):
                    for run in (missing, retained, alias):
                        with self.subTest(phase=phase, name=name, run=run):
                            command = [sys.executable, '-c', probe, str(ROOT / 'src/smes/campaigns/power_cli.py'), phase[5:7], {'make_cases': 'cases', 'mesh_b3': 'mesh', 'lorentz3': 'lorentz'}[name], '--run-dir', str(run)]
                            result = subprocess.run(command, capture_output=True, text=True)
                            self.assertNotEqual(result.returncode, 0)
                            self.assertNotIn('NATIVE_IMPORT_BEFORE_VALIDATION', result.stderr)
            self.assertEqual({p.name for p in retained.iterdir()}, {'.retained-campaign', 'design.json'})

    def test_cases_use_changed_selected_snapshot_instead_of_stale_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for phase in PHASES:
                with self.subTest(phase=phase):
                    run = root / phase; run.mkdir()
                    selected = json.loads((ROOT / 'data/catalog' / phase / 'design.json').read_text())
                    selected['R_m'] += .125
                    (run / 'design.json').write_text(json.dumps(selected))
                    (run / 'geom.json').write_text('{"R": -999}')
                    generator_result(phase, 'make_cases', run, run_dir=run)
                    first = json.loads((run / 'geom.json').read_text())
                    self.assertEqual(first['R'], selected['R_m'])
                    selected['R_m'] += .25
                    (run / 'design.json').write_text(json.dumps(selected))
                    generator_result(phase, 'make_cases', run, run_dir=run)
                    second = json.loads((run / 'geom.json').read_text())
                    self.assertEqual(second['R'], selected['R_m'])
                    self.assertNotEqual(first, second)

    def test_cli_dispatch_preserves_phase_and_explicit_analysis_tag(self):
        from smes.campaigns.power_cli import main
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = root / 'run'; run.mkdir()
            (run / 'design.json').write_bytes((ROOT / 'data/catalog/phaseB3_power/design.json').read_bytes())
            for phase in ('B3', 'B4', 'B5', 'B6'):
                for tag in ('mu0', 'mu025'):
                    with patch('smes.campaigns.power_cli.execute', return_value={}) as dispatch, contextlib.redirect_stdout(io.StringIO()):
                        main([phase, 'analyze', '--run-dir', str(run),
                              '--output-dir', str(root / 'new-analysis'), '--tag', tag])
                    selected, action, args = dispatch.call_args.args
                    self.assertEqual((selected, action, args.tag), (phase, 'analyze', tag))
                    self.assertEqual(args.run_dir, run.resolve())
            with patch('smes.campaigns.power_cli.execute', return_value={}) as dispatch, contextlib.redirect_stdout(io.StringIO()):
                main(['B3', 'analyze', '--run-dir', str(run), '--output-dir', str(root / 'new-analysis')])
            self.assertEqual(dispatch.call_args.args[2].tag, 'mu0')

    def test_shared_modules_have_no_import_effects_or_native_imports(self):
        probe = '''import builtins
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name in ('gmsh', 'magpylib'):
        raise AssertionError(name)
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
from smes.campaigns import power_cases, power_mesh, power_lorentz
'''
        result = subprocess.run([sys.executable, '-c', probe], cwd=ROOT / 'sim', capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
