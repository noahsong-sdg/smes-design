"""Unit tests for integrated/economics/measured.py column selection and timestamp parsing."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrated" / "economics"))

from smes.integrated.economics import measured as M


class TestMeasuredParser(unittest.TestCase):
    def test_excludes_tdp_percent_columns_and_sums_watt_columns(self):
        csv_text = (
            "timestamp,gpu0_Power_TDP,gpu0_power_W,gpu1_Power_TDP,gpu1_power_W,cpu_power_W\n"
            "2025-07-17 09:50:19.100000,72.5,500.0,68.0,450.0,120.0\n"
            "2025-07-17 09:50:19.120000,74.0,510.0,70.0,460.0,125.0\n"
            "2025-07-17 09:50:19.140000,71.0,490.0,69.0,455.0,118.0\n"
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sample.csv"
            p.write_text(csv_text)
            t, P = M.load(p)
        self.assertEqual(len(t), 3)
        self.assertAlmostEqual(t[0], 0.0, places=6)
        self.assertAlmostEqual(t[1], 0.02, places=6)
        self.assertAlmostEqual(t[2], 0.04, places=6)
        # Strictly gpu0_power_W + gpu1_power_W (excludes TDP % and cpu_power_W)
        self.assertAlmostEqual(P[0], 950.0, places=6)
        self.assertAlmostEqual(P[1], 970.0, places=6)
        self.assertAlmostEqual(P[2], 945.0, places=6)

    def test_scaling_modes_preserve_length_and_ordering(self):
        import numpy as np
        t = np.arange(0, 60.0, 0.02)
        P = 4000.0 + 2500.0 * np.sin(2.0 * np.pi * t / 1.5)
        u, _ = M.unit_trace(t, P)
        s_sync = M.scale(u, "sync")
        s_jit = M.scale(u, "jitter")
        s_indep = M.scale(u, "indep")
        self.assertEqual(len(s_sync), len(s_jit))
        self.assertEqual(len(s_sync), len(s_indep))
        # Independent random offsets smooth out variance vs synchronous scaling
        self.assertLess(np.std(s_indep), np.std(s_sync))


if __name__ == "__main__":
    unittest.main()
