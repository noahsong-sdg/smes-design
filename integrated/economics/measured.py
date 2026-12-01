"""Replay of a measured 8-GPU node trace through the same controller, sizing and cost as the synthetic trace.

Input: one CSV of Elsayed et al., Sci. Data (2026), doi 10.1038/s41597-026-07496-6 (20 ms, 15 min). Licence CC BY-NC-ND 4.0:
keep the file outside the repository; do not distribute it. Run:  python measured.py PATH.csv [...] -> measured.json

Scaling assumptions (the data set has one node; the facility has approximately 1500):
  sync   every node follows the same trace. Upper limit of the swing.
  jitter each of 32 groups of nodes has a random delay (sd 50 ms). ASSUMED.
  indep  the nodes have random offsets over the whole record. Lower limit.
The p99.9 of the node power maps to 1.0 of the synthetic trace. The record repeats to fill the duty window.
"""
import csv, json, re, sys
from pathlib import Path
import numpy as np
import ai_smoothing as A

HERE = Path(__file__).parent
TIME = re.compile(r"time|date|elapsed", re.I)
POWER = re.compile(r"gpu.*power|power.*(draw|usage|w\b|watt)", re.I)
NOT = re.compile(r"limit|percent|%|cpu|cap|tdp", re.I)


def seconds(col):
    from datetime import datetime
    try:
        v = np.array([float(c) for c in col]); v = v - v[0]
        return v / (1e3 if np.median(np.diff(v)) > 5 else 1)
    except ValueError:
        pass
    out = []
    for c in col:
        for f in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S.%f", "%H:%M:%S.%f", "%d.%m.%Y %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
            try:
                out.append(datetime.strptime(c.strip(), f).timestamp()); break
            except ValueError:
                continue
        else:
            raise SystemExit(f"time format not known: {c!r}")
    return np.array(out) - out[0]


def load(path):
    rows = list(csv.reader(open(path, newline="", errors="replace")))
    head, rows = rows[0], [r for r in rows[1:] if len(r) == len(rows[0])]
    it = next(i for i, h in enumerate(head) if TIME.search(h))
    ip = [i for i, h in enumerate(head) if POWER.search(h) and not NOT.search(h)]
    if not ip:
        raise SystemExit("no GPU power column: " + " | ".join(head))
    print("time:", head[it], " power:", [head[i] for i in ip])
    t = seconds([r[it] for r in rows]); P = np.sum([[float(r[i] or "nan") for r in rows] for i in ip], axis=0)
    ok = np.isfinite(P) & np.r_[True, np.diff(t) > 0]
    return t[ok], P[ok]


def unit_trace(t, P):
    """Resample to the model step; p99.9 -> 1.0; repeat to fill the window."""
    tt = np.arange(0, t[-1], A.dt); u = np.interp(tt, t, P); u = np.clip(u / np.percentile(u, 99.9), 0, 1)
    n = len(A.T); return u, np.resize(u, n)


def scale(u, how, seed=0):
    rng = np.random.default_rng(seed); n = len(A.T)
    if how == "sync":
        return np.resize(u, n)
    sh = rng.normal(0, 0.05, 32) if how == "jitter" else rng.uniform(0, len(u) * A.dt, 32)
    return np.resize(np.mean([np.roll(u, int(round(s / A.dt))) for s in sh], axis=0), n)


def main(paths):
    import sensitivity as S
    out = []
    for p in paths:
        t, P = load(p); u, _ = unit_trace(t, P)
        for how in ("sync", "jitter", "indep"):
            d = A.make_duty(rack=True, trace=scale(u, how)); smes = A.smes_opt((A.smes_in(d), A.M.TAU_COUPLING, 24.0, 1, 1.0, "split"))
            r = dict(file=Path(p).name, scaling=how, sample_ms=float(np.median(np.diff(t)) * 1e3), minutes=float(t[-1] / 60),
                     node_kW=dict(mean=float(P.mean() / 1e3), p1=float(np.percentile(P, 1) / 1e3), p999=float(np.percentile(P, 99.9) / 1e3)),
                     duty=A.strip(d), smes_toroid_musd=smes["tco_musd"], **S.size_all(d))
            out.append(r); print(how, {k: r["duty"][k] for k in ("E_range_MJ", "P_peak_MW", "thru_GWh_yr", "grid_pp5_MW")}, r["smes_toroid_musd"], flush=True)
    (HERE / "measured.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1:])
