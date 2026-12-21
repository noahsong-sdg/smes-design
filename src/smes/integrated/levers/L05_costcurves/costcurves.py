"""Lever 5: projected cost curves. ai_smoothing (40 MJ usable, 20 MW, 5e6 full swings/yr, 20 yr) under 2026/2030/2035
price scenarios; SMES re-optimised per scenario on the integrated model (read-only import, constants monkeypatched);
competitors (supercap, LFP ESS, LTO power battery) sized for least 20-yr TCO including replacements priced in the
replacement year. Finds the tape price at which SMES ties the best competitor.

  .venv/bin/python integrated/levers/L05_costcurves/costcurves.py  -> costcurves.json
Every constant: SOURCES.md key in brackets, or ASSUMED.
"""
from smes.paths import PROJECT_ROOT
from dataclasses import replace
from smes.integrated.parameters import DEFAULTS
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

HERE = evidence_dir("L05_costcurves")
from smes.integrated import model as M                                  # noqa: E402
from smes.engineering import aging                                       # noqa: E402

APP = M.APPS["ai_smoothing"]
YEARS, CYC = APP["years"], APP["cycles_per_yr"]
E_KWH = APP["E_usable_MJ"] / 3.6                   # 11.1 kWh usable per swing
P_KW = APP["P_MW"] * 1e3
THRU = E_KWH * CYC                                 # 5.56e7 kWh/yr through the store
ELEC = APP["elec_usd_kwh"]
PCS_LOSS = 0.03        # ASSUMED: 2 conversions x ~98.5 % (SiC), applied to every technology incl. SMES (model omits it)

# ---------------------------------------------------------------- price curves: value(year) = v2026 * f(year)
# scenario keys: "lo" = cheap (good for that technology), "mid", "hi" = expensive
TAPE0 = dict(lo=10.0, mid=18.0, hi=30.0)           # $/m, 4 mm [T1-T4]; model baseline 24
TAPE_LR = dict(lo=0.25, mid=0.19, hi=0.12)         # per doubling of cumulative output [T5]; mid = "halves per 10x"
TAPE_TD = dict(lo=1.7, mid=2.6, hi=5.0)            # yr per doubling of cumulative output = 50/30/15 %/yr growth [T6]
CRYO0 = dict(lo=2000.0, mid=3000.0, hi=4000.0)     # installed $/W at 25 W, 20 K [C1]; model 3000
CRYO_DECL = dict(lo=0.03, mid=0.015, hi=0.0)       # ASSUMED %/yr (mature GM product, no learning data)
CRYO_EFF_GAIN = dict(lo=0.02, mid=0.01, hi=0.0)    # ASSUMED %Carnot gain /yr [C2: flat historically]
PCS0 = dict(lo=120.0, mid=250.0, hi=350.0)         # $/kW, MW SiC AFE + DC-DC [P1-P3]; model 250
PCS_DECL = dict(lo=0.06, mid=0.03, hi=0.01)        # %/yr [P2: SiC substrate -25..30 % in 2024]
LI_PCS_FRAC = 0.7                                  # ASSUMED: battery needs AFE only, no 2:1 DC-DC stage
SC0 = dict(lo=8000.0, mid=15000.0, hi=27000.0)     # $/kWh installed storage block + BOP [S1, S2]
SC_LR, SC_TD = dict(lo=0.15, mid=0.10, hi=0.05), dict(lo=3.0, mid=4.0, hi=6.0)   # [S3]
SC_NFULL = dict(lo=1.5e6, mid=1.0e6, hi=0.5e6)     # full-depth cycles [S1, S4]
SC_K = dict(lo=2.0, mid=1.5, hi=1.0)               # N = N_full D^-k (aging.py; unmeasured at shallow depth)
LFP0 = dict(lo=110.0, mid=180.0, hi=260.0)         # $/kWh installed energy part, 2026 [B1, B2]
LTO0 = dict(lo=400.0, mid=650.0, hi=1000.0)        # $/kWh installed [B3: ~3x LFP]
LI_DECL = dict(lo=0.08, mid=0.05, hi=0.02)         # %/yr [B4: NREL 2023 2030 band; BNEF -8 % 2024->25]
LFP = dict(Nfull=dict(lo=10000, mid=6000, hi=4000), C=1.0, cal=dict(lo=20, mid=15, hi=12), loss=0.04)   # [B5]
LTO = dict(Nfull=dict(lo=30000, mid=20000, hi=15000), C=10.0, cal=dict(lo=25, mid=20, hi=15), loss=0.03)  # [B3]
LI_K = dict(lo=1.3, mid=1.13, hi=1.0)              # EFC = N_full D^(1-k); k=1.13 from 0.5 % DoD micro-cycles [B6]
IC77_KA = 0.20                                     # 4 mm tape Ic at 77 K self-field, kA [T7]: 0.15-0.28 seen
SC_LOSS = 0.03                                     # ASSUMED: ESR loss over a 2 s swing (DOE TSA: 85-98 % RTE)


