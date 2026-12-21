"""Hybrid storage split by frequency: does SMES win one band inside a hybrid, even though it loses alone?

The central storage power Ps is split by a first-order filter at f_split into a slow part and a fast part. Each part
becomes its own duty (energy swing, peak power, throughput, rainflow cycles; ws_gridrules.from_ps). Two pairings:

  smes_fast   SMES takes the fast part (many shallow cycles, its no-wear strength); supercap takes the slow part.
  smes_slow   SMES takes the slow part (the energy); supercap takes the fast part.

Each part is priced on its own (SMES re-optimised, supercap from the wear model at its central inputs, revised central
prices). The two stores share one grid inverter and one controls package on a common DC link, so the hybrid is
credited the duplicated inverter rating (P_fast + P_slow - P_total) and one controls package.

  smes study run ws_hybrid --output-dir /abs/new-dir
"""
import json
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from smes.integrated import model as M
from smes.integrated.economics import ai_smoothing as AS
from smes.integrated.economics import ws_costs as C
from smes.integrated.economics import ws_gridrules as R
from smes.integrated.economics import ws_wear as W
from smes.integrated.parameters import DEFAULTS

SPLITS_HZ = (0.03, 0.1, 0.3, 1.0, 3.0)


def split(Ps, fc):
    a = np.exp(-2 * np.pi * fc * AS.dt)
    slow = lfilter([1 - a], [1, -a], Ps)
    return slow, Ps - slow


def part(d0, Ps):
    return {**{k: v for k, v in d0.items() if not k.startswith("_") and k not in ("E_range_MJ", "P_peak_MW", "thru_GWh_yr")},
            **R.from_ps(d0["_Pl"], Ps)}


def credit(P_parts, P_tot, q, st):
    m = q["mult"]
    life = q["life"]
    conv = m["converter"] * q["grid"] * max(sum(P_parts) - P_tot, 0) / 1e3
    conv *= 1 + M.pv_replacements(life, settings=st) + q["refurb"] * (1 + st.DISC) ** -10 - M.salvage(life, settings=st)
    return (conv + m["controls"] * st.CONTROLS_USD) / 1e6


def main(*, output_dir, settings=DEFAULTS, maxiter=80):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    from smes.integrated.economics import global_sensitivity as G
    sm0, sc0, st = C.baseline()
    d0 = G.base("central"); q = C.revised(1)
    wear = dict(N_full=1e6, L_cal=11.0, w=0.5, m=3.0, a_rms=0.25)     # centre of ws_wear.sample's ranges

    def price_sc(d):
        Pw = st.MP * d["P_peak_MW"] * 1e6
        bank = W.supercap_mech(d, 12000, wear, settings=st,
                               score=lambda k: C.ledger(sm0, C.sc_entry(k, Pw, st), q, settings=st)["sc"])
        return C.ledger(sm0, C.sc_entry(bank, Pw, st), q, settings=st)["sc"], Pw

    def price_smes(d):
        sm = C.reoptimised_smes(1, d, maxiter)
        return C.ledger(sm, sc0, q, settings=st)["smes"], sm["P_W"]

    pure_sc, P_tot = price_sc(d0)
    pure_sm, _ = price_smes(d0)
    print(f"pure: SMES {pure_sm:.2f}  supercap {pure_sc:.2f}  (central wear inputs)", flush=True)
    rows = []
    for fc in SPLITS_HZ:
        slow, fast = split(d0["_Ps"], fc)
        ds, df = part(d0, slow), part(d0, fast)
        r = dict(f_split_Hz=fc, slow=dict(E_MJ=ds["E_range_MJ"], P_MW=ds["P_peak_MW"]), fast=dict(E_MJ=df["E_range_MJ"], P_MW=df["P_peak_MW"]))
        for name, (d_sm, d_sc) in (("smes_fast", (df, ds)), ("smes_slow", (ds, df))):
            a, Pa = price_smes(d_sm); b, Pb = price_sc(d_sc)
            cr = credit((Pa, Pb), P_tot, q, st)
            r[name] = dict(smes_part=a, sc_part=b, credit=cr, total=a + b - cr, vs_pure_sc=a + b - cr - pure_sc)
            # ideal controller bound: the two parts' peak powers sum exactly to the total (no duplicated converter at all)
            Pm, Pc = d_sm["P_peak_MW"], d_sc["P_peak_MW"]; kk = (P_tot / st.MP / 1e6) / (Pm + Pc)
            ai, _ = price_smes({**d_sm, "P_peak_MW": Pm * kk}); bi, _ = price_sc({**d_sc, "P_peak_MW": Pc * kk})
            ci = st.CONTROLS_USD * q["mult"]["controls"] / 1e6
            r[name]["ideal_total"] = ai + bi - ci; r[name]["ideal_vs_pure_sc"] = ai + bi - ci - pure_sc
        rows.append(r)
        print(f"split {fc:5.2f} Hz  slow {ds['E_range_MJ']:5.1f} MJ/{ds['P_peak_MW']:4.1f} MW  fast {df['E_range_MJ']:5.1f} MJ/{df['P_peak_MW']:4.1f} MW | "
              + "  ".join(f"{k}: {r[k]['smes_part']:.2f}+{r[k]['sc_part']:.2f}-{r[k]['credit']:.2f}={r[k]['total']:.2f} ({r[k]['vs_pure_sc']:+.2f})"
                          for k in ("smes_fast", "smes_slow"))
              + "  ideal: " + " ".join(f"{k} {r[k]['ideal_vs_pure_sc']:+.2f}" for k in ("smes_fast", "smes_slow")), flush=True)
    (out / "ws_hybrid.json").write_text(json.dumps(dict(pure=dict(smes=pure_sm, sc=pure_sc), rows=rows, note=__doc__), indent=1, default=float))
    return rows


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
