"""SMES + supercap hybrid on the current pipeline (corrected accounting, HYBRID.md). The storage power of each duty is
split with a first-order low-pass at f_split: SMES takes the fast part, the supercap the slow part. Each has its own
converter and controls (a shared DC bus could save one grid inverter; not credited). SMES re-optimised per point.
  python hybrid.py -> hybrid.json
"""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import json, time
from multiprocessing import Pool
import numpy as np, rainflow
from smes.integrated.economics import crossover as X; from smes.integrated.economics import global_sensitivity as G; from smes.integrated.economics import horizon as H

AS = G.AS
FSPLIT = [0.5, 1.0, 3.0, 10.0]
MF = [1.0, 3.0]


from smes.integrated.parameters import DEFAULTS
from functools import partial


def sub(d, Ps, name):
    e = -np.cumsum(Ps) * AS.dt
    cyc = np.array([(r, c) for r, _, c, *_ in rainflow.extract_cycles(e[::10])])
    return {**d, "_Ps": Ps, "_e": e, "_cyc": cyc, "E_range_MJ": float(e.max() - e.min()) / 1e6,
            "P_peak_MW": float(np.abs(Ps).max()) / 1e6, "thru_GWh_yr": float(np.sum(np.abs(Ps)) * AS.dt * AS.PER_YR / 2 / 3.6e12)}


def parts(duty, fs):
    d = G.D0[H.tag(duty)]; slow = AS.lp(d["_Ps"], fs)
    for nm, Ps in ((f"{duty}_fast{fs}", d["_Ps"] - slow), (f"{duty}_slow{fs}", slow)):
        if nm not in G.D0:
            G.D0[nm] = sub(d, Ps, nm)
    return f"{duty}_fast{fs}", f"{duty}_slow{fs}"


def job(a, *, settings=DEFAULTS):
    duty, fs, mf = a
    fast, slow = parts(duty, fs)
    r = G.one((0, {**X.CEN, "magnet_factor": mf}, fast, 80), settings=settings)
    sc = {f"{u}_k{k}": AS.supercap(G.D0[slow], u, f"k{k}", settings=G.parameters(X.CEN, base=settings))["tco_musd"] for u in (12000,) for k in (1.0, 1.5, 2.0)}
    pure = {f"{u}_k{k}": AS.supercap(G.D0[H.tag(duty)], u, f"k{k}", settings=G.parameters(X.CEN, base=settings))["tco_musd"] for u in (12000,) for k in (1.0, 1.5, 2.0)}
    return dict(duty=duty, fs=fs, mf=mf, smes_fast=r["smes"], viol=r["viol"], E_fast_MJ=G.D0[fast]["E_range_MJ"],
                P_fast_MW=G.D0[fast]["P_peak_MW"], sc_slow=sc, sc_pure=pure)


HERE = PROJECT_ROOT / "studies/economics/evidence"


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time()
    with Pool(8) as p:
        R = p.map(partial(job, settings=settings), [(d, f, m) for d in ("central", "harsh") for f in FSPLIT for m in MF], chunksize=1)
    json.dump(dict(years=settings.YEARS, rows=R, secs=time.time() - t0), open(output_dir / "hybrid.json", "w"), indent=1, default=float)
    for r in R:
        h = {k: round(r["smes_fast"] + v, 2) for k, v in r["sc_slow"].items()}
        print(f"{r['duty']:8} split {r['fs']:4} Hz mf {r['mf']}  SMES fast {r['E_fast_MJ']:.1f} MJ/{r['P_fast_MW']:.1f} MW ${r['smes_fast']:.2f}M  "
              f"hybrid {h}  pure SC {dict((k, round(v, 2)) for k, v in r['sc_pure'].items())}")
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run hybrid --output-dir /absolute/new-run")
