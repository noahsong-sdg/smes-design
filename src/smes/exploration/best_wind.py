"""Winding cost in the optimization: designs A and B, and all 100 MW cells, with low, central and high winding cost (BEST-TWO.md)."""

from smes.exploration.files import open_input, open_output
import json
from smes.exploration import best
from smes.exploration import best_repair as R

def main():
    rows = json.load(open_input("best_map.json"))
    out = dict(cells=[], designs={})
    for e in rows:
        P, t, N = e["P"], e["t"], e["N"]; c = dict(P=P, t=t, N=N, low=e["low"], central=e["central"])
        for q in (800., 3e3):
            for w in R.WIND:
                o = [R.opt(P * t, P, N / 20, min(.5 / t, 1e3), seed=k, gens=600, q_rec=q, wind=w) for k in (0, 1)]; b = min((z for z in o if z["ok"]), key=lambda z: z["tco"], default=None); c[f"{w}_{q:g}"] = b and b["tco"] / 1e6
                for n, cell in best.CELLS.items():
                    if (P, t, N) == cell: out["designs"][f"{n} {w} {q:g}"] = dict(b, seeds=[z["tco"] / 1e6 for z in o])
        out["cells"].append(c)
    json.dump(out, open_output("best_wind.json", "w"), indent=1)
    for k, d in out["designs"].items(): x = d["x"]; print(k, "%.2f" % (d["tco"] / 1e6), "seeds", [round(v, 2) for v in d["seeds"]], "winding $M %.2f" % (d["parts"][-1] / 1e6), "km %.0f I %.0f m %d Cu %.1f mm2 r1 %.2f al %.2f be %.2f s %.2f fs %.2f B %.2f E %.0f" % (d["km"], x["I_A"], round(x["m"]), x["Acu_mm2"], x["r1"], x["alpha"], x["beta"], x["s"], x["fs"], d["B"], d["E"] / 1e6))
    for q in ("800", "3000"):
        for w in R.WIND: k = f"{w}_{q}"; print(k, "below central", sum(bool(c[k]) and c[k] < c["central"] for c in out["cells"]), "below low", [(c["t"], c["N"], round(c[k], 1), round(c["low"], 1)) for c in out["cells"] if c[k] and c[k] < c["low"]])

if __name__ == '__main__':
    main()
