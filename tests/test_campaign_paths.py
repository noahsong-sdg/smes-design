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
                source = Path(directory) / 'geom3.py'
                shutil.copy2(ROOT / 'sim' / campaign / 'geom3.py', source)
                spec = importlib.util.spec_from_file_location('isolated_geometry', source)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self.assertFalse(source.with_name('design.json').exists())
                with self.assertRaises(FileNotFoundError):
                    module.load_geometry(source.with_name('design.json'))
                design = ROOT / 'data/catalog' / campaign / 'design.json'
                geometry = module.load_geometry(design)
                self.assertEqual(geometry['R'], json.loads(design.read_text())['R_m'])

    def test_cases_use_selected_run_and_source_template_from_unrelated_cwd(self):
        for campaign in CAMPAIGNS:
            with self.subTest(campaign=campaign), tempfile.TemporaryDirectory() as directory:
                run = Path(directory) / 'run'; run.mkdir()
                shutil.copy2(ROOT / 'data/catalog' / campaign / 'design.json', run)
                script = ROOT / 'sim' / campaign / 'make_cases.py'
                subprocess.run([sys.executable, str(script), '--run-dir', str(run)],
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
            script = ROOT / 'sim/phaseB3_power/run.sh'
            subprocess.run(['bash', str(script), str(run), 'mu0.export'], env=environment, check=True)
            args = capture.read_text().splitlines()
            self.assertIn(str(script.parent) + ':/source:ro', args)
            self.assertIn(str(run.resolve()) + ':/work', args)
            self.assertEqual(args[-1], '/work/mu0.export')
            retained = temp / 'retained'; retained.mkdir()
            (retained / '.retained-campaign').touch()
            nested = retained / 'nested'; nested.mkdir()
            (nested / 'mu0.export').write_text('retained export')
            result = subprocess.run(['bash', str(script), str(nested), 'mu0.export'],
                                    env=environment, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained evidence is read-only', result.stderr)

            result = subprocess.run(['bash', str(script), str(script.parent), 'mu0.export'],
                                    env=environment, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('separate from source', result.stderr)

    def test_generation_cannot_overwrite_retained_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            shutil.copy2(ROOT / 'data/catalog/phaseB3_power/design.json', run)
            (run / '.retained-campaign').touch()
            result = subprocess.run([sys.executable, str(ROOT / 'sim/phaseB3_power/make_cases.py'),
                                     '--run-dir', str(run)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('retained evidence is read-only', result.stderr)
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
                    result = subprocess.run([sys.executable, str(ROOT / 'sim' / campaign / 'summarize.py'),
                                             '--run-dir', str(run), '--output-dir', str(output)],
                                            capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('retained evidence is read-only', result.stderr)
                    self.assertFalse((output / 'results.json').exists())
                self.assertFalse((retained / 'new-analysis').exists())

    def test_analysis_cannot_overwrite_retained_run(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            shutil.copy2(ROOT / 'data/catalog/phaseB3_power/design.json', run)
            result = subprocess.run([sys.executable, str(ROOT / 'sim/phaseB3_power/summarize.py'),
                                     '--run-dir', str(run), '--output-dir', str(run)],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('separate from retained run', result.stderr)
            self.assertFalse((run / 'results.json').exists())
