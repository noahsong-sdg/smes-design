"""L11 combined orbital case: the best honest SMES variants against a life-sized supercap, on ONE lifetime launched-mass basis.

Question. L01 (weld-free rings), L10 (CFRP case) and L07/L09 (life-sized supercaps) each suggested that SMES could win
orbital_dc on mass, but they were computed against different SMES baselines (the 2-anchor stress fit, 44.8 t) and different
supercap models (L07 51.1 t vs L09 32.9 t). Here everything uses the current model.py (five-anchor stress fit, x1.15
margin) and the same supercap engine (L07 competitors.py), the same space constants, PCS, and heat accounting.

Kill criterion (fixed before computing). For each SMES variant: SMES "wins" orbital_dc if supercap lifetime launched mass /
SMES lifetime launched mass > 1 at central values AND in >= 50 % of Monte Carlo draws. A variant whose win depends on an
ASSUMED material credit (ring_cryo: 4 K S-N scaling; cfrp: strain-capped composite at the steel-calibrated stress) is
reported as conditional on that credit. The headline claim is made only from variants that win without such credits.

Basis (both technologies, 40 MJ usable, 20 MW, 5e6 cycles/yr, 10 yr; model.py APPS["orbital_dc"]):
  installed mass + replaced mass over 10 yr; PCS at model.PCS_KW_PER_KG for both; every kW of loss heat or cryo wall-plug
  charged SPACE_POWER_KG_PER_KW (solar + radiator). Correction to L07: the supercap's heat-transport loop (cold plates,
  pumped loop; THERM kg/kW) is now charged in orbit too, as the SMES cryocooler hardware is. SMES cryocoolers are assumed
  to last 10 yr (no replacement mass; flight cryocooler heritage ~10 yr) and SMES has no wear-out.

SMES variants (DE, objective = mass alone, both quench-detection options, best feasible kept):
  welded     model.py as is (IIW FAT90 welds)
  ring_rt    L01 weld-free forged ring, room-temperature S-N (no cryo credit), joint mass included
  ring_cryo  L01, S-N scaled by the 316LN 4 K / 293 K UTS ratio                                   [ASSUMED credit]
  cfrp       case (tension half of the structure) in UD CFRP, 1550 kg/m3, sigma <= 400 MPa (0.3 % strain cap x 135 GPa,
             L10), stress from the steel-calibrated fit; compression half (nose / bucking cylinder) a forged 316LN ring
             under ring_rt base-metal fatigue, no weld                                             [ASSUMED credit]

Monte Carlo (N_MC draws): supercap bands from L07 sweep.draw (k, N_full, voltage laws, v_min, thermal kg/kW). Shared
constants are drawn once per draw and applied to both: SPACE_POWER_KG_PER_KW 10-25, PCS_KW_PER_KG 3-8. SMES-only:
SPACE_STATIC 0.15-0.40, SPACE_CRYOSTAT_KG_PER_M2 10-25, SPACE_CRYO_KG_PER_W20 15-40 (all ASSUMED bands, uniform).
SMES designs are fixed at their central optimum (not re-optimised per draw), which is conservative for SMES.

  .venv/bin/python integrated/levers/L11_combined_orbital/combined.py opt   -> smes.json   (DE, ~parallel)
  .venv/bin/python integrated/levers/L11_combined_orbital/combined.py mc    -> results.json, table on stdout
"""
from dataclasses import replace
from smes.integrated.parameters import DEFAULTS
from smes.integrated.levers.paths import evidence_dir, output_path
import copy
import json
import math
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

HERE = evidence_dir("L11_combined_orbital")
from smes.integrated import model as M            # noqa: E402
from smes.integrated.levers.L01_weldfree import weldfree as WF         # noqa: E402
from smes.integrated.levers.L07_cyclelife import competitors as C       # noqa: E402

warnings.filterwarnings("ignore")
APP = "orbital_dc"
A = M.APPS[APP]
N_LIFE = A["cycles_per_yr"] * A["years"]
RHO_CFRP, SIG_CFRP = 1550.0, 400.0
N_MC = 400


