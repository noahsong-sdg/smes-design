"""Replay of a measured 8-GPU node trace through the same controller, sizing and cost as the synthetic trace.

Input: one CSV of Elsayed et al., Sci. Data (2026), doi 10.1038/s41597-026-07496-6 (20 ms, 15 min). Licence CC BY-NC-ND 4.0:
keep the file outside the repository; do not distribute it. Run: smes study run measured --trace-files /external/trace.csv --output-dir /absolute/new/measured

Scaling assumptions (the data set has one node; the facility has approximately 1500):
  sync   every node follows the same trace. Upper limit of the swing.
  jitter each of 32 groups of nodes has a random delay (sd 50 ms). ASSUMED.
  indep  the nodes have random offsets over the whole record. Lower limit.
The p99.9 of the node power maps to 1.0 of the synthetic trace. The record repeats to fill the duty window.
"""

import csv, json, re, sys
from pathlib import Path
import numpy as np
from smes.integrated.economics import ai_smoothing as A

TIME = re.compile(r"time|date|elapsed", re.I)
POWER = re.compile(r"gpu.*power|power.*(draw|usage|w\b|watt)", re.I)
NOT = re.compile(r"limit|percent|%|cpu|cap|tdp", re.I)


from smes.integrated.parameters import DEFAULTS
from functools import partial


def seconds(col, *, time_unit=None):
    from datetime import datetime
    try:
        v = np.array([float(c) for c in col])
    except ValueError:
        v = None
    if v is not None:
        if time_unit not in ("s", "ms", "us"):
            raise ValueError("numeric timestamps require explicit time_unit: s, ms or us")
        return (v - v[0]) / {"s": 1, "ms": 1000, "us": 1000000}[time_unit]
    if time_unit is not None:
        raise ValueError("declared numeric time unit requires numeric timestamps")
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


def validate_trace(t, P):
    if len(t) < 2 or len(t) != len(P):
        raise ValueError("trace requires at least two paired time/power samples")
    if not np.isfinite(t).all() or not np.isfinite(P).all():
        raise ValueError("time and GPU power must be finite")
    if not np.all(np.diff(t) > 0):
        raise ValueError("time must be globally strictly increasing")
    if np.any(P < 0) or not np.any(P > 0):
        raise ValueError("GPU power must be nonnegative with positive normalization")


def load(path, *, time_unit=None):
    try:
        with open(path, newline="", errors="strict") as source:
            rows = list(csv.reader(source))
        if len(rows) < 3:
            raise ValueError("CSV requires a header and at least two samples")
        head, rows = rows[0], rows[1:]
        if any(len(r) != len(head) for r in rows):
            raise ValueError("CSV row width differs from header")
        it = next((i for i, h in enumerate(head) if TIME.search(h)), None)
        ip = [i for i, h in enumerate(head) if POWER.search(h) and not NOT.search(h)]
        if it is None or not ip:
            raise ValueError("CSV requires time and GPU power columns: " + " | ".join(head))
        t = seconds([r[it] for r in rows], time_unit=time_unit)
        P = np.sum([[float(r[i]) for r in rows] for i in ip], axis=0)
        validate_trace(t, P)
        return t, P
    except (ValueError, SystemExit) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def unit_trace(t, P):
    """Resample to the model step; p99.9 -> 1.0; repeat to fill the window."""
    validate_trace(t, P)
    tt = np.arange(0, t[-1], A.dt)
    if len(tt) < 2:
        raise ValueError("trace duration requires at least two model steps")
    u = np.interp(tt, t, P)
    norm = np.percentile(u, 99.9)
    if not np.isfinite(norm) or norm <= 0:
        raise ValueError("resampled trace requires positive finite normalization")
    u = np.clip(u / norm, 0, 1)
    return u, np.resize(u, len(A.T))


def scale(u, how, seed=0):
    rng = np.random.default_rng(seed); n = len(A.T)
    if how == "sync":
        return np.resize(u, n)
    sh = rng.normal(0, 0.05, 32) if how == "jitter" else rng.uniform(0, len(u) * A.dt, 32)
    return np.resize(np.mean([np.roll(u, int(round(s / A.dt))) for s in sh], axis=0), n)


def main(paths, *, output_dir, settings=DEFAULTS, time_unit=None):
    output_dir = Path(output_dir)
    from smes.integrated.economics import sensitivity as S
    from .measured_contract import identity, envelope
    spec = identity(paths, settings, time_unit=time_unit)
    prepared = [(p, *load(p, time_unit=time_unit)) for p in paths]
    out = []
    for p, t, P in prepared:
        u, _ = unit_trace(t, P)
        for how in ("sync", "jitter", "indep"):
            d = A.make_duty(rack=True, trace=scale(u, how), settings=settings); smes = A.smes_opt((A.smes_in(d, settings=settings), settings.TAU_COUPLING, 24.0, 1, 1.0, "split"), settings=settings)
            r = dict(file=Path(p).name, scaling=how, sample_ms=float(np.median(np.diff(t)) * 1e3), minutes=float(t[-1] / 60),
                     node_kW=dict(mean=float(P.mean() / 1e3), p1=float(np.percentile(P, 1) / 1e3), p999=float(np.percentile(P, 99.9) / 1e3)),
                     duty=A.strip(d), smes_toroid_musd=smes["tco_musd"], **S.size_all(d, settings=settings))
            out.append(r); print(how, {k: r["duty"][k] for k in ("E_range_MJ", "P_peak_MW", "thru_GWh_yr", "grid_pp5_MW")}, r["smes_toroid_musd"], flush=True)
    (output_dir / "measured.json").write_text(json.dumps(envelope(spec, out), indent=1, default=float))


if __name__ == "__main__":
    raise SystemExit("Use smes study run measured --trace-files /external/trace.csv --output-dir /absolute/new-run")
