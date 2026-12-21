"""Continue the zero-moment and no-limit shapes at 64, then 96 points, and evaluate at 192 (the grid rule of README study 2)."""

from smes.exploration.files import open_input, open_output
import json
import math
import numpy as np
from scipy.optimize import minimize
from smes.exploration import freeform2 as G
from multiprocessing import Pool

def go(r):
    x = np.array(r["x"]); N, z = r["N"], r["zero"]; tr = []
    for K in (64, 96):
        f, _ = G.build(N, K, zero=z)
        def fun(q): o = f(q); a, b = float(o[0]), np.array(o[1]).ravel(); return (a, b) if np.isfinite(a) and np.isfinite(b).all() else (1e3, 0 * q)
        for _ in range(2): x = minimize(fun, x, jac=True, method="L-BFGS-B", options=dict(maxiter=400, maxfun=600)).x
        tr.append([float(f(x)[2]), float(f(x)[3])])
    f, _ = G.build(N, 192, zero=z); o = f(x); return dict(N=N, zero=z, start=r["start"], fam=r["fam"], trace=tr, am192=float(o[2]), pen192=float(o[3]), J=float(o[4]), dist=float(o[7]), mom=float(o[8]), x=x.tolist())

def main():
    R = json.load(open_input("freeform2.json"))
    J = []
    for z in (False, True):
        for N in (1, 2, 4, 6):
            w = [r for r in R if r["N"] == N and r["zero"] == z and r["fam"] == "free" and r["pen"] < .02]
            J += sorted(w, key=lambda r: min(r["am"], r["am64"]))[:2 if N > 4 else 3]
    with Pool(3) as p: O = p.map(go, J, chunksize=1)
    for o in O: print(o["zero"], o["N"], o["start"], "64: %.2f (pen %.4f) 96: %.2f (%.4f)" % (*o["trace"][0], *o["trace"][1]), "192: %.2f pen %.4f dist %.3f" % (o["am192"], o["pen192"], o["dist"]))
    json.dump(O, open_output("freeform3.json", "w"))

if __name__ == '__main__':
    main()
