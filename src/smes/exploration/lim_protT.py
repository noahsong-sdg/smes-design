"""Dump of option T designs (LIMITS.md, change 1): the same circuit and limits as option S, 0.9 of the dump voltage."""

from smes.exploration.files import open_input, open_output
import json
from smes.exploration import best_dump as D
from smes.exploration import best_quench as Q

def main():
    des = json.load(open_input("lim_design.json"))["T"]
    out = {}
    for k in ("A T central 800", "B T central 800", "A T central 3000", "B T central 3000"):
        w = des[k]; x = w["x"]; d = D.build(w, 2); m = d["m"]; Vd = x["V_kV"] * 1e3 * .9; d["R0"] = Vd / x["I_A"]; T0 = Q.run(dict(I=x["I_A"], Acu=x["Acu_mm2"] * 1e-6, Ac=w["Ac"], B=w["B"], V=Vd, L=w["L"], L_H=2 * w["E"] / x["I_A"] ** 2 / m), n=3, dx=.01, t_end=4., stop=True)["T_hot"]; out[k] = []
        for case in (1, 2, 3, 4, 5, 6):
            for i in sorted({0, m // 2, m // 4} if case != 3 else {0}): r = D.run(d, case, i, T0, 4000, 11 / 12, .005); out[k].append(r); print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items() if a != "limits"}, "FAIL:", [a for a, b in r["limits"].items() if not b], flush=True)
    json.dump(out, open_output("lim_protT.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
