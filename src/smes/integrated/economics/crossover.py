"""Break-even map: where does the NbTi solenoid cost less than the supercapacitor?
All constants at central values except: magnet factor, supercapacitor price and fade exponent k, and the grid-controller corner fc
(a lower fc asks the store for a larger energy swing). SMES is re-optimised per (fc, magnet factor); the supercapacitor per (fc, price, k).
  python crossover.py -> crossover.json
"""

from smes.paths import PROJECT_ROOT
import json, os, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from smes.integrated.economics import global_sensitivity as G

HERE = PROJECT_ROOT / "studies/economics/evidence"
FC = [0.02, 0.05, 0.1, 0.2]                 # Hz; 0.2 = central duty, 0.05 = compliant duty
MF = [0.0, 1.0, 1.25, 1.5, 2.0, 3.0, 5.0]   # mf 0 = tape only; a break-even of 0 then means none
SC_USD = [6000, 9000, 12000, 18000, 25000]
SC_K = [1.0, 1.5, 2.0]
CEN = {k: v[1] for k, v in G.PAR.items()}


from smes.integrated.parameters import DEFAULTS
from functools import partial


def duty(fc):
    tag = f"fc{fc}"
    if tag not in G.D0:
        G.D0[tag] = G.AS.make_duty(rack=True, fc=fc)
    return tag


def smes_job(a, *, settings=DEFAULTS):
    fc, mf = a
    r = G.one((0, {**CEN, "magnet_factor": mf}, duty(fc), 80), settings=settings)
    return dict(fc=fc, mf=mf, smes=r["smes"], viol=r["viol"], magnet=r["magnet"])


def sc_job(a, *, settings=DEFAULTS):
    fc, usd, k = a
    d = G.D0[duty(fc)]
    return dict(fc=fc, usd=usd, k=k, sc=G.AS.supercap(d, usd, f"k{k}", settings=G.parameters(CEN, base=settings))["tco_musd"])


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time()
    with Pool(int(os.environ.get("SMES_WORKERS", 8))) as pool:
        S = pool.map(partial(smes_job, settings=settings), [(f, m) for f in FC for m in MF], chunksize=1)
        Q = pool.map(partial(sc_job, settings=settings), [(f, u, k) for f in FC for u in SC_USD for k in SC_K])
    out = dict(fc=FC, mf=MF, sc_usd=SC_USD, sc_k=SC_K, smes=S, sc=Q)
    # break-even magnet factor per (fc, sc price, k): interpolate SMES TCO in mf
    be = []
    for f in FC:
        s = sorted((r["mf"], r["smes"]) for r in S if r["fc"] == f and r["viol"] < 0.01)
        m, t = map(np.array, zip(*s))
        for q in (q for q in Q if q["fc"] == f):
            mf_be = float(np.interp(q["sc"], t, m, left=np.nan, right=np.inf)) if t[0] <= q["sc"] else 0.0
            be.append(dict(fc=f, usd=q["usd"], k=q["k"], sc=q["sc"], mf_breakeven=mf_be))
    out["breakeven"] = be; out["secs"] = time.time() - t0
    (output_dir / "crossover.json").write_text(json.dumps(out, indent=1, default=float))
    for f in FC:
        print(f"fc={f}: SMES", [(r["mf"], round(r["smes"], 2)) for r in S if r["fc"] == f])
        for k in SC_K:
            print(f"   k={k}", [(b["usd"], round(b["sc"], 2), round(b["mf_breakeven"], 2)) for b in be if b["fc"] == f and b["k"] == k])
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run crossover --output-dir /absolute/new-run")
