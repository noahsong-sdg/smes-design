"""Real-trace check: the headline pipeline (revised prices, re-optimised SMES, mechanism-wear supercap) on the eight
bottom-up facility scenarios built from the measured B200 node trace (ws_traces; raw data outside the repo, CC BY-NC-ND).

ws_traces priced these at the original inputs. Here each scenario's duty (rack capacitors on, 0.2 Hz filter) gets the
same treatment as the headline: SMES re-optimised at revised central prices, supercap bank re-chosen per wear sample.

  smes study run ws_validate --output-dir /abs/new-dir   (needs SMES_TRACE_UNITS or /tmp/ai-power-traces/units.npz)
"""
import json, os
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from smes.integrated.economics import ws_costs as C
from smes.integrated.economics import ws_traces as T
from smes.integrated.economics import ws_wear as W
from smes.integrated.parameters import DEFAULTS


def _duty(a):
    i, name, spec = a
    A = T.A
    unit = T.to_unit(T.facility(spec, seed=i))
    with T.rack_energy(A.RACK_J_PER_GPU, 17e6 / (A.GPU_KW_ALLIN * 1e3)):
        d = A.make_duty(rack=True, fc=0.2, trace=unit)
    sm = C.reoptimised_smes(1, d, 80)
    return name, d, sm


def main(*, output_dir, settings=DEFAULTS, n=40):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    _, sc0, st = C.baseline(); q = C.revised(1); P = W.sample(n)
    pct = lambda a: [float(x) for x in np.percentile(a, [5, 50, 95])]
    jobs = [(i, nm, sp) for i, (nm, sp) in enumerate(T.scenarios().items())]
    with Pool(min(len(jobs), int(os.environ.get("SMES_WORKERS", os.cpu_count() or 4)))) as pool:
        res = pool.map(_duty, jobs, chunksize=1)
    rows = []
    for name, d, sm in res:
        Pw = st.MP * d["P_peak_MW"] * 1e6
        scs = []
        for p in P:
            bank = W.supercap_mech(d, 12000, p, settings=st, score=lambda k: C.ledger(sm, C.sc_entry(k, Pw, st), q, settings=st)["sc"])
            scs.append(C.ledger(sm, C.sc_entry(bank, Pw, st), q, settings=st)["sc"])
        smes = C.ledger(sm, C.sc_entry(bank, Pw, st), q, settings=st)["smes"]
        gap = smes - np.array(scs)
        r = dict(name=name, E_MJ=d["E_range_MJ"], P_MW=d["P_peak_MW"], smes=smes, sc_p5_50_95=pct(scs), gap_p5_50_95=pct(gap),
                 p_smes_cheaper=float(np.mean(gap < 0)))
        rows.append(r)
        print(f"{name:26} E {r['E_MJ']:5.1f} MJ  P {r['P_MW']:5.1f} MW  SMES {smes:6.2f}  SC {r['sc_p5_50_95'][1]:6.2f}  "
              f"gap {r['gap_p5_50_95'][1]:+5.2f} ({r['gap_p5_50_95'][0]:+.2f} to {r['gap_p5_50_95'][2]:+.2f})  P(SMES) {r['p_smes_cheaper']:.0%}", flush=True)
    (out / "ws_validate.json").write_text(json.dumps(dict(rows=rows, n=n, note=__doc__), indent=1, default=float))
    return rows


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
