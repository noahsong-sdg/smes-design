"""CAD wheels share the OCP namespace and must live in separate environments."""
import importlib.metadata as metadata
from pathlib import Path
import unittest
import tomllib


ROOT = Path(__file__).resolve().parents[1]


def pins(group):
    groups = tomllib.loads((ROOT / "pyproject.toml").read_text())["dependency-groups"]
    return dict(value.split("==") for value in groups[group])


class CadEnvironmentTest(unittest.TestCase):
    def test_locks_keep_competing_ocp_providers_separate(self):
        primary = pins("cadquery")
        detail = pins("build123d")
        self.assertIn("cadquery-ocp", primary)
        self.assertNotIn("cadquery-ocp-novtk", primary)
        self.assertIn("cadquery-ocp-novtk", detail)
        self.assertNotIn("cadquery-ocp", detail)

    def test_scientific_lock_has_no_cad_or_graphics_provider(self):
        scientific = pins("scientific")
        for name in ("cadquery", "cadquery-ocp", "cadquery-ocp-novtk", "build123d", "vtk", "mujoco"):
            self.assertNotIn(name, scientific)
        primary = pins("cadquery")
        for name, version in scientific.items():
            with self.subTest(package=name):
                self.assertEqual(version, primary[name])

    def test_scientific_runtime_matches_locked_versions(self):
        for name, version in pins("scientific").items():
            with self.subTest(package=name):
                self.assertEqual(metadata.version(name), version)


if __name__ == "__main__":
    unittest.main()
