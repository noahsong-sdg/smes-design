"""Time instead of a 2026 snapshot: in which install year, if any, does SMES become cheaper?

Price paths (install year Y, 20-year cost from Y, today's dollars):
  REBCO tape $/m (REBCO-PRICE.md): today $18/m; Faraday Factory says price halves per 10x volume, fusion demand points to
    ~$10/m by 2030. slow: -5 %/yr. central: $18 -> $10 by 2030, then -7 %/yr. fast: -20 %/yr. Floor $3/m (judgement).
  Supercap $/kWh (judgement; mature product, Thunder Said Energy ~$10k/kWh today, DOE sees a pathway down):
    slow: flat. central: -3 %/yr. fast: -6 %/yr (sourced; see SC_RATE).
  Converters, both technologies: -2 %/yr (judgement; mostly cancels).
  NbTi conductor: flat (mature commodity), shown for the 100 MW site.

Sites: 20 MW central duty (0.2 Hz, REBCO), and 100 MW under a 0.1 Hz low-pass rule (REBCO and NbTi). Magnet at
bottom-up materials cost (mf 1); revised central cost inputs otherwise; supercap from the wear model at central inputs.

  smes study run ws_time --output-dir /abs/new-dir
"""
import dataclasses
import functools
import json
import os
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from smes.integrated.economics import ws_costs as C
from smes.integrated.economics import ws_wear as W
from smes.integrated.parameters import DEFAULTS

YEARS = (2026, 2028, 2030, 2033, 2036, 2040)
WEAR = dict(N_full=1e6, L_cal=11.0, w=0.5, m=3.0, a_rms=0.25)


def tape(path, y):
    t = y - 2026
    if path == "slow":
        p = 18 * 0.95 ** t
    elif path == "fast":
        p = 18 * 0.80 ** t
    else:
        p = 18 * (10 / 18) ** (min(t, 4) / 4) * 0.93 ** max(t - 4, 0)
    return max(p, 3.0)


# Supercap real price decline per year. Evidence: Maxwell's 2,600 F large cell listed at $54 mid-volume in 2006; a
# 3,000 F cell lists at about $55 (qty 105) at DigiKey in 2026, i.e. ~2.1 -> ~1.8 c/F nominal, ~3 %/yr real. DOE's
# 2023 assessment: materials are 71 % of cell cost; its best funded innovation portfolios cut LCOS 23-26 % over 4-7 yr
# (~4-6 %/yr). Hence flat / 3 % / 6 %.
SC_RATE = dict(slow=0.0, central=0.03, fast=0.06)


def q_year(y, sc_path):
    q = dict(C.revised(1)); t = y - 2026; c = 0.98 ** t
    for k in ("grid", "chop", "dcdc"):
        q[k] *= c
    q["sc_kwh"] *= (1 - SC_RATE[sc_path]) ** t
    return q


@functools.lru_cache(maxsize=2)
def duty(site):
    from smes.integrated.economics import global_sensitivity as G, ws_gridrules as R
    if site == "20MW":
        return G.base("central")
    d0 = G.base("central")
    d = R.ctl(100, 0.1, 1e15)
    return {**{k: v for k, v in d0.items() if not k.startswith("_") and k not in d}, **d}


def smes_job(a):
    site, cond, path, y, maxiter = a
    from smes.integrated.economics import global_sensitivity as G
    base = dataclasses.replace(G.DEFAULT_STUDY, tape_usd_m=tape(path, y) if cond is None else G.DEFAULT_STUDY.tape_usd_m)
    sm = C.reoptimised_smes(1, duty(site), maxiter, q=q_year(y, "central"), base=base, cond=cond)
    return a, sm


def main(*, output_dir, settings=DEFAULTS, maxiter=80):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    sm0, sc0, st = C.baseline()
    jobs = [(site, None, path, y, maxiter) for site in ("20MW", "100MW") for path in ("slow", "central", "fast") for y in YEARS]
    jobs += [("100MW", "NbTi_4K", "flat", y, maxiter) for y in YEARS]
    with Pool(int(os.environ.get("SMES_WORKERS", 8))) as pool:
        SM = dict(pool.map(smes_job, jobs, chunksize=1))
    res = {}
    for site in ("20MW", "100MW"):
        d = duty(site); Pw = st.MP * d["P_peak_MW"] * 1e6
        for scp in ("slow", "central", "fast"):
            sc_by_y = {}
            for y in YEARS:
                q = q_year(y, scp)
                bank = W.supercap_mech(d, 12000, WEAR, settings=st,
                                       score=lambda k: C.ledger(sm0, C.sc_entry(k, Pw, st), q, settings=st)["sc"])
                sc_by_y[y] = (C.sc_entry(bank, Pw, st), q)
            paths = [("REBCO", p) for p in ("slow", "central", "fast")] + ([("NbTi_4K", "flat")] if site == "100MW" else [])
            for cond, tp in paths:
                key = f"{site} {cond} tape-{tp} sc-{scp}"; rows = []
                for y in YEARS:
                    sm = SM[(site, None if cond == "REBCO" else cond, tp, y, maxiter)]
                    e, q = sc_by_y[y]; L = C.ledger(sm, e, q, settings=st)
                    rows.append(dict(year=y, tape_usd_m=tape(tp, y) if cond == "REBCO" else None, sc_usd_kwh=q["sc_kwh"],
                                     smes=L["smes"], sc=L["sc"], gap=L["gap"]))
                g = [r["gap"] for r in rows]; cross = None
                for (y0, g0), (y1, g1) in zip(zip(YEARS, g), zip(YEARS[1:], g[1:])):
                    if g0 >= 0 > g1:
                        cross = y0 + (y1 - y0) * g0 / (g0 - g1); break
                if g[0] < 0:
                    cross = YEARS[0]
                res[key] = dict(rows=rows, crossover_year=cross)
                print(f"{key:40} " + " ".join(f"{r['year']}:{r['gap']:+6.2f}" for r in rows)
                      + f"  crossover {cross:.0f}" if cross else f"{key:40} " + " ".join(f"{r['year']}:{r['gap']:+6.2f}" for r in rows) + "  no crossover by 2040", flush=True)
    (out / "ws_time.json").write_text(json.dumps(dict(cases=res, years=YEARS, note=__doc__), indent=1, default=float))
    return res


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
