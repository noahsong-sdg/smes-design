"""Lever 4: high field (15-20 T class REBCO at 20 K, CFS/SPARC TFMC style) for navy_pulse.

Wraps integrated/model.py read-only. Three honesty corrections, each switchable:
  1. Ic(B) above the fit data (Robinson DB, 0-8 T): Kim fit (as model) vs a sourced shape correction
     - <= 8 T: model Kim fit (FFJ, Robinson DB, data to 8.0 T)
     - 8-15 T: power law Jc ~ B^-0.6       (Molodyk et al. 2021 Sci Rep 11:2084, 20 K exponent ~0.6)
     - > 15 T: Jc ~ B^-1 (flat pinning force) (same paper: F_p saturates at ~15 T at 20 K)
     plus a global "level" factor: 1.0 = Robinson FFJ sample (model default), 0.70 = FFJ Mirai 1500 A/mm2 @ 20 K 20 T,
     0.375 = FFJ Hermes mid-production 800 A/mm2 (600-1000) @ 20 K 20 T, both converted at 4 mm x 56 um (Molodyk).
  2. Case stress outside the two Code_Aster anchors (a/t 14.1-47.5, p_mag 4.2-29.6 MPa):
     "fit"      = model's sigma = C p (a/t)^1.589 extrapolated freely
     "membrane" = below a/t 14.1, continue with membrane scaling sigma ~ p (a/t)^1 (ASSUMED, conservative vs beta 1.589)
  3. Virial sanity: E / M_struct must stay <= sigma_case / rho_ss (Q = 1 bound using peak stress); flagged if violated.
  python integrated/levers/L04_highfield/highfield.py  -> results.json
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

HERE = evidence_dir("L04_highfield")
from smes.integrated import model as M  # noqa: E402

KIM0 = M.kim
B_DATA = 8.0
AT_LO, AT_HI = 14.14, 47.5            # anchor a/t envelope (B2, B3)
P_LO, P_HI = 4.19, 29.56              # anchor magnetic pressure envelope, MPa
# 20 K, 20 T, B//c Ic per 4 mm (sourced): Mirai Je 1500 A/mm2, Hermes 600-1000 A/mm2, wire 56 um thick
IC20T_MIRAI = 1500 * 4 * 0.056        # 336 A
IC20T_HERMES = 800 * 4 * 0.056        # 179 A
IC20T_MOLODYK = (220, 270)            # measured, SuperOx/FFJ YBCO, three labs


def kim_shape(B):
    B = float(B)
    if B <= B_DATA:
        return KIM0(B)
    i8 = KIM0(B_DATA)
    if B <= 15.0:
        return i8 * (B / B_DATA) ** -0.6
    return i8 * (15.0 / B_DATA) ** -0.6 * (B / 15.0) ** -1.0


LEVEL = {"robinson": 1.0, "mirai": IC20T_MIRAI / (kim_shape(20) * 0.4), "hermes": IC20T_HERMES / (kim_shape(20) * 0.4)}


def critical_current(ic):
    if ic == "kim":
        return KIM0
    level = LEVEL[ic]
    return lambda field: level * kim_shape(field)


def evaluate(x, app="navy_pulse", stress="fit", *, ic="kim"):
    r = M.evaluate(x, app, critical_current=critical_current(ic))
    t = r["x"]["t_case_mm"] / 1e3; at = r["a_m"] / t
    p = r["B_peak_T"] ** 2 / (2 * M.MU0) / 1e6
    sig = r["case_sigma_MPa"]
    if stress == "membrane" and at < AT_LO:
        sig = M.STRESS_C * p * AT_LO ** M.STRESS_BETA * (at / AT_LO)
    s = M.APPS[app]["s_min"]; N_life = M.APPS[app]["cycles_per_yr"] * M.APPS[app]["years"]
    dsig = sig * (1 - s ** 2); wsf = M.iiw_allow(N_life) / dsig
    r["case_sigma_MPa"], r["case_dsigma_MPa"], r["weld_sf"] = sig, dsig, wsf
    r["constraints"]["case_static"] = 1 - sig / M.SIGMA_ALLOW
    r["constraints"]["weld_fatigue"] = wsf - 1
    r["feasible"] = all(v >= 0 for v in r["constraints"].values())
    E_struct = r["E_MJ"] * 1e6 / (r["struct_t"] * 1e3) / 1e3              # kJ/kg of structure
    r["virial"] = {"E_over_Mstruct_kJkg": E_struct, "Q1_ceiling_kJkg": sig * 1e6 / M.RHO_SS / 1e3,
                   "Q_effective": sig * 1e6 / M.RHO_SS / 1e3 / E_struct}
    r["flags"] = {"a_over_t": at, "p_mag_MPa": p, "stress_a_t_extrapolated": not (AT_LO <= at <= AT_HI),
                  "stress_p_extrapolated": not (P_LO <= p <= P_HI), "Ic_B_perp_beyond_data": r["B_perp_T"] > B_DATA,
                  "virial_violated": E_struct > sig * 1e6 / M.RHO_SS / 1e3}
    return r


VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 20.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
        ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 120), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0),
        ("n_fil", 1, 60)]


X0 = json.loads((PROJECT_ROOT / "studies/magnet/evidence/optimize.json").read_text())["navy_pulse/cowound"]["x"]   # baseline seed
MAXITER, POPSIZE = 60, 10      # machine shared with other agents: small DE, seeded with the baseline optimum


def obj(r, w):
    return r["mass_t"] + w * r["volume_m3"]


def f(v, w, stress, bmax, ic):
    x = {n: val for (n, _, _), val in zip(VARS, v)}; x["detect"] = "cowound"
    if x["B_nom_T"] > bmax:
        return 1e6 * (1 + x["B_nom_T"] - bmax)
    try:
        r = evaluate(x, "navy_pulse", stress, ic=ic)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 1e9
    if isinstance(r["B_perp_T"], complex) or not r["B_perp_T"] > 0 or isinstance(r["mass_t"], complex):
        return 1e9                                   # surrogate extrapolated to a non-physical field: reject
    o = obj(r, w)
    if not math.isfinite(o):
        return 1e9
    viol = sum(max(0.0, -c) for c in r["constraints"].values())
    return o * (1 + 20 * viol) + 10 * viol


def run(task, *, seed_design=X0, maxiter=MAXITER, popsize=POPSIZE):
    ic, stress, bmax, w = task[:4]; bmin = task[4] if len(task) > 4 else None
    bounds = [(lo, hi) for _, lo, hi in VARS]
    bounds[1] = (1.0, bmax) if bmin is None else (bmin, bmax)
    t0 = time.time()
    x0 = [min(max(seed_design[n], lo), hi) for (n, _, _), (lo, hi) in zip(VARS, bounds)]
    res = differential_evolution(f, bounds, args=(w, stress, bmax, ic), seed=1, maxiter=maxiter, popsize=popsize, tol=1e-7,
                                 polish=False, x0=x0)
    x = {n: float(val) for (n, _, _), val in zip(VARS, res.x)}; x["detect"] = "cowound"
    r = evaluate(x, "navy_pulse", stress, ic=ic)
    keep = ["E_MJ", "a_m", "R_m", "B_nom_T", "B_peak_T", "B_perp_T", "tapes_per_turn", "tape_km", "J_eng_A_mm2",
            "case_sigma_MPa", "weld_sf", "T_hot_K", "struct_t", "mass_t", "volume_m3", "capex_musd", "tco_musd"]
    out = {k: r[k] for k in keep if k in r}
    out.update(x=x, feasible=r["feasible"], constraints=r["constraints"], virial=r["virial"], flags=r["flags"],
               kJ_kg_usable=10e3 / (r["mass_t"] * 1e3), kJ_L_usable=10e3 / (r["volume_m3"] * 1e3),
               struct_frac=r["struct_t"] / r["mass_t"], secs=time.time() - t0)
    out["B_nom_T"] = x["B_nom_T"]
    out["r_c_m"] = r["a_m"] + r["pack_mm"][0] / 2e3 + x["t_case_mm"] / 1e3 + 0.15
    return f"{ic}|{stress}|{bmax:g}|{w:g}" + (f"|fixB{bmin:g}" if bmin else ""), out


if __name__ == "__main__":
    tasks = [("kim", "fit", 8.0, 2.0), ("robinson", "membrane", 8.0, 2.0), ("robinson", "membrane", 8.0, 8.0),
             ("hermes", "membrane", 8.0, 2.0)]
    for ic, stress in (("kim", "fit"), ("robinson", "membrane"), ("mirai", "membrane"), ("hermes", "membrane")):
        for w in (0.0, 2.0, 8.0, 32.0):
            tasks.append((ic, stress, 20.0, w))
    if sys.argv[1:] == ["sweep"]:          # fixed-B_nom sweep: where does volume go as field rises?
        tasks = [(ic, st, B + 0.05, 8.0, B) for ic, st in (("kim", "fit"), ("mirai", "membrane"))
                 for B in (8.0, 10.0, 12.0, 14.0, 16.0)]
    with Pool(5) as pool:
        res = dict(pool.map(run, tasks))
    for k, v in res.items():
        print(f"{k:28s} feas {v['feasible']!s:5s} Bnom {v['B_nom_T']:5.2f} Bpk {v['B_peak_T']:5.2f} "
              f"m {v['mass_t']:6.2f} t V {v['volume_m3']:5.2f} m3 {v['kJ_kg_usable']:.2f} kJ/kg {v['kJ_L_usable']:.2f} kJ/L "
              f"a/t {v['flags']['a_over_t']:.1f} t {v['x']['t_case_mm']:.0f}mm a {v['a_m']:.3f} rc {v['r_c_m']:.3f} SFw {v['weld_sf']:.2f} Qeff {v['virial']['Q_effective']:.1f}", flush=True)
    meta = {"levels": LEVEL, "kim_shape_20T_A_per_4mm": kim_shape(20) * 0.4, "kim_20T_A_per_4mm": KIM0(20) * 0.4,
            "kim_15T_A_per_4mm": KIM0(15) * 0.4, "shape_15T_A_per_4mm": kim_shape(15) * 0.4}
    (output_path(Path(HERE / ("results_sweep.json" if sys.argv[1:] == ["sweep"] else "results.json")).name)).write_text(json.dumps({"meta": meta, "runs": res}, indent=1, default=float))
