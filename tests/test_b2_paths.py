"""B2 frozen fixtures use selected campaign roots, not source-side generated files."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'sim/phaseB2_aster'


class B2PathsTest(unittest.TestCase):
    def test_generation_reads_selected_parameter_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'b2').mkdir()
            params = json.loads((ROOT / 'studies/engineering/reference/params.json').read_text())
            params['major_radius_m'] *= 1.01
            (root / 'b2/params.json').write_text(json.dumps(params))
            result = subprocess.run([sys.executable, str(SOURCE / 'campaign.py'), '--run-dir', str(root),
                                     'b2/make_cases.py'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((root / 'b2/geom.json').read_text())['R'], params['major_radius_m'])
            self.assertIn('/work/b2/comb_bonded.comm', (root / 'b2/comb_bonded.export').read_text())
            self.assertFalse((SOURCE / 'b2/geom.json').exists())

    def test_retained_marker_blocks_generation_and_docker(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.retained-campaign').touch()
            result = subprocess.run([sys.executable, str(SOURCE / 'campaign.py'), '--run-dir', str(root),
                                     'b2/make_cases.py'], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained', result.stderr.lower())
            result = subprocess.run(['bash', str(SOURCE / 'run.sh'), str(root), 'b2/comb_bonded.export'],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained', result.stderr.lower())

    def test_analysis_refuses_source_and_retained_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.retained-campaign').touch()
            (root / 'b2').mkdir()
            sibling = root.parent / (root.name + '-retained')
            sibling.mkdir()
            self.addCleanup(shutil.rmtree, sibling)
            (sibling / '.retained-campaign').touch()
            for output in (SOURCE, root / 'analysis', sibling / 'analysis'):
                result = subprocess.run([sys.executable, str(SOURCE / 'campaign.py'), '--run-dir', str(root),
                                         'b2/post.py', '--output-dir', str(output)],
                                        capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertRegex(result.stderr.lower(), 'source|retained')


if __name__ == '__main__':
    unittest.main()
