"""Narrow the estimates: Monte Carlo over every uncertain price/life input, for the two SMES niches.

Each input is drawn from a triangular (low, mode, high) distribution with the band stated below.
Competitors use compare.tco(); the SMES uses the power-optimized coil from power_design.design()
(20 kA, 3 T, 40-filament striated tape), so the SMES now carries its AC loss.
Shallow cycling: the AI-smoothing swings are partial, so competitor cycle life gets a 1-4x multiplier.
Outputs P10/P50/P90 20-yr cost and the probability that each technology is cheapest, plus a
tornado (rank correlation) of what drives the SMES-vs-best-alternative gap.
Writes out/uncertainty.json, out/uncertainty.png.
"""
import contextlib
import io
import json
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr

with contextlib.redirect_stdout(io.StringIO()):
    import compare
    import power_design as pdz
import aging

OUT = Path(__file__).with_name("out")
import sys
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)

LP = json.loads((OUT / "load_profile.json").read_text())   # domain 4: real AI-training trace + controller
SC_LIFE_K = sorted((float(k.split("=")[1]), v) for k, v in LP["supercap_life_multiplier_vs_sine"].items())
E_TRACE_S = LP["smes"]["energy_used_MJ"] / 20.0 / 0.75 * 0.75  # seconds of full power actually needed (20 MJ / 20 MW)
REL = json.loads((OUT / "reliability.json").read_text())   # domain 5a
import os
YEAR = int(os.environ.get("BUILD_YEAR", "2026"))           # domain 5b: learning curves
BANDS = {  # name: (low, mode, high)
    "supercap_usd_per_kWh": (7_000, 12_000, 25_000),   # TSE ~10k system; 10-30k quoted; retail modules 50k+
    "supercap_Nfull_Mcyc": (0.5, 1.0, 1.5),   # rated full-depth cycle life
    "supercap_k_depth": (1.0, 1.5, 2.0),      # cycle-life depth exponent N = N_full * D^-k (aging.py)
    "supercap_T_C": (25, 35, 45),             # cell temperature in the cabinet
    "supercap_V_cell": (2.3, 2.5, 2.7),       # operating cell voltage (derating)
    "flywheel_usd_per_kWh": (3_000, 6_000, 10_000),
    "flywheel_standby_pct_h": (1, 3, 5),
    "shallow_cycle_life_mult": (1, 2, 4),     # flywheel/Li-ion only now
    "pcs_usd_per_kW": (150, 250, 350),
    "tape_usd_per_m": (15, 22, 30),            # 2025-26 street price for mass-produced PLD REBCO
    "hyst_field_mult": (0.7, 1.0, 1.4),       # winding-averaged field swing (Brandt hysteresis, validated V6)
    "tau_coupling_ms": (0.3, 3.0, 30.0),      # striated-cable coupling time constant (literature 0.1-10s of ms)
    "cryo_usd_per_W": (1_500, 3_000, 5_000),
    "cryo_W_per_W": (25, 40, 60),
    "smes_structure_mult": (0.7, 1, 1.5),
    "smes_downtime_h_yr": tuple(REL["smes_downtime_h_yr"]),
    "supercap_downtime_h_yr": tuple(REL["supercap_downtime_h_yr"]),
    "downtime_usd_per_h": tuple(REL["downtime_cost_usd_per_h"]),
    "tape_learning_rate": (0.12, 0.18, 0.25),  # price drop per doubling of cumulative REBCO output
    "tape_doubling_yr": (1.5, 2.5, 4.0),       # fusion-driven capacity growth
    "sc_learning_rate": (0.05, 0.10, 0.15),
    "sc_doubling_yr": (3.0, 4.0, 6.0),
    "trace_ac_mult": (0.5, 1.0, 3.0),          # x load_profile AC-loss multiplier (trace realism)
    "ic_derate": (0.75, 0.88, 0.95),          # strain/bending, Ic scatter, joints (audit #3)
    "lead_W_per_kA_60K": (38, 42, 50),        # optimum Cu lead to the intercept, per lead (audit #4)
    "smes_bop_frac": (0.12, 0.20, 0.35),      # building, install, commissioning (audit #5)
    "supercap_bop_frac": (0.08, 0.15, 0.25),  # containers, HVAC, fire suppression, install (audit #5)
}
APP_NAMES = ["AI training load smoothing", "Pulsed power (fusion/accelerator)"]
COMP = ["Supercapacitor", "Flywheel (steel, high speed)", "Li-ion LTO (high power)"]
base_tech = {k: dict(v) for k, v in compare.TECH.items()}


