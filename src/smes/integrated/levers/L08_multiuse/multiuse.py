"""Lever 8: one magnet, several jobs. Credits (a) active radiation shielding, (b) magnetorquer dipole, (c) ground
power-quality / FCL value against the orbital_dc and ai_smoothing optima. integrated/model.py imported read-only.
  .venv/bin/python integrated/levers/L08_multiuse/multiuse.py  -> multiuse.json
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

import magpylib as magpy
import numpy as np
from scipy.optimize import differential_evolution

HERE = evidence_dir("L08_multiuse")
ROOT = PROJECT_ROOT                      # integrated/
from smes.integrated import model as M                           # noqa: E402

OPT = json.loads((PROJECT_ROOT / "studies/magnet/evidence/optimize.json").read_text())
def main():
    global AD_100MIL, AD_GENEROUS, A_lat, B, B0, BL, BL_an, B_LEO_T, B_axis, B_far, Bh, Bphi, C_GV, E_use, G, I0, MTQ_KG_PER_400AM2, Nc, P, P_kW, R, RACK_KW, RACK_M3, RACK_T, SUPERCAP_KJ_KG, THRESH, VARS, V_all, V_hole, _, a, app, b, bands, base, best, c, col, cost_rt, cover, credit, d, frac, geo_frac, ground, h_r, hi, i, inside, k, kW_in_hole, key, l, lab, lo, m, m_oneturn, m_vec, n, need_t, net, nm, o, out, pa, ph, pr, r, r_c, racks, res, rh, rho, rr, s, seed, steel_gcm2, t, t_rt, th, v, val, viol, w, x, x0, yrs, z, zz
    out = {}

    # ------------------------------------------------------------------ constants (sourced or ASSUMED)
    C_GV = 0.2998                 # rigidity [GV] = 0.2998 * B[T] * rho[m]; reflection condition p < q*int(B dr) (A_z conservation)
    def rig_gv(Ek_MeV, m=938.272):  # proton rigidity
        return math.sqrt((Ek_MeV + m) ** 2 - m ** 2) / 1e3
    THRESH = {"SPE p 200 MeV": rig_gv(200), "trapped p 400 MeV": rig_gv(400), "GCR p 1 GeV": rig_gv(1000)}
    AD_100MIL = 0.254 * 2.70       # g/cm2: 100 mil Al, NASA reference shielding (ntrs 20160011221-type analyses)
    AD_GENEROUS = 10.0             # g/cm2: ASSUMED generous electronics shield
    SUPERCAP_KJ_KG = 7.0           # brief: 7-10 kJ/kg (Maxwell BMOD0063 P125: 63 F, 125 V, ~61 kg -> ~8 kJ/kg)
    RACK_KW, RACK_M3, RACK_T = 120.0, 1.7, 1.36   # ASSUMED, press-reported GB200 NVL72 class rack
    B_LEO_T = 30e-6                # ASSUMED order of magnitude, IGRF field at ~500-650 km is ~20-50 uT
    MTQ_KG_PER_400AM2 = 7.0        # Lusospace MTQ400: +/-400 A m2, <7 kg (satsearch listing)


    # ------------------------------------------------------------------ (a)+(b) orbital: geometry + field
    def coils(r, I):
        """n filament loops of radius a on major radius R, NI = turns_per_coil * I, normals azimuthal."""
        a, R, n, Nc = r["a_m"], r["R_m"], int(round(r["x"]["n"])), r["turns_per_coil"]
        col = magpy.Collection()
        for i in range(n):
            c = magpy.current.Circle(current=Nc * I, diameter=2 * a, position=(R, 0, 0))
            c.rotate_from_angax(90, "x", anchor=(R, 0, 0))     # normal along y = +phi at phi=0
            c.rotate_from_angax(360 * i / n, "z", anchor=0)
            col.add(c)
        return col


    def ideal_BL(r, frac, theta):
        """int |B| dl along a ray from the hole centre at elevation theta, ideal toroid, current frac*I0."""
        a, R = r["a_m"], r["R_m"]; B0 = r["B_id_T"] * frac * (R - a)
        l = np.linspace(0, 3 * R, 6000); rho, z = l * math.cos(theta), l * math.sin(theta)
        inside = (rho - R) ** 2 + z ** 2 < a ** 2
        return float(np.trapezoid(np.where(inside, B0 / np.maximum(rho, 1e-9), 0.0), l))


    def orbital(key):
        o = OPT[key]; r = M.evaluate(o["x"], "orbital_dc")
        a, R, I0 = r["a_m"], r["R_m"], o["x"]["I_kA"] * 1e3; s = M.APPS["orbital_dc"]["s_min"]
        pr, pa = r["pack_mm"][0] / 1e3, r["pack_mm"][1] / 1e3; t = o["x"]["t_case_mm"] / 1e3
        r_c = a + pr / 2 + t + 0.15                        # cryostat minor radius, as in model.py
        col = coils(r, I0)
        # radial bending power, numeric (filaments) vs analytic
        rr = np.linspace(0.0, 2.5 * R, 4000)
        n = int(round(o["x"]["n"]))
        res = {}
        for lab, ph in (("through_coil", 0.0), ("between_coils", math.pi / n)):
            P = np.c_[rr * math.cos(ph), rr * math.sin(ph), 0 * rr]
            B = col.getB(P); Bphi = -B[:, 0] * math.sin(ph) + B[:, 1] * math.cos(ph)
            res[lab] = float(np.trapezoid(np.abs(Bphi), rr))
        BL_an = r["B_id_T"] * (R - a) * math.log((R + a) / (R - a))
        # hole: field-free check
        h_r = R - r_c; zz = np.linspace(-a, a, 21); rh = np.linspace(0, h_r, 21)
        G = np.array([(x, 0.0, z) for x in rh for z in zz] + [(x * math.cos(math.pi / n), x * math.sin(math.pi / n), z) for x in rh for z in zz])
        Bh = np.linalg.norm(col.getB(G), axis=1)
        B_axis = np.linalg.norm(col.getB(np.c_[0 * zz, 0 * zz, zz * 3]), axis=1)
        # dipole: vector sum of loop moments, plus far field check
        m_vec = sum(c.current * math.pi * (c.diameter / 2) ** 2 * c.orientation.apply([0, 0, 1]) for c in col.children)
        B_far = float(np.linalg.norm(col.getB((20.0, 0, 5.0))))
        m_oneturn = I0 * math.pi * R ** 2                      # helical-advance / interconnect loop if not cancelled
        # solid-angle coverage with BL >= threshold (ideal toroid, rays from hole centre)
        th = np.linspace(0, math.pi / 2, 400); w = np.cos(th)
        cover = {}
        for frac, lab in ((1.0, "full_charge"), (s, "bottom_of_swing")):
            BL = np.array([ideal_BL(r, frac, x) for x in th])
            cover[lab] = {k: float(np.trapezoid(w * (BL * C_GV >= v), th) / np.trapezoid(w, th)) for k, v in THRESH.items()}
            cover[lab]["BL_equator_Tm"] = float(BL[0])
        geo_frac = a / R
        # passive steel already on those rays: inner leg case (2 walls) + winding
        steel_gcm2 = 2 * t * 100 * 7.9 + pr * 100 * 8.5 * M.FILL
        # usable hole volume and electronics it could hold
        V_hole = math.pi * h_r ** 2 * 2 * a
        racks = V_hole / RACK_M3; kW_in_hole = racks * RACK_KW
        A_lat = 2 * math.pi * h_r * 2 * a                    # lateral wall the toroid "covers"
        credit = {"in_hole_100mil_t": A_lat * AD_100MIL * 10 / 1e3,
                  "in_hole_10gcm2_t": A_lat * AD_GENEROUS * 10 / 1e3}
        # absurd ceiling: magnet replaces a 10 g/cm2 shield around the whole 20 MW compute, packed as a cube
        V_all = M.APPS["orbital_dc"]["P_MW"] * 1e3 / RACK_KW * RACK_M3
        credit["ceiling_all_compute_10gcm2_t"] = 6 * V_all ** (2 / 3) * AD_GENEROUS * 10 / 1e3
        credit["magnetorquer_t"] = 3 * MTQ_KG_PER_400AM2 / 1e3 * 5      # ASSUMED: 3 axes x 5 large rods for a ~100 t-class bus
        E_use = M.APPS["orbital_dc"]["E_usable_MJ"] * 1e3                 # kJ
        m = r["mass_t"] * 1e3
        net = {k: E_use / (m - v * 1e3) for k, v in credit.items()}
        net["realistic_sum"] = E_use / (m - 1e3 * (credit["in_hole_10gcm2_t"] + credit["magnetorquer_t"]))
        need_t = (m - E_use / SUPERCAP_KJ_KG) / 1e3
        return dict(mass_t=r["mass_t"], kJ_kg=E_use / m, a_m=a, R_m=R, r_cryostat_m=r_c, I0_kA=I0 / 1e3, B_id_T=r["B_id_T"],
                    BL_radial_Tm={"analytic_ideal": BL_an, **res, "bottom_of_swing": BL_an * s},
                    cutoff_GV_full=BL_an * C_GV, cutoff_GV_bottom=BL_an * s * C_GV, thresholds_GV=THRESH,
                    sky_coverage=cover, geometric_tube_fraction=geo_frac, passive_on_rays_gcm2=steel_gcm2,
                    hole_radius_m=h_r, hole_Bmax_T=float(Bh.max()), hole_Bmean_T=float(Bh.mean()), axis_Bmax_T=float(B_axis.max()),
                    hole_volume_m3=V_hole, racks_in_hole=racks, kW_in_hole=kW_in_hole,
                    dipole_loops_Am2=float(np.linalg.norm(m_vec)), dipole_oneturn_Am2=m_oneturn,
                    torque_oneturn_Nm=m_oneturn * B_LEO_T, B_far_20m_T=B_far,
                    B_far_if_oneturn_T=1e-7 * 2 * m_oneturn / 20.6 ** 3,
                    credit_t=credit, net_kJ_kg=net, credit_needed_for_supercap_t=need_t)


    for key in ("orbital_dc/cowound", "orbital_dc/plain"):
        out[key] = orbital(key)


    # ------------------------------------------------------------------ (c) ground: cost of providing ride-through reserve
    VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
            ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60)]


    def f(v, app):
        x = {nm: val for (nm, _, _), val in zip(VARS, v)}; x["detect"] = "cowound"
        try:
            r = M.evaluate(x, app)
        except (ValueError, ZeroDivisionError, OverflowError):
            return 1e9
        o = r["tco_musd"]
        if not math.isfinite(o):
            return 1e9
        viol = sum(max(0.0, -c) for c in r["constraints"].values())
        return o * (1 + 20 * viol) + 10 * viol


    base = OPT["ai_smoothing/cowound"]["tco_musd"]
    P_kW, yrs = M.APPS["ai_smoothing"]["P_MW"] * 1e3, M.APPS["ai_smoothing"]["years"]
    ground = {"base_tco_musd": base, "base_usd_per_kW_yr": base * 1e6 / (P_kW * yrs)}
    x0 = [OPT["ai_smoothing/cowound"]["x"][nm] for nm, _, _ in VARS]
    for t_rt in (0.5, 1.0):
        app = {**M.APPS["ai_smoothing"], "E_usable_MJ": 40 + 20 * t_rt}       # 20 MW held in reserve for t_rt seconds
        best = None
        for seed in (1, 2):
            res = differential_evolution(f, [(lo, hi) for _, lo, hi in VARS], args=(app,), seed=seed, maxiter=80, popsize=12,
                                         tol=1e-7, polish=False, x0=x0)
            best = res if best is None or res.fun < best.fun else best
        x = {nm: float(v) for (nm, _, _), v in zip(VARS, best.x)}; x["detect"] = "cowound"
        r = M.evaluate(x, app)
        d = r["tco_musd"] - base
        ground[f"ride_through_{t_rt}s"] = {"E_usable_MJ": app["E_usable_MJ"], "tco_musd": r["tco_musd"], "feasible": r["feasible"],
                                           "delta_tco_musd": d, "breakeven_usd_per_kW_yr": d * 1e6 / (P_kW * yrs)}
    # value bands, $/kW-yr (ASSUMED unless noted; see RESULTS.md)
    bands = {"frequency_regulation_FFR": (0, 0), "sag_ride_through": (5, 20), "fcl_avoided_switchgear": (0, 5)}
    lo, hi = sum(b[0] for b in bands.values()), sum(b[1] for b in bands.values())
    ground["value_bands_usd_per_kW_yr"] = bands
    cost_rt = ground["ride_through_0.5s"]["breakeven_usd_per_kW_yr"]
    for lab, v in (("low", lo), ("high", hi)):
        credit = (v - cost_rt * (v > 0)) * P_kW * yrs / 1e6      # ride-through needs the reserve; FCL alone does not
        ground[f"net_tco_{lab}_musd"] = base - credit
        ground[f"net_tco_{lab}_pct"] = -100 * credit / base
    ground["kill_threshold_usd_per_kW_yr"] = 0.10 * ground["base_usd_per_kW_yr"]
    out["ai_smoothing"] = ground

    (output_path(Path(HERE / "multiuse.json").name)).write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
