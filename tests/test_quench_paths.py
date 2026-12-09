"""Phase C execution uses explicit data roots and cannot overwrite retained evidence."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'sim/phaseC_quench'


class QuenchPathsTest(unittest.TestCase):
    def test_generator_requires_explicit_campaign_and_rejects_retained_data(self):
        with tempfile.TemporaryDirectory() as directory:
            campaign = Path(directory)
            (campaign / '.retained-campaign').touch()
            for args, message in (([], '--campaign-dir'),
                                  (['--campaign-dir', str(campaign)], 'retained evidence')):
                result = subprocess.run([sys.executable, str(SOURCE / 'make_inputs.py'), *args],
                                        cwd=directory, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
            self.assertFalse((campaign / 'inputs').exists())

    def test_input_generation_is_independent_of_source_and_caller_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            campaign = Path(directory) / 'fresh'
            campaign.mkdir()
            subprocess.run([sys.executable, str(SOURCE / 'make_inputs.py'),
                            '--campaign-dir', str(campaign)], cwd=directory,
                           capture_output=True, text=True, check=True)
            import yaml
            for name in ('a_ins_3p2', 'b_ins_1p0', 'c_NI_3p2'):
                actual = yaml.safe_load((campaign / 'inputs' / f'{name}.yaml').read_text())
                self.assertEqual(actual['general']['magnet_name'], name)
                self.assertEqual(actual['power_supply']['I_control_LUT'][-1], 2000.)
            self.assertFalse((SOURCE / 'inputs').exists())

    def test_docker_source_readonly_and_solver_failure_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            campaign = root / 'campaign'
            campaign.mkdir()
            binary = root / 'docker'
            binary.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$DOCKER_ARGS"\nexit 7\n')
            binary.chmod(0o755)
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'],
                       DOCKER_ARGS=str(root / 'args'))
            result = subprocess.run(['bash', str(SOURCE / 'run_case.sh'), str(campaign), 'test'],
                                    cwd=root, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 7)
            args = (root / 'args').read_text().splitlines()
            self.assertIn(str(SOURCE) + ':/source:ro', args)
            self.assertIn(str(campaign.resolve()) + ':/work', args)
            self.assertIn('/source/run_fiqus.py', args)
            self.assertIn('FAILED', (campaign / 'runs/test.log').read_text())
            self.assertTrue((campaign / 'runs/test.time').is_file())

    def test_sibling_retained_tree_rejects_all_writable_paths(self):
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
            for target in (retained, nested, alias):
                commands = (
                    [sys.executable, str(SOURCE / 'analyze.py'), '--campaign-dir', str(campaign),
                     '--output-dir', str(target / 'new-analysis')],
                    [sys.executable, str(SOURCE / 'make_inputs.py'), '--campaign-dir', str(target)],
                    ['bash', str(SOURCE / 'run_case.sh'), str(target), 'test'],
                    [sys.executable, str(SOURCE / 'air_domain.py'), '--output-file', str(target / 'air.json')],
                    [sys.executable, str(SOURCE / 'nz_length.py'), str(root / 'missing.pos'), '0.001', str(target / 'nz.json')],
                )
                for command in commands:
                    with self.subTest(command=command):
                        result = subprocess.run(command, cwd=root, capture_output=True, text=True)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn('retained evidence is read-only', result.stderr)
                self.assertFalse((target / 'new-analysis').exists())
                self.assertFalse((target / 'inputs').exists())
                self.assertFalse((target / 'runs').exists())

    def test_analysis_refuses_source_or_retained_output(self):
        with tempfile.TemporaryDirectory() as directory:
            campaign = Path(directory) / 'campaign'
            campaign.mkdir()
            for output in (campaign, campaign / 'analysis', SOURCE / 'analysis'):
                result = subprocess.run([sys.executable, str(SOURCE / 'analyze.py'),
                                         '--campaign-dir', str(campaign), '--output-dir', str(output)],
                                        cwd=directory, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('output must be outside', result.stderr)


if __name__ == '__main__':
    unittest.main()
