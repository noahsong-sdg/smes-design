"""Grid-rule scenario matrix: one storage duty per grid-interconnection rule, SMES vs supercapacitor 20-yr cost.

Each rule turns the same load trace (ai_smoothing.base_trace, rack capacitors on) into the power the grid is allowed to see;
the store carries the rest. Sizes: 20 MW (central trace) and 100 MW (trace x5, as ridethrough.py "grid" case: the rule
keeps its absolute MW numbers where it has them).

Rule families (inputs labelled in studies/economics/workstreams/gridrules.md):
  ramp   : grid power may not change faster than R (MW/s); filter otherwise off (corner 5 Hz)
  lpf    : first-order low-pass at corner fc (the existing controller), ramp unlimited
  band   : no grid content in [f1, f2] Hz (forced-oscillation rule); store absorbs a causal 2nd-order band-pass of the load
  pp     : grid peak-to-peak <= X MW in any rolling 5 s window (unfiltered); the highest LPF corner that complies is used
  flicker: weak-bus flicker limit mapped to a pp limit (see gridrules.md; voltage-side fixes such as a STATCOM are cheaper)
SMES: global_sensitivity.one (central constants, magnet factor 1, NbTi 4 K by default; WS_CONDS=REBCO20,NbTi_4K adds REBCO). Supercap: same call ($12k/kWh, k 1.5).
  PYTHONPATH=src python -c "from smes.integrated.economics import ws_gridrules as W; W.main(output_dir='/abs/dir')"
"""
import json
import math
import os
import time
import warnings
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import rainflow
from scipy.signal import butter, sosfilt

from smes.integrated.economics import ai_smoothing as AS
from smes.integrated.economics import crossover as X
from smes.integrated.economics import global_sensitivity as G

warnings.filterwarnings("ignore")
SIZES = (20, 100)
CONDS = tuple(os.environ.get("WS_CONDS", "NbTi_4K").split(","))   # NbTi is the cheaper SMES on the central duty (RESULTS.md)
MAXITER = int(os.environ.get("WS_MAXITER", 50))


def trace(mw):
    k = mw / 20
    return k * AS.P0 + 0.025 * (k - 1)          # 0.5 + 20 P -> k (0.5 + 20 P0) MW, as ridethrough.py


def from_ps(Pl, Ps, **meta):
    """Duty dict (same keys ai_smoothing/global_sensitivity read) from a store power trace Ps = Pl - Pgrid (W)."""
    e = -np.cumsum(Ps) * AS.dt
    cyc = np.array([(r, c) for r, _, c, *_ in rainflow.extract_cycles(e[::10])])
    Pg = Pl - Ps
    return dict(meta, E_range_MJ=float(e.max() - e.min()) / 1e6, P_peak_MW=float(np.abs(Ps).max()) / 1e6,
                thru_GWh_yr=float(np.sum(np.abs(Ps)) * AS.dt * AS.PER_YR / 2 / 3.6e12),
                grid_pp5_MW=AS.pp_window(Pg, band=False) / 1e6, grid_max_ramp_MW_s=float(np.abs(np.diff(Pg)).max() * AS.FS / 1e6),
                _e=e, _cyc=cyc, _Ps=Ps, _Pl=Pl)


def ctl(mw, fc, ramp, **meta):
    d = AS.make_duty(0.0, True, fc, ramp, trace=trace(mw))
    Pg = d["_Pl"] - d["_Ps"]
    d.update(meta, grid_pp5_MW=AS.pp_window(Pg, band=False) / 1e6, grid_max_ramp_MW_s=float(np.abs(np.diff(Pg)).max() * AS.FS / 1e6))
    return d


K_SOC_RAMP = 0.01   # 1/s, JUDGEMENT: slow state-of-charge return (100 s) for ramp-only rules; the 10/s of ctl(fc=5) wound up


def ramp(mw, R, k_soc=K_SOC_RAMP, **meta):
    """Ramp-only rule: grid follows the rack-filtered load as fast as R (W/s) allows, with a slow SoC return."""
    Pl = AS.make_duty(0.0, True, 50.0, 1e15, trace=trace(mw))["_Pl"]
    dP = R * AS.dt; Pg = float(Pl[0]); E = 0.0; Ps = np.empty_like(Pl); dt = AS.dt
    for n in range(Pl.size):
        x = Pl[n] - k_soc * E - Pg
        Pg += dP if x > dP else (-dP if x < -dP else x)
        Ps[n] = Pl[n] - Pg
        E -= Ps[n] * dt
    return from_ps(Pl, Ps, **meta)


def ramp_best(mw, R, **meta):
    """Ramp-only rule with the SoC return gain chosen per rule (smallest stored energy over a log grid, 0.003-3 /s)."""
    best = None
    for k in (0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0):
        d = ramp(mw, R, k, **meta)
        if best is None or d["E_range_MJ"] < best["E_range_MJ"]:
            best = d; d["k_soc"] = k
    return best


