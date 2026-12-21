"""DC power architecture: does an 800 V or medium-voltage DC campus bus change SMES vs supercaps?

The AC baseline gives each store its own grid inverter. On a DC bus the site's shared rectifier is already paid for,
so a store needs only its DC stage. What that stage must do differs by technology:

  ac            reference: both behind a grid inverter (revised prices, re-optimised SMES, wear-model supercap).
  dc800_direct  800 V bus. Supercap DC-DC to the bus, no inverter. SMES chopper straight on the bus, so the coil voltage
                is capped at 0.8 kV and the current is high (re-optimised under that cap).
  dc800_iso     800 V bus. SMES keeps its ~10 kV link through an isolated step-up DC-DC priced like the grid inverter
                (judgement: a medium-voltage solid-state transformer costs about what an inverter does), 1 % loss.
  mvdc          10 kV DC campus bus. SMES chopper straight on the bus (no inverter). The supercap bank (about 1 kV)
                needs an isolated high-ratio stage, priced like the grid inverter, 1 % loss.
  mvdc_sc_stacked  10 kV DC bus, but the supercap bank is stacked to ~10 kV in series so a non-isolated DC-DC suffices
                (no extra cost for string insulation or balancing: optimistic for supercaps). Brackets the mvdc case.

Same revised cost cases as ws_costs; each supercap bank re-chosen per wear sample under each layout's prices.

  smes study run ws_dc --output-dir /abs/new-dir
"""
import dataclasses
import json
from pathlib import Path

import numpy as np

from smes.integrated.economics import ws_costs as C
from smes.integrated.economics import ws_wear as W
from smes.integrated.parameters import DEFAULTS

CASES = ("low", "central", "high")
ISO_LOSS = 0.010     # isolated DC-DC stage loss per pass (judgement, as the supercap DC-DC)
# Isolated DC-DC price relative to the grid inverter, $/kW. Sources bracket it: CIGRE/Springer "DC-DC converters for
# DC grids" puts an isolated DC-DC at ~2 pu of a same-rated MMC converter (non-isolated 1.1-1.3 pu); an offshore-hydrogen
# review gives DAB EUR150-250/kW against an AC-DC front end at EUR300-450/kW (~0.5x). Swept, not assumed.
# Volume EV-charger power modules (PFC + isolated SiC DC-DC, 15-40 kW, ~97.5 %) sell for ~$20-29/kW at module level,
# 0.2-0.26x the $110/kW central inverter; they are ~1 kV units that a 10 kV stage would stack in series. Hence 0.25x.
ISO_FACTOR = (0.25, 0.5, 1.0, 2.0)


def layouts(q):
    """Per layout: (SMES input set, SMES optimiser extras, SMES V cap kV, supercap input set, supercap inverter loss)."""
    none = dict(q, grid=0.0, inv=0.0)
    # 800 V direct bus uses 1.7 kV-class IGBTs (935 V DC working, ~1.5 V drop) rather than 3.3/6.5 kV devices.
    dc800_sm = dict(none, dev_v_dc=1700.0 * 0.55, drop=1.5)
    out = {
        "ac": (q, {}, 10.0, q, q["inv"]),
        "dc800_direct": (dc800_sm, {"inv_loss": 0.0}, 0.8, none, 0.0),
        "mvdc_sc_stacked": (none, {"inv_loss": 0.0}, 10.0, none, 0.0),
    }
    for k in ISO_FACTOR:                                  # isolated stage priced at k x the grid inverter $/kW
        iso = dict(q, grid=q["grid"] * k, inv=ISO_LOSS)
        tag = "" if k == 1.0 else f"@{k:g}x"
        out["dc800_iso" + tag] = (iso, {"inv_loss": ISO_LOSS}, 10.0, none, 0.0)
        out["mvdc" + tag] = (none, {"inv_loss": 0.0}, 10.0, iso, ISO_LOSS)
    return out


