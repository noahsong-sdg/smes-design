"""Joint uncertainty: every revised input and every wear input sampled together, then ranked by how much of the gap's
spread it explains.

The one-at-a-time studies vary one input with the others at central. Here each of N Latin-hypercube samples draws all
inputs at once, each uniformly (log-uniform for prices) between the low and high revised case values (ws_costs), plus:
  magnet_x   multiplier on the SMES magnet cost: tape price and build overrun together. 0.7-3.0, log-uniform (judgement: tape at
             $10/m at 1x build gives ~0.7; a FOAK overrun of 3x is common).
  chop/dcdc  correlated via a Gaussian copula (rho = 0.85) so both keep their exact log-uniform marginals while reflecting shared IGBT/margin movement.
  wear       the five mechanism-model inputs over ws_wear.sample's ranges.
SMES keeps the central re-optimised design (re-optimising per sample moves the gap by under $0.1M: ws_headline reopt);
the supercap bank is re-chosen per sample. Importance: standardised rank-regression coefficients (SRRC) on the gap and
their squares' share of explained rank variance.

  smes study run ws_joint --output-dir /abs/new-dir
"""
import json, math, os
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.stats import norm, qmc, rankdata

from smes.integrated.economics import ws_costs as C
from smes.integrated.economics import ws_wear as W
from smes.integrated.parameters import DEFAULTS

LO, HI = C.revised(0), C.revised(2)
SCAL = ["grid", "chop", "dcdc", "dump", "elec", "life", "drop", "cryo", "cryo_svc", "sc_kwh"]
LOG = {"grid", "chop", "dcdc", "dump", "elec", "cryo", "cryo_svc", "sc_kwh"}
MULT = list(LO["mult"])
WEAR = dict(N_full=(5e5, 2e6, "log"), L_cal=(7, 15, "lin"), w=(0, 1, "lin"), m=(2, 4, "lin"), a_rms=(0, 0.5, "lin"))
NAMES = SCAL + ["mult_" + k for k in MULT if k != "controls"] + ["magnet_x"] + ["wear_" + k for k in WEAR]

_G = {}


def _pick(u, lo, hi, log):
    return math.exp(math.log(lo) + u * (math.log(hi) - math.log(lo))) if log else lo + u * (hi - lo)


def _corr_u(u1, u2, rho=0.85):
    """Gaussian copula transform: preserves exact Uniform(0,1) marginal while correlating u2 with u1 at correlation rho."""
    z1 = norm.ppf(np.clip(u1, 1e-9, 1 - 1e-9))
    z2 = norm.ppf(np.clip(u2, 1e-9, 1 - 1e-9))
    return float(norm.cdf(rho * z1 + math.sqrt(1.0 - rho**2) * z2))


def draw(u):
    q = dict(C.revised(1)); i = 0
    for k in SCAL:
        q[k] = _pick(u[i], LO[k], HI[k], k in LOG); i += 1
    # Correlate chopper & DC-DC via Gaussian copula (preserves exact log-uniform marginal for dcdc).
    u_chop = u[SCAL.index("chop")]; u_dcdc = u[SCAL.index("dcdc")]
    q["dcdc"] = _pick(_corr_u(u_chop, u_dcdc, rho=0.85), LO["dcdc"], HI["dcdc"], True)
    q["mult"] = dict(q["mult"])
    for k in MULT:
        if k == "controls":
            continue
        q["mult"][k] = _pick(u[i], LO["mult"][k], HI["mult"][k], False); i += 1
    # Realistic magnet multiplier [0.7, 3.0]: 0.7x = volume tape at 1x build, 3.0x = FOAK build overrun (avoids 50% sub-materials mass).
    mx = _pick(u[i], 0.7, 3.0, True); i += 1
    wear = {}
    for k, (lo, hi, sc) in WEAR.items():
        wear[k] = _pick(u[i], lo, hi, sc == "log"); i += 1
    return q, mx, wear


def _init(sm, sc0, st, d):
    _G.update(sm=sm, sc0=sc0, st=st, d=d)


def _eval(u):
    sm, sc0, st, d = _G["sm"], _G["sc0"], _G["st"], _G["d"]
    q, mx, wear = draw(u)
    smx = dict(sm, mag=sm["mag"] * mx)
    bank = W.supercap_mech(d, 12000, wear, settings=st, score=lambda k: C.ledger(smx, C.sc_entry(k, sc0["P_W"], st), q, settings=st)["sc"])
    L = C.ledger(smx, C.sc_entry(bank, sc0["P_W"], st), q, settings=st)
    return L["smes"], L["sc"], L["gap"]


def main(*, output_dir, settings=DEFAULTS, n=3000):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    from smes.integrated.economics import global_sensitivity as G
    _, sc0, st = C.baseline(); d = G.base("central")
    sm = C.reoptimised_smes(1, d, 80)
    U = qmc.LatinHypercube(len(NAMES), seed=11).random(n)
    with Pool(int(os.environ.get("SMES_WORKERS", os.cpu_count() or 4)), initializer=_init, initargs=(sm, sc0, st, d)) as pool:
        res = np.array(pool.map(_eval, list(U), chunksize=25))
    gap = res[:, 2]
    # Rank against the realized correlated dcdc draw (not the raw independent uniform coordinate).
    U_real = U.copy()
    ic, idc = SCAL.index("chop"), SCAL.index("dcdc")
    U_real[:, idc] = [_corr_u(u[ic], u[idc], rho=0.85) for u in U]
    X = np.column_stack([rankdata(U_real[:, j]) for j in range(len(NAMES))]); y = rankdata(gap)
    X = (X - X.mean(0)) / X.std(0); y = (y - y.mean()) / y.std()
    b = np.linalg.lstsq(X, y, rcond=None)[0]; r2 = float(1 - ((y - X @ b) ** 2).mean())
    share = b ** 2 / (b ** 2).sum()
    rank = sorted(zip(NAMES, b.tolist(), share.tolist()), key=lambda t: -abs(t[1]))
    pct = [float(x) for x in np.percentile(gap, [5, 25, 50, 75, 95])]
    summ = dict(n=n, gap_p5_25_50_75_95=pct, p_smes_cheaper=float(np.mean(gap < 0)), rank_r2=r2,
                smes_p5_50_95=[float(x) for x in np.percentile(res[:, 0], [5, 50, 95])],
                sc_p5_50_95=[float(x) for x in np.percentile(res[:, 1], [5, 50, 95])])
    print(f"n {n}: gap p5 {pct[0]:+.2f}  p50 {pct[2]:+.2f}  p95 {pct[4]:+.2f}  P(SMES cheaper) {summ['p_smes_cheaper']:.1%}  rank R2 {r2:.2f}")
    for nm, bb, sh in rank[:12]:
        print(f"  {nm:16} SRRC {bb:+.2f}  share {sh:5.1%}")
    # what would SMES need: conditional win rate in the cheapest-magnet decile
    mxcol = NAMES.index("magnet_x"); lowm = U[:, mxcol] < 0.1
    summ["p_smes_cheaper_cheapest_magnet_decile"] = float(np.mean(gap[lowm] < 0))
    print(f"  P(SMES cheaper | magnet_x in its cheapest 10 %) {summ['p_smes_cheaper_cheapest_magnet_decile']:.1%}")
    (out / "ws_joint.json").write_text(json.dumps(dict(summary=summ, ranking=[dict(name=a, srrc=b_, share=c) for a, b_, c in rank],
                                                       note=__doc__), indent=1, default=float))
    return summ


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
