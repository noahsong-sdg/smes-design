"""Built (or final-design) SMES coils: inductance, energy and peak field from published dimensions only."""

from smes.exploration.files import open_output
import sys
import json
import math
import numpy as np
from smes.integrated.architectures import axisym as X

MC = [("BPA 30 MJ, table II", 1.33, 1.73, 1.15, 900, 4900, "LA-7701-PR (1978), table II: mean radius 1.53 m, thickness 0.40 m, height 1.15 m"),
      ("BPA 30 MJ, table I", 1.32, 1.74, 1.15, 900, 4900, "LA-7701-PR table I: thickness 0.42 m (height not legible, table II value)"),
      ("Chubu 1 MVA", .19, .35, .554, 6 * 49 * 18, 500, "search summary: ID 0.38, OD 0.70, height 0.554 m, 6 x 49 x 18 turns. Target was seen first: not blind"),
      ("Grenoble Bi-2212", .15, .407, .222, None, 315, "arXiv 0812.3639 table 1. No turns: the energy 800 kJ is an input. Peak field was seen: not blind")]

def main():
    out = []
    for n, a, b, h, N, I, src in MC:
        r = {}
        for nf in (576, 2304):
            c = X.coil(a, b, -h / 2, h / 2, 1.0, nf); e = X.energy([c]); pr, pz, Br, Bz = X.winding_field([c], c)
            NI = N * I if N else math.sqrt(8e5 / e)
            r[nf] = dict(L_H=2 * e * N ** 2 if N else None, E_MJ=e * NI ** 2 / 1e6, Bmax_T=float(np.hypot(Br, Bz).max()) * NI, Brmax_T=float(abs(Br).max()) * NI, NI=NI)
        out.append(dict(name=n, src=src, **r[2304], coarse=r[576])); print(n, {k: round(v, 3) for k, v in r[2304].items() if v}, "coarse B", round(r[576]["Bmax_T"], 3))
    json.dump(out, open_output("blind.json", "w"), indent=1)

if __name__ == '__main__':
    main()
