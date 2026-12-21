"""Capability selection and managed synchronization must fail closed."""
from itertools import combinations
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DependencySyncTests(unittest.TestCase):
    def fixture(self, root):
        shutil.copyfile(ROOT / 'rebuild.sh', root / 'rebuild.sh')
        fakebin = root / 'bin'
        fakebin.mkdir()
        log = root / 'commands'
        uv = fakebin / 'uv'
        uv.write_text('#!/bin/sh\nprintf "%s\\n" "$UV_PROJECT_ENVIRONMENT $*" >> "$COMMAND_LOG"\nexit "${SYNC_STATUS:-0}"\n')
        uv.chmod(0o755)
        python = root / '.venv-scientific/bin/python'
        python.parent.mkdir(parents=True)
        python.write_text('#!/bin/sh\nprintf "python %s\\n" "$*" >> "$COMMAND_LOG"\n')
        python.chmod(0o755)
        env = dict(os.environ, PATH=str(fakebin) + os.pathsep + os.environ['PATH'],
                   COMMAND_LOG=str(log))
        env.pop('SMES_SCIENTIFIC_PYTHON', None)
        # Ambient project selection must not redirect any managed capability.
        env['UV_PROJECT_ENVIRONMENT'] = str(root / 'wrong-environment')
        return env, log, python

    def test_pre_migration_existing_environment_is_synchronized_every_run(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            env, log, _ = self.fixture(root)
            for _ in range(2):
                result = subprocess.run(['sh', 'rebuild.sh', 'quick'], cwd=root, env=env,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
            syncs = [line for line in log.read_text().splitlines() if ' sync ' in line]
            self.assertEqual(syncs, [f'{root}/.venv-scientific sync --locked --only-group scientific --python 3.11'] * 2)

    def test_failed_sync_stops_before_any_scientific_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            env, log, _ = self.fixture(root)
            result = subprocess.run(['sh', 'rebuild.sh', 'quick'], cwd=root,
                                    env=dict(env, SYNC_STATUS='23'), capture_output=True)
            self.assertEqual(result.returncode, 23)
            self.assertFalse(any(line.startswith('python ') for line in log.read_text().splitlines()))

    def test_external_interpreter_override_is_used_without_sync(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            env, log, python = self.fixture(root)
            result = subprocess.run(['sh', 'rebuild.sh', 'quick'], cwd=root,
                                    env=dict(env, SMES_SCIENTIFIC_PYTHON=str(python)), capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(' sync ', log.read_text())
            result = subprocess.run(['sh', 'rebuild.sh', 'quick'], cwd=root,
                                    env=dict(env, SMES_SCIENTIFIC_PYTHON=str(root / 'missing')), capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_uv_rejects_every_conflicting_selection_without_mutating_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, UV_PROJECT_ENVIRONMENT=str(Path(directory) / 'unused'))
            for first, second in combinations(('scientific', 'cadquery', 'build123d'), 2):
                result = subprocess.run(['uv', 'sync', '--project', str(ROOT), '--locked', '--dry-run',
                                         '--only-group', first, '--only-group', second],
                                        env=env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('incompatible', result.stderr)
            self.assertFalse((Path(directory) / 'unused').exists())

    def test_stale_lock_is_rejected_without_syncing_existing_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            for name in ('pyproject.toml', 'uv.lock'):
                shutil.copyfile(ROOT / name, root / name)
            pyproject = root / 'pyproject.toml'
            pyproject.write_text(pyproject.read_text().replace('    "rainflow==3.3.0",\n', ''))
            sentinel = root / '.venv-scientific/sentinel'
            subprocess.run(['uv', 'venv', '--python', sys.executable, str(sentinel.parent)],
                           check=True, capture_output=True)
            sentinel.write_text('pre-migration environment')
            env = dict(os.environ, UV_PROJECT_ENVIRONMENT=str(sentinel.parent))
            result = subprocess.run(['uv', 'sync', '--project', str(root), '--locked', '--dry-run',
                                     '--offline', '--only-group', 'scientific'],
                                    env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('lockfile', result.stderr)
            self.assertEqual(sentinel.read_text(), 'pre-migration environment')
