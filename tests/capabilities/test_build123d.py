"""Explicit build123d capability qualification in its incompatible OCCT environment."""
import importlib.metadata as metadata
from pathlib import Path
import unittest
import tomllib

ROOT = Path(__file__).resolve().parents[2]


class Build123dCapabilityTests(unittest.TestCase):
    def test_locked_provider_is_installed_without_competing_occt(self):
        values = tomllib.loads((ROOT / "pyproject.toml").read_text())["dependency-groups"]["build123d"]
        locked = dict(value.split("==") for value in values)
        for name in ('build123d', 'cadquery-ocp-novtk'):
            self.assertEqual(metadata.version(name), locked[name])
        with self.assertRaises(metadata.PackageNotFoundError):
            metadata.distribution('cadquery-ocp')

    def test_build123d_constructs_geometry(self):
        from build123d import Box
        self.assertAlmostEqual(Box(1, 2, 3).volume, 6)
