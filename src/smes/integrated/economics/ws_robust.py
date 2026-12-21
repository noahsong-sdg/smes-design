"""Optimiser robustness: is the +$1.6M headline an artefact of one differential-evolution run?

The central SMES design is re-optimised (revised central prices, central duty) with 6 seeds at the standard settings
(maxiter 80, popsize 8), then with 24 polished multi-starts, and with more effort (maxiter 300, popsize 20), with and without a Nelder-Mead polish. Each design is
priced in the ledger against the central supercap (wear model, central wear inputs). The spread across runs is the
optimiser's contribution to the uncertainty; the best design found is the fairest SMES number.

  smes study run ws_robust --output-dir /abs/new-dir
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path

import numpy as np

from smes.integrated.economics import ws_costs as C
from smes.integrated.economics import ws_wear as W
from smes.integrated.parameters import DEFAULTS

RUNS = [dict(seed=s, maxiter=80, popsize=8, polish=False) for s in range(1, 7)] + \
       [dict(seed=s, maxiter=80, popsize=8, polish=True) for s in range(1, 25)] + \
       [dict(seed=s, maxiter=300, popsize=20, polish=False) for s in (1, 2, 3)] + \
       [dict(seed=s, maxiter=300, popsize=20, polish=True) for s in (1, 2, 3)]
WEAR = dict(N_full=1e6, L_cal=11.0, w=0.5, m=3.0, a_rms=0.25)


def _run(r):
    from smes.integrated.economics import global_sensitivity as G
    d = G.base("central")
    sm = C.reoptimised_smes(1, d, r["maxiter"], seed=r["seed"], popsize=r["popsize"], polish=r["polish"])
    return r, sm


def main(*, output_dir, settings=DEFAULTS):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    from smes.integrated.economics import global_sensitivity as G
    _, sc0, st = C.baseline(); d = G.base("central"); q = C.revised(1)
    with Pool(int(os.environ.get("SMES_WORKERS", os.cpu_count() or 4))) as pool:
        res = pool.map(_run, RUNS)
    rows = []
    for r, sm in res:
        bank = W.supercap_mech(d, 12000, WEAR, settings=st, score=lambda k: C.ledger(sm, C.sc_entry(k, sc0["P_W"], st), q, settings=st)["sc"])
        L = C.ledger(sm, C.sc_entry(bank, sc0["P_W"], st), q, settings=st)
        rows.append({**r, "smes": L["smes"], "sc": L["sc"], "gap": L["gap"], "V_kV": sm["V_V"] / 1e3, "s_min": sm["s_min"], "magnet_musd": sm["mag"] / 1e6})
        print(f"seed {r['seed']} maxiter {r['maxiter']:3d} pop {r['popsize']:2d} polish {r['polish']!s:5}  SMES {L['smes']:.3f}  gap {L['gap']:+.3f}  "
              f"V {sm['V_V']/1e3:.1f} kV  s {sm['s_min']:.2f}  magnet ${sm['mag']/1e6:.2f}M", flush=True)
    g = np.array([r["gap"] for r in rows]); std = g[:6]; ms = g[6:30]
    summ = dict(standard_spread_musd=float(std.max() - std.min()), standard_mean=float(std.mean()), best_gap=float(g.min()),
                best_run=rows[int(g.argmin())], multistart24_best=float(ms.min()), multistart24_p50=float(np.median(ms)))
    print(f"standard runs: gap {std.mean():+.3f} (spread {summ['standard_spread_musd']:.3f}); best found anywhere {g.min():+.3f}")
    (out / "ws_robust.json").write_text(json.dumps(dict(rows=rows, summary=summ, note=__doc__), indent=1, default=float))
    return rows


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