def tape_price(y, s):
    return TAPE0[s] * (1 - TAPE_LR[s]) ** ((y - 2026) / TAPE_TD[s])


def decl(v0, r, y):
    return v0 * (1 - r) ** (y - 2026)


def lr_price(v0, lr, td, y):
    return v0 * (1 - lr) ** ((y - 2026) / td)


# ---------------------------------------------------------------- SMES on the integrated model
VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
        ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60)]
_orig_wpw = M.cryo_wpw
BASE = dict(TAPE_USD_PER_M=M.TAPE_USD_PER_M, CRYO_USD_PER_W_25=M.CRYO_USD_PER_W_25, PCS_USD_PER_KW=M.PCS_USD_PER_KW,
            CONTINGENCY=M.CONTINGENCY, BOP=M.BOP)


def smes_settings(tape, cryo_w, pcs, contingency=None, bop=None):
    return replace(DEFAULTS, TAPE_USD_PER_M=tape, CRYO_USD_PER_W_25=cryo_w,
                   PCS_USD_PER_KW=pcs,
                   CONTINGENCY=BASE["CONTINGENCY"] if contingency is None else contingency,
                   BOP=BASE["BOP"] if bop is None else bop)


def evaluate_smes(x, settings, eff_mult=1.0):
    return M.evaluate(x, "ai_smoothing", settings=settings,
                      cryo_efficiency=lambda heat, temp: _orig_wpw(heat, temp) / eff_mult)


def _f(v, settings, eff_mult):
    x = {n: val for (n, _, _), val in zip(VARS, v)}; x["detect"] = "cowound"
    try:
        r = evaluate_smes(x, settings, eff_mult)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 1e9
    viol = sum(max(0.0, -c) for c in r["constraints"].values())
    return r["tco_musd"] * (1 + 20 * viol) + 10 * viol


X0 = json.loads((PROJECT_ROOT / "studies/magnet/evidence/optimize.json").read_text())["ai_smoothing/cowound"]["x"]
V0 = [X0[n] for n, _, _ in VARS]


def smes_tco(settings, eff_mult=1.0):
    """Re-optimise (DE, seeded with the baseline optimum). Returns model TCO + converter-loss line, and the design."""
    res = differential_evolution(_f, [(lo, hi) for _, lo, hi in VARS], args=(settings, eff_mult), seed=1, maxiter=30, popsize=8, tol=1e-6,
                                 polish=False, x0=V0)
    x = {n: float(val) for (n, _, _), val in zip(VARS, res.x)}; x["detect"] = "cowound"
    r = evaluate_smes(x, settings, eff_mult)
    loss = YEARS * THRU * PCS_LOSS * ELEC / 1e6
    return dict(tco=r["tco_musd"] + loss, model_tco=r["tco_musd"], feasible=r["feasible"], tape_km=r["tape_km"],
                B_peak=r["B_peak_T"], tape_share=r["cost_musd"]["tape"] * (1 + settings.CONTINGENCY) * (1 + settings.BOP) / r["tco_musd"])


def smes_case(y, s):
    pcs_s = s
    kw = dict(lo=dict(contingency=0.15, bop=0.12), mid={}, hi=dict(bop=0.35))[s]   # FOAK vs NOAK [audit bands 12-35 %]
    settings = smes_settings(tape_price(y, s), decl(CRYO0[s], CRYO_DECL[s], y),
                             decl(PCS0[pcs_s], PCS_DECL[pcs_s], y), **kw)
    return smes_tco(settings, (1 + CRYO_EFF_GAIN[s]) ** (y - 2026))


# ---------------------------------------------------------------- competitors
def pcs_installed(y, s, frac=1.0):
    return frac * decl(PCS0[s], PCS_DECL[s], y) * P_KW * 1.2          # x1.2 install/BOP (same as SMES BOP)


def replace_cost(price_fn, life, y0):
    """Sum of energy-part replacement prices at the projected price in each replacement year (undiscounted)."""
    t, c = life, 0.0
    while t < YEARS - 1e-9:
        c += price_fn(y0 + t); t += life
    return c


def supercap(y, s):
    best = None
    pfn = lambda yy: lr_price(SC0[s], SC_LR[s], SC_TD[s], yy)
    for D in np.geomspace(1.0, 0.02, 60):
        E_inst = E_KWH / (0.75 * D)
        L = aging.life_yr(CYC, D, T_C=35, V_cell=2.5, k=SC_K[s], N_full=SC_NFULL[s])
        cap_e = pfn(y) * E_inst
        cap = cap_e + pcs_installed(y, s)
        repl = replace_cost(pfn, L, y) * E_inst
        tco = cap + repl + YEARS * (0.01 * cap + THRU * (PCS_LOSS + SC_LOSS) * ELEC)
        if best is None or tco < best[0]:
            best = (tco, dict(D=D, E_inst_kWh=E_inst, life_yr=L, capex=cap / 1e6, repl=repl / 1e6))
    return best[0] / 1e6, best[1]


