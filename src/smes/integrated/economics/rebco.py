"""REBCO 20 K solenoid vs supercapacitor: same pipeline as crossover.py, conductor swapped (REBCO.md).
Tape price ($/m, 4 mm) x magnet factor x duty; NbTi rerun alongside as a check. python rebco.py -> rebco.json
"""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import json, os, time
from multiprocessing import Pool
from smes.integrated.economics import crossover as X; from smes.integrated.economics import global_sensitivity as G

TAPE = [30.0, 18.0, 10.0, 6.0]   # $/m 4 mm: today high / central, 2030 central / low (REBCO-PRICE research, Dec 2026)
MF = [1.0, 1.5, 2.0, 3.0, 5.0]
FC = [0.2, 0.05]


from smes.integrated.parameters import DEFAULTS
from functools import partial


def job(a, *, settings=DEFAULTS):
    cond, tape, fc, mf = a
    r = G.one((0, {**X.CEN, "magnet_factor": mf, "cond": cond, "tape_usd_m": tape}, X.duty(fc), 80), settings=settings)
    return dict(cond=cond, tape=tape, fc=fc, mf=mf, smes=r["smes"], viol=r["viol"], magnet=r["magnet"])


HERE = PROJECT_ROOT / "studies/economics/evidence"


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time()
    jobs = [("REBCO20", t, f, m) for t in TAPE for f in FC for m in MF] + [("NbTi_4K", 0, f, 1.0) for f in FC]
    with Pool(int(os.environ.get("SMES_WORKERS", 8))) as pool:
        R = pool.map(partial(job, settings=settings), jobs, chunksize=1)
        Q = pool.map(partial(X.sc_job, settings=settings), [(f, u, k) for f in FC for u in (12000, 18000) for k in (1.0, 1.5, 2.0)])
    json.dump(dict(smes=R, sc=Q, secs=time.time() - t0), open(output_dir / "rebco.json", "w"), indent=1, default=float)
    for r in R:
        print(f"{r['cond']:8} tape {r['tape']:4.0f} fc {r['fc']:<4} mf {r['mf']:3.1f}  SMES {r['smes']:6.2f}  viol {r['viol']:.3f}")
    for q in Q:
        print(f"SC fc {q['fc']:<4} ${q['usd']} k {q['k']}  {q['sc']:.2f}")
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run rebco --output-dir /absolute/new-run")
