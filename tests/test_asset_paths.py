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

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def check_asset_root_override_is_independent_of_working_directory(tmp_path):
    assets = (tmp_path / 'selected assets').resolve()
    env = dict(os.environ, SMES_ASSET_ROOT=str(assets), PYTHONPATH=str(ROOT))
    result = subprocess.check_output([
        sys.executable, '-c',
        'import asset_paths,json; print(json.dumps([str(asset_paths.CAD_DIR),str(asset_paths.RENDER_DIR)]))'
    ], cwd=tmp_path, env=env, text=True)
    assert json.loads(result) == [str(assets / 'cad'), str(assets / 'render')]


def check_cad_producer_preserves_explicit_output_override(tmp_path):
    spec = importlib.util.spec_from_file_location('smes_asset_model', ROOT / 'model.py')
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    output = tmp_path / 'new' / 'cad'
    with mock.patch.object(model, '_load_params', return_value={'fixture': True}), \
         mock.patch.dict(sys.modules, {'cadquery': object()}), \
         mock.patch.object(model, '_build_with_cadquery',
                           side_effect=lambda cq, params, output, write_files: (params, output, write_files)):
        assert model.build_model(output, write_files=False) == ({'fixture': True}, output, False)


def check_media_preparation_uses_external_masters_without_source_payloads(tmp_path):
    assets = (tmp_path / 'selected assets').resolve()
    render = assets / 'render'
    render.mkdir(parents=True)
    names = ['hero_top_post', 'hero_arc_post', 'hero_macro_post', 'still_5',
             'still_10', 'still_15', 'still_20', 'still_25', 'still_30.5_clean',
             'solenoid_post']
    for name in names:
        Image.new('RGB', (16, 16), 'blue').save(render / f'{name}.png')
    for name in ['smes_cutaway.mp4', 'smes_sizzle.mp4']:
        (render / name).write_bytes(b'fixture, not a real encoded movie')
    fakebin = tmp_path / 'bin'
    fakebin.mkdir()
    ffmpeg = fakebin / 'ffmpeg'
    ffmpeg.write_text('''#!/usr/bin/env python3
import os,sys
from pathlib import Path
args=sys.argv[1:]
source=Path(args[args.index('-i')+1])
assert source.parent == Path(os.environ['SMES_ASSET_ROOT'])/'render'
assert source.is_file()
Path(args[-1]).write_bytes(b'encoded fixture')
''')
    ffmpeg.chmod(0o755)
    output = tmp_path / 'published media'
    env = dict(os.environ, SMES_ASSET_ROOT=str(assets), SMES_MEDIA_OUTPUT=str(output),
               PATH=str(fakebin) + os.pathsep + str(Path(sys.executable).parent) + os.pathsep + os.environ['PATH'])
    subprocess.run(['sh', str(ROOT / 'site/prepare_media.sh')], cwd=tmp_path,
                   env=env, check=True, capture_output=True)
    assert len(list(output.glob('*.jpg'))) == 11
    assert (output / 'quench.jpg').is_file()
    assert (output / 'cutaway.mp4').is_file()
    assert (output / 'reel.mp4').is_file()


class AssetPathsTest(unittest.TestCase):
    def test_asset_root_override(self):
        with tempfile.TemporaryDirectory() as directory:
            check_asset_root_override_is_independent_of_working_directory(Path(directory))

    def test_cad_output_override(self):
        with tempfile.TemporaryDirectory() as directory:
            check_cad_producer_preserves_explicit_output_override(Path(directory))

    def test_external_media_pipeline(self):
        with tempfile.TemporaryDirectory() as directory:
            check_media_preparation_uses_external_masters_without_source_payloads(Path(directory))

    def test_producer_rejects_sibling_retained_archive_and_descendant(self):
        import asset_paths
        with tempfile.TemporaryDirectory() as directory:
            retained = Path(directory) / 'another-campaign'
            retained.mkdir()
            (retained / '.retained-campaign').write_text('retained')
            for output in [retained, retained / 'new' / 'nested']:
                with self.subTest(output=output), self.assertRaisesRegex(ValueError, 'Retained assets'):
                    asset_paths.writable_directory(output)
            self.assertEqual(asset_paths.writable_directory(Path(directory) / 'new'),
                             (Path(directory) / 'new').resolve())
