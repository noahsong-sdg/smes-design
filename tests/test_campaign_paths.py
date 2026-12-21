"""Retained campaigns read explicit snapshots and never populate source on import."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGNS = ('phaseB3_power', 'phaseB4_navy', 'phaseB5_orbital', 'phaseB6_deeppack')


class CampaignPathsTest(unittest.TestCase):
    def test_geometry_import_does_not_recreate_stale_source_snapshot(self):
        for campaign in CAMPAIGNS:
            with self.subTest(campaign=campaign), tempfile.TemporaryDirectory() as directory:
                source = Path(directory) / 'power_geometry.py'
                shutil.copy2(ROOT / 'src/smes/campaigns/power_geometry.py', source)
                spec = importlib.util.spec_from_file_location('isolated_geometry', source)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self.assertFalse(source.with_name('design.json').exists())
                with self.assertRaises(FileNotFoundError):
                    module.load_geometry(source.with_name('design.json'))
                design = ROOT / 'data/catalog' / campaign / 'design.json'
                geometry = module.load_geometry(design, fixed_pack=campaign == 'phaseB3_power')
                self.assertEqual(geometry['R'], json.loads(design.read_text())['R_m'])

    def test_cases_use_selected_run_and_source_template_from_unrelated_cwd(self):
        for campaign in CAMPAIGNS:
            with self.subTest(campaign=campaign), tempfile.TemporaryDirectory() as directory:
                run = Path(directory) / 'run'; run.mkdir()
                shutil.copy2(ROOT / 'data/catalog' / campaign / 'design.json', run)
                script = ROOT / 'src/smes/campaigns/power_cli.py'
                subprocess.run([sys.executable, str(script), campaign[5:7], 'cases', '--run-dir', str(run)],
                               cwd=directory, check=True, capture_output=True, text=True)
                self.assertTrue((run / 'geom.json').is_file())
                self.assertIn('/work/mu0.comm', (run / 'mu0.export').read_text())
                self.assertFalse((Path(directory) / 'geom.json').exists())

    def test_docker_mounts_source_readonly_and_selected_run_writable(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory); run = temp / 'run'; run.mkdir()
            (run / 'mu0.export').write_text('retained export')
            fake = temp / 'docker'; fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$DOCKER_ARGS"\n')
            fake.chmod(0o755)
            capture = temp / 'args'
            environment = dict(os.environ, PATH=str(temp) + ':' + os.environ['PATH'], DOCKER_ARGS=str(capture))
            script = ROOT / 'src/smes/campaigns/power_cli.py'
            subprocess.run([sys.executable, str(script), 'B3', 'run', '--run-dir', str(run)], env=environment, check=True)
            args = capture.read_text().splitlines()
            self.assertIn(str(ROOT / 'sim/phaseB3_power') + ':/source:ro', args)
            self.assertIn(str(run.resolve()) + ':/work', args)
            self.assertEqual(args[-1], '/work/mu0.export')
            retained = temp / 'retained'; retained.mkdir()
            (retained / '.retained-campaign').touch()
            nested = retained / 'nested'; nested.mkdir()
            (nested / 'mu0.export').write_text('retained export')
            result = subprocess.run([sys.executable, str(script), 'B3', 'run', '--run-dir', str(nested)],
                                    env=environment, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained', result.stderr.lower())

            result = subprocess.run([sys.executable, str(script), 'B3', 'run', '--run-dir', str(script.parent)],
                                    env=environment, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('source', result.stderr.lower())

    def test_generation_cannot_overwrite_retained_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            shutil.copy2(ROOT / 'data/catalog/phaseB3_power/design.json', run)
            (run / '.retained-campaign').touch()
            result = subprocess.run([sys.executable, str(ROOT / 'src/smes/campaigns/power_cli.py'), 'B3', 'cases',
                                     '--run-dir', str(run)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained', result.stderr.lower())
            self.assertFalse((run / 'geom.json').exists())

    def test_outputs_cannot_write_a_different_retained_campaign_or_descendant(self):
        for campaign in CAMPAIGNS:
            with self.subTest(campaign=campaign), tempfile.TemporaryDirectory() as directory:
                root = Path(directory); run = root / 'run'; run.mkdir()
                retained = root / 'another-retained'; retained.mkdir()
                (retained / '.retained-campaign').touch()
                shutil.copy2(ROOT / 'data/catalog' / campaign / 'design.json', run)
                alias = root / 'retained-alias'; alias.symlink_to(retained, target_is_directory=True)
                for output in (retained, retained / 'new-analysis', alias / 'new-analysis'):
                    result = subprocess.run([sys.executable, str(ROOT / 'src/smes/campaigns/power_cli.py'), campaign[5:7], 'analyze',
                                             '--run-dir', str(run), '--output-dir', str(output)],
                                            capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('retained', result.stderr.lower())
                    self.assertFalse((output / 'results.json').exists())
                self.assertFalse((retained / 'new-analysis').exists())

    def test_analysis_cannot_overwrite_retained_run(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            shutil.copy2(ROOT / 'data/catalog/phaseB3_power/design.json', run)
            result = subprocess.run([sys.executable, str(ROOT / 'src/smes/campaigns/power_cli.py'), 'B3', 'analyze',
                                     '--run-dir', str(run), '--output-dir', str(run)],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('separate from retained run', result.stderr)
            self.assertFalse((run / 'results.json').exists())