def main(*, output_dir, settings=DEFAULTS, n=60, maxiter=80):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    from smes.integrated.architectures import archs as A
    from smes.integrated.economics import global_sensitivity as G, ws_voltage as WV
    sm0, sc0, st = C.baseline()
    d = G.base("central")
    P = W.sample(n)
    pct = lambda a: [float(x) for x in np.percentile(a, [5, 50, 95])]
    res = {}
    for c, name in enumerate(CASES):
        q = C.revised(c); res[name] = {}
        for lay, (qs, extra, vmax, qc, inv_c) in layouts(q).items():
            base = dataclasses.replace(G.DEFAULT_STUDY, V_MAX_V=vmax * 1e3)
            # Include voltage adders inside the optimiser objective and post-hoc ledger consistently.
            fin0, one0, cap = A.finish, G.one, {}
            def fin(r, *a, settings=None, **k):
                o_fin = fin0(r, *a, settings=settings, **k)
                if o_fin is not None:
                    o_fin = dict(o_fin)
                    o_fin["tco_musd"] = o_fin["tco_musd"] + WV.adders(
                        o_fin, settings, mag_mult=qs["mult"]["magnet"], conv_mult=qs["mult"]["converter"],
                        pcs_life=qs["life"], refurb=qs["refurb"], include_om=True)["total"]
                return o_fin
            def one(*a, **k):
                cap["o"], cap["p"] = one0(*a, **k), a[0][1]
                return cap["o"]
            A.finish, G.one = fin, one
            try:
                sm = C.reoptimised_smes(c, d, maxiter, q=qs, extra=extra, base=base)
            finally:
                A.finish, G.one = fin0, one0
            ad_pv = WV.adders(cap["o"], G.parameters(cap["p"], base=base),
                              mag_mult=qs["mult"]["magnet"], conv_mult=qs["mult"]["converter"],
                              pcs_life=qs["life"], refurb=qs["refurb"], include_om=True)["total"]
            stc = dataclasses.replace(st, INV_LOSS=inv_c)
            rows = []
            for p in P:
                bank = W.supercap_mech(d, 12000, p, settings=stc,
                                       score=lambda k: C.ledger(sm, C.sc_entry(k, sc0["P_W"], st), qc, settings=st)["sc"])
                e = C.sc_entry(bank, sc0["P_W"], st)
                rows.append((C.ledger(sm, e, qs, settings=st)["smes"] + ad_pv, C.ledger(sm, e, qc, settings=st)["sc"]))
            smes = rows[0][0]; scs = np.array([r[1] for r in rows]); gap = smes - scs
            res[name][lay] = dict(smes=smes, sc_p5_50_95=pct(scs), gap_p5_50_95=pct(gap), p_smes_cheaper=float(np.mean(gap < 0)),
                                  smes_V_kV=sm["V_V"] / 1e3, smes_I_kA=sm["P_W"] / (sm["s_min"] * sm["V_V"]) / 1e3, smes_s_min=sm["s_min"],
                                  smes_conv_loss_kW=C.ledger(sm, e, qs, settings=st)["conv_kW"], voltage_adder_musd=float(ad_pv))
            r = res[name][lay]
            print(f"{name:8} {lay:13} SMES {smes:6.2f}  SC {r['sc_p5_50_95'][1]:6.2f}  gap {r['gap_p5_50_95'][1]:+5.2f} "
                  f"({r['gap_p5_50_95'][0]:+.2f} to {r['gap_p5_50_95'][2]:+.2f})  P(SMES) {r['p_smes_cheaper']:.0%}  "
                  f"coil {r['smes_V_kV']:.1f} kV {r['smes_I_kA']:.1f} kA  conv loss {r['smes_conv_loss_kW']:.0f} kW", flush=True)
    (out / "ws_dc.json").write_text(json.dumps(dict(cases=res, n=n, iso_loss=ISO_LOSS, iso_factor=ISO_FACTOR, note=__doc__), indent=1, default=float))
    return res


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
