"""CAD/render producers and web-media consumers share one explicit asset root."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]


def check_asset_root_override_is_independent_of_working_directory(tmp_path):
    assets = (tmp_path / 'selected assets').resolve()
    env = dict(os.environ, SMES_ASSET_ROOT=str(assets), PYTHONPATH=str(ROOT / 'src'))
    result = subprocess.check_output([
        sys.executable, '-c',
        'from smes import paths; import json; print(json.dumps([str(paths.CAD_DIR),str(paths.RENDER_DIR)]))'
    ], cwd=tmp_path, env=env, text=True)
    assert json.loads(result) == [str(assets / 'cad'), str(assets / 'render')]


def check_cad_producer_preserves_explicit_output_override(tmp_path):
    from smes.engineering import cad as model
    output = tmp_path / 'new' / 'cad'
    with mock.patch.object(model, '_load_params', return_value={'fixture': True}), \
         mock.patch.dict(sys.modules, {'cadquery': object()}), \
         mock.patch.object(model, '_build_with_cadquery',
                           side_effect=lambda cq, params, output, write_files: (params, output, write_files)):
        assert model.build_model(output, write_files=False) == ({'fixture': True}, output, False)



class AssetPathsTest(unittest.TestCase):
    def test_asset_root_override(self):
        with tempfile.TemporaryDirectory() as directory:
            check_asset_root_override_is_independent_of_working_directory(Path(directory))

    def test_cad_output_override(self):
        with tempfile.TemporaryDirectory() as directory:
            check_cad_producer_preserves_explicit_output_override(Path(directory))

    def test_producer_rejects_sibling_retained_archive_and_descendant(self):
        from smes import paths as asset_paths
        with tempfile.TemporaryDirectory() as directory:
            retained = Path(directory) / 'another-campaign'
            retained.mkdir()
            (retained / '.retained-campaign').write_text('retained')
            for output in [retained, retained / 'new' / 'nested']:
                with self.subTest(output=output), self.assertRaisesRegex(ValueError, 'Retained assets'):
                    asset_paths.writable_directory(output)
            self.assertEqual(asset_paths.writable_directory(Path(directory) / 'new'),
                             (Path(directory) / 'new').resolve())


class ProtectedAssetOutputsTest(unittest.TestCase):
    def test_source_and_entire_retained_root_are_read_only(self):
        from smes.paths import PROJECT_ROOT, writable_directory
        for path in (PROJECT_ROOT / 'fresh', Path.home() / 'omega-data/assets/new'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                writable_directory(path)
        with tempfile.TemporaryDirectory() as directory:
            alias = Path(directory) / 'source-alias'
            alias.symlink_to(PROJECT_ROOT, target_is_directory=True)
            with self.assertRaises(ValueError):
                writable_directory(alias / 'fresh')

    def test_warm_and_cold_roots_and_child_aliases_under_alternate_home(self):
        from smes.paths import writable_directory
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            with mock.patch('pathlib.Path.home', return_value=home):
                for name in ('omega-data', 'omega-evidence'):
                    root = home / name
                    # Missing roots are protected too; no directory needs to be marked.
                    with self.assertRaises(ValueError):
                        writable_directory(root / 'missing' / 'new')
                    root.mkdir()
                    edition = root / 'sealed'; edition.mkdir()
                    (edition / 'sentinel').write_text('immutable')
                    alias = home / (name + '-alias')
                    alias.symlink_to(edition, target_is_directory=True)
                    for output in (root, edition, alias / 'new'):
                        with self.subTest(output=output), self.assertRaises(ValueError):
                            writable_directory(output)
                    self.assertEqual((edition / 'sentinel').read_text(), 'immutable')
                self.assertEqual(writable_directory(home / 'allowed'), (home / 'allowed').resolve())
