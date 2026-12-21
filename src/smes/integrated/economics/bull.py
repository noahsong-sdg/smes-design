"""Bull case for the NbTi solenoid against the supercapacitor (BULL-CASE.md).
  E1 tornado:  each constant alone at the end of its band that favours SMES (both ends run; the better one kept), magnet factor 1.
  E2 stack:    all constants at their SMES end together, and the top-5 levers only; break-even magnet factor from a sweep.
  E3 ride-through: extra stored energy added to the duty of both technologies (0, 20, 100, 300 MJ).
  E4 fast duty: higher grid-controller corner (0.5, 1 Hz): less energy, more cycles.
  python bull.py -> bull.json
"""

from smes.paths import PROJECT_ROOT
import json, os, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from smes.integrated.economics import global_sensitivity as G

HERE = PROJECT_ROOT / "studies/economics/evidence"
CEN = {k: v[1] for k, v in G.PAR.items()}
SKIP = {"magnet_factor"}


from smes.integrated.parameters import DEFAULTS
from functools import partial


def duty(fc=0.2, extra=0.0):
    tag = f"fc{fc}_x{extra}"
    if tag not in G.D0:
        d = dict(G.AS.make_duty(rack=True, fc=fc))
        d["E_range_MJ"] = d["E_range_MJ"] + extra / G.AS.ME     # extra usable energy after the energy margin
        G.D0[tag] = d
    return tag


def job(a, *, settings=DEFAULTS):
    name, p, fc, extra = a
    r = G.one((0, p, duty(fc, extra), 80), settings=settings)
    return dict(name=name, p=p, fc=fc, extra=extra, smes=r["smes"], sc=r["sc"], diff=r["smes"] - r["sc"], viol=r["viol"])


def mf_sweep(name, p, fc=0.2, extra=0.0, mfs=(1, 2, 3, 5, 8, 12, 20)):
    return [(f"{name}|mf{m}", {**p, "magnet_factor": m}, fc, extra) for m in mfs]


def breakeven(rows):
    rows = sorted((r["p"]["magnet_factor"], r["diff"]) for r in rows)
    m, d = map(np.array, zip(*rows))
    if d[0] >= 0: return 0.0
    if d[-1] < 0: return float("inf")
    return float(np.interp(0, d, m))


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time(); W = int(os.environ.get("SMES_WORKERS", 8))
    with Pool(W) as pool:
        # E1
        J = [("central", CEN, 0.2, 0.0)] + [(f"{n}|{e}", {**CEN, n: G.PAR[n][i]}, 0.2, 0.0) for n in G.PAR if n not in SKIP for i, e in ((0, "lo"), (2, "hi"))]
        R1 = pool.map(partial(job, settings=settings), J, chunksize=1)
        c = R1[0]["diff"]; tor = {}
        for n in G.PAR:
            if n in SKIP: continue
            lo, hi = (next(r for r in R1 if r["name"] == f"{n}|{e}") for e in ("lo", "hi"))
            best = lo if lo["diff"] < hi["diff"] else hi
            tor[n] = dict(end=best["name"].split("|")[1], value=best["p"][n], gain=c - best["diff"], diff=best["diff"])
        tor = dict(sorted(tor.items(), key=lambda t: -t[1]["gain"]))
        bull = {**CEN, **{n: v["value"] for n, v in tor.items() if v["gain"] > 0}}
        top5 = {**CEN, **{n: v["value"] for n, v in list(tor.items())[:5]}}
        # E2-E4
        J = mf_sweep("all", bull) + mf_sweep("top5", top5) + mf_sweep("central", CEN)
        J += [j for x in (20, 100, 300) for j in mf_sweep(f"ride{x}", CEN, 0.2, x)]
        J += [j for f in (0.5, 1.0) for j in mf_sweep(f"fc{f}", CEN, f, 0.0)]
        J += [j for x in (100, 300) for j in mf_sweep(f"all_ride{x}", bull, 0.2, x)]
        R2 = pool.map(partial(job, settings=settings), J, chunksize=1)
    groups = {}
    for r in R2:
        groups.setdefault(r["name"].split("|")[0], []).append(r)
    be = {g: dict(breakeven=breakeven(rs), at_mf1=next(r for r in rs if r["p"]["magnet_factor"] == 1)) for g, rs in groups.items()}
    out = dict(central_diff=c, tornado=tor, bull_constants=bull, top5=list(tor)[:5], groups=be, rows1=R1, rows2=R2, secs=time.time() - t0)
    (output_dir / "bull.json").write_text(json.dumps(out, indent=1, default=float))
    print(f"central diff {c:+.2f}")
    for n, v in list(tor.items())[:12]: print(f"  {n:16s} {v['end']} {v['value']:<10g} gain {v['gain']:+.2f}")
    for g, v in be.items(): print(f"{g:14s} mf1: smes {v['at_mf1']['smes']:.2f} sc {v['at_mf1']['sc']:.2f}  breakeven mf {v['breakeven']:.2f}")
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run bull --output-dir /absolute/new-run")
