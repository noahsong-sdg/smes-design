"""Facility-level synthetic AI-datacenter power traces built bottom-up, and the SMES vs supercap cost on each.

Hierarchy: GPU iteration shape (measured Elsayed et al. 2026 node trace, time-stretched to the job's iteration time)
-> parallel group (pipeline-stage offset + straggler jitter; lockstep inside a job) -> job (size, iteration time,
checkpoints, start / failure-restart) -> facility (job mix + inference + idle GPUs + cooling with its own lag and
chiller staging). Rack PSU capacitors / BBU are applied by ai_smoothing.make_duty (rack flag; BBU by patching the
rack energy per GPU for the duration of one call).

Every input is tagged in INPUTS below as sourced / judgement / guess. Outputs go only to output_dir.
Write-up: studies/economics/workstreams/traces.md
"""
import os
import json
import time
from contextlib import contextmanager
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from smes.integrated.economics import ai_smoothing as A
from smes.integrated.economics import crossover as X
from smes.integrated.economics import global_sensitivity as G

FS, N = A.FS, len(A.T)
T = A.T
MEASURED_CACHE = Path(os.environ.get("SMES_TRACE_UNITS", "/tmp/ai-power-traces/units.npz"))   # derived unit traces (outside the repo, licence CC BY-NC-ND)
MEASURED_KEY = "LLM_B200_8GPU_Node_Lamma8B_SeqLength2048_Deepspeedds_z3_BatchSize16"
MEASURED_PERIOD_S = 8.5        # sourced (derived): dominant FFT peak 0.118 Hz of that trace, this repo's analysis

INPUTS = {
    "gpu_shape": ("sourced", "Elsayed et al., Sci. Data 2026, doi:10.1038/s41597-026-07496-6; B200 Llama-8B ZeRO-3 node "
                  "trace: p5 0.23, median 0.90 of p99.9, period ~8.5 s"),
    "IT_MW": (17.0, "judgement: 17 MW IT + up to ~3.5 MW cooling keeps the facility at the 20 MW scale of the study"),
    "GPU_KW_ALLIN": (A.GPU_KW_ALLIN, "assumption reused from ai_smoothing.py"),
    "idle_frac": (0.10, "judgement: idle GPU+host power ~10 % of peak (H100/B200 idle ~70-140 W of 700-1000 W)"),
    "big_job_iter_s": (6.0, "sourced-derived: Llama-3 405B, 16M-token batch on 16k H100 at ~400 TFLOP/s -> 6*405e9*16e6/"
                       "(16384*4e14) ~ 6 s (Dubey et al. 2024, arXiv:2407.21783)"),
    "small_job_iter_s": ((0.5, 4.0), "judgement"),
    "straggler_sigma_s": (0.03, "guess: tens of ms between groups behind a collective barrier"),
    "pipeline_offset_s": (0.15, "judgement: one micro-batch stage delay; spreads the start of compute across stages"),
    "checkpoint": ((600.0, 30.0, 0.25), "judgement: every 10 min, 30 s synchronous save at ~25 % power; Choukse et al. "
                   "2025 (arXiv:2508.14318) name checkpoints as a low-power phase but give no magnitude"),
    "failure": ((400.0, 180.0), "sourced-rate/judged-shape: Llama-3 saw 419 interruptions in 54 days on 16k GPUs "
                "(~1 per 3 h); restart down-time 3 min is judgement"),
    "inference_cv": (0.25, "guess: per-replica power std/mean; replicas independent -> aggregate std ~ 0.25/sqrt(n)"),
    "inference_tau_s": (2.0, "guess: request-burst correlation time"),
    "cooling": ((0.20, 120.0, 4), "judgement: non-IT load 0.20 x IT (PUE 1.2), first-order lag 120 s from thermal "
                "mass, chillers in 4 discrete stages"),
    "bbu_J_per_gpu": (5000.0, "guess: rack BBU used for ride-through ~ a few s at GPU power; option flag only"),
    "rack_caps_J_per_gpu": (A.RACK_J_PER_GPU, "sourced: NVIDIA GB300 NVL72 power shelf 65 J/GPU"),
}