def evaluate(x, arch, *, settings=DEFAULTS, kf=WF.KF, joint=None):
    if arch == "welded":
        return M.evaluate(x, APP, settings=settings)
    if arch in ("ring_rt", "ring_cryo"):
        return WF.evaluate(x, APP, arch, settings=settings, kf=kf, joint=joint)
    # cfrp
    r = M.evaluate(x, APP, settings=settings)
    con = dict(r["constraints"]); con.pop("weld_fatigue")
    con["case_static"] = 1 - r["case_sigma_MPa"] / SIG_CFRP
    con["base_fatigue_compression_half"] = WF.base_sf(r["case_sigma_MPa"], A["s_min"], N_LIFE, cryo=False, kf=kf) - 1
    half = r["struct_t"] / 2
    struct = half * RHO_CFRP / M.RHO_SS + half
    out = dict(r, constraints=con, struct_t=struct, mass_t=r["mass_t"] - r["struct_t"] + struct)
    out["feasible"] = all(v >= 0 for v in con.values())
    return out


def f(v, arch, detect, settings=DEFAULTS, kf=WF.KF, joint=None):
    x = {nm: val for (nm, _, _), val in zip(WF.VARS, v)}; x["detect"] = detect
    try:
        r = evaluate(x, arch, settings=settings, kf=kf, joint=joint)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 1e9
    o = r["mass_t"]
    if not math.isfinite(o):
        return 1e9
    viol = sum(max(0.0, -c) for c in r["constraints"].values())
    return o * (1 + 20 * viol) + 10 * viol


def run(job, *, settings=DEFAULTS, kf=WF.KF, joint=None):
    arch, detect = job
    res = differential_evolution(f, WF.BOUNDS, args=(arch, detect, settings, kf, joint), seed=1, maxiter=150, popsize=20, tol=1e-7, polish=False)
    x = {nm: float(val) for (nm, _, _), val in zip(WF.VARS, res.x)}; x["detect"] = detect
    r = evaluate(x, arch, settings=settings, kf=kf, joint=joint)
    con = {k: float(v) for k, v in r["constraints"].items()}
    return f"{arch}/{detect}", dict(x=x, feasible=bool(r["feasible"]), mass_t=float(r["mass_t"]), struct_t=float(r["struct_t"]),
                                    wallplug_kW=float(r["wallplug_kW"]), case_sigma_MPa=float(r["case_sigma_MPa"]),
                                    B_peak_T=float(r["B_peak_T"]), binding=min(con, key=con.get), constraints=con)


def supercap_best(sc=None, therm=None, *, settings=DEFAULTS, x_grid=C.X_GRID, v_grid=C.V_GRID):
    """L07 engine, life_mass goal, with the heat-transport loop charged in orbit."""
    sc = sc or C.SC; th = therm or C.THERM
    best = None
    for X in x_grid:
        for v in v_grid:
            d = C.supercap(A, X, v, sc, therm=th)
            if not d["ok"]:
                continue
            s = C.system(d, A, therm=th, settings=settings)
            loop = th["kg_per_kW"] * s["loss_kW"] / 1e3
            s = dict(s, mass_t=s["mass_t"] + loop, m_life_t=s["m_life_t"] + loop, loop_t=loop)
            if best is None or s["m_life_t"] < best["m_life_t"]:
                best = s
    return best


def smes_mass(arch, x, *, settings=DEFAULTS, kf=WF.KF, joint=None):
    r = evaluate(x, arch, settings=settings, kf=kf, joint=joint)
    return r["mass_t"], r["feasible"]


CONST = ("SPACE_POWER_KG_PER_KW", "PCS_KW_PER_KG", "SPACE_STATIC", "SPACE_CRYOSTAT_KG_PER_M2", "SPACE_CRYO_KG_PER_W20")


