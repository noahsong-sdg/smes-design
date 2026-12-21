"""Dump of one winding with protection (rules in BEST-TWO.md): the counted central designs. If copper fails, one repeat of the optimization with a lower copper limit."""

from smes.exploration.files import open_input, open_output
import json
import sys
import numpy as np
from smes.exploration import best
from smes.exploration import best_repair as R
from smes.exploration import best_quench as Q
from smes.exploration import best_dump as D

def check(w, opt, ndt=4000, fine=2):
    x = w["x"]; d = D.build(w, fine); m = d["m"]; Vd = x["V_kV"] * 1e3 * (.9 if opt == "S" else 1.); d["R0"] = Vd / x["I_A"]; clamp = opt == "V"
    T0 = Q.run(dict(I=x["I_A"], Acu=x["Acu_mm2"] * 1e-6, Ac=w["Ac"], B=w["B"], V=Vd, L=w["L"], L_H=2 * w["E"] / x["I_A"] ** 2 / m), n=3, dx=.01, t_end=4., stop=True)["T_hot"]; res = []
    for case in (1, 2, 3, 4, 5, 6):
        for i in sorted({0, m // 2, m // 4} if case != 3 else {0}): r = D.run(d, case, i, T0, ndt, 11 / 12, .005, clamp); res.append(r); print("   ", {a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items() if a != "limits"}, "FAIL:", [a for a, b in r["limits"].items() if not b], flush=True)
    return dict(m=m, T0=float(T0), Vd=Vd, runs=res, passed=all(r["ok"] for r in res if r["case"] in (1, 3, 5, 6)), over=max((r["copper"] for r in res if r["case"] in (1, 3, 5, 6))))

def main():
    des = json.load(open_input("best_prot.json"))["designs"]
    out = {}
    for n in ("A", "B"):
        P, t, N = best.CELLS[n]
        for q in (800., 3e3):
            for opt in "SV":
                k = f"{n} {opt} central {q:g}"; w = des[k]; lim = 200e6; print(k, "%.2f" % (w["tco"] / 1e6), flush=True); c = check(w, opt); e = out[k] = dict(first=dict(tco=w["tco"] / 1e6, **c))
                if not c["passed"]:
                    lim *= 190 / max(c["over"], 190.); o = [R.opt(P * t, P, N / 20, min(.5 / t, 1e3), seed=s, gens=600, q_rec=q, wind="central", prot=opt + " central", scu_max=lim) for s in (0, 1)]; b = min((z for z in o if z["ok"]), key=lambda z: z["tco"], default=None)
                    if b: print("  repeat, copper limit %.0f MPa: %.2f" % (lim / 1e6, b["tco"] / 1e6), flush=True); e["repeat"] = dict(limit=lim, tco=b["tco"] / 1e6, design=b, **check(b, opt))
    o = [R.opt(1e8 * .3, 1e8, 1e9 / 20, .5 / .3, seed=s, gens=600, q_rec=3e3, wind="central", prot="S central") for s in (0, 1)]
    b = min((z for z in o if z["ok"]), key=lambda z: z["tco"])
    print("100 MW 0.3 s 1e9 S central 3000: %.2f" % (b["tco"] / 1e6), flush=True)
    out["0.3 s 1e9 S central 3000"] = dict(first=dict(tco=b["tco"] / 1e6, design=b, **check(b, "S")))
    json.dump(out, open_output("best_prot_dump.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
