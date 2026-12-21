"""Rack-level storage as competitor and complement to facility SMES (studies/economics/workstreams/rackcaps.md).

Rack tiers (per GPU; a GB300 NVL72 rack = 72 GPUs, ~1.8 kW facility IT per GPU in ai_smoothing.py):
  none   : no rack storage.
  psu    : GB300 power-shelf electrolytics, 65 J/GPU, 50 % usable (exactly ai_smoothing.RACK_*). No power cap
           of its own (the PSUs carry full rack power). Bundled in the rack price: $0 extra to the buyer.
  lic1   : one Delta-class lithium-ion-capacitor "power capacitance shelf", 15 s at 20 kW = 300 kJ per rack,
           75 % usable (judgement), power limited to 20 kW per rack.
  licN   : LIC shelves sized to carry the whole rack swing (ceil(rack swing / 20 kW) shelves per rack).
Rack storage is applied to a fraction `adopt` of racks (0..1); the rest pass the raw load. The facility grid controller
(ai_smoothing.make_duty, 0.2 Hz, 10 MW/s) then sizes the facility store on the residual.
Firmware-only option: GPU power floor (ai_smoothing burn) with PSU caps, no storage at all.

  PYTHONPATH=src python -c "from smes.integrated.economics import ws_rackcaps as W; W.main(output_dir='...')"
"""
import json
import math
import time
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from smes.integrated import model as M
from smes.integrated.economics import ai_smoothing as AS
from smes.integrated.economics import crossover as X
from smes.integrated.economics import favorable as FV
from smes.integrated.economics import global_sensitivity as G
from smes.integrated.parameters import DEFAULTS

GPU_PER_RACK = 72                       # NVL72 (NVIDIA product name)
LIC_SHELF_J, LIC_SHELF_W = 300e3, 20e3  # Delta power capacitance shelf: 15 s hold-up at 20 kW (Delta data-center page)
LIC_USABLE = 0.75                       # JUDGEMENT: LIC 3.8 -> ~2.5 V window
LIC_SHELF_USD = (8e3, 15e3, 30e3)       # GUESS: no public price; ~$25-100/kJ LIC module + shelf electronics
TIERS = ("none", "psu", "lic1", "licN")
ADOPT = (0.0, 0.25, 0.5, 0.75, 1.0)
TRACES = ("central", "iter1")           # synthetic training trace; 1 s lockstep square wave (favorable.py)
MF = (0.0, 1.0)
SC_USD, SC_K = 12000.0, 1.5             # central supercap (RESULTS.md headline)
BBU_CYCLES = (1000.0, 3000.0)           # JUDGEMENT: Li-ion BBU full-equivalent cycle life (backup cells, not cycling cells)
BBU_USD_PER_KWH = 600.0                 # GUESS: ORv3 BBU shelf incl. electronics, $/kWh of cell energy


def raw_pu(trace):
    return AS.P0 if trace == "central" else FV.trace(f"iter{trace[4:]}")


def rack_store(Pl, J_per_gpu, usable, W_per_gpu):
    """Per-unit rack filter on the facility load Pl (W): lowest LP corner whose energy fits; store power clipped.
    Returns (load seen upstream, corner Hz, store full-equivalent cycles per year)."""
    E = J_per_gpu * AS.N_GPU * usable
    Plim = W_per_gpu * AS.N_GPU if W_per_gpu else np.inf
    for fr in np.geomspace(0.02, 200, 100):
        s = np.clip(Pl - AS.lp(Pl, fr), -Plim, Plim)
        e = np.cumsum(s) * AS.dt
        if e.max() - e.min() <= E:
            fec = float(np.sum(np.abs(s))) * AS.dt / 2 * AS.PER_YR / (J_per_gpu * AS.N_GPU)
            return Pl - s, float(fr), fec
    return Pl, None, 0.0


def tier_params(tier, Pl):
    if tier == "psu":
        return AS.RACK_J_PER_GPU, AS.RACK_USABLE, None, 0
    swing_rack = (Pl.max() - Pl.min()) / AS.N_GPU * GPU_PER_RACK
    n = 1 if tier == "lic1" else math.ceil(swing_rack / LIC_SHELF_W)
    return n * LIC_SHELF_J / GPU_PER_RACK, LIC_USABLE, n * LIC_SHELF_W / GPU_PER_RACK, n


_CACHE = {}


def duty(trace, tier, adopt, floor=0.0):
    key = (trace, tier, adopt, floor)
    if key in _CACHE:
        return _CACHE[key]
    P = np.maximum(raw_pu(trace), floor)
    Pl = 0.5e6 + 20e6 * P
    info = dict(rack_fc_hz=None, shelves_per_rack=0, rack_fec_yr=0.0, rack_J_per_kW=0.0)
    if tier != "none" and adopt > 0:
        J, u, W, n = tier_params(tier, Pl)
        y, fc, fec = rack_store(Pl, J, u, W)
        P = (1 - adopt) * P + adopt * (y - 0.5e6) / 20e6
        info = dict(rack_fc_hz=fc, shelves_per_rack=n, rack_fec_yr=fec, rack_J_per_kW=J / AS.GPU_KW_ALLIN)
    d = AS.make_duty(0.0, False, trace=P)          # floor already applied; waste below recomputed
    d["waste_MW"] = 20.0 * float(np.mean(np.maximum(raw_pu(trace), floor) - raw_pu(trace)))
    d.update(info)
    _CACHE[key] = d
    return d


