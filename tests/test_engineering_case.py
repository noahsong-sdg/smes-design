"""Selected engineering cases preserve reference formulas and never overwrite source inputs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from smes.engineering import cad, sizing
from smes.engineering.cli import main
from smes.engineering.paths import PROJECT_ROOT, REFERENCE_ROOT, validate_case

ROOT = Path(__file__).resolve().parents[1]


class EngineeringCaseTest(unittest.TestCase):
    def test_reference_sizing_preserves_pre_migration_results(self):
        rows = json.loads((ROOT / 'tests/fixtures/engineering-sizing.json').read_text())
        for row in rows:
            self.assertEqual(sizing.size(row['target']), row['expected'])

    def test_new_case_and_stale_case_are_independent(self):
        before = {p.name: p.read_bytes() for p in REFERENCE_ROOT.iterdir()}
        with tempfile.TemporaryDirectory() as directory:
            case = Path(directory) / 'selected'
            self.assertEqual(main(['create', '--run-dir', str(case)]), 0)
            original = (case / 'params.json').read_bytes()
            (case / 'calibration.json').write_text('{"stale": 4}')
            with self.assertRaises(FileExistsError):
                main(['create', '--run-dir', str(case)])
            self.assertEqual((case / 'params.json').read_bytes(), original)
        self.assertEqual({p.name: p.read_bytes() for p in REFERENCE_ROOT.iterdir()}, before)

    def test_case_boundaries_include_symlink_and_retained_ancestors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            link = root / 'source-link'
            link.symlink_to(PROJECT_ROOT, target_is_directory=True)
            retained = root / 'retained'
            retained.mkdir()
            (retained / '.retained-campaign').write_text('read only')
            for path in (PROJECT_ROOT / 'new', link / 'new', retained / 'new'):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    validate_case(path)

    def test_help_does_not_import_native_backends_or_run_calculations(self):
        code = '''import builtins,sys
real_import = builtins.__import__
def guarded(name, *args, **kwargs):
 if name in ('cadquery','build123d','magpylib','mujoco','skfem'):
  raise AssertionError('native import during help: '+name)
 return real_import(name,*args,**kwargs)
builtins.__import__=guarded
from smes.engineering.cli import main
main(['--help'])
'''
        subprocess.run([sys.executable, '-c', code], check=True, capture_output=True,
                       env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')))

    def test_run_passes_case_to_selected_process(self):
        with tempfile.TemporaryDirectory() as directory:
            case = Path(directory) / 'case'
            main(['create', '--run-dir', str(case)])
            with mock.patch('smes.engineering.cli.subprocess.run') as run:
                run.return_value.returncode = 0
                self.assertEqual(main(['run', 'analysis', '--run-dir', str(case)]), 0)
            self.assertEqual(run.call_args.args[0][-1], 'smes.engineering.analysis')
            self.assertTrue(run.call_args.kwargs['cwd'].is_relative_to(case.resolve() / 'editions'))
            self.assertEqual(run.call_args.kwargs['env']['SMES_ENGINEERING_CASE'], str(run.call_args.kwargs['cwd']))
            self.assertEqual(len(list((case / 'editions').glob('*/completion.json'))), 1)

    def test_cad_uses_explicit_case_params(self):
        with tempfile.TemporaryDirectory() as directory:
            case = Path(directory) / 'case'
            main(['create', '--run-dir', str(case)])
            params = json.loads((case / 'params.json').read_text())
            params['inputs']['n_coils'] = 7
            (case / 'params.json').write_text(json.dumps(params))
            fake = object()
            with mock.patch.dict(sys.modules, {'cadquery': fake}), \
                 mock.patch.object(cad, '_build_with_cadquery') as build:
                main(['cad', '--run-dir', str(case), '--backend', 'cadquery',
                      '--output-dir', str(Path(directory) / 'cad')])
            self.assertEqual(build.call_args.args[1]['inputs']['n_coils'], 7)


if __name__ == '__main__':
    unittest.main()
