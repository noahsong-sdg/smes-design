"""Regression and verification tests for the REBCO delamination mitigation FE study."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim" / "phaseD_solenoid"))

import delamination as D


class TestDelaminationFE(unittest.TestCase):
    def test_analytic_verifications_pass(self):
        v = D.verify_solver()
        self.assertTrue(v["passed"], f"Analytic checks failed: {v}")
        self.assertLess(v["free_contraction_max_stress_MPa"], 1e-8)
        self.assertLess(v["two_ring_rel_err"], 1e-4)

    def test_bonded_4sided_reproduces_code_aster_and_mitigations_work(self):
        r = D.run_study(write_json=False)
        base_cool = r["baseline_bonded_4sided"]["cool"]["sr_max_MPa"]
        base_comb = r["baseline_bonded_4sided"]["comb"]["sr_max_MPa"]
        # Reproduces Phase B2 Code_Aster ~40 MPa transverse tension in bonded 4-sided steel box
        self.assertGreater(base_cool, 35.0)
        self.assertLess(base_cool, 65.0)
        self.assertGreater(base_comb, 30.0)

        # Mitigation A: low-CTE filler reduces cool-down transverse tension monotonically
        cte_cool = [row["cool_sr_max_MPa"] for row in r["cte_filler_sweep"]]
        self.assertGreater(cte_cool[0], 35.0)
        self.assertLess(cte_cool[-1], 10.0)
        for a, b in zip(cte_cool, cte_cool[1:]):
            self.assertLessEqual(b, a + 1e-6)

        # Mitigation B/C: dry/slip interface + external overband is strictly compressive (sr_max <= 0)
        dry_band_20 = [
            row for row in r["overband_preload_sweep"]
            if row["band"] == "steel" and row["t_mm"] == 20.0 and row["sigma_pre_MPa"] == 0.0
        ][0]
        self.assertLessEqual(dry_band_20["pack_sr_max_MPa"], 0.0)
        self.assertLess(dry_band_20["pack_st_max_MPa"], r["interface_ablation"]["dry_slip_noband_lorentz"]["st_max_MPa"])


if __name__ == "__main__":
    unittest.main()