def draw():
    s = {k: random.triangular(lo, hi, mode) for k, (lo, mode, hi) in BANDS.items()}
    yrs = YEAR - 2026
    s["tape_usd_per_m"] *= (1 - s["tape_learning_rate"]) ** (yrs / s["tape_doubling_yr"])
    s["supercap_usd_per_kWh"] *= (1 - s["sc_learning_rate"]) ** (yrs / s["sc_doubling_yr"])
    return s


def smes_tco(app, s):
    pdz.TAPE_USD_PER_M, pdz.CRYO_USD_PER_W, pdz.CRYO_W_PER_W = s["tape_usd_per_m"], s["cryo_usd_per_W"], s["cryo_W_per_W"]
    pdz.HYST_MULT, pdz.TAU_COUPLING_S = s["hyst_field_mult"], s["tau_coupling_ms"] / 1e3
    pdz.AC_DUTY_MULT = LP["smes"]["ac_loss_multiplier_vs_sine"] * s["trace_ac_mult"]
    pdz.IC_DERATE, pdz.LEAD_W_PER_KA_60K, pdz.BOP_FRAC = s["ic_derate"], s["lead_W_per_kA_60K"], s["smes_bop_frac"]
    pdz.APP.update(P_MW=app["P_MW"], E_usable_MJ=app["P_MW"] * app["t_s"], cycles_per_yr=app["cycles_yr"])
    compare.econ.COSTS["pcs_usd_per_kW"] = s["pcs_usd_per_kW"]
    old = compare.econ.COSTS["structure_mass_factor"]
    compare.econ.COSTS["structure_mass_factor"] = old * s["smes_structure_mult"]
    try:
        I = max(20e3, 2 * app["P_MW"] * 1e6 / pdz.V_MAX)  # P at half current must meet the target
        r = pdz.design(I, 3.0, 40)
    finally:
        compare.econ.COSTS["structure_mass_factor"] = old
    return r["tco20_musd"] + 20 * s["smes_downtime_h_yr"] * s["downtime_usd_per_h"] / 1e6


def comp_tco(app, name, s):
    t = compare.TECH[name]
    t.update(base_tech[name])
    bop = 1 + s["supercap_bop_frac"] if name == "Supercapacitor" else 1.15
    t["c_kW"] = s["pcs_usd_per_kW"] * (base_tech[name]["c_kW"] / 250) * bop
    if name == "Supercapacitor":
        # physics-based aging; the designer picks the oversizing (swing depth D) that minimizes TCO
        t["c_kWh"] = s["supercap_usd_per_kWh"] * bop
        best = None
        for D in (1.0, 0.7, 0.5, 0.35, 0.25, 0.15, 0.1):
            t["dod"] = base_tech[name]["dod"] * D
            mult = float(np.interp(s["supercap_k_depth"], [k_ for k_, _ in SC_LIFE_K], [v for _, v in SC_LIFE_K])) \
                if app is compare.APPS["AI training load smoothing"] else 1.0   # real trace vs 0.5 Hz sine
            L = aging.life_yr(app["cycles_yr"], D, T_C=s["supercap_T_C"], V_cell=s["supercap_V_cell"],
                              k=s["supercap_k_depth"], N_full=s["supercap_Nfull_Mcyc"] * 1e6 * mult)
            t["cycles"], t["cal_years"] = app["cycles_yr"] * L, min(L, 20)
            v = compare.tco(app, name)["tco20_musd"]
            if best is None or v < best[0]:
                best = (v, D, L)
        SC_CHOICE.append(best[1:])
        return best[0] + 20 * s["supercap_downtime_h_yr"] * s["downtime_usd_per_h"] / 1e6
    if name.startswith("Flywheel"):
        t["c_kWh"], t["standby_frac_per_h"] = s["flywheel_usd_per_kWh"], s["flywheel_standby_pct_h"] / 100
    if app is compare.APPS["AI training load smoothing"] and name != "Supercapacitor":
        t["cycles"] *= s["shallow_cycle_life_mult"]
    return compare.tco(app, name)["tco20_musd"]


