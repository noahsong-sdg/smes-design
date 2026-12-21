"""Regression tests locking in all Wave 1 critical deep-audit fixes in smes-design."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "integrated"))
sys.path.insert(0, str(ROOT / "integrated" / "economics"))
sys.path.insert(0, str(ROOT / "integrated" / "architectures"))

from smes.integrated.economics import ai_smoothing as AS
from smes.integrated.architectures import common as C
from smes.integrated.architectures import archs as A
from smes.integrated import model as M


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

    def test_joint_heat_counts_the_sections(self):
        cr = C.cryo(0.0, 4.2, 20e3, 0.0, n_leads=0, n_joints=2)
        self.assertAlmostEqual(cr["Q_cold"], 2 * 2.4e-9 * 20e3**2, places=6)
        # A design with more dump sections has more joints in the winding: ns + 1 for each coil
        d = AS.make_duty(rack=True)
        app, _, _ = AS.smes_app(AS.ME * d["E_range_MJ"], AS.MP * d["P_peak_MW"], d["_e"], M.TAU_COUPLING, AS.smes_in(d)[3])
        duty = dict(E_u=AS.ME * d["E_range_MJ"] * 1e6, P=AS.MP * d["P_peak_MW"] * 1e6, app=app)
        x = dict(r1=2.0, alpha=1.1, beta=0.5, I_kA=10.0, A_cu_mm2=50.0, n_sect=10, V_kV=3.0, n_fil=1, s_min=0.8)
        q = [A.evaluate_solenoid({**x, "n_sect": n}, duty, "NbTi_4K", "steel")["Q_cold_W"] for n in (10, 60)]
        self.assertAlmostEqual(q[1] - q[0], 50 * 2.4e-9 * 10e3**2, places=6)

    def test_no_shield_stage_at_65_K(self):
        cr65 = C.cryo(10.0, 65.0, 0.0, 0.0, n_leads=0, n_joints=0)
        self.assertEqual(cr65["Q60"], 0.0)
        expected_capex = M.REDUNDANCY * M.cryo_usd(10.0) * (M.cryo_wpw(10.0, 65.0) / M.cryo_wpw(10.0, 20.0))
        self.assertAlmostEqual(cr65["capex"], expected_capex, places=2)

    def test_inverter_loss_is_the_same_rule_for_both_technologies(self):
        # CONVERTER.md: the inverter loss is 1.5 % for each pass, SMES and supercapacitor, on each basis with a grid connection
        d = AS.make_duty(rack=True); thru = AS.MP * d["thru_GWh_yr"] * 1e6
        inv_sc, inv_sm = {}, {}
        for b in ("split", "whole", "dcbus"):
            settings = AS.replace(AS.DEFAULTS, PCS_BASIS=b)
            inv_sc[b] = AS.supercap(d, 12000.0, "k1.5", settings=settings)["loss_kWh"] - 2 * thru * M.DCDC_LOSS
            inv_sm[b] = (M.smes_conv_loss_W(20e6, 0.8, thru, settings=settings) - M.smes_conv_loss_W(20e6, 0.8, 0.0, settings=settings)) * 8.76
        for b in inv_sc:
            self.assertAlmostEqual(inv_sc[b], inv_sm[b], delta=1e-6 * thru)
        self.assertAlmostEqual(inv_sc["whole"], 2 * thru * M.INV_LOSS, delta=1e-6 * thru)
        self.assertAlmostEqual(inv_sc["dcbus"], 0.0, delta=1e-6 * thru)

    def test_round_wire_without_table_is_an_error(self):
        with self.assertRaises(KeyError):
            C.ac_watts(1.0, 1.0, dict(cycles_per_yr=1e6, duty_mult=1.0), round_wire=True, s_min=0.8)

    def test_wide_band_ac_loss_reaches_the_nbti_loss(self):
        from smes.integrated.economics import wide_band as W
        seen = []
        opt, sc = W.optimise, AS.supercap
        S = AS.S_TAB
        app = dict(s_table=(S, S * 0.0, S * 0.0), s_table_bean=(S, S * 0.0))
        d = dict(E_range_MJ=20.0, P_peak_MW=17.0, thru_GWh_yr=20.0, app=app, _e=AS.np.zeros(4), _Ps=AS.np.zeros(4), _cyc=AS.np.zeros((1, 2)))
        W.DUTY = ({(0, "none", 20): "j"}, {"j": d})
        keep = W.setup
        try:
            W.setup = lambda p, **kw: AS.DEFAULTS
            W.optimise = lambda p, dd, price, m, *a, **kw: seen.append(C.ac_watts(1.0, 1.0, dd["app"], True, 0.8)) or dict(tco=1.0, E_MJ=100.0, magnet=1.0)
            AS.supercap = lambda *a, **k: dict(tco_musd=1.0)
            for f in (1.0, 10.0):
                W.one((0, dict(trace=0, rule="none", mw=20, basis="split", ac_loss=f, fatigue_cycles=1.0, sc_usd_kwh=1.0, sc_k=1.5)))
        finally:
            W.setup, W.optimise, AS.supercap = keep, opt, sc
        self.assertAlmostEqual(seen[2] / seen[0], 10.0, places=6)

    def test_bean_loss_against_direct_critical_state(self):
        # Direct critical-state integration of a cylinder in a transverse field gives 0.0088 at 0.2 Bp and 4.95 at 5 Bp (units mu0 = Jc = R = 1);
        # the low-field limit is 128/(9 pi) Bm^3
        jc = C.conductor_jc_for_loss("NbTi_4K", 5.0); R = 5e-6
        for b, want, tol in ((0.2, 128 / (9 * AS.math.pi) * (0.2 * 2 / AS.math.pi) ** 3, 0.1), (5.0, 4.948, 0.12)):
            q = C.ac_loss_per_m3_cycle("NbTi_4K", 0.0, b * 2 / AS.math.pi * C.MU0 * jc * R, 5.0) / (1 / 3) / (C.MU0 * jc**2 * R**2)
            self.assertLess(abs(q / want - 1), tol)

    def test_coil_forces_sum_to_zero(self):
        import json
        import numpy as np
        K = np.array(json.loads((ROOT / "studies/engineering/evidence" / "quench_force_matrix.json").read_text())); s = np.full(18, 0.4); s[0] = 1.0
        F = np.einsum("i,j,ijk->ik", s, s, K)
        self.assertLess(np.linalg.norm(F.sum(0)), 1e-6 * np.abs(F).max())
        self.assertLess(abs(np.linalg.norm(K.sum(1)[0]) / 0.4776e6 - 1), 0.01)          # magpylib centering force, analysis.py

    def test_ac_scaling_exact_carnot_20K(self):
        from smes.integrated.economics import ac_scaling
        self.assertAlmostEqual(ac_scaling.CRYO_WPW_20K, 70.0, places=9)


if __name__ == "__main__":
    unittest.main()