# ------------------------------------------------------------------ level 1: GPU / node iteration shape
def _template():
    if MEASURED_CACHE.is_file():
        with np.load(MEASURED_CACHE) as z:
            k = next(k for k in z.files if MEASURED_KEY in k)
            u = np.asarray(z[k][:900_000], float)
        return u, MEASURED_PERIOD_S
    # The square wave changes every number in this study, so it is used only when asked for, never silently.
    if os.environ.get("SMES_TRACES_SQUARE") != "1":
        raise FileNotFoundError(f"measured unit traces not found at {MEASURED_CACHE}; set SMES_TRACE_UNITS to the "
                                "units.npz cache, or SMES_TRACES_SQUARE=1 to use the parametric square wave on purpose")
    tt = np.arange(0, 900, 1 / FS)
    return np.where((tt % MEASURED_PERIOD_S) < 0.7 * MEASURED_PERIOD_S, 1.0, 0.23), MEASURED_PERIOD_S


_TEMPLATE = None


def _unit():
    """Measured iteration shape, loaded on first use (not at import)."""
    global _TEMPLATE
    if _TEMPLATE is None:
        u, per = _template(); _TEMPLATE = (u, per, len(u) / FS)
    return _TEMPLATE


def group_wave(iter_s, phase_s):
    """One parallel group's normalized power: the measured shape stretched to iter_s, shifted by phase_s."""
    U, U_PER, U_LEN = _unit()
    tau = ((T - phase_s) * (U_PER / iter_s)) % U_LEN
    return np.interp(tau, np.arange(len(U)) / FS, U)


# ------------------------------------------------------------------ level 2-3: groups -> job (lockstep + offsets)
def job_wave(rng, iter_s, groups=8, stages=4, jitter_s=0.03, pipe_s=0.15, ckpt=None, start_s=None, fail=None,
             idle=0.10):
    """Mean over parallel groups (fraction of the job's peak). Lockstep: one common phase, plus a fixed pipeline-stage
    offset and a straggler jitter per group. Events force the whole job to a low level."""
    phase0 = rng.uniform(0, iter_s)
    w = np.zeros(N)
    for g in range(groups):
        w += group_wave(iter_s, phase0 + (g % stages) * pipe_s + rng.normal(0, jitter_s))
    w /= groups
    if ckpt is not None:                           # (period, duration, level, first)
        per, dur, lvl, first = ckpt
        for tc in np.arange(first, A.T_END, per):
            w[(T >= tc) & (T < tc + dur)] = lvl
    if start_s is not None:                        # job launch: idle, then 30 s load/warm-up ramp
        w[T < start_s] = idle
        r = (T >= start_s) & (T < start_s + 30)
        w[r] = idle + (w[r] - idle) * (T[r] - start_s) / 30
    if fail is not None:                           # failure: instant drop to idle, restart after down-time
        tf, down = fail
        w[(T >= tf) & (T < tf + down)] = idle
    return w


