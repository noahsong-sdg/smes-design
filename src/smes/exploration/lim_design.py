"""Design changes 1, 4 and 5 of LIMITS.md: integrated protection (option T), factory modules, larger plants."""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
from smes.exploration import best
from smes.exploration import best_repair as R
from smes.exploration import duty_map as D

C = R.C

YN = lambda P, t, N, **kw: min((q for q in (R.opt(P * t, P, N / 20, min(.5 / t, 1e3), seed=k, gens=600, **kw) for k in (0, 1)) if q["ok"]), key=lambda q: q["tco"], default=None)

def main():
    base = dict(q_rec=800., wind="central")
    out = dict(T={}, modules={}, scale=[])
    comp = lambda P, t, N: [min((D.OTH[k](P, t, N, j) for k in D.OTH)) / 1e6 for j in (False, True)]
    for n, (P, t, N) in best.CELLS.items():
        for q in (800., 3e3):
            for l in R.PROT: w = YN(P, t, N, q_rec=q, wind="central", prot="T " + l); out["T"][f"{n} T {l} {q:g}"] = w; print("T", n, l, q, round(w["tco"] / 1e6, 2), "m", round(w["x"]["m"]), "I", round(w["x"]["I_A"]), "loss kW", round(w["prot_w"] / 1e3), flush=True)
    rows = json.load(open_input("best_map.json"))
    out["T_cells"] = []
    for e in rows: w = YN(e["P"], e["t"], e["N"], prot="T central", **base); out["T_cells"].append(dict(t=e["t"], N=e["N"], low=e["low"], central=e["central"], tco=w and w["tco"] / 1e6))
    print("T cells below central", sum(bool(c["tco"]) and c["tco"] < c["central"] for c in out["T_cells"]), "low", sum(bool(c["tco"]) and c["tco"] < c["low"] for c in out["T_cells"]), flush=True)
    for P, rm in ((1e8, 1e9), (1e7, 1e9), (1e7, 1.8), (5e6, 1.8)):                                                                # modules of the 3 s, 1e8 duty
        for t, N in ((3, 1e8), (1, 1e8)):
            w = YN(P, t, N, prot="T central", r_max=rm, **base); ce, lo = comp(P, t, N); k = f"{P / 1e6:g} MW {t} s r_max {rm:g}"
            if w is None: print(k, "infeasible"); continue
            r = dict(tco=w["tco"] / 1e6, per_100MW=w["tco"] / P * 1e2, low_per_100MW=lo * 1e8 / P, central_per_100MW=ce * 1e8 / P, mag=w["mag"] / 1e6, x=w["x"])
            # parts with learning: magnet, cryostat, cryogenics and protection in the capital cost with 2 % maintenance
            pcs = (.7 * 250e-3 * P + .3 * 250e-3 * P / w["x"]["s"]); learnable = (w["capex"] - C.MULT * (pcs + R.M.CONTROLS_USD)) * 1.4
            for lr in (.95, .90, .85): f = 100 ** math.log2(lr); r[f"learn{lr}"] = (w["tco"] - learnable * (1 - f)) / P * 1e2
            out["modules"][k] = r; print(k, {a: round(b, 1) if isinstance(b, float) else 0 for a, b in r.items() if a != "x"}, "r_out", round(w["x"]["r1"] * w["x"]["alpha"], 2), flush=True)
    for P in (3e8, 1e9):
        for t in D.TS:
            for N in D.NS:
                if N * 2 * t > D.T20: continue
                w = YN(P, t, N, prot="T central", **base); ce, lo = comp(P, t, N); out["scale"].append(dict(P=P, t=t, N=N, tco=w and w["tco"] / 1e6, central=ce, low=lo, x=w and w["x"]))
        z = [c for c in out["scale"] if c["P"] == P]; print("scale", P / 1e6, "cells", len(z), "below central", [(c["t"], c["N"], round(c["tco"]), round(c["central"])) for c in z if c["tco"] and c["tco"] < c["central"]], "below low", [(c["t"], c["N"], round(c["tco"]), round(c["low"])) for c in z if c["tco"] and c["tco"] < c["low"]], flush=True)
    json.dump(out, open_output("lim_design.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
