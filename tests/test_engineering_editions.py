import fcntl
import json
import os
import runpy
import sys
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from smes.engineering.editions import calculate
from smes.engineering.paths import validate_case
from smes.engineering.validation_inputs import sector_angle, stress_reference


class CaseEditionsTest(unittest.TestCase):
    def test_old_case_aliases_rejected_without_outside_write(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); case = root / 'case'; case.mkdir()
            sentinel = root / 'sentinel'; sentinel.write_text('unchanged')
            out = case / 'out'; out.mkdir()
            (out / 'analysis.json').symlink_to(sentinel)
            with self.assertRaisesRegex(ValueError, 'aliased'):
                validate_case(case)
            self.assertEqual(sentinel.read_text(), 'unchanged')
            (out / 'analysis.json').unlink(); out.rmdir()
            out.symlink_to(root, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, 'aliased'):
                validate_case(case)

    def test_failures_remain_unpublished_and_success_has_bound_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            case = Path(d); (case / 'params.json').write_text('{"old":true}')
            def failed(work):
                (work / 'params.json').write_text('{"partial":true}')
                return 9
            self.assertEqual(calculate(case, 'analysis', failed), 9)
            self.assertEqual(json.loads((case / 'params.json').read_text()), {'old': True})
            self.assertFalse(list((case / 'editions').glob('*/completion.json')))
            self.assertEqual(calculate(case, 'analysis', lambda work: 0), 0)
            receipt = json.loads(next((case / 'editions').glob('*/completion.json')).read_text())
            self.assertEqual(receipt['status'], 'complete')
            self.assertIn('params.json', receipt['inputs'])
            self.assertTrue(receipt['producer'])

    def test_exclusive_writer(self):
        with tempfile.TemporaryDirectory() as d:
            case = Path(d)
            with (case / '.writer.lock').open('a') as claim:
                fcntl.flock(claim, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with self.assertRaisesRegex(ValueError, 'already has a writer'):
                    calculate(case, 'analysis', lambda _: self.fail('ran'))

    def test_missing_reference_fails_before_analysis_and_outputs(self):
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.dict(os.environ, SMES_ENGINEERING_CASE=d), \
             mock.patch('smes.engineering.validation_inputs.stress_reference',
                        side_effect=FileNotFoundError('selected reference missing')):
            with self.assertRaisesRegex(FileNotFoundError, 'selected reference missing'):
                runpy.run_module('smes.engineering.validate', run_name='__main__')
            self.assertFalse((Path(d) / 'out').exists())

    def test_unbound_optimizer_rows_are_rejected_before_optimizer(self):
        from smes.integrated import model, optimize
        with tempfile.TemporaryDirectory() as d:
            old = Path(d) / 'optimize.json'; old.write_text('{"stale":true}')
            with mock.patch.object(sys, 'argv', ['optimize', next(iter(model.APPS)), '--run-dir', d]), \
                 mock.patch('scipy.optimize.differential_evolution', side_effect=AssertionError('optimizer ran')):
                with self.assertRaisesRegex(ValueError, 'historical'):
                    optimize.main()
            self.assertEqual(old.read_text(), '{"stale":true}')

    def test_reference_is_shared_and_sector_uses_selected_geometry(self):
        self.assertIn('vm_PACK', stress_reference())
        self.assertAlmostEqual(sector_angle(9), 2 * sector_angle(18))
        with self.assertRaises(ValueError):
            sector_angle(0)


if __name__ == '__main__':
    unittest.main()
