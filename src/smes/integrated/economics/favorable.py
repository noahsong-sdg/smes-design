"""Duties chosen to suit SMES (FAVORABLE.md): deep, frequent swings reaching the store with no rack capacitors in front.
  iterT  synchronous training-iteration swing, 15 % <-> 100 % of the 20 MW block, period T s (+5 % jitter), rack caps off
  norack the synthetic central trace with the rack capacitors removed
Corrected accounting; horizon from SMES_YEARS. python favorable.py -> favorable_<Y>.json
"""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import json, time
from multiprocessing import Pool
import numpy as np
from smes.integrated.economics import crossover as X; from smes.integrated.economics import global_sensitivity as G

AS = G.AS
MF = [0.0, 1.0, 2.0, 3.0, 5.0]
COND = [("REBCO20", 18.0), ("REBCO20", 10.0)]   # tape $/m: today central, 2030 central
NAMES = ["norack", "iter1", "iter3", "iter10", "iter30"]


from smes.integrated.parameters import DEFAULTS
from functools import partial


def trace(name):
    if name == "norack":
        return None
    T = float(name[4:]); rng = np.random.default_rng(1)
    edges = np.cumsum(T * (1 + 0.05 * rng.normal(0, 1, int(AS.T[-1] / T) + 10)))   # each period jittered 5 %
    k = np.searchsorted(edges, AS.T); start = np.r_[0, edges][k]; ph = (AS.T - start) / np.diff(np.r_[0, edges])[k]
    return np.where(ph < 0.7, 1.0, 0.15)                  # 70 % compute, 30 % communication/stall


def tag(n):
    if n not in G.D0:
        G.D0[n] = AS.make_duty(rack=False, fc=0.2, trace=trace(n))
    return n


def sm(a, *, settings=DEFAULTS):
    n, mf, cond, tape = a
    r = G.one((0, {**X.CEN, "magnet_factor": mf, "cond": cond, "tape_usd_m": tape or 24.0}, tag(n), 80), settings=settings)
    return dict(duty=n, mf=mf, cond=f"{cond}@{tape:g}", smes=r["smes"], viol=r["viol"])


def sc(a, *, settings=DEFAULTS):
    n, usd, k = a
    d = G.D0[tag(n)]; b = AS.supercap(d, usd, f"k{k}", settings=G.parameters(X.CEN, base=settings))
    return dict(duty=n, usd=usd, k=k, sc=b["tco_musd"], life=b["life_yr"], X=b["X"], E_MJ=d["E_range_MJ"], P_MW=d["P_peak_MW"],
                full_cyc_yr=d["thru_GWh_yr"] * 3.6e12 / max(d["E_range_MJ"] * 1e6, 1))


HERE = PROJECT_ROOT / "studies/economics/evidence"


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time(); Y = settings.YEARS
    with Pool(8) as p:
        S = p.map(partial(sm, settings=settings), [(n, m, c, t) for n in NAMES for m in MF for c, t in COND], chunksize=1)
        Q = p.map(partial(sc, settings=settings), [(n, u, k) for n in NAMES for u in (12000, 18000) for k in (1.0, 1.5, 2.0)])
    for q in Q:
        q["mf_breakeven"] = {}
        for c in {r["cond"] for r in S}:
            m, t = map(np.array, zip(*sorted((r["mf"], r["smes"]) for r in S if r["duty"] == q["duty"] and r["cond"] == c)))
            q["mf_breakeven"][c] = (float(np.interp(q["sc"], np.maximum.accumulate(t), m)) if q["sc"] <= t.max() else ">5") if t[0] <= q["sc"] else None
    json.dump(dict(years=Y, smes=S, sc=Q, secs=time.time() - t0), open(output_dir / f"favorable_{Y}.json", "w"), indent=1, default=float)
    for n in NAMES:
        q0 = next(q for q in Q if q["duty"] == n)
        print(f"{n:7} E {q0['E_MJ']:.1f} MJ  P {q0['P_MW']:.1f} MW  full cycles/yr {q0['full_cyc_yr']:.2e}  SMES by mf", [(r["cond"], r["mf"], round(r["smes"], 2)) for r in S if r["duty"] == n])
        for q in (q for q in Q if q["duty"] == n):
            print(f"    SC ${q['usd']} k{q['k']}: {q['sc']:.2f}  X {q['X']:.1f}  break-even mf {q['mf_breakeven']}")
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run favorable --output-dir /absolute/new-run")
