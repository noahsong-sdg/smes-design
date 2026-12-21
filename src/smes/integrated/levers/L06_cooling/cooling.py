"""Lever 6: cheaper or free cooling.  Wraps integrated/model.py read-only (post-processes the cryo terms).

  (a) operating temperature T_op = 20..50 K with FFJ Kim fits from the Robinson data at each T
  (b) co-located LH2 (20 K) or LNG (111 K) cold
  (c) passive radiative cooling in orbit (L2-like sunshield vs LEO)

  python integrated/levers/L06_cooling/cooling.py   -> results.json, kim_fits.json
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import importlib.util
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit, differential_evolution

HERE = evidence_dir("L06_cooling")
ROOT = PROJECT_ROOT
INT = PROJECT_ROOT / "studies/magnet/evidence"
from smes.integrated import model as M


class O:  # copied from integrated/optimize.py (importing it would launch its optimisation loop)
    VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
            ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60)]
    BOUNDS = [(lo, hi) for _, lo, hi in VARS]

    @staticmethod
    def objective(r, app):
        return r["tco_musd"] if M.APPS[app]["objective"] == "tco" else r["mass_t"] + 2.0 * r["volume_m3"]

TEMPS = [20, 25, 30, 35, 40, 45, 50]
SIGMA_SB = 5.670374e-8

# ------------------------------------------------------------------ (a) Ic(B,T): Kim fit per T, same recipe as b1_tape_band.py
# Source: Robinson Research Institute, FFJ YBCO 2G HTS, figshare doi 10.6084/m9.figshare.23536374.v4 (data/robinson/23536374)
def kim(B, Ic0, B0, alpha):
    return Ic0 / (1 + B / B0) ** alpha


def fit_kim():
    mins = pd.read_excel(ROOT / "data/robinson/23536374/Minimum Ic field dependences.xlsx", sheet_name=None)
    fits = {}
    for T in TEMPS:
        s = mins[f"{T}K"]; s = s[s["Field (T)"] >= 0.5]
        B, Ic = s["Field (T)"].to_numpy(), s["Ic/w (A/cm)"].to_numpy()
        p, _ = curve_fit(kim, B, Ic, p0=(Ic.max() * 2, 1.0, 0.8), maxfev=20000, bounds=([0, 1e-3, 0.05], [1e6, 50, 3]))
        fits[T] = dict(Ic0=p[0], B0=p[1], alpha=p[2], rms_pct=float(100 * np.sqrt(np.mean((kim(B, *p) / Ic - 1) ** 2))),
                       Ic_3T=float(kim(3, *p)), Ic_6T=float(kim(6, *p)))
    return fits


KIMS = {int(temp): values for temp, values in json.loads((HERE / "kim_fits.json").read_text()).items()}

# ------------------------------------------------------------------ cryocooler scaling with temperature
# ter Brake & Wiegerinck, "Low-power cryocooler survey", Cryogenics 42 (2002) 705-718, https://ris.utwente.nl/ws/files/6849622/Brake02low.pdf
#   Eq.5 cost(k$) = 10.78 Pin(kW)^0.79   -> cost ratio at fixed Q = (Pin(T)/Pin(20))^0.79
#   Eq.4 mass(kg) = a(T) Qc^b(T), a = 157 exp(-0.0533 T), b = 0.009 T + 0.1275   -> mass ratio at fixed Q
def tb_mass(Q, T):
    return 157 * math.exp(-0.0533 * T) * max(Q, 1.0) ** (0.009 * T + 0.1275)


# static load into the cold mass (thermal_network.py split of the model's 14.5 W/area: rad 7.11 W, G10 struts 7.41 W)
F_RAD = 7.107 / (7.107 + 7.410)


def f_rad(T):   # shield stays at 60 K; radiation ~ (60^4 - T^4)
    return (60**4 - T**4) / (60**4 - 20**4)


def f_cond(T):  # ASSUMED: G10 / HTS-lead conductivity ~ proportional to T over 20-60 K, so integral ~ (60^2 - T^2)
    return (60**2 - T**2) / (60**2 - 20**2)


# ------------------------------------------------------------------ (c) passive radiator constants
EPS_RAD = 0.90               # ASSUMED black cryo-radiator coating
RAD_KG_M2 = (3.5, 5.0, 10.0)  # low/central/high system areal mass. Airbus HiPeR datasheet <3.5 kg/m2 excl. structure
#   (https://www.airbus.com/sites/g/files/jlcbta136/files/2021-09/datasheet-hiper.pdf); 5-7 kg/m2 state of the art and
#   ~10 kg/m2 for large legacy systems (US patent 5267605; ISS PV radiator 7.8 kg/m2, SAE 932151)
SHIELD_KG_M2 = 1.0           # ASSUMED: JWST-like 5-layer Kapton (50 + 4x25 um, 1.42 g/cc -> 0.21 kg/m2 film) + booms/cables x~5
SHIELD_AREA_X = 1.5          # ASSUMED: sunshield planform / (radiator + cryostat) planform
DT_LINK = 5.0                # ASSUMED: radiator runs 5 K below the cold mass (conductive link)
EARTH_OLR = 240.0            # W/m2, Earth outgoing longwave (NASA CERES energy budget, ~240 W/m2)
LEO_F_EARTH = 0.1            # ASSUMED: best-case view factor of an edge-on radiator to Earth at 650 km dawn-dusk SSO


def radiator(Q, T_rad, env="L2", kgm2=RAD_KG_M2[1]):
    q = EPS_RAD * SIGMA_SB * T_rad**4 - (EPS_RAD * LEO_F_EARTH * EARTH_OLR if env == "LEO" else 0.0)
    if q <= 0:
        return math.inf, math.inf
    A = Q / q
    return A, A * kgm2


# ------------------------------------------------------------------ wrapped evaluation
def evaluate_T(x, app, T=20, mode="cryo", env="L2", kgm2=RAD_KG_M2[1]):
    """mode: 'cryo' (cryocooler at T), 'lh2' (LH2 boil-off at 20 K + GH2 to 60 K, no cooler, no wall-plug),
             'lh2_backup' (as lh2 but a full cryocooler kept as backup), 'passive' (radiator stages, orbit only)."""
    fit = KIMS[T]
    z0 = float(np.interp(T, M._Tg, M._Zg))
    r = M.evaluate(x, app,
        critical_current=lambda field: kim(field, fit["Ic0"], fit["B0"], fit["alpha"]),
        hotspot_temperature=lambda miits, area: float(np.interp(miits / area**2 + z0, M._Zg, M._Tg)))
    A = M.APPS[app]; x = r["x"]; I = x["I_kA"] * 1e3; space = A.get("space", False)
    # recompute cold-stage load at T
    t = x["t_case_mm"] / 1e3; pr = r["pack_mm"][0] / 1e3
    r_c = r["a_m"] + pr / 2 + t + 0.15
    area = 4 * math.pi**2 * r["R_m"] * r_c / (4 * math.pi**2 * 2.85 * (0.95 * 1.25 + 0.15))
    sp = M.SPACE_STATIC if space else 1.0
    stat = sp * 14.5 * area * (F_RAD * f_rad(T) + (1 - F_RAD) * f_cond(T))
    Q20 = stat + 34.6 * (I / 20e3) ** 2 + 2 * M.LEAD_20 * I / 1e3 * f_cond(T) + r["ac_loss_W"]
    Q60 = r["Q60_W"]
    cryo_old = r["cost_musd"]["cryo"] * 1e6
    wallplug = Q20 * M.cryo_wpw(Q20, T) + Q60 * M.cryo_wpw(Q60, 60)
    c20 = M.cryo_usd(Q20) * (M.cryo_wpw(Q20, T) / M.cryo_wpw(Q20, 20)) ** 0.79
    cryo = M.REDUNDANCY * (c20 + 0.25 * M.cryo_usd(Q60))
    kgw = M.SPACE_CRYO_KG_PER_W20 if space else M.CRYO_KG_PER_W20
    m_cryo = kgw * (Q20 * tb_mass(Q20, T) / tb_mass(Q20, 20) + Q60 / 8)
    m_extra, h2_kg_day = 0.0, 0.0
    if mode in ("lh2", "lh2_backup"):
        # LH2 latent heat 446 kJ/kg (NIST); GH2 20->60 K sensible cp ~ 5/2 R/M = 10.3 kJ/kg/K (rotation frozen) -> 0.41 MJ/kg
        h2_kg_day = max(Q20 / 446e3 + Q60 / (10.3e3 * 40), (Q20 + Q60) / (446e3 + 10.3e3 * 40)) * 86400
        wallplug = 0.0
        if mode == "lh2":
            cryo = 0.2 * cryo        # ASSUMED: LH2 heat exchanger + transfer line ~20 % of the cryocooler it replaces
            m_cryo = 0.2 * m_cryo
    if mode == "passive":
        A1, m1 = radiator(Q20, T - DT_LINK, env, kgm2)
        A2, m2 = radiator(Q60, 60 - DT_LINK, env, kgm2)
        # each stage: passive if lighter than the cryocooler + its power, else keep the cooler (hybrid)
        a20 = kgw * Q20 * tb_mass(Q20, T) / tb_mass(Q20, 20) + M.SPACE_POWER_KG_PER_KW * Q20 * M.cryo_wpw(Q20, T) / 1e3
        a60 = kgw * Q60 / 8 + M.SPACE_POWER_KG_PER_KW * Q60 * M.cryo_wpw(Q60, 60) / 1e3
        A_cryo = 4 * math.pi**2 * r["R_m"] * r_c
        p20 = m1 + SHIELD_KG_M2 * SHIELD_AREA_X * A1
        p60 = m2 + SHIELD_KG_M2 * SHIELD_AREA_X * A2
        use20, use60 = p20 < a20, p60 < a60
        m_cryo = (0 if use20 else a20) + (0 if use60 else a60)
        m_extra = (p20 if use20 else 0) + (p60 if use60 else 0) + (SHIELD_KG_M2 * SHIELD_AREA_X * A_cryo / math.pi if (use20 or use60) else 0)
        wallplug = 0.0               # power mass already inside a20/a60
        r["passive_stages"] = {"cold": bool(use20), "shield": bool(use60), "A_cold_m2": A1, "A_shield_m2": A2,
                               "passive_cold_kg": p20, "active_cold_kg": a20, "passive_shield_kg": p60, "active_shield_kg": a60}
    capex = r["capex_musd"] * 1e6 + (1 + M.CONTINGENCY) * (1 + M.BOP) * (cryo - cryo_old)
    opex = wallplug * 8760 / 1e3 * A["elec_usd_kwh"] + 0.02 * capex + M.CRYO_MAINT * cryo
    m_cryo_old = kgw * (r["Q20_W"] + r["Q60_W"] / 8)
    m_power_old = M.SPACE_POWER_KG_PER_KW * r["wallplug_kW"] if space else 0.0
    m_power = M.SPACE_POWER_KG_PER_KW * wallplug / 1e3 if space else 0.0
    mass = r["mass_t"] * 1e3 - m_cryo_old - m_power_old + m_cryo + m_power + m_extra
    r.update(Q20_W=Q20, wallplug_kW=wallplug / 1e3, capex_musd=capex / 1e6, opex_musd_yr=opex / 1e6,
             tco_musd=(capex + A["years"] * opex) / 1e6, mass_t=mass / 1e3, T_op=T, mode=mode, h2_kg_day=h2_kg_day,
             cryo_musd=cryo / 1e6, m_cryo_t=(m_cryo + m_power + m_extra) / 1e3)
    r["cost_musd"]["cryo"] = cryo / 1e6
    r["feasible"] = all(v >= 0 for v in r["constraints"].values()) and math.isfinite(mass)
    return r


def f(v, app, T, mode, env):
    x = {n: val for (n, _, _), val in zip(O.VARS, v)}; x["detect"] = "cowound"
    try:
        r = evaluate_T(x, app, T, mode, env)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 1e9
    o = O.objective(r, app)
    if not math.isfinite(o):
        return 1e9
    viol = sum(max(0.0, -c) for c in r["constraints"].values())
    return o * (1 + 20 * viol) + 10 * viol


def run(job):
    app, T, mode, env, *rest = job
    seed = rest[0] if rest else 1
    res = differential_evolution(f, O.BOUNDS, args=(app, T, mode, env), seed=seed, maxiter=150, popsize=20, tol=1e-7, polish=False)
    x = {n: float(val) for (n, _, _), val in zip(O.VARS, res.x)}; x["detect"] = "cowound"
    r = evaluate_T(x, app, T, mode, env)
    keep = ["tco_musd", "capex_musd", "mass_t", "volume_m3", "Q20_W", "Q60_W", "ac_loss_W", "wallplug_kW", "tape_km",
            "tapes_per_turn", "B_peak_T", "B_perp_T", "struct_t", "weld_sf", "T_hot_K", "cryo_musd", "m_cryo_t", "h2_kg_day"]
    out = {"app": app, "T": T, "mode": mode, "env": env, "seed": seed, "objective": O.objective(r, app), "feasible": r["feasible"], "x": x,
           "cost_musd": r["cost_musd"], **{k: r[k] for k in keep}}
    if "passive_stages" in r:
        out["passive_stages"] = r["passive_stages"]
    print(f"{app:12s} {mode:10s} {env:3s} T={T} obj={out['objective']:.3f} feas={r['feasible']} tco={r['tco_musd']:.2f} "
          f"mass={r['mass_t']:.2f} tape={r['tape_km']:.0f}km Q20={r['Q20_W']:.1f}", flush=True)
    return out


if __name__ == "__main__":
    # sanity: T=20 cryo mode must reproduce the baseline model exactly
    base = json.loads((INT / "optimize.json").read_text())
    for k in ("ai_smoothing/cowound", "orbital_dc/cowound"):
        app = k.split("/")[0]; r0 = M.evaluate(base[k]["x"], app); r1 = evaluate_T(base[k]["x"], app, 20, "cryo")
        print("check", k, round(r0["tco_musd"], 4), round(r1["tco_musd"], 4), round(r0["mass_t"], 4), round(r1["mass_t"], 4))
    (output_path(Path(HERE / "kim_fits.json").name)).write_text(json.dumps(KIMS, indent=1))
    jobs = [("ai_smoothing", T, "cryo", "-") for T in TEMPS] + [("orbital_dc", T, "cryo", "-") for T in TEMPS]
    jobs += [("orbital_dc", T, "passive", "L2") for T in TEMPS]
    jobs += [("ai_smoothing", 20, "lh2", "-"), ("ai_smoothing", 20, "lh2_backup", "-")]
    with Pool(8) as p:
        res = p.map(run, jobs)
    (output_path(Path(HERE / "results.json").name)).write_text(json.dumps(res, indent=1, default=float))
