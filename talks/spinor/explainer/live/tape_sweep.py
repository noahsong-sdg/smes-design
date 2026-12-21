"""Tape-price sweep on the headline basis: ws_headline central, re-optimised SMES with the ws_voltage adders inside the
objective (live/headline_design.py; the adders are added to every SMES total), revised(1) inputs, supercap banks re-chosen at revised(1) per wear sample (ws_headline 'reopt'), median over 120 wear banks.
The SMES design is then held fixed; purchased tape (parts conductor) scales linearly with $/m while winding labor stays fixed per km.

  cd smes-design && PYTHONPATH=src:talks/spinor/explainer/live .venv/bin/python talks/spinor/explainer/live/tape_sweep.py
"""
import numpy as np
import headline_design as H
from smes.integrated.economics import ws_costs as C, ws_wear as W, global_sensitivity as G, crossover as X, ai_smoothing as AS

st = G.parameters(X.CEN, base=G.DEFAULT_STUDY); d = G.base("central"); q = C.revised(1)
hd = H.design(); sm, o, cap = hd["sm"], hd["o"], hd
ADD = float(hd["ad"]["total"])       # voltage adders, $M, independent of tape price
mf = q["mult"]["magnet"] / q["mult"]["converter"]
P_W = sm["P_W"]
banks = [W.supercap_mech(d, 12000, p, settings=st, score=lambda k: C.ledger(sm, C.sc_entry(k, P_W, st), q, settings=st)["sc"])
         for p in W.sample(120)]
scs = [C.sc_entry(b, P_W, st) for b in banks]
p0 = G.parameters(cap["p"], base=G.DEFAULT_STUDY).tape_usd_m
km = o["cond_km_equiv"]
print(f"reopt design: {km:.2f} km tape, I {o['NI_MA'] * 1e6 / o['turns']:.0f} A, E {o['E_MJ']:.1f} MJ, B {o['B_peak_T']:.2f} T, "
      f"V {o['V_V'] / 1e3:.2f} kV, tape ${p0}/m")
tape_part = o["parts"]["conductor"]                                         # conductor only (winding labor is fixed per km, matches export_grid.py)
print(f"bare tape {km * 1e3 * p0 / 1e6:.3f} $M, model conductor {o['parts']['conductor'] / 1e6:.3f} $M")
rows = {}
for price in [4, 6, 8, 10, 12, 14, 18, 24, 30]:
    s = dict(sm); s["mag"] = sm["mag"] + tape_part * (price / p0 - 1)
    r = [C.ledger(s, x, q, settings=st) for x in scs]
    g = np.array([z["gap"] for z in r]) + ADD; c = np.median([z["sc"] for z in r])
    rows[price] = (r[0]["smes"] + ADD, c, np.median(g))
    print(f"{price:3} $/m  SMES {r[0]['smes'] + ADD:.3f}  SC {c:.3f}  gap {np.median(g):+.3f}  P(SMES cheaper) {np.mean(g < 0):.0%}")
slope = (rows[30][0] - rows[6][0]) / 24
print(f"slope {slope:.4f} $M per $/m ({slope / (km * 1e3 / 1e6):.2f}x bare), break-even {p0 - rows[p0][2] / slope:.2f} $/m")
