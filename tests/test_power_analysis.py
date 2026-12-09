"""One selected run owns every artifact in a completed power-campaign analysis."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sim'))
from power_campaign import analyze, publication
from power_paths import validate_output


def geometry_loader(campaign):
    spec = importlib.util.spec_from_file_location(
        'fixture_geometry', ROOT / 'sim' / campaign / 'geom3.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_geometry


def selected_run(root, name, scale, campaign='phaseB3_power'):
    """Small real arrays exercise the numerical path without a solver run."""
    run = root / name
    run.mkdir()
    design = json.loads((ROOT / 'data/catalog' / campaign / 'design.json').read_text())
    design['fixture_run'] = name
    (run / 'design.json').write_text(json.dumps(design))
    (run / 'lorentz_info.json').write_text(json.dumps({'fixture_run': name}))
    (run / 'b3_stats.json').write_text(json.dumps({'fixture_run': name}))
    x = np.array([[design['R_m'] + 1, .1, z] for z in (.1, .2, .3, .4)])
    arrays = {'xyz': x, 'u_3': np.ones((4, 3)) * scale * 1e-6,
              'u_4': np.ones((4, 3)) * scale * 2e-6}
    for group in ('CASE', 'NOSE', 'BUCK', 'B0', 'B1'):
        arrays['m_' + group] = np.ones(4, dtype=bool)
        for t in range(1, 5):
            arrays[f'vm_{group}_{t}'] = np.arange(1, 5) * scale * t * 1e6
        for t in (3, 4):
            stress = np.zeros((4, 6))
            stress[:, 0] = np.arange(1, 5) * scale * t * 1e6
            arrays[f's_{group}_{t}'] = stress
    np.savez(run / 'out_mu0.npz', **arrays)
    return run


class PowerAnalysisTest(unittest.TestCase):
    def test_shared_output_boundary_preserves_retained_ancestors_and_source_siblings(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            run = selected_run(root, 'selected', 1)
            retained = root / 'retained'
            retained.mkdir()
            marker = retained / '.retained-campaign'
            marker.write_text('immutable evidence')
            alias = root / 'alias'
            alias.symlink_to(retained, target_is_directory=True)
            for output in (retained, retained / 'nested' / 'new', alias / 'new'):
                with self.subTest(output=output):
                    with self.assertRaisesRegex(ValueError, 'retained evidence is read-only'):
                        validate_output(run, output.resolve(), analysis=True)
            # The public API resolves aliases itself before enforcing the boundary.
            with self.assertRaisesRegex(ValueError, 'retained evidence is read-only'):
                analyze(run, alias / 'api-new', geometry_loader('phaseB3_power'), 'B3 power')
            with self.assertRaisesRegex(ValueError, 'separate from source'):
                validate_output(run, ROOT / 'sim/phaseB4_navy/new-analysis', analysis=True)
            sibling = root / 'retained-sibling' / 'new-analysis'
            validate_output(run, sibling, analysis=True)
            self.assertFalse(sibling.parent.exists())
            self.assertEqual(list(retained.iterdir()), [marker])
            self.assertEqual(marker.read_text(), 'immutable evidence')

    def test_new_editions_label_the_selected_campaign_and_preserve_exclusion(self):
        families = (('phaseB3_power', 'B3 power', '50mm'),
                    ('phaseB4_navy', 'B4 navy', '15mm'),
                    ('phaseB5_orbital', 'B5 orbital', '15mm'),
                    ('phaseB6_deeppack', 'B6 deep-pack', '15mm'))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for campaign, label, exclusion in families:
                with self.subTest(campaign=campaign):
                    run = selected_run(root, campaign, 1, campaign)
                    output = root / (campaign + '-analysis')
                    with patch('matplotlib.figure.Figure.suptitle') as title:
                        analyze(run, output, geometry_loader(campaign), label)
                    selected_design = json.loads((run / 'design.json').read_text())
                    self.assertIn(selected_design.get('source') or run.name, title.call_args.args[0])
                    result = json.loads((output / 'results.json').read_text())
                    self.assertIn('excluding_nose_end_corner_' + exclusion,
                                  result['case_fatigue_summary'])

    def test_cross_campaign_entrypoint_preserves_selected_design_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'selected-orbital', 1, 'phaseB5_orbital')
            output = root / 'summary'
            result = subprocess.run(
                [sys.executable, str(ROOT / 'sim/phaseB4_navy/summarize.py'),
                 '--run-dir', str(run), '--output-dir', str(output)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            summary = json.loads((output / 'results.json').read_text())
            receipt = json.loads((output / 'analysis.json').read_text())
            self.assertEqual(receipt['analysis_profile'], 'B4 navy')
            self.assertEqual(receipt['design_source'], summary['design']['source'])
            self.assertIn('orbital_dc', summary['model_notes']['peak_field'])
            self.assertNotIn('B4 navy', summary['model_notes']['peak_field'])

    def test_design_is_read_once_for_geometry_summary_and_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'original-run', 1, 'phaseB5_orbital')
            output = root / 'summary'
            design_path = run.resolve() / 'design.json'
            original = json.loads(design_path.read_text())
            reads = []
            read_text = Path.read_text

            def changing_read(path, *args, **kwargs):
                contents = read_text(path, *args, **kwargs)
                if path == design_path:
                    reads.append(path)
                    altered = {**original, 'source': 'changed after first read', 'R_m': 99}
                    path.write_text(json.dumps(altered))
                return contents

            with patch.object(Path, 'read_text', changing_read):
                analyze(run, output, geometry_loader('phaseB5_orbital'), 'B5 orbital')
            self.assertEqual(len(reads), 1)
            summary = json.loads((output / 'results.json').read_text())
            receipt = json.loads((output / 'analysis.json').read_text())
            self.assertEqual(summary['design'], original)
            self.assertEqual(receipt['design_source'], original['source'])
            self.assertIn(original['source'], summary['model_notes']['peak_field'])

    def test_standalone_summary_recomputes_without_an_intermediate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'selected', 2)
            output = root / 'fresh-summary'
            result = subprocess.run(
                [sys.executable, str(ROOT / 'sim/phaseB3_power/summarize.py'),
                 '--run-dir', str(run), '--output-dir', str(output)],
                cwd=directory, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((output / 'results.json').read_text())
                             ['design']['fixture_run'], 'selected')

    def test_plot_failure_does_not_publish_partial_analysis(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = selected_run(root, 'selected', 2)
            output = root / 'analysis'
            with patch('matplotlib.figure.Figure.savefig', side_effect=RuntimeError('plot failed')):
                with self.assertRaisesRegex(RuntimeError, 'plot failed'):
                    analyze(run, output, geometry_loader('phaseB3_power'), 'B3 power')
            self.assertFalse(output.exists())
            analyze(run, output, geometry_loader('phaseB3_power'), 'B3 power')
            self.assertTrue((output / 'results.json').is_file())

    def test_all_family_docker_mounts_and_failed_solver_status(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = root / 'run'; run.mkdir()
            (run / 'mu0.export').write_text('selected export')
            fake = root / 'docker'
            fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$DOCKER_ARGS"\nexit 17\n')
            fake.chmod(0o755)
            capture = root / 'args'
            environment = dict(os.environ, PATH=str(root) + ':' + os.environ['PATH'],
                               DOCKER_ARGS=str(capture))
            for campaign in ('phaseB3_power', 'phaseB4_navy', 'phaseB5_orbital', 'phaseB6_deeppack'):
                with self.subTest(campaign=campaign):
                    script = ROOT / 'sim' / campaign / 'run.sh'
                    result = subprocess.run(['bash', str(script), str(run), 'mu0.export'],
                                            env=environment, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 17, result.stderr)
                    arguments = capture.read_text().splitlines()
                    self.assertIn(str(script.parent.resolve()) + ':/source:ro', arguments)
                    self.assertIn(str(run.resolve()) + ':/work', arguments)
                    self.assertEqual(arguments[-1], '/work/mu0.export')

    def test_selected_run_cannot_mix_with_an_old_intermediate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = selected_run(root, 'old', 1)
            second = selected_run(root, 'selected', 2)
            old_output, new_output = root / 'old-analysis', root / 'new-analysis'
            load = geometry_loader('phaseB3_power')
            analyze(first, old_output, load, 'B3 power')
            original = {p.name: p.read_bytes() for p in old_output.iterdir() if p.is_file()}
            # A pre-existing output is never adopted as the selected run's intermediate.
            with self.assertRaises(FileExistsError):
                analyze(second, old_output, load, 'B3 power')
            self.assertEqual(original, {p.name: p.read_bytes() for p in old_output.iterdir() if p.is_file()})
            analyze(second, new_output, load, 'B3 power')
            result = json.loads((new_output / 'results.json').read_text())
            intermediate = json.loads((new_output / 'results_mu0.json').read_text())
            self.assertEqual(result['design']['fixture_run'], 'selected')
            self.assertEqual(result['lorentz']['fixture_run'], 'selected')
            self.assertEqual(result['mesh']['fixture_run'], 'selected')
            self.assertEqual(result['vm_CASE'], intermediate['vm_CASE'])
            self.assertEqual(result['vm_CASE']['I0']['max'], 24)
            self.assertEqual(result['case_fatigue_summary']['all_nodes']['principal_range_max_MPa'], 8)
            self.assertIn('excluding_nose_end_corner_50mm', result['case_fatigue_summary'])
            for name in ('results.json', 'results_mu0.json', 'plot_mu0.png', 'analysis.json'):
                self.assertTrue((new_output / name).is_file(), name)

    def test_failed_attempt_never_publishes_and_retry_is_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'analysis'
            with self.assertRaisesRegex(RuntimeError, 'plot failed'):
                with publication(output) as staging:
                    (staging / 'results_mu0.json').write_text('partial')
                    self.assertFalse(output.exists())
                    raise RuntimeError('plot failed')
            self.assertFalse(output.exists())
            with publication(output) as staging:
                (staging / 'complete').write_text('selected run')
                self.assertFalse(output.exists())
            self.assertEqual((output / 'complete').read_text(), 'selected run')
            self.assertFalse((output / 'results_mu0.json').exists())
            with self.assertRaises(FileExistsError):
                with publication(output):
                    self.fail('completed publication was reopened')

    def test_killed_owner_releases_claim_for_clean_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'analysis'
            code = ("import sys,time; from pathlib import Path; "
                    "from power_campaign import publication; "
                    "manager=publication(Path(sys.argv[1])); staging=manager.__enter__(); "
                    "(staging/'partial').write_text('old attempt'); "
                    "print('claimed',flush=True); time.sleep(30)")
            env = {**os.environ, 'PYTHONPATH': str(ROOT / 'sim')}
            child = subprocess.Popen([sys.executable, '-c', code, str(output)],
                                     stdout=subprocess.PIPE, text=True, env=env)
            try:
                self.assertEqual(child.stdout.readline().strip(), 'claimed')
                with self.assertRaises(FileExistsError):
                    with publication(output):
                        self.fail('live owner lost its claim')
                child.kill()
                child.wait(timeout=10)
                with publication(output) as staging:
                    (staging / 'complete').write_text('new attempt')
                self.assertEqual((output / 'complete').read_text(), 'new attempt')
                self.assertFalse((output / 'partial').exists())
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=10)
                child.stdout.close()

    def test_fe_preflights_later_output_before_any_solver(self):
        import shutil
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project, runs = root / 'project', root / 'runs'
            (project / 'sim').mkdir(parents=True)
            (project / '.venv/bin').mkdir(parents=True)
            (project / '.venv/bin/python').symlink_to(sys.executable)
            shutil.copyfile(ROOT / 'rebuild.sh', project / 'rebuild.sh')
            for name in ('power_preflight.py', 'power_paths.py', 'aster_paths.py'):
                shutil.copyfile(ROOT / 'sim' / name, project / 'sim' / name)
            counter = root / 'solver-calls'
            for campaign in ('phaseB4_navy', 'phaseB5_orbital', 'phaseB6_deeppack'):
                source = project / 'sim' / campaign
                source.mkdir()
                (source / 'lorentz3.py').write_text(
                    'from pathlib import Path\nPath(' + repr(str(counter)) + ').touch()\n')
            completed = runs / 'analysis/phaseB6_deeppack'
            completed.mkdir(parents=True)
            (completed / 'results.json').write_text('old completed edition')
            result = subprocess.run(['sh', str(project / 'rebuild.sh'), 'fe'],
                                    capture_output=True, text=True,
                                    env={**os.environ, 'SMES_RUN_ROOT': str(runs)})
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('analysis destination already exists', result.stderr)
            self.assertFalse(counter.exists())
            self.assertEqual((completed / 'results.json').read_text(), 'old completed edition')

    def test_concurrent_attempt_cannot_join_an_owned_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'analysis'
            claimed, release = threading.Event(), threading.Event()
            errors = []

            def owner():
                try:
                    with publication(output) as staging:
                        (staging / 'complete').write_text('first owner')
                        claimed.set()
                        if not release.wait(10):
                            raise RuntimeError('test did not release owner')
                except BaseException as error:
                    errors.append(error)
                    claimed.set()

            worker = threading.Thread(target=owner)
            worker.start()
            try:
                self.assertTrue(claimed.wait(10))
                self.assertFalse(errors)
                with self.assertRaises(FileExistsError):
                    with publication(output):
                        self.fail('second attempt entered owned staging')
                self.assertFalse(output.exists())
            finally:
                release.set()
                worker.join(10)
            self.assertFalse(worker.is_alive())
            self.assertFalse(errors)
            self.assertEqual((output / 'complete').read_text(), 'first owner')
