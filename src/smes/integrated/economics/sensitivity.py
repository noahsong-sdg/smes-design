"""Sensitivities the central AI-smoothing run (ai_smoothing.py) holds fixed. Every case re-sizes every technology.

  controller : low-pass corner fc x ramp limit, with the grid metric from the ERCOT LLWG proposal (19 Jun 2026):
               active power kept to 0.1-55 Hz, <= 10 MW peak-to-peak over any rolling 5 s window. The limit is absolute,
               so each case also reports the largest facility (peak MW, trace scaled linearly) that would comply.
  workload   : Latin-hypercube ensemble of synthetic training traces around the central one (iteration period 0.6-30 s,
               swing depth, compute fraction, desynchronised jobs, stragglers, checkpoints, restarts, edge slew).
               Ranges are ASSUMED, anchored to Choukse et al. arXiv 2508.14318 (FFT energy 0.2-3 Hz; drops "once per
               second or less, to once every tens of seconds"). No measured trace is available to us.
               Each trace runs with the central controller AND with fc scaled to the trace's period (same attenuation
               of the fundamental as the central case).
  tau        : coupling time constant with the magnet design FROZEN at the central optimum (pure physics sensitivity),
               next to the re-optimised bracket already in ai_smoothing.json.
  weld       : required weld fatigue safety factor 1.0 .. 3.0, magnet re-optimised.

  .venv/bin/python integrated/economics/sensitivity.py   -> sensitivity.json  (~10 min, Pool(6))
"""

from smes.paths import PROJECT_ROOT
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.stats import qmc

HERE = PROJECT_ROOT / "studies/economics/evidence"
from smes.integrated.economics import ai_smoothing as A  # noqa: E402

M = A.M
FCS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0)
RAMPS = (2e6, 5e6, 10e6, 20e6)
TAUS = (0.3e-3, 3e-3, 30e-3, 300e-3, 1.0)
WELD_MINS = (1.0, 1.25, 1.5, 2.0, 3.0)
N_ENS = 32
# name, lo, hi, log-scale
WL = [("period_s", 0.6, 30.0, True), ("comp_frac", 0.5, 0.85, False), ("low", 0.2, 0.5, False),
      ("jitter", 0.02, 0.10, False), ("jobs_u", 0.0, 1.0, False), ("straggler_p", 0.0, 0.05, False),
      ("ckpt_every_s", 300.0, 3600.0, True), ("ckpt_s", 5.0, 60.0, True), ("ckpt_level", 0.1, 0.35, False),
      ("restart_u", 0.0, 1.0, False), ("edge_ms", 20.0, 500.0, True)]
CENTRAL_WL = dict(period_s=1.2, comp_frac=0.65, low=0.35, jitter=0.067, jobs=1, straggler_p=0.02, ckpt_every_s=300.0,
                  ckpt_s=10.0, ckpt_level=0.15, restart=True, edge_ms=20.0)


from smes.integrated.parameters import DEFAULTS
from functools import partial


def workload(p, seed):
    """Normalised facility power (1.0 = all GPUs computing), same conventions as A.base_trace()."""
    rng = np.random.default_rng(seed)
    t = A.T
    n_jobs = 1 if p["jobs_u"] < 0.5 else 2 if p["jobs_u"] < 0.8 else 4
    shares = rng.dirichlet(np.full(n_jobs, 5.0)) if n_jobs > 1 else np.ones(1)
    P = np.zeros_like(t)
    for share in shares:
        per = p["period_s"] * (rng.uniform(0.8, 1.25) if n_jobs > 1 else 1.0)
        Pj = np.empty_like(t)
        ti = -rng.uniform(0, per)
        while ti < A.T_END:
            it = max(rng.normal(per, p["jitter"] * per), 0.2 * per)
            cf = np.clip(rng.uniform(p["comp_frac"] - 0.1, p["comp_frac"] + 0.1), 0.3, 0.95)
            i0, i1, i2 = (max(0, int(v * A.FS)) for v in (ti, ti + cf * it, ti + it))
            Pj[i0:i1] = 1.0 + rng.normal(0, 0.02)
            Pj[i1:i2] = p["low"] + rng.normal(0, 0.03)
            if rng.random() < p["straggler_p"]:
                i3 = max(0, int((ti + it + rng.uniform(1, 4)) * A.FS)); Pj[i2:i3] = p["low"] - 0.05; ti += max(0, i3 - i2) / A.FS
            ti += it
        Pj = Pj[: t.size]
        for tc in np.arange(rng.uniform(0, p["ckpt_every_s"]), A.T_END, p["ckpt_every_s"]):
            Pj[(t >= tc) & (t < tc + p["ckpt_s"])] = p["ckpt_level"]
        P += share * Pj
    if p["restart_u"] < 0.5:
        tr = rng.uniform(200, 1000)
        P[(t >= tr) & (t < tr + 60)] = 0.1
    w = max(1, int(p["edge_ms"] - 20))
    return np.convolve(P, np.ones(w) / w, mode="same") if w > 1 else P


