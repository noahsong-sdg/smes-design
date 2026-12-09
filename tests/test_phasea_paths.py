"""The Norris benchmark keeps source, raw campaign data and derived analysis separate."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'sim/phaseA_fiqus'


class PhaseAPathsTest(unittest.TestCase):
    def test_analysis_reads_selected_campaign_from_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            campaign = root / 'campaign'
            for amplitude in (36, 60, 84, 108):
                power = campaign / f'runs/I{amplitude}/Geometry_1/Mesh_1/Solution_{amplitude}/txt_files/power.txt'
                power.parent.mkdir(parents=True)
                power.write_text('0.005 1\n0.015 1\n0.025 1\n')
            output = root / 'analysis'
            subprocess.run([sys.executable, str(SOURCE / 'analyze.py'), '--campaign-dir', str(campaign),
                            '--output-dir', str(output)], cwd=root, check=True, capture_output=True)
            table = (output / 'results_table.md').read_text()
            self.assertEqual(table.count('2.0000e-02'), 4)
            self.assertTrue((output / 'fiqus_vs_norris.png').is_file())
            self.assertFalse((campaign / 'results_table.md').exists())

    def test_producer_uses_source_template_and_readonly_mount(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            campaign = root / 'campaign'
            campaign.mkdir()
            docker = root / 'docker'
            docker.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$DOCKER_ARGS"\nexit 7\n')
            docker.chmod(0o755)
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'], DOCKER_ARGS=str(root / 'args'))
            result = subprocess.run(['bash', str(SOURCE / 'run_one.sh'), str(campaign), '36'],
                                    cwd=root, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 7)
            self.assertEqual((campaign / 'inputs/strip_36.yaml').read_text(),
                             (SOURCE / 'base.yaml').read_text().replace('AMP', '36'))
            args = (root / 'args').read_text().splitlines()
            self.assertIn(str(SOURCE) + ':/source:ro', args)
            self.assertIn(str(campaign.resolve()) + ':/work', args)
            self.assertIn('/source/run_fiqus.py', args)
            self.assertTrue(any('CAC_CC_constJc_template.pro:ro' in value for value in args))

    def test_stale_invocation_and_any_retained_ancestor_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            campaign = root / 'input'
            campaign.mkdir()
            retained = root / 'other-campaign/retained'
            nested = retained / 'nested'
            nested.mkdir(parents=True)
            (retained / '.retained-campaign').touch()
            alias = root / 'alias'
            alias.symlink_to(nested, target_is_directory=True)
            stale = subprocess.run([sys.executable, str(SOURCE / 'analyze.py')], cwd=root,
                                   capture_output=True, text=True)
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn('--campaign-dir', stale.stderr)
            for target in (retained, nested, alias):
                commands = (
                    [sys.executable, str(SOURCE / 'analyze.py'), '--campaign-dir', str(campaign),
                     '--output-dir', str(target / 'analysis')],
                    ['bash', str(SOURCE / 'run_one.sh'), str(target), '36'],
                    ['bash', str(SOURCE / 'run_all.sh'), str(target)],
                )
                for command in commands:
                    result = subprocess.run(command, cwd=root, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('retained evidence is read-only', result.stderr)
                for name in ('analysis', 'inputs', 'runs'):
                    self.assertFalse((target / name).exists())


if __name__ == '__main__':
    unittest.main()
