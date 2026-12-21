"""B2 dispatch authorizes the actual working child before any scientific IO."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'sim/phaseB2_aster'


class B2ExecutionTest(unittest.TestCase):
    def test_selected_arrays_publish_complete_results_and_plot_failure_publishes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            child = root / 'b2'; child.mkdir()
            (child / 'params.json').write_text((ROOT / 'studies/engineering/reference/params.json').read_text())
            arrays = {'xyz': np.array([[10., .1, .1], [10., .1, .2]]),
                      'u': np.ones((2, 3)) * 2e-6,
                      'u_comps': np.array(['DX', 'DY', 'DZ']),
                      's_PACK': np.ones((2, 6)) * 2e6}
            for group in ('CASE', 'NOSE', 'BUCK', 'PACK'):
                arrays['m_' + group] = np.ones(2, dtype=bool)
                arrays['vm_' + group] = np.array([2e6, 4e6])
            np.savez(child / 'out_selected.npz', **arrays)
            output = root / 'complete'
            command = [sys.executable, str(SOURCE / 'campaign.py'), '--run-dir', str(root),
                       'b2/post.py', '--output-dir', str(output)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads((output / 'results.json').read_text())
            self.assertEqual(set(data), {'selected'})
            self.assertEqual(data['selected']['vm_CASE']['max'], 4)
            self.assertTrue((output / 'plot_selected.png').is_file())
            failed = root / 'failed'
            code = ('import runpy,sys; import matplotlib; matplotlib.use("Agg"); '
                    'import matplotlib.pyplot; from unittest.mock import patch; '
                    'sys.path.insert(0,sys.argv[1]); sys.argv=[sys.argv[2],"--output-dir",sys.argv[3]]; '
                    '\nwith patch("matplotlib.figure.Figure.savefig",side_effect=RuntimeError("plot failed")):'
                    '\n runpy.run_path(sys.argv[0],run_name="__main__")')
            result = subprocess.run([sys.executable, '-c', code, str(SOURCE / 'b2'),
                                     str(SOURCE / 'b2/post.py'), str(failed)],
                                    cwd=child, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('plot failed', result.stderr)
            self.assertFalse(failed.exists())

    def test_imports_do_not_parse_arguments_read_snapshots_or_create_outputs(self):
        scripts = ('b2/geom.py', 'b2/make_cases.py', 'b2/mesh_b2.py',
                   'b2/lorentz.py', 'b2/post.py', 'bench/mesh_bench.py',
                   'bench/check_bench.py')
        code = ('import importlib.util,sys; '
                'sys.path.insert(0,sys.argv[2]); '
                's=importlib.util.spec_from_file_location("isolated",sys.argv[1]); '
                'm=importlib.util.module_from_spec(s); s.loader.exec_module(m)')
        with tempfile.TemporaryDirectory() as directory:
            for script in scripts:
                with self.subTest(script=script):
                    source = SOURCE / script
                    result = subprocess.run([sys.executable, '-c', code, str(source),
                                             str(source.parent), '--unexpected-argument'],
                                            cwd=directory, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(list(Path(directory).iterdir()), [])

    def test_dispatch_checks_resolved_child_and_whole_project_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = root / 'run'; run.mkdir()
            retained = root / 'retained'; retained.mkdir()
            (retained / '.retained-campaign').touch()
            (retained / 'params.json').write_text((ROOT / 'studies/engineering/reference/params.json').read_text())
            for target in (retained, SOURCE / 'b2', ROOT / 'sim/phaseB4_navy'):
                child = run / 'b2'
                child.symlink_to(target, target_is_directory=True)
                try:
                    result = subprocess.run([sys.executable, str(SOURCE / 'campaign.py'),
                                             '--run-dir', str(run), 'b2/make_cases.py'],
                                            capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertRegex(result.stderr.lower(), 'retained|source')
                    self.assertFalse((retained / 'geom.json').exists())
                finally:
                    child.unlink()

    def test_docker_rejects_nested_retained_export_before_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            child = root / 'b2'; child.mkdir()
            (child / '.retained-campaign').touch()
            (child / 'case.export').write_text('frozen export')
            result = subprocess.run(['bash', str(SOURCE / 'run.sh'), str(root), 'b2/case.export'],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained', result.stderr.lower())

    def test_analysis_refuses_stale_destination_and_does_not_publish_missing_raw(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'bench').mkdir()
            output = root / 'old-analysis'; output.mkdir()
            old = output / 'bench_results.json'; old.write_text('{"old":true}')
            command = [sys.executable, str(SOURCE / 'campaign.py'), '--run-dir', str(root),
                       'bench/check_bench.py', '--output-dir']
            result = subprocess.run(command + [str(output)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(old.read_text(), '{"old":true}')
            fresh = root / 'fresh-analysis'
            result = subprocess.run(command + [str(fresh)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(fresh.exists())


if __name__ == '__main__':
    unittest.main()
