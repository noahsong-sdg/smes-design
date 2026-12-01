"""Regression tests locking in all Wave 1 critical deep-audit fixes in smes-design."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "integrated"))
sys.path.insert(0, str(ROOT / "integrated" / "economics"))
sys.path.insert(0, str(ROOT / "integrated" / "architectures"))

import ai_smoothing as AS
import common as C
import archs as A
import model as M


class TestWave1AuditFixes(unittest.TestCase):
    def test_nbti_bc2_zero_and_cubic_subpenetration_bean(self):
        # Above Bc2 = 10.5 T, NbTi je must be exactly 0.0 so archs.evaluate_solenoid rejects it
        self.assertEqual(C.CONDUCTORS["NbTi_4K"]["je"](10.5), 0.0)
        self.assertEqual(C.CONDUCTORS["NbTi_4K"]["je"](12.0), 0.0)
        # Below Bp, round-wire Bean loss scales as Bm^3 (doubling Bm gives 8x loss)
        q1 = C.ac_loss_per_m3_cycle("NbTi_4K", 0.0, 1e-4, 5.0)
        q2 = C.ac_loss_per_m3_cycle("NbTi_4K", 0.0, 2e-4, 5.0)
        self.assertAlmostEqual(q2 / q1, 8.0, places=5)

    def test_round_wire_rainflow_exceeds_rebco_quartic_mult(self):
        d = AS.make_duty(rack=True)
        app, _, _ = AS.smes_app(AS.ME * d["E_range_MJ"], AS.MP * d["P_peak_MW"], d["_e"], M.TAU_COUPLING, AS.smes_in(d)[3])
        w_rebco_mult = C.ac_watts(1.0, 1.0, app, round_wire=False)
        w_bean_mult = C.ac_watts(1.0, 1.0, app, round_wire=True, s_min=0.84)
        # Round-wire linear Bean rainflow must be far larger than REBCO Bm^4 scaling at high s_min
        self.assertGreater(w_bean_mult, 5.0 * w_rebco_mult)

    def test_cryo_single_solenoid_joint_heat_and_zero_shield_guard(self):
        # 1-coil solenoid (2 joints @ 2.4 nOhm) at 20 kA has 1.92 W joint heat, not 34.6 W (36 toroid joints)
        cr = C.cryo(0.0, 4.2, 20e3, 0.0, n_leads=0, n_joints=2)
        self.assertAlmostEqual(cr["Q_cold"], 2 * 2.4e-9 * 20e3**2, places=6)
        self.assertLess(cr["Q_cold"], 5.0)
        # At T >= 60 K, Q60 == 0 must add zero shield cryocooler capex
        cr65 = C.cryo(10.0, 65.0, 0.0, 0.0, n_leads=0, n_joints=0)
        self.assertEqual(cr65["Q60"], 0.0)
        expected_capex = M.REDUNDANCY * M.cryo_usd(10.0) * (M.cryo_wpw(10.0, 65.0) / M.cryo_wpw(10.0, 20.0))
        self.assertAlmostEqual(cr65["capex"], expected_capex, places=2)

    def test_whole_basis_includes_inverter_loss_for_supercap(self):
        d = AS.make_duty(rack=True)
        old = M.PCS_BASIS
        try:
            M.PCS_BASIS = "dcbus"
            sc_dc = AS.supercap(d, 12000.0, "k1.5")
            M.PCS_BASIS = "whole"
            sc_wh = AS.supercap(d, 12000.0, "k1.5")
            M.PCS_BASIS = "split"
            sc_sp = AS.supercap(d, 12000.0, "k1.5")
        finally:
            M.PCS_BASIS = old
        # Whole basis must include grid inverter losses (same loss_kWh as split, strictly > dcbus)
        self.assertAlmostEqual(sc_wh["loss_kWh"], sc_sp["loss_kWh"], places=2)
        self.assertGreater(sc_wh["loss_kWh"], sc_dc["loss_kWh"] * 1.5)

    def test_ac_scaling_exact_carnot_20K(self):
        import ac_scaling
        self.assertAlmostEqual(ac_scaling.CRYO_WPW_20K, 70.0, places=9)


if __name__ == "__main__":
    unittest.main()
