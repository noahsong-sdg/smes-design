"""SMES side of lever L07: re-optimise the integrated model at each cycle rate (model.py imported read-only).

For each app and cycles/yr in GRID, the app dict is copied with cycles_per_yr changed (E, P, years unchanged) and
differential evolution is re-run (small budget, seeded from the optimize.json baseline via x0).
Objective: TCO for ai_smoothing; mass (+2 t/m3 volume, as optimize.py) for navy_pulse / orbital_dc.
  .venv/bin/python integrated/levers/L07_cyclelife/smes_sweep.py  -> smes_sweep.json
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

HERE = evidence_dir("L07_cyclelife")
INTEG = PROJECT_ROOT / "studies/magnet/evidence"
from smes.integrated import model as M  # noqa: E402  (read-only import)

VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
        ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60)]
BOUNDS = [(lo, hi) for _, lo, hi in VARS]
CASES = {"ai_smoothing": "cowound", "navy_pulse": "cowound", "orbital_dc": "plain"}
GRID = [1e4, 1e5, 1e6, 5e6, 2e7, 1e8]


def obj(r, A):
    return r["tco_musd"] if A["objective"] == "tco" else r["mass_t"] + 2.0 * r["volume_m3"]


def f(v, A, detect):
    x = {n: val for (n, _, _), val in zip(VARS, v)}; x["detect"] = detect
    try:
        r = M.evaluate(x, A)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 1e9
    o = obj(r, A)
    if not math.isfinite(o):
        return 1e9
    viol = sum(max(0.0, -c) for c in r["constraints"].values())
    return o * (1 + 20 * viol) + 10 * viol


if __name__ == "__main__":
    base = json.loads((INTEG / "optimize.json").read_text())
    out = {}
    apps = sys.argv[1:] or list(CASES)
    for app in apps:
        det = CASES[app]
        x0 = np.clip([base[f"{app}/{det}"]["x"][n] for n, _, _ in VARS], [b[0] for b in BOUNDS], [b[1] for b in BOUNDS])
        for c in GRID:
            A = dict(M.APPS[app]); A["cycles_per_yr"] = c
            res = differential_evolution(f, BOUNDS, args=(A, det), seed=1, maxiter=60, popsize=10, tol=1e-7,
                                         polish=False, x0=x0)
            x = {n: float(val) for (n, _, _), val in zip(VARS, res.x)}; x["detect"] = det
            r = M.evaluate(x, A)
            out[f"{app}/{c:.0e}"] = {"app": app, "cycles_per_yr": c, "x": x, "feasible": r["feasible"],
                                     "mass_t": r["mass_t"], "volume_m3": r["volume_m3"], "tco_musd": r["tco_musd"],
                                     "capex_musd": r["capex_musd"], "opex_musd_yr": r["opex_musd_yr"],
                                     "wallplug_kW": r["wallplug_kW"], "weld_sf": r["weld_sf"], "E_MJ": r["E_MJ"]}
            print(f"{app:13s} {c:8.0e} feas {r['feasible']} mass {r['mass_t']:7.2f} t  TCO {r['tco_musd']:6.2f} M$  "
                  f"wallplug {r['wallplug_kW']:6.1f} kW  weldSF {r['weld_sf']:.2f}", flush=True)
    P = HERE / "smes_sweep.json"
    import fcntl
    with open(output_path(Path(HERE / ".lock").name), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        prev = json.loads(P.read_text()) if P.exists() else {}
        output_path(Path(P).name).write_text(json.dumps({**prev, **out}, indent=1))
