"""B7 execution selects run inputs explicitly and keeps source read-only."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'sim/phaseB7_ring'


class B7PathsTest(unittest.TestCase):
    def test_pre_migration_source_snapshot_is_not_required(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            shutil.copy2(ROOT / 'data/catalog/phaseB7_ring/design.json', run / 'design.json')
            result = subprocess.run([sys.executable, str(SOURCE / 'campaign.py'),
                                     '--run-dir', str(run), 'make_cases.py'],
                                    cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            geometry = json.loads((run / 'geom.json').read_text())
            design = json.loads((run / 'design.json').read_text())
            self.assertEqual(geometry['R'], design['R_m'])
            self.assertIn('/work/mu0.comm', (run / 'mu0.export').read_text())
            self.assertFalse((SOURCE / 'design.json').exists())
            self.assertFalse((SOURCE / 'geom.json').exists())

    def test_stale_source_snapshot_is_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'project/sim/phaseB7_ring'
            run = root / 'run'
            source.mkdir(parents=True)
            shutil.copy2(ROOT / 'sim/aster_paths.py', source.parent / 'aster_paths.py')
            run.mkdir()
            for name in ('campaign.py', 'geom3.py', 'make_cases.py', 'template.comm'):
                shutil.copy2(SOURCE / name, source / name)
            design = json.loads((ROOT / 'data/catalog/phaseB7_ring/design.json').read_text())
            (run / 'design.json').write_text(json.dumps(design))
            (source / 'design.json').write_text(json.dumps({**design, 'R_m': -1}))
            subprocess.run([sys.executable, str(source / 'campaign.py'), '--run-dir', str(run),
                            'make_cases.py'], check=True, capture_output=True)
            self.assertEqual(json.loads((run / 'geom.json').read_text())['R'], design['R_m'])
            self.assertEqual(json.loads((source / 'design.json').read_text())['R_m'], -1)

    def test_launcher_rejects_source_as_writable_run(self):
        result = subprocess.run([sys.executable, str(SOURCE / 'campaign.py'),
                                 '--run-dir', str(SOURCE), 'make_cases.py'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('outside the source', result.stderr)

    def test_docker_mounts_source_readonly_and_selected_run_writable(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            docker = run / 'docker'
            docker.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$CAPTURE"\n')
            docker.chmod(0o755)
            capture = run / 'args'
            environment = dict(os.environ, PATH=str(run) + os.pathsep + os.environ['PATH'], CAPTURE=str(capture))
            subprocess.run(['bash', str(SOURCE / 'run.sh'), str(run), 'mu0.export'],
                           env=environment, check=True)
            args = capture.read_text().splitlines()
            self.assertIn(str(SOURCE) + ':/source:ro', args)
            self.assertIn(str(run.resolve()) + ':/work', args)
            self.assertEqual(args[-1], '/work/mu0.export')

    def test_analysis_rejects_source_output_destination(self):
        result = subprocess.run([sys.executable, str(SOURCE / 'ss_post.py'),
                                 '--output-dir', str(SOURCE)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('outside the source', result.stderr)

    def test_sibling_retained_outputs_and_descendant_solver_runs_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            retained = root / 'other-retained'
            work = retained / 'nested'
            work.mkdir(parents=True)
            (retained / '.retained-campaign').touch()
            result = subprocess.run([sys.executable, str(SOURCE / 'ss_post.py'),
                                     '--output-dir', str(work / 'analysis')],
                                    cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('outside retained evidence', result.stderr)
            result = subprocess.run(['bash', str(SOURCE / 'run.sh'), str(work), 'mu0.export'],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained evidence', result.stderr)

    def test_analysis_requires_separate_output_destination(self):
        result = subprocess.run([sys.executable, str(SOURCE / 'ss_post.py')],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('--output-dir', result.stderr)


if __name__ == '__main__':
    unittest.main()
