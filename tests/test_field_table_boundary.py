"""Field-table builders never overwrite scientific source or input evidence."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from smes.paths import PROJECT_ROOT
from smes.integrated import field_surrogate, field_surrogate_extend


class FieldTableBoundaryTests(unittest.TestCase):
    def test_generation_rejects_source_before_calculating(self):
        with patch.object(field_surrogate, 'ratios', side_effect=AssertionError('field work')):
            with self.assertRaises(ValueError):
                field_surrogate.main(['--output-dir', str(PROJECT_ROOT / 'fresh-table')])

    def test_extension_preserves_completed_input_without_allocating_output(self):
        source = PROJECT_ROOT / 'studies/magnet/evidence/field_surrogate.npz'
        original = source.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'new'
            with patch.object(field_surrogate_extend, 'Pool', side_effect=AssertionError('native work')):
                with self.assertRaisesRegex(SystemExit, 'already extended'):
                    field_surrogate_extend.main(['--input', str(source), '--output-dir', str(output)])
            self.assertFalse(output.exists())
        self.assertEqual(source.read_bytes(), original)
