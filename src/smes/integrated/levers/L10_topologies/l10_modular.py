"""L10(a): many small modular toroids. Re-optimise the integrated model (read-only import) for one module of E/N, P/N,
then total = N x module. Learning-curve credit is applied afterwards to the non-tape fabricated hardware only.
  .venv/bin/python integrated/levers/L10_topologies/l10_modular.py  -> modular.json (run of record: modular.log;
  stopped after ai_smoothing N=4 to respect the brief's ~15 min budget, trend already monotonic)
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

from scipy.optimize import differential_evolution

ROOT = PROJECT_ROOT
from smes.integrated import model as M  # noqa: E402
# same design variables and bounds as integrated/optimize.py (copied: importing it would re-run its optimisation loop)
VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
        ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60)]
BOUNDS = [(lo, hi) for _, lo, hi in VARS]

NS = [1, 2, 4, 8, 16, 32, 64]
# Wright's law per doubling of cumulative units, applied to winding fab, structure, cryostat, controls, cryocoolers.
# ASSUMED 10-20 %: typical manufactured-goods band (Wright 1936, J. Aero. Sci. 3:122; Nagy et al. 2013 PLOS ONE 8:e52669).
LR = (0.10, 0.20)


def f(v, app):
    x = {n: val for (n, _, _), val in zip(VARS, v)}; x["detect"] = "plain"
    try:
        r = M.evaluate(x, app)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 1e9
    o = r["tco_musd"] if app["objective"] == "tco" else r["mass_t"]
    viol = sum(max(0.0, -c) for c in r["constraints"].values())
    return o * (1 + 20 * viol) + 10 * viol if math.isfinite(o) else 1e9


def main():
    out = {}
    for name in ("orbital_dc", "ai_smoothing"):
        for N in NS:
            app = {**M.APPS[name], "E_usable_MJ": M.APPS[name]["E_usable_MJ"] / N, "P_MW": M.APPS[name]["P_MW"] / N}
            res = differential_evolution(f, BOUNDS, args=(app,), seed=1, maxiter=120, popsize=15, tol=1e-7, polish=False)
            x = {n: float(val) for (n, _, _), val in zip(VARS, res.x)}; x["detect"] = "plain"
            r = M.evaluate(x, app); c = r["cost_musd"]
            # learning credit on fabricated hardware (not tape: tape price is set by industry-wide volume, not this order)
            fab = c["tape"] * M.WIND_FAB / (1 + M.WIND_FAB) + c["structure"] + c["cryostat"] + c["controls"] + c["cryo"]
            mult = (1 + M.CONTINGENCY) * (1 + M.BOP)
            learn = {f"capex_total_lr{int(l*100)}": N * (r["capex_musd"] - mult * fab * (1 - sum((i + 1) ** math.log2(1 - l)
                     for i in range(N)) / N)) for l in LR}
            out[f"{name}/N{N}"] = dict(N=N, feasible=r["feasible"], a_m=r["a_m"], B_peak_T=r["B_peak_T"], E_MJ_total=N * r["E_MJ"],
                                       mass_t_total=N * r["mass_t"], struct_t_total=N * r["struct_t"], Q20_W_total=N * r["Q20_W"],
                                       capex_total=N * r["capex_musd"], tco_total=N * r["tco_musd"], weld_sf=r["weld_sf"],
                                       kJ_per_kg=M.APPS[name]["E_usable_MJ"] * 1e3 / (N * r["mass_t"] * 1e3), **learn)
            o = out[f"{name}/N{N}"]
            print(f"{name:12s} N={N:3d} feas={r['feasible']} a={r['a_m']:.3f} Bpk={r['B_peak_T']:.1f} mass={o['mass_t_total']:.1f} t "
                  f"({o['kJ_per_kg']:.2f} kJ/kg) struct={o['struct_t_total']:.1f} capex={o['capex_total']:.1f} "
                  f"(lr10 {o['capex_total_lr10']:.1f}, lr20 {o['capex_total_lr20']:.1f}) TCO={o['tco_total']:.1f}", flush=True)
            (output_path(Path(evidence_dir("L10_topologies") / "modular.json").name)).write_text(json.dumps(out, indent=1))   # incremental (each case ~1-3 min)


if __name__ == "__main__":
    main()