def inference_wave(rng, n_rep, cv=0.25, tau=2.0, mean=0.6):
    """Aggregate of n_rep independent replicas: OU process, std cv*mean/sqrt(n_rep)."""
    a = np.exp(-1 / (FS * tau)); s = cv * mean / np.sqrt(n_rep) * np.sqrt(1 - a * a)
    e = rng.normal(0, 1, N // 10) * s
    x = np.empty(N // 10); x[0] = 0.0
    for i in range(1, x.size):                     # 100 Hz OU, then held
        x[i] = a ** 10 * x[i - 1] + e[i] * np.sqrt(10)
    return np.clip(mean + np.repeat(x, 10)[:N], 0.1, 1.0)


def _lag(x, tau):
    return A.lp(x, 1 / (2 * np.pi * tau))


# ------------------------------------------------------------------ level 4-5: facility
def facility(spec, seed=0, it_mw=17.0, cooling=True):
    """spec: list of ("train", share, kwargs) / ("infer", share, n_rep) / ("idle", share). Returns facility MW."""
    rng = np.random.default_rng(seed)
    it = np.zeros(N)
    for item in spec:
        kind, share = item[0], item[1]
        if kind == "train":
            it += share * job_wave(rng, **item[2])
        elif kind == "infer":
            it += share * inference_wave(rng, item[2])
        else:
            it += share * 0.10
    it_W = it_mw * 1e6 * it
    tot = it_W.copy()
    if cooling:
        c = 0.20 * _lag(it_W, 120.0)
        step = 0.20 * it_mw * 1e6 / 4                      # 4 chiller stages
        tot += np.ceil(c / step) * step * 0.5 + c * 0.5    # half staged compressors, half continuous fans/pumps
    return tot


def to_unit(fac_W):
    """make_duty takes P with Pl = 0.5 MW + 20 MW * P."""
    return (fac_W - 0.5e6) / 20e6


@contextmanager
def rack_energy(j_per_gpu, n_gpu):
    old = (A.RACK_J_PER_GPU, A.N_GPU)
    A.RACK_J_PER_GPU, A.N_GPU = j_per_gpu, n_gpu
    try:
        yield
    finally:
        A.RACK_J_PER_GPU, A.N_GPU = old


# ------------------------------------------------------------------ scenarios
def scenarios():
    big = dict(iter_s=6.0, groups=16, stages=4)
    ck = (600.0, 30.0, 0.25, 600.0)
    r = np.random.default_rng(7)
    small = [("train", 1 / 32, dict(iter_s=float(r.uniform(0.5, 4.0)), groups=4, stages=2,
                                    ckpt=(600.0, 20.0, 0.25, float(r.uniform(0, 600))))) for _ in range(32)]
    return {
        "S1_one_big_sync": [("train", 0.95, dict(big, ckpt=ck)), ("idle", 0.05)],
        "S2_one_big_fail_restart": [("train", 0.95, dict(big, ckpt=ck, fail=(400.0, 180.0))), ("idle", 0.05)],
        "S3_one_big_fast_1.2s": [("train", 0.95, dict(iter_s=1.2, groups=16, stages=4, ckpt=ck)), ("idle", 0.05)],
        "S4_four_jobs": [("train", .40, dict(big, ckpt=(600., 30., .25, 600.))),
                         ("train", .30, dict(iter_s=3.0, groups=8, ckpt=(600., 30., .25, 250.))),
                         ("train", .15, dict(iter_s=2.0, groups=8, ckpt=(600., 30., .25, 420.))),
                         ("train", .10, dict(iter_s=1.2, groups=4, start_s=500.0)), ("idle", .05)],
        "S5_four_jobs_ckpt_storm": [("train", .40, dict(big, ckpt=(600., 30., .25, 300.))),
                                    ("train", .30, dict(iter_s=3.0, groups=8, ckpt=(600., 30., .25, 300.))),
                                    ("train", .15, dict(iter_s=2.0, groups=8, ckpt=(600., 30., .25, 300.))),
                                    ("train", .10, dict(iter_s=1.2, groups=4, ckpt=(600., 30., .25, 300.))),
                                    ("idle", .05)],
        "S6_32_small_jobs": small,
        "S7_mixed_train_infer": [("train", .55, dict(big, ckpt=ck)), ("infer", .30, 200)]
                                + [("train", .015, kw) for _, _, kw in small[:10]],
        "S8_inference_only": [("infer", 0.90, 500), ("idle", 0.10)],
    }


# ------------------------------------------------------------------ swing scaling (duty-free, fast)
def band_pp(fac_W):
    return A.pp_window(fac_W) / 1e6


def scaling_study():
    out = {"K_jobs": [], "jitter": [], "gpus_fixed_job": []}
    for K in (1, 2, 4, 8, 16, 32, 64):           # fixed total, K equal independent jobs
        vals = []
        for seed in range(3):
            r = np.random.default_rng(100 + seed)
            spec = [("train", 1 / K, dict(iter_s=float(r.uniform(2.0, 8.0)) if K > 1 else 6.0,
                                         groups=4, stages=1, jitter_s=0.03)) for _ in range(K)]
            vals.append(band_pp(facility(spec, seed=seed, cooling=False)))
        out["K_jobs"].append(dict(K=K, pp5_MW=float(np.mean(vals)), sd=float(np.std(vals))))
    for js in (0.0, 0.1, 0.3, 1.0, 3.0, 100.0):  # one 17 MW job, straggler jitter in s (100 = effectively random)
        spec = [("train", 1.0, dict(iter_s=6.0, groups=32, stages=1, jitter_s=js))]
        out["jitter"].append(dict(jitter_s=js, pp5_MW=band_pp(facility(spec, seed=1, cooling=False))))
    for n_jobs in (1, 2, 4, 8, 16):              # facility grows by adding 2.1 MW jobs of fixed size
        vals = []
        for seed in range(3):
            r = np.random.default_rng(200 + seed)
            spec = [("train", 1.0, dict(iter_s=float(r.uniform(2.0, 8.0)), groups=4, stages=1)) for _ in range(n_jobs)]
            vals.append(band_pp(facility(spec, seed=seed, it_mw=2.125, cooling=False)))
        out["gpus_fixed_job"].append(dict(n_jobs=n_jobs, it_MW=2.125 * n_jobs, pp5_MW=float(np.mean(vals))))
    k = np.array([[r["K"], r["pp5_MW"]] for r in out["K_jobs"]])
    out["slope_vs_K"] = float(np.polyfit(np.log(k[:, 0]), np.log(k[:, 1]), 1)[0])
    g = np.array([[r["n_jobs"], r["pp5_MW"]] for r in out["gpus_fixed_job"]])
    out["slope_vs_size"] = float(np.polyfit(np.log(g[:, 0]), np.log(g[:, 1]), 1)[0])
    return out


# ------------------------------------------------------------------ duty + cost
def cost_job(a):
    name, rack, unit, n_gpu = a
    j = {"none": None, "caps": A.RACK_J_PER_GPU, "bbu": 5000.0}[rack]
    with rack_energy(j or A.RACK_J_PER_GPU, n_gpu):
        duty = A.make_duty(rack=j is not None, fc=0.2, trace=unit)
    st = G.DEFAULT_STUDY
    sm = {mf: G.one((0, {**X.CEN, "magnet_factor": mf}, f"ws_{name}_{rack}", 80), settings=st, duty=duty)["smes"]
          for mf in (0.0, 1.0)}
    sc = {k: A.supercap(duty, 12000, f"k{k}", settings=G.parameters(X.CEN, base=st))["tco_musd"] for k in (1.0, 1.5, 2.0)}
    cyc = duty["_cyc"]; frac_deep = float(np.sum(cyc[cyc[:, 0] > 0.5 * cyc[:, 0].max(), 1]) * A.PER_YR)
    return dict(name=name, rack=rack, E_MJ=duty["E_range_MJ"], P_MW=duty["P_peak_MW"], thru_GWh_yr=duty["thru_GWh_yr"],
                load_pp5_MW=duty["load_pp5_MW"], grid_pp5_MW=duty["grid_pp5_MW"], load_ramp_MW_s=duty["load_max_ramp_MW_s"],
                deep_cycles_yr=frac_deep, n_cycles_yr=float(cyc[:, 1].sum() * A.PER_YR), rack_fc_hz=duty["rack_fc_hz"],
                smes=sm, sc=sc)


def main(*, output_dir):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    units, meta = {}, {}   # anchor (A.P0, caps) checked separately: reproduces SC k1.5 17.03, SMES mf1 18.84
    for i, (name, spec) in enumerate(scenarios().items()):
        fac = facility(spec, seed=i)
        units[name] = to_unit(fac)
        meta[name] = dict(mean_MW=float(fac.mean() / 1e6), max_MW=float(fac.max() / 1e6), min_MW=float(fac.min() / 1e6),
                          raw_pp5_MW=band_pp(fac))
        np.save(out / f"{name}.npy", fac[::20].astype(np.float32))   # 50 Hz copy for plotting
    n_gpu = 17e6 / (A.GPU_KW_ALLIN * 1e3)
    jobs = [(n, "caps", u, n_gpu) for n, u in units.items()]
    jobs += [(n, r, units[n], n_gpu) for n in ("S1_one_big_sync", "S3_one_big_fast_1.2s") for r in ("none", "bbu")]
    with Pool(8) as pool:
        res = pool.map_async(cost_job, jobs, chunksize=1)
        scal = scaling_study()
        rows = res.get()
    result = dict(inputs={k: v for k, v in INPUTS.items()}, meta=meta, rows=rows, scaling=scal, secs=time.time() - t0)
    (out / "ws_traces.json").write_text(json.dumps(result, indent=1, default=str))
    for r in rows:
        print(f"{r['name']:26} {r['rack']:4} E {r['E_MJ']:6.1f} P {r['P_MW']:5.1f} loadpp5 {r['load_pp5_MW']:5.1f} "
              f"SMES mf0/1 {r['smes'][0.0]:6.2f}/{r['smes'][1.0]:6.2f}  SC k1/1.5/2 {r['sc'][1.0]:6.2f}/{r['sc'][1.5]:6.2f}/{r['sc'][2.0]:6.2f}")
    print(json.dumps(scal, indent=1)); print(json.dumps(meta, indent=1))
    print(f"{time.time() - t0:.0f} s")
    return result
