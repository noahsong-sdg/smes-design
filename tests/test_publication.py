"""Publication tests use synthetic jobs, never scientific studies."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from smes.integrated.parameters import DEFAULTS
from smes.publication import study_edition, admit_upstream


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = patch('smes.publication.producer', return_value={'synthetic.py': 'stable'})
        self.source.start()
        self.addCleanup(self.source.stop)

    def test_success_and_stale_output(self):
        target = self.root / 'edition'
        with study_edition(target, study='synthetic', settings=DEFAULTS) as stage:
            (stage / 'result.json').write_text('{}')
            self.assertFalse(target.exists())
        self.assertEqual(admit_upstream(target / 'result.json'), (target / 'result.json').resolve())
        (target / 'result.json').write_text('{"altered": true}')
        with self.assertRaisesRegex(ValueError, 'stale'):
            admit_upstream(target / 'result.json')
        with self.assertRaisesRegex(ValueError, 'new study'):
            with study_edition(target, study='synthetic', settings=DEFAULTS):
                self.fail('must reject completed destination')

    def test_failure_is_unpublished_and_concurrency_rejected(self):
        target = self.root / 'edition'
        with self.assertRaisesRegex(RuntimeError, 'interrupted'):
            with study_edition(target, study='synthetic', settings=DEFAULTS) as stage:
                (stage / 'partial.json').write_text('{}')
                with self.assertRaises(FileExistsError):
                    with study_edition(target, study='synthetic', settings=DEFAULTS):
                        self.fail('second writer entered')
                raise RuntimeError('interrupted')
        self.assertFalse(target.exists())
        stages = list(self.root.glob('.*.pending-*'))
        self.assertEqual(len(stages), 1)
        self.assertFalse((stages[0] / 'completion.json').exists())

    def test_changed_input_and_old_format(self):
        input_path = self.root / 'input.json'
        input_path.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'historical'):
            admit_upstream(input_path)
        with self.assertRaisesRegex(ValueError, 'changed'):
            with study_edition(self.root / 'edition', study='synthetic', settings=DEFAULTS, inputs=[input_path]) as stage:
                input_path.write_text('{"changed":true}')
        self.assertFalse((stage / 'completion.json').exists())

    def test_output_alias_does_not_publish(self):
        outside = self.root / 'outside'
        outside.write_text('sentinel')
        with self.assertRaisesRegex(ValueError, 'alias'):
            with study_edition(self.root / 'edition', study='synthetic', settings=DEFAULTS) as stage:
                (stage / 'result.json').symlink_to(outside)
        self.assertEqual(outside.read_text(), 'sentinel')


class InstalledProducerTests(unittest.TestCase):
    def test_executing_package_is_bound_separately_from_resource_checkout(self):
        import smes.publication as publication
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            code = root / 'installed/smes'
            code.mkdir(parents=True)
            module = code / 'publication.py'
            module.write_text('executing version A')
            resources = root / 'resources'
            resources.mkdir()
            with patch.object(publication, '__file__', str(module)), patch.object(publication, 'PROJECT_ROOT', resources):
                first = publication.producer()
                module.write_text('executing version B')
                second = publication.producer()
            self.assertNotEqual(first['code/publication.py'], second['code/publication.py'])


class StudyPreflightTests(unittest.TestCase):
    def test_source_destination_rejected_before_engine_import(self):
        from smes.integrated.economics import cli
        from smes.paths import PROJECT_ROOT
        with patch.object(cli, 'import_module', side_effect=AssertionError('engine imported')):
            with self.assertRaisesRegex(ValueError, 'outside source'):
                cli.main(['run', 'crossover', '--output-dir', str(PROJECT_ROOT / 'never-create')])