res = {}
SC_CHOICE = []
compare.APPS["AI training load smoothing"]["t_s"] = round(E_TRACE_S, 2)   # was 2.0 s (sized for the sine)
for a in APP_NAMES:
    app = compare.APPS[a]
    samples, rows = [], []
    for _ in range(N):
        s = draw()
        row = {"SMES (power design)": smes_tco(app, s), **{n: comp_tco(app, n, s) for n in COMP}}
        samples.append(s); rows.append(row)
    names = list(rows[0])
    arr = {n: np.array([r[n] for r in rows]) for n in names}
    winner = [min(r, key=r.get) for r in rows]
    best_alt = np.array([min(r[n] for n in COMP) for r in rows])
    gap = arr["SMES (power design)"] - best_alt
    drivers = {k: float(spearmanr([s[k] for s in samples], gap)[0]) for k in BANDS}
    res[a] = {"pct": {n: [float(np.percentile(arr[n], q)) for q in (10, 50, 90)] for n in names},
              "p_cheapest": {n: winner.count(n) / N for n in names},
              "gap_smes_minus_best_alt_p10_p50_p90": [float(np.percentile(gap, q)) for q in (10, 50, 90)],
              "supercap_chosen_depth_and_life_yr_median": [float(np.median([c[0] for c in SC_CHOICE[-N:]])), float(np.median([c[1] for c in SC_CHOICE[-N:]]))],
              "p_smes_cheapest_by_k": {f"k {lo:.2f}-{hi:.2f}": float(np.mean([w == "SMES (power design)" for w, s_ in zip(winner, samples) if lo <= s_["supercap_k_depth"] < hi]))
                                       for lo, hi in ((1.0, 1.33), (1.33, 1.67), (1.67, 2.01))},
              "drivers_spearman": dict(sorted(drivers.items(), key=lambda kv: -abs(kv[1])))}
for n in COMP:
    compare.TECH[n].update(base_tech[n])
if YEAR != 2026:
    (OUT / f"uncertainty_{YEAR}.json").write_text(json.dumps({"N": N, "results": res}, indent=2)); raise SystemExit
(OUT / "uncertainty.json").write_text(json.dumps({"bands": BANDS, "N": N, "results": res}, indent=2))

fig, axes = plt.subplots(2, 2, figsize=(12, 7))
for col, a in enumerate(APP_NAMES):
    r = res[a]
    ax = axes[0, col]
    names = list(r["pct"])
    for i, n in enumerate(names):
        lo, mid, hi = r["pct"][n]
        ax.plot([lo, hi], [i, i], color="#c0392b" if "SMES" in n else "#4a7bb7", lw=6, alpha=0.5)
        ax.plot(mid, i, "k|", ms=14)
        ax.text(hi, i, f"  P50 ${mid:.0f}M, cheapest {100*r['p_cheapest'][n]:.0f} %", va="center", fontsize=8)
    ax.set_yticks(range(len(names)), [n.replace(" (", "\n(") for n in names], fontsize=8)
    ax.set_xscale("log"); ax.set_title(f"{a}: 20-yr cost, P10-P90", fontsize=10)
    ax = axes[1, col]
    d = list(r["drivers_spearman"].items())[:7][::-1]
    ax.barh([k for k, _ in d], [v for _, v in d], color=["#c0392b" if v > 0 else "#2e8b57" for _, v in d])
    ax.set_title("drivers of (SMES - best alternative): + hurts SMES", fontsize=10); ax.tick_params(labelsize=8)
fig.tight_layout(); fig.savefig(OUT / "uncertainty.png", dpi=140); plt.close(fig)
print(json.dumps(res, indent=1))
