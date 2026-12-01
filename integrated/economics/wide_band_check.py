"""Numerical checks of wide_band.py: (fine) all rows on a 4x finer field grid; (conv) more optimiser work, other seed, same limits;
(wide) the same work with wider limits. conv and wide use 100 random rows. The acceptance rule is in WIDE-BAND.md.

python wide_band_check.py          writes wide_band_check.json
"""
import json, os, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from scipy.optimize import differential_evolution
import wide_band as W

HERE = Path(__file__).parent
BASE = W.bounds; BASE_DE = W.differential_evolution; BASE_EVAL = W.A.evaluate_solenoid
WIDE = dict(r1=(0.1, 20.0), alpha=(1.01, 10.0), beta=(0.02, 8.0), I_kA=(0.2, 120.0), n_sect=(1, 200), V_kV=(0.5, 10.0), s_min=(0.15, 0.98))


def wide_bounds(mw):
    g = max(1.0, mw / 20)
    return [(n, *(WIDE.get(n, (lo, hi)) if n != "I_kA" else (0.2, 120.0 * g))) for n, lo, hi in BASE(mw)]


def de(f, b, **kw):
    return BASE_DE(f, b, **{**kw, "seed": 2, "maxiter": 200, "popsize": 10})


def job(a):
    mode, r = a; p = r["p"]
    if mode == "fine":                                   # the saved designs, 4x the filaments; no optimisation
        W.setup(p); out = dict(k=r["k"])
        def fixed(f, b, **kw):
            fixed.n += 1; x = np.array([r[("bu", "built")[fixed.n - 1]]["x"][n] for n, _, _ in BASE(p["mw"])])
            return type("R", (), dict(x=x))
        fixed.n = 0
        W.differential_evolution = fixed
        W.A.evaluate_solenoid = lambda x, d, c, s, nf=None: BASE_EVAL(x, d, c, s, nf=4 * W.A.NF)
        try:
            n = W.one((r["k"], p))
        finally:
            W.differential_evolution = BASE_DE; W.A.evaluate_solenoid = BASE_EVAL
    else:
        W.bounds = wide_bounds if mode == "wide" else BASE; W.differential_evolution = de
        try:
            n = W.one((r["k"], p))
        finally:
            W.bounds = BASE; W.differential_evolution = BASE_DE
    n["mode"] = mode
    return n


def main():
    R = [json.loads(l) for l in (HERE / "wide_band.jsonl").read_text().splitlines()]
    byk = {r["k"]: r for r in R}; pick = np.random.default_rng(5).choice(sorted(byk), 100, replace=False)
    jobs = [("fine", r) for r in R] + [(m, byk[int(k)]) for k in pick for m in ("conv", "wide")]
    f = HERE / "wide_band_check.jsonl"; seen = {(q["mode"], q["k"]) for q in map(json.loads, f.read_text().splitlines())} if f.exists() else set()
    jobs = [j for j in jobs if (j[0], j[1]["k"]) not in seen]
    duties = W.build_duties(None)
    with Pool(int(os.environ.get("SMES_WORKERS", 4)), W.init, (duties,)) as pool, open(f, "a") as h:
        for c, n in enumerate(pool.imap_unordered(job, jobs)):
            h.write(json.dumps(n, default=float) + "\n"); h.flush()
            if c % 50 == 0: print(c, "/", len(jobs), flush=True)
    N = [json.loads(l) for l in f.read_text().splitlines()]; o = {}
    win = dict(bottom_up=lambda r: r["bu"]["viol"] < .01 and r["bu"]["tco"] < r["sc"], built_p5=lambda r: r["built"]["viol"] < .01 and r["built_q5_tco"] < r["sc"],
               built_median=lambda r: r["built"]["viol"] < .01 and r["built"]["tco"] < r["sc"])
    for mode in ("fine", "conv", "wide"):
        S = [(byk[n["k"]], n) for n in N if n["mode"] == mode]; o[mode] = dict(n=len(S))
        for nm, w in win.items():
            o[mode][nm] = dict(old=float(np.mean([w(a) for a, _ in S])), new=float(np.mean([w(b) for _, b in S])), changed=float(np.mean([w(a) != w(b) for a, b in S])))
        for k in ("bu", "built"):
            q = [b[k]["tco"] / a[k]["tco"] for a, b in S]; o[mode][k] = dict(cost_ratio_p5_p50_p95=np.percentile(q, [5, 50, 95]).tolist(), infeasible=float(np.mean([b[k]["viol"] >= .01 for _, b in S])))
    (HERE / "wide_band_check.json").write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))


if __name__ == "__main__":
    main()