def job(a, *, settings=DEFAULTS):
    trace, tier, adopt, mf = a
    d = duty(trace, tier, adopt)
    r = G.one((0, {**X.CEN, "magnet_factor": mf, "cond": "REBCO20", "tape_usd_m": 18.0}, "x", 80), settings=settings, duty=d)
    return dict(trace=trace, tier=tier, adopt=adopt, mf=mf, smes=r["smes"], viol=r["viol"])


def main(*, output_dir, settings=DEFAULTS):
    out_dir = Path(output_dir); out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    cs = G.parameters(X.CEN, base=settings)
    ann = M.annuity(settings=cs)
    n_racks = AS.N_GPU / GPU_PER_RACK
    cases = [(tr, ti, a) for tr in TRACES for ti in TIERS for a in (ADOPT if ti != "none" else (0.0,))]
    rows = []
    for tr, ti, a in cases:
        d = duty(tr, ti, a)
        sc = AS.supercap(d, SC_USD, f"k{SC_K}", settings=cs)["tco_musd"] if d["E_range_MJ"] > 0.05 else 0.0
        n_sh = d["shelves_per_rack"]
        rack_musd = {f"{int(p/1e3)}k": a * n_racks * n_sh * p * settings.MULT / 1e6 for p in LIC_SHELF_USD}
        rows.append(dict(trace=tr, tier=ti, adopt=a, E_MJ=d["E_range_MJ"], P_MW=d["P_peak_MW"], load_pp5_MW=d["load_pp5_MW"],
                         thru_GWh_yr=d["thru_GWh_yr"], rack_fc_hz=d["rack_fc_hz"], shelves_per_rack=n_sh,
                         rack_J_per_kW=d["rack_J_per_kW"], rack_fec_yr=d["rack_fec_yr"], sc_facility_musd=sc,
                         rack_musd=rack_musd, compliant_without_facility=d["load_pp5_MW"] <= AS.GRID_PP_LIMIT_MW))
        print(f"{tr:7} {ti:4} a={a:.2f}  fc_rack {d['rack_fc_hz']}  shelves {n_sh}  E {d['E_range_MJ']:6.2f} MJ  P {d['P_peak_MW']:5.2f} MW  "
              f"pp5 {d['load_pp5_MW']:5.2f}  SC ${sc:5.2f}M  rack ${rack_musd['15k']:5.2f}M  FEC/yr {d['rack_fec_yr']:.2e}", flush=True)
    print("duties %.0f s" % (time.time() - t0), flush=True)

    jobs = [(tr, ti, a, mf) for tr, ti, a in cases if ti in ("none", "psu", "lic1") and a in (0.0, 0.5, 1.0) for mf in MF]
    with Pool(8) as p:
        S = p.map(partial(job, settings=settings), jobs, chunksize=1)
    for r in rows:
        for s in S:
            if (s["trace"], s["tier"], s["adopt"]) == (r["trace"], r["tier"], r["adopt"]):
                r[f"smes_mf{s['mf']:g}"] = s["smes"]
    print("SMES %.0f s" % (time.time() - t0), flush=True)

    # BBU used as smoother: wear on the rack swing it would carry if sized like licN energy
    bbu = []
    for tr in TRACES:
        d = duty(tr, "licN", 1.0)
        for c in BBU_CYCLES:
            bbu.append(dict(trace=tr, cycles=c, fec_yr=d["rack_fec_yr"], life_yr=c / max(d["rack_fec_yr"], 1e-9)))

    # firmware only: GPU power floor, PSU caps on, no storage
    fw = []
    for tr in TRACES:
        for f in (0.5, 0.7, 0.8, 0.9, 0.95):
            d = AS.make_duty(f, True, trace=raw_pu(tr) if tr != "central" else None, settings=cs)
            burn = d["waste_MW"] * 1e3 * AS.PUE_WASTE * 8760 * cs.ELEC * ann / 1e6
            fw.append(dict(trace=tr, floor=f, waste_MW=d["waste_MW"], burn_musd=burn, load_pp5_MW=d["load_pp5_MW"],
                           E_MJ=d["E_range_MJ"], compliant=d["load_pp5_MW"] <= AS.GRID_PP_LIMIT_MW))
            print(f"firmware {tr:7} floor {f:.2f}  burn {d['waste_MW']:.2f} MW ${burn:.1f}M  pp5 {d['load_pp5_MW']:.1f} MW  E {d['E_range_MJ']:.2f} MJ", flush=True)

    res = dict(assumptions=dict(N_GPU=AS.N_GPU, n_racks=n_racks, gpu_kw=AS.GPU_KW_ALLIN, psu_J_per_gpu=AS.RACK_J_PER_GPU,
                                psu_usable=AS.RACK_USABLE, lic_shelf_J=LIC_SHELF_J, lic_shelf_W=LIC_SHELF_W, lic_usable=LIC_USABLE,
                                lic_shelf_usd=LIC_SHELF_USD, mult=settings.MULT, sc_usd_kwh=SC_USD, sc_k=SC_K, tape_usd_m=18.0,
                                bbu_cycles=BBU_CYCLES, annuity=ann),
               rows=rows, smes=S, bbu=bbu, firmware=fw, secs=time.time() - t0)
    (out_dir / "ws_rackcaps.json").write_text(json.dumps(res, indent=1, default=float))
    print("done %.0f s" % (time.time() - t0))