def ensemble():
    u = qmc.LatinHypercube(d=len(WL), seed=7).random(N_ENS)
    out = []
    for row in u:
        p = {}
        for (nm, lo, hi, lg), v in zip(WL, row):
            p[nm] = math.exp(math.log(lo) + v * math.log(hi / lo)) if lg else lo + v * (hi - lo)
        out.append(p)
    return out


def size_all(d, *, settings=DEFAULTS):
    """Non-SMES technologies on duty d (central prices)."""
    return dict(supercap_k1_5=A.supercap(d, 12000.0, "k1.5", settings=settings)["tco_musd"], supercap_Vonly=A.supercap(d, 12000.0, "Vonly", settings=settings)["tco_musd"],
                lfp_k1=A.lfp(d, 200.0, 6000.0, 1.0, settings=settings)["tco_musd"], lfp_k1_25=A.lfp(d, 200.0, 6000.0, 1.25, settings=settings)["tco_musd"],
                lfp_shared_k1_13=A.lfp_shared_marginal(d, k=1.13, settings=settings)["tco_musd"])


def smes_args(d, tau=3e-3, tape=24.0, weld=1.0):
    return (A.smes_in(d), tau, tape, 1, weld)


def pct(v):
    return [float(x) for x in np.percentile(v, [10, 50, 90])]


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time()
    # ---------------- controller bracket (rack on, floor 0 = the central duty family)
    ctl = {(fc, r): A.make_duty(0.0, True, fc, r, settings=settings) for fc in FCS for r in RAMPS}
    print("controller duties %.0f s" % (time.time() - t0), flush=True)
    # ---------------- workload ensemble
    ens = ensemble()
    ens_duty = []
    for i, p in enumerate(ens):
        tr = workload(p, 100 + i)
        fc_t = min(A.FC_HZ, A.FC_HZ * 1.2 / p["period_s"])
        dc = A.make_duty(0.0, True, trace=tr, settings=settings)
        dt_ = dc if fc_t == A.FC_HZ else A.make_duty(0.0, True, fc_t, trace=tr, settings=settings)
        ens_duty.append((p, fc_t, dc, dt_))
    print("ensemble duties %.0f s" % (time.time() - t0), flush=True)
    # ---------------- all SMES optimisations in one pool
    jobs = [("ctl", k, smes_args(d)) for k, d in ctl.items()]
    jobs += [("ens_c", i, smes_args(e[2])) for i, e in enumerate(ens_duty)]
    jobs += [("ens_t", i, smes_args(e[3])) for i, e in enumerate(ens_duty) if e[1] != A.FC_HZ]
    dcen = ctl[(A.FC_HZ, A.RAMP_W_S)]
    jobs += [("weld", w, smes_args(dcen, weld=w)) for w in WELD_MINS if w != 1.0]
    with Pool(6) as pool:
        res = pool.map(partial(A.smes_opt, settings=settings), [j[2] for j in jobs])
    S = {(j[0], j[1]): r for j, r in zip(jobs, res)}
    print("SMES done %.0f s" % (time.time() - t0), flush=True)

    # ---------------- grid-rule readings: smallest compliant store for each reading of the limit and each event class
    rules = {"normal_band_edge0.05": ("grid_pp5_MW", None), "normal_band_edge0.1": ("grid_pp5_edge01_MW", None),
             "normal_unfiltered": ("grid_pp5_unfiltered_MW", None), "with_trip_unfiltered": ("grid_pp5_unfiltered_MW", "trip"),
             "with_trip_band_edge0.05": ("grid_pp5_MW", "trip")}
    tripped = A.P0.copy(); tripped[(A.T >= 600.0) & (A.T < 720.0)] = 0.0      # all jobs stop for 120 s, then restart
    RF = [(f, r) for f in (0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.5) for r in (1e6, 1.5e6, 2e6, 3e6, 5e6, 10e6, 20e6)]
    grid_d = {ev: {k: A.make_duty(0.0, True, *k, trace=tr, settings=settings) for k in RF} for ev, tr in ((None, None), ("trip", tripped))}
    best_rule = {}
    for nm, (metric, ev) in rules.items():
        ok = [d for d in grid_d[ev].values() if d[metric] <= A.GRID_PP_LIMIT_MW]
        best_rule[nm] = min(ok, key=lambda d: A.supercap(d, 12000.0, "k1.5", settings=settings)["tco_musd"]) if ok else None
    with Pool(6) as pool:
        rr = pool.map(partial(A.smes_opt, settings=settings), [smes_args(d) for d in best_rule.values() if d])
    rr = iter(rr)
    grid_rule = {nm: None if d is None else {**A.strip(d), "metric": rules[nm][0], "smes": {k: v for k, v in next(rr).items() if k != "x"}, **size_all(d, settings=settings)}
                 for nm, d in best_rule.items()}
    for nm, g in grid_rule.items():
        print("rule", nm, g and (g["fc_hz"], g["ramp_MW_s"], round(g["E_range_MJ"], 1), round(g[g["metric"]], 2), round(g["smes"]["tco_musd"], 2), round(g["supercap_k1_5"], 2)), flush=True)

    out = {"grid_rule": grid_rule, "grid_limit": dict(source="ERCOT LLWG, LCL Power Variation Limit Discussion, 19 Jun 2026 (proposed)",
                              pp_MW=A.GRID_PP_LIMIT_MW, window_s=A.GRID_WIN_S, band_hz=[0.1, 55.0]),
           "controller": [], "workload": {"cases": []}, "tau_fixed_design": [], "weld": []}
    for (fc, r), d in ctl.items():
        row = {k: v for k, v in A.strip(d).items()}
        row["smes"] = {k: v for k, v in S[("ctl", (fc, r))].items() if k != "x"}
        row.update(size_all(d, settings=settings))
        out["controller"].append(row)
        print(f"fc {fc:5.2f} ramp {r/1e6:4.0f}  E {d['E_range_MJ']:6.1f} P {d['P_peak_MW']:5.1f}  pp5 {d['grid_pp5_MW']:5.2f} "
              f"maxpeak {d['max_compliant_peak_MW']:6.0f} | SMES {row['smes']['tco_musd']:6.2f}{'' if row['smes']['feasible'] else '*'} "
              f"SC {row['supercap_k1_5']:6.2f} LFP {row['lfp_k1']:6.2f}", flush=True)

    for i, (p, fc_t, dc, dt_) in enumerate(ens_duty):
        case = dict(params=p, fc_tied_hz=fc_t)
        for tag, d, key in (("central_fc", dc, ("ens_c", i)), ("tied_fc", dt_, ("ens_t", i) if fc_t != A.FC_HZ else ("ens_c", i))):
            sm = S[key]
            case[tag] = dict(E_range_MJ=d["E_range_MJ"], P_peak_MW=d["P_peak_MW"], load_pp5_MW=d["load_pp5_MW"],
                             grid_pp5_MW=d["grid_pp5_MW"], max_compliant_peak_MW=d["max_compliant_peak_MW"],
                             smes=sm["tco_musd"], smes_feasible=sm["feasible"], smes_tape_km=sm["tape_km"], **size_all(d, settings=settings))
        out["workload"]["cases"].append(case)
        c = case["tied_fc"]
        print(f"ens {i:2d} T {p['period_s']:5.1f}s low {p['low']:.2f} fc {fc_t:.3f}  E {c['E_range_MJ']:6.1f}  pp5 {c['grid_pp5_MW']:5.2f} | "
              f"SMES {c['smes']:6.2f}{'' if c['smes_feasible'] else '*'} SC {c['supercap_k1_5']:6.2f} LFP {c['lfp_k1']:6.2f}", flush=True)
    for tag in ("central_fc", "tied_fc"):
        cs = [c[tag] for c in out["workload"]["cases"]]
        out["workload"][tag] = {k: pct([c[k] for c in cs]) for k in ("E_range_MJ", "P_peak_MW", "grid_pp5_MW", "smes", "supercap_k1_5", "lfp_k1", "lfp_shared_k1_13")}
        out["workload"][tag]["smes_wins_vs_supercap"] = sum(c["smes"] < c["supercap_k1_5"] for c in cs)
        out["workload"][tag]["smes_infeasible"] = sum(not c["smes_feasible"] for c in cs)
        out["workload"][tag]["compliant_at_20MW"] = sum(c["grid_pp5_MW"] <= A.GRID_PP_LIMIT_MW for c in cs)
    out["workload"]["n"] = N_ENS
    out["workload"]["ranges"] = {nm: [lo, hi] for nm, lo, hi, _ in WL}
    out["workload"]["central"] = CENTRAL_WL

    # ---------------- tau with the central magnet frozen
    xc = dict(S[("ctl", (A.FC_HZ, A.RAMP_W_S))]["x"]); xc["detect"] = "cowound"
    reopt = json.loads((HERE / "ai_smoothing.json").read_text())["brackets"]["floor0.0_rackTrue"]
    for tau in TAUS:
        settings = A.replace(settings, TAU_COUPLING=tau, TAPE_USD_PER_M=24.0, WELD_SF_MIN=1.0)
        app, mult, neq = A.smes_app(*A.smes_in(dcen, settings=settings)[:3], tau, A.smes_in(dcen, settings=settings)[3], settings=settings)
        r = M.evaluate(xc, app, settings=settings)
        ro = reopt[f"tau{tau*1e3:g}ms_tape24"]
        out["tau_fixed_design"].append(dict(tau_ms=tau * 1e3, tco_musd=r["tco_musd"], ac_loss_W=r["ac_loss_W"], wallplug_kW=r["wallplug_kW"],
                                            feasible=r["feasible"], violated=[k for k, v in r["constraints"].items() if v < 0],
                                            reopt_tco_musd=ro["tco_musd"], reopt_ac_loss_W=ro["ac_loss_W"], reopt_n_fil=ro["n_fil"]))
        print(f"tau {tau*1e3:7.1f} ms fixed {r['tco_musd']:6.2f} ({r['ac_loss_W']:8.1f} W, feas {r['feasible']})  reopt {ro['tco_musd']:6.2f}", flush=True)

    # ---------------- weld margin
    for w in WELD_MINS:
        sm = S[("ctl", (A.FC_HZ, A.RAMP_W_S))] if w == 1.0 else S[("weld", w)]
        out["weld"].append({k: v for k, v in sm.items() if k != "x"})
        print(f"weld SF >= {w:4.2f}: TCO {sm['tco_musd']:6.2f} weld_sf {sm['weld_sf']:.2f} B {sm['B_peak_T']:.2f} T tape {sm['tape_km']:.0f} km "
              f"struct {sm['struct_t']:.0f} t feas {sm['feasible']}", flush=True)

    (output_dir / "sensitivity.json").write_text(json.dumps(out, indent=1, default=float))
    print("done %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    raise SystemExit("Use smes study run sensitivity --output-dir /absolute/new-run")