def battery(y, s, chem):
    p = LFP if chem == "LFP" else LTO
    p0 = (LFP0 if chem == "LFP" else LTO0)[s]
    pfn = lambda yy: decl(p0, LI_DECL[s], yy)
    best = None
    for E_inst in np.geomspace(P_KW / p["C"], 5e5, 80):
        D = E_KWH / E_inst
        efc = p["Nfull"][s] * D ** (1 - LI_K[s])
        L = min(p["cal"][s], efc * E_inst / THRU)
        cap_e = pfn(y) * E_inst
        cap = cap_e + pcs_installed(y, s, LI_PCS_FRAC)
        repl = replace_cost(pfn, L, y) * E_inst
        tco = cap + repl + YEARS * (0.025 * cap + THRU * (PCS_LOSS + p["loss"]) * ELEC)
        if best is None or tco < best[0]:
            best = (tco, dict(E_inst_MWh=E_inst / 1e3, D=D, life_yr=L, capex=cap / 1e6, repl=repl / 1e6))
    return best[0] / 1e6, best[1]


COMP = {"supercap": supercap, "LFP": lambda y, s: battery(y, s, "LFP"), "LTO": lambda y, s: battery(y, s, "LTO")}


TAPE_GRID = (0.0, 3.0, 6.0, 10.0, 15.0, 22.0, 30.0)


def smes_vs_tape(y):
    """SMES TCO (re-optimised) vs tape $/m, other SMES inputs at the year's central values."""
    out = []
    for p in TAPE_GRID:
        settings = smes_settings(p, decl(CRYO0["mid"], CRYO_DECL["mid"], y), decl(PCS0["mid"], PCS_DECL["mid"], y))
        out.append(smes_tco(settings, (1 + CRYO_EFF_GAIN["mid"]) ** (y - 2026))["tco"])
    return out


def crossover(curve, comp_tco):
    """Tape $/m where the SMES curve meets comp_tco (linear interpolation). None if SMES loses even at $0/m."""
    if curve[0] > comp_tco:
        return None
    if curve[-1] < comp_tco:
        return TAPE_GRID[-1]
    return float(np.interp(comp_tco, curve, TAPE_GRID))


if __name__ == "__main__":
    out = {"tape_usd_per_m": {}, "smes": {}, "comp": {}, "crossover": {}}
    for y in (2026, 2030, 2035):
        out["tape_usd_per_m"][y] = {s: tape_price(y, s) for s in ("lo", "mid", "hi")}
        out["smes"][y] = {s: smes_case(y, s) for s in ("lo", "mid", "hi")}
        out["comp"][y] = {c: {s: dict(zip(("tco", "detail"), f(y, s))) for s in ("lo", "mid", "hi")} for c, f in COMP.items()}
        curve = smes_vs_tape(y)
        out.setdefault("smes_vs_tape", {})[y] = dict(zip(TAPE_GRID, curve))
        for band in ("lo", "mid", "hi"):
            best_c = min(COMP, key=lambda c: out["comp"][y][c][band]["tco"])
            bt = out["comp"][y][best_c][band]["tco"]
            out["crossover"].setdefault(y, {})[band] = dict(best=best_c, best_tco=bt, tape_usd_per_m=crossover(curve, bt),
                                                           smes_tco_at_free_tape=curve[0])
        sm = out["smes"][y]
        print(f"\n== {y}  tape $/m lo/mid/hi " + " / ".join(f"{out['tape_usd_per_m'][y][s]:.1f}" for s in ("lo", "mid", "hi")))
        print("  SMES vs tape $/m (central other inputs): " + ", ".join(f"{p:g}:{v:.1f}" for p, v in zip(TAPE_GRID, curve)))
        print("  SMES     " + " / ".join(f"{sm[s]['tco']:.1f}" for s in ("lo", "mid", "hi"))
              + f"   (model-only mid {sm['mid']['model_tco']:.1f}, tape share {sm['mid']['tape_share']:.0%}, feas {sm['mid']['feasible']})")
        for c in COMP:
            r = out["comp"][y][c]
            print(f"  {c:8s} " + " / ".join(f"{r[s]['tco']:.1f}" for s in ("lo", "mid", "hi")) + "   mid: "
                  + ", ".join(f"{k}={v:.3g}" for k, v in r["mid"]["detail"].items()))
        for band, cx in out["crossover"][y].items():
            print(f"  crossover vs best ({band} band: {cx['best']} {cx['best_tco']:.1f}): tape "
                  + (f"${cx['tape_usd_per_m']:.2f}/m (${cx['tape_usd_per_m'] / IC77_KA:.0f}/kA·m at 77 K sf)" if cx["tape_usd_per_m"] is not None else f"none (SMES {cx['smes_tco_at_free_tape']:.1f} at $0)"))
    (output_path(Path(HERE / "costcurves.json").name)).write_text(json.dumps(out, indent=1, default=float))
