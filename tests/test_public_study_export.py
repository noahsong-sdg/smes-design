"""Closed reviewed releases survive renderer retirement without changing provenance."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from smes import releases as public


class PublicStudyExportTest(unittest.TestCase):
    def source(self, root):
        source = root / 'source'
        shutil.copytree(ROOT / 'releases' / public.EDITION, source / public.RELEASE)
        return source

    def test_closed_release_preserves_reviewed_bytes_and_historical_anchors(self):
        files = public.bundle_files()
        self.assertEqual({n: hashlib.sha256(b).hexdigest() for n, b in files.items()}, public.REVIEWED_FILES)
        values = json.loads(files['public-study.json'])
        self.assertEqual(len(values), 13)
        self.assertEqual(len(values['MAGNET_ARCHITECTURES']), 13)
        row = next(r for r in values['CORNER_ROWS'] if r['fcHz'] == .2)
        self.assertEqual((row['toroidM'], row['supercapM']), (27.3, 18.3))
        manifest = json.loads(files['manifest.json'])
        self.assertIsNone(manifest['studyDate'])
        self.assertEqual(manifest['qualification'], 'software-consistency-only')
        # Producer identity belongs to the archived exporter, never this copier.
        self.assertNotEqual(manifest['producer']['sources']['export_public_study.py'],
                            hashlib.sha256(Path(public.__file__).read_bytes()).hexdigest())

    def test_release_works_without_retired_renderer_or_live_models(self):
        with tempfile.TemporaryDirectory() as name:
            source = self.source(Path(name))
            self.assertFalse((source / 'integrated').exists())
            self.assertFalse((source / 'public-editions').exists())
            self.assertEqual(public.bundle_files(source), public.bundle_files())

    def test_modified_manifest_payload_or_inventory_fails_before_output(self):
        for name in ('manifest.json', 'public-study.json', 'private.json'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); source = self.source(root)
                (source / public.RELEASE / name).write_text('{}')
                output = root / 'new-parent/bundle'
                with self.assertRaisesRegex(ValueError, 'reviewed identity|extra files'):
                    public.export_bundle(output, source)
                self.assertFalse(output.parent.exists())

    def test_pre_migration_manifest_does_not_select_a_current_or_default_release(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            old = source / 'public-editions' / public.EDITION
            old.mkdir(parents=True)
            (old / 'manifest.json').write_text('{}')
            with self.assertRaises(FileNotFoundError):
                public.bundle_files(source)

    def test_source_files_and_directory_cannot_alias_outside_ownership(self):
        for entry in ('manifest.json', 'directory'):
            with self.subTest(entry=entry), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); source = self.source(root)
                directory = source / public.RELEASE
                if entry == 'directory':
                    shutil.move(directory, root / 'external')
                    directory.symlink_to(root / 'external', target_is_directory=True)
                else:
                    target = root / entry
                    shutil.move(directory / entry, target)
                    (directory / entry).symlink_to(target)
                with self.assertRaisesRegex(ValueError, 'owned|regular file'):
                    public.bundle_files(source)

    def test_export_and_check_are_exact_and_do_not_overwrite(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); target = root / 'bundle'
            public.export_bundle(target)
            public.check_bundle(target)
            with self.assertRaises(FileExistsError):
                public.export_bundle(target)
            (target / 'public-study.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'modified'):
                public.check_bundle(target)

    def test_interrupted_publication_leaves_no_partial_bundle(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with patch.object(public.os, 'rename', side_effect=OSError('interrupted')):
                with self.assertRaisesRegex(OSError, 'interrupted'):
                    public.export_bundle(root / 'failed')
            self.assertEqual(list(root.iterdir()), [])

    def test_retained_destinations_and_aliases_refuse_without_writes(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); retained = root / 'retained'; retained.mkdir()
            (retained / '.retained-campaign').touch()
            alias = root / 'alias'; alias.symlink_to(retained, target_is_directory=True)
            for output in (retained / 'child', alias / 'child'):
                with self.subTest(output=output):
                    with self.assertRaisesRegex(ValueError, 'retained scientific evidence'):
                        public.export_bundle(output)
                    self.assertFalse(output.exists())

    def test_import_performs_no_reads(self):
        spec = importlib.util.spec_from_file_location('uninvoked_public_export', ROOT / 'src/smes/releases.py')
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('read on import')):
            spec.loader.exec_module(module)
