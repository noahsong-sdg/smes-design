"""Protection cost in the optimization (BEST-TWO.md): central winding cost, options S and V, low, central and high; all 100 MW cells and designs A and B."""

from smes.exploration.files import open_input, open_output
import json
import sys
from smes.exploration import best
from smes.exploration import best_repair as R

def main():
    rows = json.load(open_input("best_map.json"))
    out = dict(cells=[], designs={})
    for e in rows:
        P, t, N = e["P"], e["t"], e["N"]; c = dict(P=P, t=t, N=N, low=e["low"], central=e["central"])
        for q in (800., 3e3):
            for pr in (f"{o} {l}" for o in "SV" for l in R.PROT):
                o = [R.opt(P * t, P, N / 20, min(.5 / t, 1e3), seed=k, gens=600, q_rec=q, wind="central", prot=pr) for k in (0, 1)]; b = min((z for z in o if z["ok"]), key=lambda z: z["tco"], default=None); c[f"{pr} {q:g}"] = b and b["tco"] / 1e6
                for n, cell in best.CELLS.items():
                    if (P, t, N) == cell: out["designs"][f"{n} {pr} {q:g}"] = dict(b, seeds=[z["tco"] / 1e6 for z in o])
        out["cells"].append(c); print(P, t, N, flush=True)
    json.dump(out, open_output("best_prot.json", "w"), indent=1)
    for k, d in out["designs"].items(): x = d["x"]; print(k, "%.2f" % (d["tco"] / 1e6), "seeds", [round(v, 2) for v in d["seeds"]], "prot $M %.2f loss kW %.0f" % (d["prot_usd"] / 1e6, d["prot_w"] / 1e3), "km %.0f I %.0f m %d V %.1f s %.2f scu %.0f E %.0f" % (d["km"], x["I_A"], round(x["m"]), x["V_kV"], x["s"], d["scu"] / 1e6, d["E"] / 1e6))
    for q in ("800", "3000"):
        for l in R.PROT: g = [(c, min(v for v in (c[f"S {l} {q}"], c[f"V {l} {q}"]) if v)) for c in out["cells"] if c[f"S {l} {q}"] or c[f"V {l} {q}"]]; print(q, l, "below central", [(c["t"], c["N"], round(v, 1), round(c["central"], 1)) for c, v in g if v < c["central"]], "below low", [(c["t"], c["N"], round(v, 1), round(c["low"], 1)) for c, v in g if v < c["low"]])

if __name__ == '__main__':
    main()