def mc(smes):
    from smes.integrated.levers.L07_cyclelife import sweep as SW
    rng = np.random.default_rng(1)
    x_grid = np.geomspace(1.0, 1e3, 160)
    rows = []
    for i in range(N_MC):
        sc, _, _, therm, _ = SW.draw(rng)
        settings = replace(DEFAULTS, SPACE_POWER_KG_PER_KW=rng.uniform(10, 25), PCS_KW_PER_KG=rng.uniform(3, 8),
                           SPACE_STATIC=rng.uniform(0.15, 0.40), SPACE_CRYOSTAT_KG_PER_M2=rng.uniform(10, 25),
                           SPACE_CRYO_KG_PER_W20=rng.uniform(15, 40))
        b = supercap_best(sc, therm, settings=settings, x_grid=x_grid,
                          v_grid=np.linspace(sc["v_min"], 1.0, 11))
        row = dict(sc_t=b["m_life_t"], k=sc["k"], v=b["v"], X=b["X"], n_rep=b["n_rep"],
                   **{c: getattr(settings, c) for c in CONST})
        for arch, rec in smes.items():
            row[arch] = smes_mass(arch, rec["x"], settings=settings)[0]
        rows.append(row)
    return rows


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "mc"
    if mode == "opt":
        jobs = [(a, d) for a in ("welded", "ring_rt", "ring_cryo", "cfrp") for d in ("cowound", "plain")]
        with Pool(8) as p:
            res = dict(p.map(run, jobs))
        for k, v in res.items():
            print(f"{k:20s} mass {v['mass_t']:6.1f} t  feas {v['feasible']}  sigma {v['case_sigma_MPa']:5.0f}  "
                  f"Bpk {v['B_peak_T']:.1f}  binding {v['binding']}", flush=True)
        (output_path(Path(HERE / "smes_all.json").name)).write_text(json.dumps(res, indent=1))
        best = {}
        for a in ("welded", "ring_rt", "ring_cryo", "cfrp"):
            c = [res[f"{a}/{d}"] for d in ("cowound", "plain") if res[f"{a}/{d}"]["feasible"]]
            best[a] = min(c, key=lambda r: r["mass_t"]) if c else None
        (output_path(Path(HERE / "smes.json").name)).write_text(json.dumps(best, indent=1))
        sys.exit()

    smes = {a: r for a, r in json.loads((HERE / "smes.json").read_text()).items() if r}
    # central supercap: L07 as published (no loop) and with the loop correction
    l07 = C.best("supercap", A, "life_mass")
    cen = supercap_best()
    print(f"supercap central: L07 engine as published {l07['m_life_t']:.1f} t; + heat-transport loop {cen['m_life_t']:.1f} t "
          f"(X {cen['X']:.2f}, v {cen['v']:.2f}, {cen['n_rep']} replacements, loss {cen['loss_kW']:.1f} kW, "
          f"{40e3 / (cen['mass_t'] * 1e3):.2f} kJ/kg installed)")
    rows = mc(smes)
    out = {"supercap_central": {k: v for k, v in cen.items() if isinstance(v, (int, float, bool))},
           "supercap_l07_as_published_t": l07["m_life_t"], "smes": smes, "mc": {}, "N_MC": N_MC}
    sc = np.array([r["sc_t"] for r in rows]); ks = np.array([r["k"] for r in rows])
    print(f"\n{'variant':10s} {'SMES t':>7s} {'kJ/kg':>6s} {'SC/SMES central':>16s} {'ratio p10/p50/p90':>20s}")
    for arch, rec in smes.items():
        m = np.array([r[arch] for r in rows]); ratio = sc / m
        rc = cen["m_life_t"] / rec["mass_t"]
        out["mc"][arch] = dict(central_ratio=rc,
                               ratio_p10_p50_p90=np.percentile(ratio, [10, 50, 90]).tolist(),
                               smes_t_p10_p50_p90=np.percentile(m, [10, 50, 90]).tolist(),
                               corr_k_logratio=float(np.corrcoef(ks, np.log(ratio))[0, 1]),
                               wins=bool(rc > 1 and (ratio > 1).mean() >= 0.5))
        o = out["mc"][arch]
        print(f"{arch:10s} {rec['mass_t']:7.1f} {40e3 / (rec['mass_t'] * 1e3):6.2f} {rc:16.2f} "
              + "/".join(f"{v:.2f}" for v in o["ratio_p10_p50_p90"]).rjust(20) + f"   corr(k) {o['corr_k_logratio']:+.2f}")
    print(f"supercap lifetime mass p10/50/90: " + "/".join(f"{v:.1f}" for v in np.percentile(sc, [10, 50, 90])) + " t")
    # supercap k sensitivity at central other values
    out["supercap_vs_k"] = {}
    for k in (1.0, 1.25, 1.5, 1.75, 2.0):
        b = supercap_best(dict(C.SC, k=k)); out["supercap_vs_k"][k] = b["m_life_t"]
    print("supercap lifetime mass vs k: " + ", ".join(f"k={k}: {v:.1f} t" for k, v in out["supercap_vs_k"].items()))
    out["mc_rows"] = rows
    (output_path(Path(HERE / "results.json").name)).write_text(json.dumps(out, indent=1, default=float))