def band(mw, f1, f2, **meta):
    Pl = AS.make_duty(0.0, True, 50.0, 1e15, trace=trace(mw))["_Pl"]          # rack-filtered load (controller irrelevant here)
    sos = butter(2, [f1, f2], btype="bandpass", fs=AS.FS, output="sos")
    Ps = sosfilt(sos, Pl - Pl.mean())
    return from_ps(Pl, Ps, **meta)


def pp(mw, limit_MW, **meta):
    """Highest LPF corner (unlimited ramp) whose grid pp over 5 s stays <= limit: bisection in log fc, 7 steps (~10 % in fc)."""
    lo, hi = math.log(0.002), math.log(1.0); best = None
    for _ in range(7):
        fc = math.exp((lo + hi) / 2); d = ctl(mw, fc, 1e15, **meta)
        if d["grid_pp5_MW"] <= limit_MW:
            best, lo = d, math.log(fc); d["fc_chosen_hz"] = fc
        else:
            hi = math.log(fc)
    return best


def events(mw):
    """Load features for the analytic estimates: cycle swing, checkpoint step, long-dip step (W) and the long dip length (s)."""
    Pl = AS.make_duty(0.0, True, 50.0, 1e15, trace=trace(mw))["_Pl"]
    t = AS.T
    m = lambda a, b: float(Pl[(t >= a) & (t < b)].mean())
    hi = float(np.percentile(Pl[(t > 20) & (t < 290)], 95)); lo = float(np.percentile(Pl[(t > 20) & (t < 290)], 5))
    return dict(dP_cycle=hi - lo, dP_ckpt=m(280, 299) - m(302, 309), dP_dip=m(880, 899) - m(905, 955), tau_dip=60.0, period=1.2)


def analytic(rule, ev, **p):
    """First-order energy estimates (J). Judgement-level formulas, written out in gridrules.md."""
    dP, tau, Tc = ev["dP_dip"], ev["tau_dip"], ev["period"]
    cyc = ev["dP_cycle"] * Tc / 4                                       # square wave the grid does not follow: half swing x half period
    if rule == "ramp":
        R = p["R"]
        step = dP**2 / (2 * R) if dP / R <= tau else dP * tau - R * tau**2 / 4
        return max(step, cyc if 2 * ev["dP_cycle"] / Tc > R else 0.0)
    if rule == "lpf":
        w = 2 * math.pi * p["fc"] * 1.3                                  # SoC feedback lifts the effective corner ~1.3x (ai_smoothing)
        return max(dP / w * (1 - math.exp(-w * tau)), cyc)
    if rule == "band":
        return max(dP / (2 * math.pi * p["f1"]), cyc if p["f1"] < 1 / Tc < p["f2"] else 0.0)
    return float("nan")


def rules(mw):
    S = 0.5 + 20 * mw / 20                                               # nominal site MW
    R = []
    for r in (0.1, 0.3, 1.0, 3.0, 10.0, 30.0):                           # absolute MW/s
        R.append(("ramp", f"ramp {r:g} MW/s", dict(R=r * 1e6), ("ramp", (mw, r * 1e6))))
    for pm in (1.0, 10.0):                                               # % of site per minute (MISO/utility style)
        rr = pm / 100 * S / 60
        R.append(("ramp", f"ramp {pm:g} %/min ({rr:.3g} MW/s)", dict(R=rr * 1e6), ("ramp", (mw, rr * 1e6))))
    R.append(("ramp", "ramp 20 MW/min (NPRR1191 draft)", dict(R=20e6 / 60), ("ramp", (mw, 20e6 / 60))))
    for fc in (0.01, 0.03, 0.1, 0.3, 1.0):
        R.append(("lpf", f"low-pass {fc:g} Hz", dict(fc=fc), ("ctl", (mw, fc, 1e15))))
    for f1, f2 in ((0.1, 2.0), (0.3, 0.7), (0.05, 5.0)):
        R.append(("band", f"no content {f1:g}-{f2:g} Hz", dict(f1=f1, f2=f2), ("band", (mw, f1, f2))))
    for lim in (10.0, 0.05 * S, 0.02 * S):
        R.append(("pp", f"pp <= {lim:.3g} MW / 5 s", dict(X=lim), ("pp", (mw, lim))))
    R.append(("flicker", "flicker, weak 34.5 kV bus (pp <= 5.7 MW)", dict(X=5.7), ("pp", (mw, 5.7))))
    return R


def build(spec):
    kind, args = spec
    return {"ctl": ctl, "ramp": ramp_best, "band": band, "pp": pp}[kind](*args)


def job(a):
    key, d, cond, *mf = a
    r = G.one((0, {**X.CEN, "magnet_factor": mf[0] if mf else 1.0, "cond": cond}, "x", MAXITER), duty=d)
    return key, cond, r


