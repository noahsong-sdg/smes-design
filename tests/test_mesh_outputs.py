"""Validate both mesh artifacts before native meshing can touch selected inputs."""
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sim'))


def destinations(run, output, name):
    # Imported lazily: command tests still diagnose native import ordering clearly.
    from smes.campaigns.aster_paths import mesh_destinations
    return mesh_destinations(run, output, name)


def selected_run(root, campaign):
    run = root / campaign
    run.mkdir()
    design = (ROOT / 'data/catalog' / campaign / 'design.json').read_bytes()
    (run / 'design.json').write_bytes(design)
    return run


NATIVE_IMPORT_PROBE = r"""
import builtins, pathlib, runpy, sys
script = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(script.parent))
sys.argv[:] = [str(script), *sys.argv[2:]]
original_import = builtins.__import__
def guarded_import(name, *args, **kwargs):
    if name == 'gmsh' or name.startswith('gmsh.'):
        raise AssertionError('NATIVE_GMSH_IMPORT_BEFORE_VALIDATION')
    return original_import(name, *args, **kwargs)
builtins.__import__ = guarded_import
runpy.run_path(str(script), run_name='__main__')
"""


class MeshOutputsTest(unittest.TestCase):
    def test_valid_mesh_and_statistics_names_are_distinct_and_selected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'phaseB7_ring')
            output = root / 'outputs'
            output.mkdir()
            mesh, stats = destinations(run, output, 'b7f.msh')
            self.assertEqual(mesh, output.resolve() / 'b7f.msh')
            self.assertEqual(stats, output.resolve() / 'b7f_stats.json')
            # Replacing every '.msh' in a full path would corrupt this valid name.
            mesh, stats = destinations(run, output, 'detail.msh.msh')
            self.assertEqual(mesh.name, 'detail.msh.msh')
            self.assertEqual(stats.name, 'detail.msh_stats.json')
            self.assertEqual(list(output.iterdir()), [])

    def test_missing_suffix_and_paths_outside_output_are_rejected_without_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'phaseB7_ring')
            output = root / 'outputs'
            output.mkdir()
            before = (run / 'design.json').read_bytes()
            for name in ('mesh', 'design.json', '../outside.msh', str(root / 'absolute.msh')):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    destinations(run, output, name)
            self.assertEqual((run / 'design.json').read_bytes(), before)
            self.assertEqual(list(output.iterdir()), [])
            self.assertFalse((root / 'outside.msh').exists())
            self.assertFalse((root / 'absolute.msh').exists())

    def test_source_retained_and_symlink_output_boundaries_are_enforced(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'phaseB7_ring')
            retained = root / 'retained'
            retained.mkdir()
            marker = retained / '.retained-campaign'
            marker.write_text('immutable')
            alias = root / 'retained-alias'
            alias.symlink_to(retained, target_is_directory=True)
            for output in (ROOT / 'sim/phaseB4_navy', retained / 'nested', alias / 'nested'):
                with self.subTest(output=output), self.assertRaises(ValueError):
                    destinations(run, output, 'b7f.msh')
            self.assertEqual(marker.read_text(), 'immutable')
            self.assertEqual([p.name for p in retained.iterdir()], ['.retained-campaign'])

    def test_mesh_or_statistics_cannot_alias_design_or_each_other(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'phaseB7_ring')
            design = run / 'design.json'
            before = design.read_bytes()
            for artifact in ('mesh', 'stats'):
                for link in ('symlink', 'hardlink'):
                    with self.subTest(artifact=artifact, link=link):
                        output = root / (artifact + '-' + link)
                        output.mkdir()
                        target = output / ('b7f.msh' if artifact == 'mesh' else 'b7f_stats.json')
                        if link == 'symlink':
                            target.symlink_to(design)
                        else:
                            target.hardlink_to(design)
                        with self.assertRaises(ValueError):
                            destinations(run, output, 'b7f.msh')
                        self.assertEqual(design.read_bytes(), before)
            output = root / 'same-artifact'
            output.mkdir()
            mesh = output / 'b7f.msh'
            mesh.write_bytes(b'previous mesh')
            stats = output / 'b7f_stats.json'
            stats.hardlink_to(mesh)
            with self.assertRaises(ValueError):
                destinations(run, output, 'b7f.msh')
            self.assertEqual(mesh.read_bytes(), b'previous mesh')
            self.assertEqual(stats.read_bytes(), b'previous mesh')

    def test_existing_mesh_symlink_cannot_escape_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'phaseB7_ring')
            output = root / 'outputs'
            output.mkdir()
            outside = root / 'outside.msh'
            outside.write_text('previous unrelated evidence')
            (output / 'b7f.msh').symlink_to(outside)
            with self.assertRaises(ValueError):
                destinations(run, output, 'b7f.msh')
            self.assertEqual(outside.read_text(), 'previous unrelated evidence')

    def test_all_five_mesh_clis_reject_bad_outputs_before_native_import(self):
        families = ('phaseB3_power', 'phaseB4_navy', 'phaseB5_orbital',
                    'phaseB6_deeppack', 'phaseB7_ring')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for campaign in families:
                run = selected_run(root, campaign)
                source = ROOT / 'sim' / campaign
                script = source / 'mesh_b7.py' if campaign == 'phaseB7_ring' else ROOT / 'src/smes/campaigns/power_cli.py'
                alias = run / 'design-alias.msh'
                alias.symlink_to(run / 'design.json')
                before = (run / 'design.json').read_bytes()
                invalid = ('mesh', 'design.json', '../escaped.msh',
                           str(root / 'absolute.msh'), alias.name)
                for name in invalid:
                    with self.subTest(campaign=campaign, name=name):
                        arguments = ['0.02', name]
                        if campaign != 'phaseB7_ring':
                            arguments = [campaign[5:7], 'mesh', '--run-dir', str(run), *arguments]
                        result = subprocess.run(
                            [sys.executable, '-c', NATIVE_IMPORT_PROBE, str(script), *arguments],
                            cwd=run, capture_output=True, text=True)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertNotIn('NATIVE_GMSH_IMPORT_BEFORE_VALIDATION', result.stderr)
                self.assertEqual((run / 'design.json').read_bytes(), before)
                self.assertEqual({p.name for p in run.iterdir()}, {'design.json', alias.name})
            self.assertFalse((root / 'escaped.msh').exists())
            self.assertFalse((root / 'absolute.msh').exists())

    def test_b7_fragment_groups_are_consumed_once_in_sequence(self):
        # Exercise the actual closure over an OCC result fixture, without a mesher.
        tree = ast.parse((ROOT / 'sim/phaseB7_ring/mesh_b7.py').read_text())
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        take = next(node for node in main.body if isinstance(node, ast.FunctionDef) and node.name == 'take')
        idx = next(node for node in main.body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == 'idx' for target in node.targets))
        fixture = ast.parse('''
def consume(m1):
    idx = 0
    def take(cnt):
        pass
    return take(2), take(1), take(1)
''')
        fixture.body[0].body[0] = copy.deepcopy(idx)
        fixture.body[0].body[1] = copy.deepcopy(take)
        namespace = {}
        exec(compile(ast.fix_missing_locations(fixture), '<b7-fragment-fixture>', 'exec'), namespace)
        groups = [[(3, 4), (3, 2)], [(3, 2), (3, 9)], [(3, 12)], [(3, 20), (3, 17)]]
        self.assertEqual(namespace['consume'](groups), ([2, 4, 9], [12], [17, 20]))


if __name__ == '__main__':
    unittest.main()
