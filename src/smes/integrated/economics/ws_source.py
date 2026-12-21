"""Fixing the swing at its source: how much site-level storage is left once GPUs, firmware and racks smooth first?

Choukse et al. 2025 (arXiv 2508.14318, Microsoft/OpenAI/NVIDIA): GB200 firmware can set ramp limits and a minimum power
floor, but the floor tops out at 90 % of TDP, so at least ~20 % of TDP stays as swing; a 90 % floor cost 10.5 % extra
energy in their simulation. Rack storage covers the rest of the fast content. Jensen et al. 2026 (EasyRider, arXiv
2604.15522): rack/row PDU with an LC filter and an LFP battery, about $0.35/W parts cost at 10 kW.

Here: the central duty with its storage swing scaled to a fraction f of today's (what is left after upstream layers),
priced for SMES (re-optimised, revised central prices) and the wear-model supercap. Also priced: the upstream
alternatives that would remove the swing instead, on the same 20-year, 5 % basis.

  smes study run ws_source --output-dir /abs/new-dir
"""
import json
from pathlib import Path

import numpy as np

from smes.integrated import model as M
from smes.integrated.economics import ws_costs as C
from smes.integrated.economics import ws_wear as W
from smes.integrated.parameters import DEFAULTS

FRACTIONS = (1.0, 0.7, 0.5, 0.3, 0.2, 0.1)
CUTOFFS_HZ = (3.0, 1.0, 0.5, 0.3)   # upstream removes all content above this; the site keeps the slower residual
FLOOR_ENERGY = 0.105        # Choukse et al.: extra energy of a 90 % power floor (simulated)
RACK_USD_W = (0.35, 0.60, 1.00)   # EasyRider parts cost; x1.7 and x2.9 for integration and markup (judgement)
RACK_LIFE_YR = 10.0         # EasyRider's harsher-trace battery life estimate


def scaled(d, f):
    out = dict(d)
    for k in ("E_range_MJ", "P_peak_MW", "thru_GWh_yr", "Ps_rms_MW"):
        out[k] = d[k] * f
    out["_e"] = d["_e"] * f; out["_Ps"] = d["_Ps"] * f
    cyc = d["_cyc"].copy(); cyc[:, 0] *= f; out["_cyc"] = cyc
    return out


def main(*, output_dir, settings=DEFAULTS, n=40, maxiter=80):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    from smes.integrated.economics import global_sensitivity as G
    _, sc0, st = C.baseline()
    d0 = G.base("central"); q = C.revised(1)
    P = W.sample(n); pct = lambda a: [float(x) for x in np.percentile(a, [5, 50, 95])]
    ann = M.annuity(settings=st)
    rows = []
    for f in FRACTIONS:
        d = scaled(d0, f)
        sm = C.reoptimised_smes(1, d, maxiter)
        Pw = sc0["P_W"] * f
        sc_tot = []
        for p in P:
            bank = W.supercap_mech(d, 12000, p, settings=st,
                                   score=lambda k: C.ledger(sm, C.sc_entry(k, Pw, st), q, settings=st)["sc"])
            sc_tot.append(C.ledger(sm, C.sc_entry(bank, Pw, st), q, settings=st)["sc"])
        smes = C.ledger(sm, C.sc_entry(bank, Pw, st), q, settings=st)["smes"]
        gap = smes - np.array(sc_tot)
        r = dict(f=f, E_MJ=d["E_range_MJ"], P_MW=d["P_peak_MW"], smes=smes, sc_p5_50_95=pct(sc_tot), gap_p5_50_95=pct(gap),
                 p_smes_cheaper=float(np.mean(gap < 0)), smes_magnet_musd=sm["mag"] / 1e6)
        rows.append(r)
        print(f"f {f:4.2f}  E {r['E_MJ']:5.1f} MJ  P {r['P_MW']:5.1f} MW  SMES {smes:6.2f}  SC {r['sc_p5_50_95'][1]:6.2f}  "
              f"gap {r['gap_p5_50_95'][1]:+5.2f} ({r['gap_p5_50_95'][0]:+.2f} to {r['gap_p5_50_95'][2]:+.2f})  P(SMES) {r['p_smes_cheaper']:.0%}", flush=True)
    # Realistic shape: GPU ramp limits and rack storage take the fastest content first, so the site keeps the low-passed
    # residual of the storage power (a slower, deeper duty), not a uniformly scaled copy.
    from smes.integrated.economics import ws_hybrid as H
    lp = []
    for fc in CUTOFFS_HZ:
        slow, _ = H.split(d0["_Ps"], fc)
        d = H.part(d0, slow)
        sm = C.reoptimised_smes(1, d, maxiter)
        Pw = st.MP * d["P_peak_MW"] * 1e6
        sc_tot = []
        for p in P:
            bank = W.supercap_mech(d, 12000, p, settings=st,
                                   score=lambda k: C.ledger(sm, C.sc_entry(k, Pw, st), q, settings=st)["sc"])
            sc_tot.append(C.ledger(sm, C.sc_entry(bank, Pw, st), q, settings=st)["sc"])
        smes = C.ledger(sm, C.sc_entry(bank, Pw, st), q, settings=st)["smes"]
        gap = smes - np.array(sc_tot)
        r = dict(cutoff_Hz=fc, E_MJ=d["E_range_MJ"], P_MW=d["P_peak_MW"], E_over_P_s=d["E_range_MJ"] / d["P_peak_MW"],
                 smes=smes, sc_p5_50_95=pct(sc_tot), gap_p5_50_95=pct(gap), p_smes_cheaper=float(np.mean(gap < 0)))
        lp.append(r)
        print(f"lowpass {fc:4.1f} Hz  E {r['E_MJ']:5.1f} MJ  P {r['P_MW']:5.1f} MW  E/P {r['E_over_P_s']:.2f} s  SMES {smes:6.2f}  "
              f"SC {r['sc_p5_50_95'][1]:6.2f}  gap {r['gap_p5_50_95'][1]:+5.2f} ({r['gap_p5_50_95'][0]:+.2f} to {r['gap_p5_50_95'][2]:+.2f})  "
              f"P(SMES) {r['p_smes_cheaper']:.0%}", flush=True)
    # upstream alternatives, 20 MW site, central electricity price
    site_MW = 20.0
    floor = FLOOR_ENERGY * site_MW * 1e3 * 8760 * q["elec"] * ann / 1e6
    rack = {u: (u * site_MW * 1e6 * (1 + M.pv_replacements(RACK_LIFE_YR, settings=st)) - u * site_MW * 1e6 * M.salvage(RACK_LIFE_YR, settings=st)) / 1e6
            for u in RACK_USD_W}
    alt = dict(gpu_floor_90pct_musd=floor, rack_storage_musd={str(k): v for k, v in rack.items()})
    print(f"upstream: 90 % power floor (10.5 % energy) ${floor:.1f}M over 20 yr; rack storage at $/W {RACK_USD_W}: "
          + ", ".join(f"${v:.1f}M" for v in rack.values()))
    (out / "ws_source.json").write_text(json.dumps(dict(rows=rows, lowpass=lp, upstream=alt, n=n, note=__doc__), indent=1, default=float))
    return rows


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
