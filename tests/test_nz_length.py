"""Regression test for the MSH 4.2 FiQuS normal-zone length and NZPV parser."""
import math
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim" / "phaseC_quench"))
import nz_length as nz  # noqa: E402


def _write_synthetic_msh42(path: Path):
    """Build a minimal 2-turn, 2-element MSH 4.2 file with 1 winding hex and 1 terminal tet."""
    # Hex element (tag 100, phys 1000000) of size 0.001 x 0.01 x 0.004 at r ~ 0.26 m -> vol = 4e-8 m^3
    # Tet element (tag 200, phys 1000006 = terminal) that must be EXCLUDED from winding volume
    text = """$MeshFormat
4.2 0 8
$EndMeshFormat
$Entities
0 0 0 2
1 0 0 0 0 0 0 1 1000000 0 0
2 0 0 0 0 0 0 1 1000006 0 0
$EndEntities
$Nodes
1 9 1 9
3 1 0 9
1
2
3
4
5
6
7
8
9
0.260 0.000 0.000
0.261 0.000 0.000
0.261 0.010 0.000
0.260 0.010 0.000
0.260 0.000 0.004
0.261 0.000 0.004
0.261 0.010 0.004
0.260 0.010 0.004
0.250 0.000 0.100
$EndNodes
$Elements
2 2 100 200
3 1 5 1
100 1 2 3 4 5 6 7 8
3 2 4 1
200 1 2 3 9
$EndElements
$ElementNodeData
1
"Temperature [K]"
1
0.0
4
0
1
2
0
2 2 100 200
4 4 1
200
500 500 500 500
5 8 1
100
20 20 20 20 20 20 20 20
$EndElementNodeData
$ElementNodeData
1
"Temperature [K]"
1
1.0
4
1
1
2
0
2 2 100 200
4 4 1
200
500 500 500 500
5 8 1
100
40 40 40 40 40 40 40 40
$EndElementNodeData
"""
    path.write_text(text)


class TestNzLengthMSH42(unittest.TestCase):
    def test_synthetic_msh42_excludes_terminal_and_measures_exact_hex_volume(self):
        with tempfile.TemporaryDirectory() as d:
            pos = Path(d) / "Temperature-DefaultFormat.pos"
            _write_synthetic_msh42(pos)
            info = nz.summarize(pos, th=0.001, tcs=30.8, heater_off_s=0.0, n_turns=1)
            self.assertEqual(info["winding_elements"], 1)
            # Volume = 0.001 * 0.01 * 0.004 = 4e-8 m^3 = 0.04 cm^3
            self.assertAlmostEqual(info["winding_volume_cm3"], 0.04, places=9)
            # Terminal at 500 K must not pollute winding max_T_K (40 K)
            self.assertAlmostEqual(info["max_T_K"], 40.0, places=9)
            self.assertAlmostEqual(info["max_nz_length_mean_m"], 0.01, places=9)
            self.assertAlmostEqual(info["max_nz_length_node_m"], 0.01, places=9)

    def test_hex_volume_matches_unit_cube(self):
        cube = np.array([
            [0, 0, 0], [2, 0, 0], [2, 3, 0], [0, 3, 0],
            [0, 0, 5], [2, 0, 5], [2, 3, 5], [0, 3, 5],
        ], dtype=float)
        self.assertAlmostEqual(nz.hex_volume(cube), 30.0, places=12)


if __name__ == "__main__":
    unittest.main()
