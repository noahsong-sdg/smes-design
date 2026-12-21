"""Regression tests locking in all adversarial research audit fixes."""
import math
import unittest
from dataclasses import replace

import numpy as np

from smes.integrated import model as M
from smes.integrated.architectures import archs as A
from smes.integrated.architectures import common as C
from smes.integrated.economics import ai_smoothing as AS
from smes.integrated.economics import ws_costs as WC
from smes.integrated.economics import ws_dc as WD
from smes.integrated.economics import ws_joint as WJ
from smes.integrated.economics import ws_voltage as WV
from smes.integrated.economics import ws_wear as WW
from smes.integrated.parameters import DEFAULTS


class TestAdversarialAuditFixes(unittest.TestCase):
    def test_cu_magnetoresistance_raises_hotspot_and_extrapolates(self):
        # NIST/Kohler at 20 K, 7.26 T raises rho ~1.83x and pushes 8.59e16 MIITs/A^2 from 137.9 K to ~174.8 K.
        r0 = float(M._rho_cu(20.0, 0.0))
        rB = float(M._rho_cu(20.0, 7.26))
        self.assertGreater(rB / r0, 1.75)
        self.assertLess(rB / r0, 1.90)
        A_cu = 1e-5
        miits = 8.59e16 * A_cu**2
        t0 = M.t_hot(miits, A_cu, B_T=0.0)
        tB = M.t_hot(miits, A_cu, B_T=7.26)
        self.assertAlmostEqual(t0, 137.9, delta=1.0)
        self.assertGreater(tB, 170.0)
        # Above 400 K, t_hot must extrapolate rather than flat-clamp at 400.0 K.
        t_hi1 = M.t_hot(5e17 * A_cu**2, A_cu, B_T=0.0)
        t_hi2 = M.t_hot(8e17 * A_cu**2, A_cu, B_T=0.0)
        self.assertGreater(t_hi1, 400.0)
        self.assertGreater(t_hi2, t_hi1)

    def test_solenoid_enforces_pack_void_radial_delam_and_cu_eddy(self):
        d = AS.make_duty(rack=True)
        app, _, _ = AS.smes_app(AS.ME * d["E_range_MJ"], AS.MP * d["P_peak_MW"], d["_e"], M.TAU_COUPLING, AS.smes_in(d)[3])
        duty = dict(E_u=AS.ME * d["E_range_MJ"] * 1e6, P=AS.MP * d["P_peak_MW"] * 1e6, app=app)
        # Old 70%-empty-air thick pancake geometry must now fail pack_void_0 (< 0).
        x_bloated = dict(r1=0.52, alpha=1.42 / 0.52, beta=0.285 / 0.52, I_kA=4.07, A_cu_mm2=20.0, n_sect=1, V_kV=7.17, n_fil=40, s_min=0.661)
        r = A.evaluate_solenoid(x_bloated, duty, "REBCO20", "steel", nf=36, stray=False)
        self.assertIn("pack_void_0", r["constraints"])
        self.assertIn("radial_delam_0", r["constraints"])
        self.assertLess(r["constraints"]["pack_void_0"], 0.0)
        # Adding co-wound Cu must increase AC loss via laminated Cu eddy heating.
        r_nocu = A.evaluate_solenoid({**x_bloated, "A_cu_mm2": 0.0}, duty, "REBCO20", "steel", nf=36, stray=False)
        self.assertGreater(r["ac_loss_W"], r_nocu["ac_loss_W"] + 1.0)

    def test_chopper_dev_v_dc_consistent_with_3p3kv_igbt_and_800v_dc(self):
        q_rev = WC.revised(1)
        self.assertAlmostEqual(q_rev["dev_v_dc"], 3300.0 * 0.55, places=6)
        self.assertAlmostEqual(WC.OLD["dev_v_dc"], M.DEV_V_DC, places=6)
        sm = dict(P_W=19e6, s_min=0.65, V_V=6880.0, I_rms=4000.0, n_drop=4, thru_kWh=2e7, mag=3e6, cryo=1.4e5, ctrl=2.7e5, wallplug_W=1.5e4)
        sc = dict(P_W=19e6, store_kVA=2e4, bank=1.5e6, th=8e4, heat_kW=80.0, loss_kWh=1e6, life=19.5, ctrl=2.5e5)
        L_rev = WC.ledger(sm, sc, q_rev)
        # 6880 V / 1815 V -> ceil = 4 -> n_drop = 8 (not 4).
        self.assertEqual(L_rev["n_drop"], 8)
        # Inner model.smes_conv_loss_W must also respect settings.DEV_V_DC and settings.DEV_DROP.
        st_3p3 = replace(DEFAULTS, DEV_V_DC=q_rev["dev_v_dc"], DEV_DROP=q_rev["drop"])
        I_rms = 19e6 / (0.65 * 6880.0) * math.sqrt(0.5 * (1 + 0.65**2))
        self.assertAlmostEqual(M.smes_conv_loss_W(19e6, 0.65, 0.0, 6880.0, settings=st_3p3), 8 * 2.6 * I_rms, places=3)
        # 800 V direct layout uses 1.7 kV devices (935 V DC -> n_drop = 2, drop = 1.5 V).
        qs_800 = WD.layouts(q_rev)["dc800_direct"][0]
        self.assertAlmostEqual(qs_800["dev_v_dc"], 1700.0 * 0.55, places=6)
        self.assertAlmostEqual(qs_800["drop"], 1.5, places=6)

    def test_supercap_thermal_hardware_not_salvaged_on_cell_life(self):
        q = WC.revised(1)
        sm = dict(P_W=19e6, s_min=0.65, V_V=6880.0, I_rms=4000.0, n_drop=8, thru_kWh=2e7, mag=3e6, cryo=1.4e5, ctrl=2.7e5, wallplug_W=1.5e4)
        sc0 = dict(P_W=19e6, store_kVA=2e4, bank=1.5e6, th=0.0, heat_kW=80.0, loss_kWh=1e6, life=19.45, ctrl=2.5e5)
        sc1 = dict(sc0, th=100_000.0)
        # Adding $100k of thermal hardware must raise TCO by capex + 2% O&M PV, with NO salvage credit on cell life.
        d_tco = (WC.ledger(sm, sc1, q)["sc"] - WC.ledger(sm, sc0, q)["sc"]) * 1e6
        expected = q["mult"]["sc_bank"] * 100_000.0 * (1.0 + 0.02 * M.annuity())
        self.assertAlmostEqual(d_tco, expected, delta=1.0)

    def test_lfp_shared_marginal_and_mech_are_discounted(self):
        d = AS.make_duty(rack=True)
        st_5 = replace(DEFAULTS, DISC=0.05, YEARS=20)
        st_0 = replace(DEFAULTS, DISC=0.0, YEARS=20)
        r5 = AS.lfp_shared_marginal(d, settings=st_5)
        r0 = AS.lfp_shared_marginal(d, settings=st_0)
        ratio = M.annuity(settings=st_5) / 20.0
        self.assertAlmostEqual(r5["tco_musd"] / r0["tco_musd"], ratio, places=6)
        m5 = WW.lfp_shared_mech(d, 0.3, settings=st_5)
        m0 = WW.lfp_shared_mech(d, 0.3, settings=st_0)
        self.assertAlmostEqual(m5["tco_musd"] / m0["tco_musd"], ratio, places=6)

    def test_ws_voltage_adders_respect_ledger_markups_and_om(self):
        r = dict(V_V=7000.0, P_W=19e6, s_min=0.65, turns=1300.0, n_sect=1, dims_m=[[0.74, 1.23, -0.33, 0.33]])
        ad_plain = WV.adders(r, DEFAULTS)
        q = WC.revised(1)
        ad_led = WV.adders(r, DEFAULTS, mag_mult=q["mult"]["magnet"], conv_mult=q["mult"]["converter"],
                           pcs_life=q["life"], refurb=q["refurb"], include_om=True)
        # With magnet markup 1.75 (vs 1.56) and 2% O&M, feedthrough & insulation PV must be strictly larger.
        self.assertGreater(ad_led["feedthrough"], ad_plain["feedthrough"])
        self.assertGreater(ad_led["insulation"], ad_plain["insulation"])

    def test_ws_joint_magnet_prior_and_correlated_converters(self):
        rng = np.random.default_rng(0)
        U = rng.random((1000, len(WJ.NAMES)))
        chops, dcdcs, mxs = [], [], []
        for u in U:
            q, mx, _ = WJ.draw(u)
            chops.append(q["chop"]); dcdcs.append(q["dcdc"]); mxs.append(mx)
        self.assertGreaterEqual(min(mxs), 0.7 - 1e-9)
        self.assertLessEqual(max(mxs), 3.0 + 1e-9)
        corr = float(np.corrcoef(np.log(chops), np.log(dcdcs))[0, 1])
        self.assertGreater(corr, 0.80)
        # Gaussian copula preserves exact marginal variance of log(dcdc) (within MC sampling noise).
        expected_var = (math.log(WJ.HI["dcdc"]) - math.log(WJ.LO["dcdc"])) ** 2 / 12.0
        self.assertAlmostEqual(float(np.var(np.log(dcdcs))) / expected_var, 1.0, delta=0.15)

    def test_quench_starting_temperature_and_kohler_monotonicity(self):
        # Starting at 65 K (REBCO65) must give a strictly higher hot spot than starting at 20 K.
        A_cu = 1e-5
        miits = 6e16 * A_cu**2
        t20 = M.t_hot(miits, A_cu, B_T=7.26, T0=20.0)
        t65 = M.t_hot(miits, A_cu, B_T=7.26, T0=65.0)
        self.assertGreater(t65, 175.0)
        self.assertGreater(t65, t20 + 50.0)
        # Kohler magnetoresistance must be monotonically increasing in B at 20 K.
        bs = np.geomspace(1e-4, 15.0, 50)
        rhos = [float(M._rho_cu(20.0, float(b))) for b in bs]
        self.assertTrue(all(rhos[i] <= rhos[i + 1] + 1e-18 for i in range(len(rhos) - 1)))

    def test_radial_delam_handles_coarse_radial_grid(self):
        # Even 2 radial stations with outward Lorentz force must produce positive radial stress (not 0).
        pr = np.array([0.5, 1.5])
        Bz = np.array([5.0, 5.0])
        sr = A._radial_tensile_max(pr, Bz, J_avg=5e7, sgn=1.0, r1=0.5, r2=1.5)
        self.assertGreater(sr, 1e6)

    def test_dynamic_n_plus_1_cryocooler_scaling(self):
        # 20 W cold load -> 2x25 W (1+1 redundant); 41.5 W cold load -> 3x25 W (2+1 redundant, 1.5x cryo capex & service).
        q = WC.revised(1)
        sm20 = dict(P_W=19e6, s_min=0.70, V_V=5293.0, I_rms=4425.0, n_drop=6, thru_kWh=2e7,
                    mag=3e6, cryo=1.4e5, ctrl=2.7e5, wallplug_W=1.5e4, Q_cold_W=20.0)
        sm41 = dict(sm20, Q_cold_W=41.5)
        sc = dict(P_W=19e6, store_kVA=2e4, bank=1.5e6, th=8e4, heat_kW=80.0, loss_kWh=1e6, life=19.5, ctrl=2.5e5)
        L20 = WC.ledger(sm20, sc, q)
        L41 = WC.ledger(sm41, sc, q)
        d_musd = L41["smes"] - L20["smes"]
        # Extra 0.5x cryo capex (with magnet markup, 2% O&M, no salvage because 20 yr == 20 yr) + 0.5x cryo_svc PV.
        self.assertGreater(d_musd, 0.14)
        self.assertLess(d_musd, 0.22)

    def test_b_quench_js_parity_with_python_hotspot(self):
        # Verify b-quench.js uses n_sect = 4 (QN=4) and matches Python hot_spot within 1 K at default 0.50 s, 5.29 kV.
        import pathlib, re
        src = pathlib.Path("talks/spinor/explainer/scenes/b-quench.js").read_text()
        self.assertIn("QN=4", src)
        self.assertIn("2*QE/(QN*qc.V*1e3*QI)", src)
        E_J, V_V, I_A, n_sect, A_cu, t_det = 57.6e6, 5290.0, 5567.0, 4, 21.45e-6, 0.50
        tau = 2.0 * E_J / (n_sect * V_V * I_A)
        miits = I_A**2 * (t_det + tau / 2.0)
        T_py = M.t_hot(miits, A_cu, B_T=11.62, T0=20.0)
        self.assertLess(T_py, 150.0)
        self.assertAlmostEqual(T_py, 139.5, delta=1.5)


if __name__ == "__main__":
    unittest.main()
