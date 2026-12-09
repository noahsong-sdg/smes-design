"""CAD wheels share the OCP namespace and must live in separate environments."""
import importlib.metadata as metadata
from pathlib import Path
import unittest

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]


def pins(path):
    return dict(line.split("==") for line in path.read_text().splitlines()
                if line and not line.startswith("#"))


class CadEnvironmentTest(unittest.TestCase):
    def test_locks_keep_competing_ocp_providers_separate(self):
        primary = pins(ROOT / "requirements.lock")
        detail = pins(ROOT / "requirements-build123d.lock")
        self.assertIn("cadquery-ocp", primary)
        self.assertNotIn("cadquery-ocp-novtk", primary)
        self.assertIn("cadquery-ocp-novtk", detail)
        self.assertNotIn("cadquery-ocp", detail)

    def test_primary_environment_has_only_the_full_ocp_provider(self):
        metadata.distribution("cadquery-ocp")
        with self.assertRaises(metadata.PackageNotFoundError):
            metadata.distribution("cadquery-ocp-novtk")

    def test_primary_cad_dependencies_are_installed_and_compatible(self):
        locked = pins(ROOT / "requirements.lock")
        for name in ("cadquery", "cadquery-ocp", "cadquery-ocp-proxy"):
            with self.subTest(package=name):
                dist = metadata.distribution(name)
                self.assertEqual(dist.version, locked[name])
                for value in dist.requires or []:
                    dependency = Requirement(value)
                    target = canonicalize_name(dependency.name)
                    if target not in locked or (dependency.marker and
                                               not dependency.marker.evaluate()):
                        continue
                    self.assertIn(locked[target], dependency.specifier)

    def test_cadquery_constructs_geometry(self):
        import cadquery
        self.assertAlmostEqual(cadquery.Workplane().box(1, 2, 3).val().Volume(), 6)


if __name__ == "__main__":
    unittest.main()
