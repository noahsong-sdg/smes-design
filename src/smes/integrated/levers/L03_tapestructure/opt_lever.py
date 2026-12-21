"""Re-optimise navy_pulse and orbital_dc with the winding as a structural member (lever.py).
Same variables/objective/penalty as integrated/optimize.py; A_fill (now co-wound steel) widened to 0-400 mm^2 and the case
allowed down to 2 mm. The baseline is re-run with the SAME (reduced) DE settings for a like-for-like comparison.
  python opt_lever.py [eps_allow ...]   -> opt_lever.json
"""
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
import time
from pathlib import Path

from scipy.optimize import differential_evolution

from smes.integrated.levers.L03_tapestructure import lever as L

M = L.M
BASE_VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
             ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0),
             ("n_fil", 1, 60)]
LEV_VARS = [v if v[0] not in ("A_fill_mm2", "t_case_mm") else ((v[0], 0, 400) if v[0] == "A_fill_mm2" else (v[0], 2, 60))
            for v in BASE_VARS]


def f(v, app, VARS, kw):
    x = {name: val for (name, _, _), val in zip(VARS, v)}; x["detect"] = "cowound"
    try:
        r = L.evaluate(x, app, **kw)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 1e9
    o = r["mass_t"] + 2.0 * r["volume_m3"]
    if not math.isfinite(o):
        return 1e9
    viol = sum(max(0.0, -c) for c in r["constraints"].values())
    return o * (1 + 20 * viol) + 10 * viol


def run(app, VARS, kw, tag, out):
    t0 = time.time()
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in VARS], args=(app, VARS, kw), seed=1, maxiter=120,
                                 popsize=14, tol=1e-7, polish=False)
    x = {name: float(val) for (name, _, _), val in zip(VARS, res.x)}; x["detect"] = "cowound"
    r = L.evaluate(x, app, **kw)
    if r.get("eps_tape") is None:
        r["kJ_per_kg"] = M.APPS[app]["E_usable_MJ"] * 1e3 / (r["mass_t"] * 1e3)
    keep = ["mass_t", "struct_t", "kJ_per_kg", "case_sigma_MPa", "weld_sf", "eps_tape", "E_MJ", "B_peak_T", "a_m",
            "tapes_per_turn", "volume_m3", "feasible", "m_buck_t", "EA_ratio", "mem_frac_base"]
    out[f"{app}/{tag}"] = {"x": x, **{k: r.get(k) for k in keep}, "constraints": r["constraints"],
                           "objective": r["mass_t"] + 2 * r["volume_m3"]}
    print(f"{app:11s} {tag:22s} mass {r['mass_t']:7.2f} t  struct {r['struct_t']:6.2f}  kJ/kg {r['kJ_per_kg']:.3f}  "
          f"sig {r['case_sigma_MPa']:.0f}  weldSF {r['weld_sf']:.2f}  eps {r.get('eps_tape') or 0:.4f}  "
          f"t_case {x['t_case_mm']:.1f}  A_fill {x['A_fill_mm2']:.0f}  feas {r['feasible']}  ({time.time() - t0:.0f}s)",
          flush=True)


if __name__ == "__main__":
    eps_list = [float(e) for e in sys.argv[1:] if e != "base"] or [0.0025]
    P = evidence_dir("L03_tapestructure") / ("opt_lever_base.json" if "base" in sys.argv else f"opt_lever_{eps_list[0]:.4f}.json")
    out = json.loads(P.read_text()) if P.exists() else {}
    for app in ("navy_pulse", "orbital_dc"):
        if "base" in sys.argv:
            run(app, BASE_VARS, dict(lever=False), "baseline", out)
            output_path(Path(P).name).write_text(json.dumps(out, indent=1, default=float))
            continue
        for eps in eps_list:
            for bonded in (False, True):
                run(app, LEV_VARS, dict(eps_allow=eps, bonded=bonded), f"eps{eps*100:.2f}%_{'bonded' if bonded else 'dry'}", out)
        output_path(Path(P).name).write_text(json.dumps(out, indent=1, default=float))
