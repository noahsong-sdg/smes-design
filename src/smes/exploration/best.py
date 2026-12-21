"""Designs A and B of BEST-TWO.md, and the check of the fast model against a fine axisymmetric grid."""

from smes.exploration.files import open_input, open_output
import json
import math
import numpy as np
from smes.exploration import solfast as S

X, M, MU0 = S.X, S.M, S.MU0

CELLS = dict(A=(1e8, 3, 1e8), B=(1e8, 1, 1e8))

STRICT = dict(Rc=1e-3, stekly=1.0)

def design(n, src="duty_map_same_strict.json"):
    P, t, N = CELLS[n]; r = next(q for q in json.load(open_input(src))["rows"] if (q["P"], q["t"], q["N"]) == (P, t, N)); x = r["smes_bottom_up"]["x"]
    e = {k: np.asarray(v).ravel()[..., 0] if k != "parts" and k != "cons" else np.asarray(v)[:, 0] for k, v in S.evaluate(np.array(x)[:, None], P * t, P, N / 20, .5 / t, strict=STRICT).items()}
    d = dict(name=n, x=x, P=P, t=t, N=N, f=.5 / t, duty=min(1, N / 20 * 2 * t / 3.156e7), r1=x[0], r2=x[0] * x[1], h=x[0] * x[2], I=x[3] * 1e3, Acu=x[4] * 1e-6, ns=round(x[5]), V=x[6] * 1e3, s=x[7], low=min(r[k][1] for k in ("supercap", "film", "flywheel", "battery")), central=min(r[k][0] for k in ("supercap", "film", "flywheel", "battery")))
    d.update({k: float(e[k]) for k in ("E", "B", "NI", "Nt", "Ac", "L", "fs", "fc", "Wac", "Q", "tco", "Vc", "Th")}); d["area"] = (d["r2"] - d["r1"]) * 2 * d["h"]; d["J"] = d["NI"] / d["area"]
    d["lay"] = int(math.ceil((d["r2"] - d["r1"]) / math.sqrt(8 * .05 * .25 / max(d["Wac"] / (d["area"] * d["L"]), 1e-3)))); d["L_H"] = 2 * d["E"] / d["I"] ** 2; d["fcu"] = d["Nt"] * (d["Acu"] + d["Ac"]) / d["area"]
    return d

def main():
    out = {}
    for n in CELLS:
        d = design(n); g = []
        for nf in (576, 2304):
            c = X.coil(d["r1"], d["r2"], -d["h"], d["h"], d["NI"], nf); pr, pz, Br, Bz = X.winding_field([c], c); g.append((X.energy([c]), np.hypot(Br, Bz).max(), d["J"] * abs(Bz * pr).max()))
        hf = math.exp(S.SP[2].ev(math.log(d["x"][1]), math.log(d["x"][2]))) * d["NI"] ** 2 / d["r1"] ** 2
        o = {k: d[k] for k in ("E", "B", "NI", "Nt", "Ac", "L", "fs", "fcu", "fc", "Wac", "Q", "tco", "Vc", "Th", "lay", "L_H", "r1", "r2", "h", "low", "J")}
        o["fine"] = dict(E=g[1][0] / d["E"] - 1, B=g[1][1] / d["B"] - 1, hoop=g[1][2] / hf - 1, grid_change=[g[1][k] / g[0][k] - 1 for k in range(3)]); o["copper_t"] = d["Nt"] * d["L"] * d["Acu"] * 8.96; out[n] = o; print(n, o)
    json.dump(out, open_output("best.json", "w"), indent=1)

if __name__ == '__main__':
    main()