def reconcile(*, output_dir, workers=9):
    """100 MW: three rules plus ridethrough's duty (0.2 Hz, 10 MW/s), REBCO mf1 and NbTi mf 0/1/2/4; break-even magnet factor."""
    t0 = time.time(); out_dir = Path(output_dir); out_dir.mkdir(parents=True, exist_ok=True)
    specs = {"ERCOT 10 MW pp / 5 s": ("pp", (100, 10.0)), "low-pass 0.1 Hz": ("ctl", (100, 0.1, 1e15)),
             "no content 0.3-0.7 Hz": ("band", (100, 0.3, 0.7)), "ridethrough duty (0.2 Hz + 10 MW/s)": ("ctl", (100, 0.2, 10e6))}
    with Pool(4) as pool:
        D = dict(zip(specs, pool.map(build, list(specs.values()))))
    V = [("REBCO20", 1.0)] + [("NbTi_4K", m) for m in (0.0, 1.0, 2.0, 4.0)]
    jobs = [((k, c, m), D[k], c, m) for k in specs for c, m in V]
    with Pool(workers) as pool:
        res = pool.map(job, jobs, chunksize=1)
    rows = []
    for (k, c, m), _, r in res:
        rows.append(dict(rule=k, cond=c, mf=m, smes=r["smes"], sc=r["sc"], viol=r["viol"], magnet=r["magnet"], E_MJ=D[k]["E_range_MJ"], P_MW=D[k]["P_peak_MW"]))
    be = {}
    for k in specs:
        pts = sorted((r["mf"], r["smes"] - r["sc"]) for r in rows if r["rule"] == k and r["cond"] == "NbTi_4K")
        m_, d_ = zip(*pts)
        be[k] = float(np.interp(0.0, d_, m_)) if d_[0] < 0 < d_[-1] else (float("inf") if d_[-1] < 0 else 0.0)
    for r in rows:
        print(f"{r['rule']:38s} {r['cond']:8s} mf {r['mf']:.0f}  E {r['E_MJ']:7.1f} MJ  P {r['P_MW']:6.1f}  SMES {r['smes']:7.2f}  SC {r['sc']:7.2f}  magnet {r['magnet']:6.2f}  viol {r['viol']:.3f}", flush=True)
    print("break-even NbTi magnet factor", {k: round(v, 2) for k, v in be.items()})
    (out_dir / "ws_gridrules_reconcile.json").write_text(json.dumps(dict(rows=rows, breakeven_mf=be, secs=time.time() - t0), indent=1, default=float))
    print(f"done {time.time() - t0:.0f} s")


def main(*, output_dir, workers=8, families=None):
    out_dir = Path(output_dir); out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time(); rows = []; duties = {}
    specs = [(mw, fam, name, p, spec) for mw in SIZES for fam, name, p, spec in rules(mw) if families is None or fam in families]
    evs = {mw: events(mw) for mw in SIZES}
    with Pool(workers) as pool:
        built = pool.map(build, [sp[4] for sp in specs], chunksize=1)
    print(f"duties {time.time() - t0:.0f} s  events", {mw: {k: round(v / 1e6, 2) if k.startswith("dP") else v for k, v in ev.items()} for mw, ev in evs.items()}, flush=True)
    for (mw, fam, name, p, _), d in zip(specs, built):
        key = (mw, name)
        row = dict(mw=mw, family=fam, rule=name, params=p, E_analytic_MJ=analytic(fam, evs[mw], **p) / 1e6)
        if d is None:
            row["note"] = "no LPF corner down to 0.002 Hz complies"
        else:
            duties[key] = d
            row.update({k: v for k, v in AS.strip(d).items() if isinstance(v, (int, float)) and not isinstance(v, bool)})
        rows.append(row)
    jobs = [(k, d, c) for k, d in duties.items() for c in CONDS]
    with Pool(workers) as pool:
        res = pool.map(job, jobs, chunksize=1)
    R = {(k, c): r for k, c, r in res}
    for row in rows:
        k = (row["mw"], row["rule"])
        for c in CONDS:
            if (k, c) in R:
                row[f"smes_{c}_musd"] = R[(k, c)]["smes"]; row[f"viol_{c}"] = R[(k, c)]["viol"]; row["supercap_musd"] = R[(k, c)]["sc"]
        if "supercap_musd" in row:
            best = min(row[f"smes_{c}_musd"] for c in CONDS)
            row["smes_minus_sc_musd"] = best - row["supercap_musd"]
        print(f"{row['mw']:4d} {row['rule']:42s} E {row.get('E_range_MJ', float('nan')):8.1f} (analytic {row['E_analytic_MJ']:8.1f}) MJ "
              f"P {row.get('P_peak_MW', float('nan')):6.1f} MW | "
              f"NbTi {row.get('smes_NbTi_4K_musd', float('nan')):7.2f} SC {row.get('supercap_musd', float('nan')):7.2f}", flush=True)
    (out_dir / ("ws_gridrules.json" if families is None else "ws_gridrules_%s.json" % "_".join(families))).write_text(json.dumps(dict(rows=rows, maxiter=MAXITER, secs=time.time() - t0), indent=1, default=float))
    print(f"done {time.time() - t0:.0f} s")
