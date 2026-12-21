"""Lever L07: crossover cycle rate and uncertainty.

1. Cycle-rate sweep: best competitor (min over supercap / LTO / LFP, each optimally oversized) vs SMES re-optimised
   at the same cycles/yr (smes_sweep.json). Figure of merit per app: ai_smoothing TCO; navy_pulse installed mass
   (life >= 5 yr); orbital_dc lifetime launched mass (and TCO incl. launch).
2. Monte Carlo at the nominal duty over the competitor uncertainties (SMES held at its model value).
  .venv/bin/python integrated/levers/L07_cyclelife/sweep.py  -> sweep.json, sweep.png
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = evidence_dir("L07_cyclelife")
from smes.integrated.levers.L07_cyclelife import competitors as C  # noqa: E402

M = C.M
SM = json.loads((HERE / "smes_sweep.json").read_text())
METRIC = {"ai_smoothing": ("tco", "tco_musd"), "navy_pulse": ("mass", "mass_t"), "orbital_dc": ("life_mass", "m_life_t")}


BASE = json.loads((PROJECT_ROOT / "studies/magnet/evidence/optimize.json").read_text())
DET = {"ai_smoothing": "cowound", "navy_pulse": "cowound", "orbital_dc": "plain"}


def smes_at(app, c, launch=C.LAUNCH_USD_KG):
    """Best feasible SMES at c cycles/yr: the re-optimised design, or the optimize.json baseline re-evaluated at c."""
    key = "tco_musd" if app == "ai_smoothing" else "mass_t"
    cands = []
    if f"{app}/{c:.0e}" in SM and SM[f"{app}/{c:.0e}"]["feasible"]:
        cands.append(SM[f"{app}/{c:.0e}"])
    rb = M.evaluate(BASE[f"{app}/{DET[app]}"]["x"], dict(M.APPS[app], cycles_per_yr=c))
    if rb["feasible"]:
        cands.append(rb)
    if not cands:
        cands = [SM[f"{app}/{c:.0e}"]]
    r = min(cands, key=lambda r: r[key])
    tco = r["tco_musd"] + (launch * r["mass_t"] * 1e3 / 1e6 if M.APPS[app].get("space") else 0.0)
    return dict(tco_musd=tco, mass_t=r["mass_t"], m_life_t=r["mass_t"], feasible=bool(r["feasible"]))


def best_all(A, goal, **kw):
    out = {t: C.best(t, A, goal, **kw) for t in ("supercap", "LTO", "LFP")}
    key = METRIC[A["name"]][1]
    ok = {t: b for t, b in out.items() if b}
    t = min(ok, key=lambda t: ok[t][key])
    return t, ok[t], out


def sweep():
    res = {}
    for app, (goal, key) in METRIC.items():
        grid = sorted({1e3} | {v["cycles_per_yr"] for v in SM.values() if v["app"] == app} | {M.APPS[app]["cycles_per_yr"]})
        rows = []
        for c in grid:
            A = dict(M.APPS[app], cycles_per_yr=c, name=app)
            t, b, allb = best_all(A, goal)
            s = smes_at(app, c)
            row = dict(cycles=c, smes=s[key], smes_feasible=s["feasible"], best_tech=t, best=b[key],
                       **{f"{tt}_{key}": (bb[key] if bb else None) for tt, bb in allb.items()})
            if app == "orbital_dc":
                row.update(smes_tco=s["tco_musd"], best_tco=min(bb["tco_musd"] for bb in allb.values() if bb))
            rows.append(row)
            print(f"{app:13s} {c:8.0e}  SMES {s[key]:8.2f}  best {t:8s} {b[key]:9.2f}  ratio comp/SMES {b[key] / s[key]:5.2f}")
        # crossover: first cycle rate above which SMES stays ahead (log-interpolated)
        r = np.array([row["best"] / row["smes"] for row in rows]); lc = np.log10(grid)
        xo = None
        for i in range(len(r) - 1):
            if r[i] < 1 <= r[i + 1] and all(r[i + 1:] >= 1):
                xo = 10 ** (lc[i] + (1 - r[i]) / (r[i + 1] - r[i]) * (lc[i + 1] - lc[i]))
        if r[0] >= 1 and all(r >= 1):
            xo = grid[0]
        res[app] = dict(rows=rows, crossover_cycles_per_yr=xo)
        print(f"  -> crossover (SMES wins above): {xo if xo is None else f'{xo:.2e}'}/yr")
    return res


def draw(rng):
    sc, lto, lfp = copy.deepcopy(C.SC), copy.deepcopy(C.LTO), copy.deepcopy(C.LFP)
    sc.update(k=rng.uniform(1, 2), N_full=rng.uniform(0.7e6, 1.5e6), p_cyc=rng.uniform(8, 16), p_cal=rng.uniform(6, 12),
              v_min=rng.uniform(0.70, 0.85), usd_kwh=rng.triangular(7e3, 12e3, 25e3))
    lto.update(N_full=rng.uniform(2e4, 4e4), k=rng.uniform(1.0, 1.5), usd_kwh=rng.uniform(400, 1000))
    lfp.update(N_full=rng.uniform(2e3, 8e3), k=rng.uniform(1.0, 1.5), usd_kwh=rng.uniform(200, 500))
    therm = dict(kg_per_kW=rng.uniform(3, 10), usd_per_kW=rng.uniform(500, 2000), T_amb=25.0)
    launch = math.exp(rng.uniform(math.log(200), math.log(6000)))
    return sc, lto, lfp, therm, launch


def monte_carlo(n=300, seed=1):
    rng = np.random.default_rng(seed)
    x_grid = np.geomspace(1.0, 1e4, 120)
    out = {app: [] for app in METRIC}
    for _ in range(n):
        sc, lto, lfp, therm, launch = draw(rng)
        v_grid = np.linspace(sc["v_min"], 1.0, 9)
        for app, (goal, key) in METRIC.items():
            A = dict(M.APPS[app], name=app)
            t, b, _ = best_all(A, goal, launch=launch, sc=sc, lto=lto, lfp=lfp, therm=therm, x_grid=x_grid, v_grid=v_grid)
            s = smes_at(app, A["cycles_per_yr"], launch)
            out[app].append(dict(ratio=b[key] / s[key], tech=t, k=sc["k"], tco_ratio=b["tco_musd"] / s["tco_musd"]))
    summ = {}
    for app, rows in out.items():
        r = np.array([x["ratio"] for x in rows]); tr = np.array([x["tco_ratio"] for x in rows])
        ks = np.array([x["k"] for x in rows])
        rho = float(np.corrcoef(ks, np.log(r))[0, 1])
        summ[app] = dict(P_smes_wins=float((r > 1).mean()), ratio_p10_p50_p90=np.percentile(r, [10, 50, 90]).tolist(),
                         P_smes_wins_tco=float((tr > 1).mean()), corr_k_logratio=rho,
                         tech_share={t: sum(x["tech"] == t for x in rows) / len(rows) for t in ("supercap", "LTO", "LFP")})
        print(f"MC {app:13s} P(SMES wins {METRIC[app][1]}) {summ[app]['P_smes_wins']:.2f}  comp/SMES p10/50/90 "
              + "/".join(f"{v:.2f}" for v in summ[app]["ratio_p10_p50_p90"])
              + f"  P(SMES wins TCO) {summ[app]['P_smes_wins_tco']:.2f}  corr(k) {rho:+.2f}  {summ[app]['tech_share']}")
    return summ


def plot(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    lab = {"tco_musd": "TCO (M$, undiscounted)", "mass_t": "installed mass (t)", "m_life_t": "lifetime launched mass (t)"}
    for a, (app, (goal, key)) in zip(ax, METRIC.items()):
        rows = res[app]["rows"]; c = [r["cycles"] for r in rows]
        a.loglog(c, [r["smes"] for r in rows], "k-o", lw=2, label="SMES (re-optimised)")
        for t, st in (("supercap", "C0-s"), ("LTO", "C1-^"), ("LFP", "C2-v")):
            a.loglog(c, [r[f"{t}_{key}"] for r in rows], st, label=t)
        a.axvline(M.APPS[app]["cycles_per_yr"], color="grey", ls=":", label="spec duty")
        a.set_title(app); a.set_xlabel("cycles / yr"); a.set_ylabel(lab[key]); a.grid(alpha=0.3, which="both")
    ax[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(output_path(Path(HERE / "sweep.png").name), dpi=120)


if __name__ == "__main__":
    res = sweep()
    plot(res)
    res["monte_carlo"] = monte_carlo()
    (output_path(Path(HERE / "sweep.json").name)).write_text(json.dumps(res, indent=1, default=float))
