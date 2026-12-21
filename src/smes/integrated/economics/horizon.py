"""Corrected accounting (audit 2026-12) across horizons and duties. Run once per horizon (env sets model.py finance):
  SMES_YEARS=40 python horizon.py -> horizon_40.json
Duties: central (rack caps, fc 0.2), compliant (fc 0.05), harsh (no rack capacitors, fc 0.05: deepest, most frequent swings).
"""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import json, os, time
from multiprocessing import Pool
import numpy as np
from smes.integrated.economics import crossover as X; from smes.integrated.economics import global_sensitivity as G

DUTY = {"central": dict(rack=True, fc=0.2), "compliant": dict(rack=True, fc=0.05), "harsh": dict(rack=False, fc=0.05)}
MF = [0.0, 1.0, 2.0, 3.0, 5.0]


from smes.integrated.parameters import DEFAULTS
from functools import partial


def tag(name):
    if name not in G.D0:
        G.D0[name] = G.AS.make_duty(**DUTY[name])
    return name


def sm(a, *, settings=DEFAULTS):
    n, mf = a
    r = G.one((0, {**X.CEN, "magnet_factor": mf}, tag(n), 80), settings=settings)
    return dict(duty=n, mf=mf, smes=r["smes"], viol=r["viol"])


def sc(a, *, settings=DEFAULTS):
    n, usd, k = a
    b = G.AS.supercap(G.D0[tag(n)], usd, f"k{k}", settings=G.parameters(X.CEN, base=settings))
    return dict(duty=n, usd=usd, k=k, sc=b["tco_musd"], life=b["life_yr"], X=b["X"])


HERE = PROJECT_ROOT / "studies/economics/evidence"


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time(); Y = settings.YEARS
    with Pool(8) as p:
        S = p.map(partial(sm, settings=settings), [(n, m) for n in DUTY for m in MF], chunksize=1)
        Q = p.map(partial(sc, settings=settings), [(n, u, k) for n in DUTY for u in (12000, 18000) for k in (1.0, 1.5, 2.0)])
    be = []
    for n in DUTY:
        m, t = map(np.array, zip(*sorted((r["mf"], r["smes"]) for r in S if r["duty"] == n)))
        for q in (q for q in Q if q["duty"] == n):
            be.append({**q, "mf_breakeven": (float(np.interp(q["sc"], np.maximum.accumulate(t), m)) if q["sc"] <= t.max() else ">5") if t[0] <= q["sc"] else None})
    json.dump(dict(years=Y, disc=settings.DISC, smes=S, sc=be, secs=time.time() - t0), open(output_dir / f"horizon_{Y}.json", "w"), indent=1, default=float)
    print(f"--- {Y} yr, disc {G.AS.M.DISC}")
    for n in DUTY:
        print(n, "SMES by mf", [(r["mf"], round(r["smes"], 2)) for r in S if r["duty"] == n])
        for b in (b for b in be if b["duty"] == n):
            print(f"   SC ${b['usd']} k{b['k']}: {b['sc']:.2f}  life {b['life']:.1f}  X {b['X']:.1f}  break-even mf {b['mf_breakeven']}")
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run horizon --output-dir /absolute/new-run")
