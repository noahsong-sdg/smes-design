"""Combined headline: the sourced cost inputs (ws_costs) and the mechanism wear model (ws_wear) applied together.

Before this, each workstream was measured against the old central model on its own. Here the supercap's bank life
comes from the mechanism wear model (Monte Carlo over its sampled inputs), and both technologies are priced with the
revised cost inputs (low / central / high cases) in the ws_costs line-by-line ledger. The SMES design is held at the
central optimum; each wear sample uses its own cost-optimal supercap bank (size and voltage) from the wear model, since
the wear model's cycling term depends on voltage. Bank choice is optimised under the old prices (first order).
Central duty, REBCO mf 1.

  smes study run ws_headline --output-dir /abs/new-dir
"""
import json
from pathlib import Path

import numpy as np

from smes.integrated.economics import ws_costs as C
from smes.integrated.economics import ws_wear as W
from smes.integrated.parameters import DEFAULTS

CASES = ("low", "central", "high")


def main(*, output_dir, settings=DEFAULTS, n=120, maxiter=80):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    from smes.integrated.economics import global_sensitivity as G
    sm, sc, st = C.baseline()
    d = G.base("central")
    P = W.sample(n)
    q = lambda a: [float(x) for x in np.percentile(a, [5, 50, 95])]
    old = C.ledger(sm, sc, C.OLD, settings=st)
    # check: at the old inputs, the ledger must reproduce the wear model's own totals for every bank
    designs = [W.supercap_mech(d, 12000, p, settings=st) for p in P]
    err = max(abs(C.ledger(sm, C.sc_entry(x, sc["P_W"], st), C.OLD, settings=st)["sc"] - x["tco_musd"]) for x in designs)
    print(f"ledger vs wear model at old inputs: max error ${err:.3f}M")
    grid = {}
    for c, name in enumerate(CASES):
        inputs = C.revised(c)
        res = {}
        # fixed: SMES at the old optimum, banks chosen under old prices.  reopt: both re-chosen under the case's prices.
        sm_re = C.reoptimised_smes(c, d, maxiter)
        for mode, smx in (("fixed", sm), ("reopt", sm_re)):
            rows = []
            for p, x0 in zip(P, designs):
                if mode == "fixed":
                    bank = x0
                else:
                    bank = W.supercap_mech(d, 12000, p, settings=st,
                                           score=lambda k: C.ledger(smx, C.sc_entry(k, sc["P_W"], st), inputs, settings=st)["sc"])
                rows.append(C.ledger(smx, C.sc_entry(bank, sc["P_W"], st), inputs, settings=st))
            gap = np.array([r["gap"] for r in rows])
            res[mode] = dict(smes=rows[0]["smes"], sc_p5_50_95=q([r["sc"] for r in rows]), gap_p5_50_95=q(gap),
                             p_smes_cheaper=float(np.mean(gap < 0)))
        res["smes_reopt_design"] = dict(s_min=sm_re["s_min"], V_kV=sm_re["V_V"] / 1e3, magnet_musd=sm_re["mag"] / 1e6)
        grid[name] = res
    lives = [x["life_yr"] for x in designs]
    result = dict(old_inputs=old, supercap_life_yr_p5_50_95=q(lives), old_life_yr=sc["life"], by_cost_case=grid,
                  ledger_check_max_err_musd=err, old_smes_design=dict(s_min=sm["s_min"], V_kV=sm["V_V"] / 1e3),
                  note="fixed: SMES at the old optimum, supercap bank per wear sample chosen under old prices; "
                       "reopt: SMES re-optimised and each bank re-chosen under the revised prices of the case")
    (out / "ws_headline.json").write_text(json.dumps(result, indent=1, default=float))
    print(f"old inputs: SMES {old['smes']:.2f}  SC {old['sc']:.2f}  gap {old['gap']:+.2f}; old SMES s_min {sm['s_min']:.3f}")
    for k, g in grid.items():
        for mode in ("fixed", "reopt"):
            r = g[mode]
            print(f"{k:8} {mode:6} SMES {r['smes']:.2f}  SC {r['sc_p5_50_95'][1]:.2f}  gap {r['gap_p5_50_95'][1]:+.2f} "
                  f"({r['gap_p5_50_95'][0]:+.2f} to {r['gap_p5_50_95'][2]:+.2f})  P(SMES cheaper) {r['p_smes_cheaper']:.0%}")
        print(f"         reopt SMES design: s_min {g['smes_reopt_design']['s_min']:.3f}, V {g['smes_reopt_design']['V_kV']:.1f} kV")
    return result


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
