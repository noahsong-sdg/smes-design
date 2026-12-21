"""Whole-design optimisation on the integrated model: one differential-evolution run per application and quench-detection option.
Objective: TCO for the grid uses, mass + 2 t/m^3 x volume for navy_pulse. Constraint violations are penalised (exterior penalty).
  python integrated/optimize.py   -> integrated/optimize.json
"""


def main():
    import json
    import math
    import sys
    from pathlib import Path
    from smes.paths import PROJECT_ROOT

    import numpy as np
    from scipy.optimize import differential_evolution

    from smes.integrated import model as M

    VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
            ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60)]
    BOUNDS = [(lo, hi) for _, lo, hi in VARS]


    def objective(r, app):
        return r["tco_musd"] if M.APPS[app]["objective"] == "tco" else r["mass_t"] + 2.0 * r["volume_m3"]


    def f(v, app, detect):
        x = {name: val for (name, _, _), val in zip(VARS, v)}; x["detect"] = detect
        try:
            r = M.evaluate(x, app)
        except (ValueError, ZeroDivisionError, OverflowError):
            return 1e9
        o = objective(r, app)
        if not math.isfinite(o):
            return 1e9
        viol = sum(max(0.0, -c) for c in r["constraints"].values())
        return o * (1 + 20 * viol) + 10 * viol


    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apps", nargs="*", choices=list(M.APPS))
    parser.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()
    from smes.publication import study_edition
    from smes.integrated.parameters import DEFAULTS
    # Unbound historical outputs are never admitted as resumable rows.
    if args.run_dir.exists():
        raise ValueError('Select a fresh --run-dir; existing optimizer results are historical')
    with study_edition(args.run_dir, study='integrated-optimize', settings=DEFAULTS,
                       options={'apps': args.apps or list(M.APPS), 'seed': 1,
                                'maxiter': 150, 'popsize': 20, 'tol': 1e-7}) as run:
        out = {}
        for app in (args.apps or M.APPS):
            for detect in ("cowound", "plain"):
                res = differential_evolution(f, BOUNDS, args=(app, detect), seed=1, maxiter=150, popsize=20, tol=1e-7, polish=False)
                x = {name: float(val) for (name, _, _), val in zip(VARS, res.x)}; x["detect"] = detect
                r = M.evaluate(x, app)
                keep = ["E_MJ", "a_m", "R_m", "N", "L_H", "B_peak_T", "B_perp_T", "tapes_per_turn", "tape_km", "J_eng_A_mm2",
                        "Q20_W", "case_sigma_MPa", "weld_sf", "T_hot_K", "struct_t", "mass_t", "volume_m3", "capex_musd", "tco_musd"]
                out[f"{app}/{detect}"] = {"x": x, "objective": objective(r, app), "feasible": r["feasible"],
                                          "constraints": r["constraints"], **{k: r[k] for k in keep if k in r}}
                print(f"{app:13s} {detect:8s} obj {objective(r, app):9.3f} feas {r['feasible']}  "
                      + " ".join(f"{k}={x[k]:.3g}" for k in ("I_kA", "B_nom_T", "k", "n", "aspect")), flush=True)
        (run / "optimize.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
