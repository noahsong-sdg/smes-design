"""Alternating-polarity cluster of vertical solenoids against one solenoid: 0.5 mT distance, conductor, force between coils, cost.

Coils: filament loops (12 x 24) with exact loop field, so the near field and the forces are 3D. Duty: the 100 MW, 3 s, 1e8-cycle cell of
the duty map and the AI duty (19 MW, 30 MJ).
"""

from smes.exploration.files import open_output
import json
import math
import numpy as np
from scipy.optimize import minimize_scalar
from smes.exploration import solfast as S

X, A, C, M = S.X, S.A, S.C, S.M

def loops(x, NI, nf=64):
    r1, al, be = x[:3]; return X.coil(r1, r1 * al, -be * r1, be * r1, NI, nf)

def B_at(c, p, centre):
    d = p - centre; rho = np.hypot(d[:, 0], d[:, 1]); Br, Bz = X.field([c], rho, d[:, 2]); k = np.maximum(rho, 1e-9)
    return np.stack([Br * d[:, 0] / k, Br * d[:, 1] / k, Bz], 1)

def total(cs, ctr, p): return sum(B_at(c, p, q) for c, q in zip(cs, ctr))

def mutual(c, ctr, j, n=48):
    """Flux of unit-sign coil 0 through coil j, by A . dl = integral of Bz over the disc: use line integral with B of loops on a grid."""
    d = np.linalg.norm(ctr[j] - ctr[0]); g, w = np.polynomial.legendre.leggauss(10); Rf = np.unique(c["r"]); tot = 0
    zf = np.unique(c["z"])[::max(1, len(np.unique(c["z"])) // 6)]; th = 2 * math.pi * np.arange(n) / n
    for R in Rf[::max(1, len(Rf) // 3)]:
        rr = R * (g + 1) / 2; P = np.array([[d + r * math.cos(t), r * math.sin(t), 0] for r in rr for t in th]); W = np.repeat(w * R / 2 * rr, n) * 2 * math.pi / n
        for z in zf: tot += float((B_at(c, P + [0, 0, z], np.zeros(3))[:, 2] * W).sum())
    return tot / (len(Rf[::max(1, len(Rf) // 3)]) * len(zf))

LAY = {1: ([(0, 0)], [1]), 2: ([(-.5, 0), (.5, 0)], [1, -1]), 4: ([(-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5)], [1, -1, -1, 1]),
       9: ([(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)], None)}

def run(E_u, P, N, f, n, gap=1.35):
    pts, sg = LAY[n]; best = None
    if sg is None:
        s = np.array([1 if (i + j) % 2 == 0 else -1 for i, j in pts], float); sg = s * np.where(np.array([abs(i) + abs(j) for i, j in pts]) == 0, 1, np.where(np.array([abs(i) + abs(j) for i, j in pts]) == 1, 1, 1))
    o = min((S.opt(E_u / n, P / n, N / 20, f, seed=k, land=False) if False else S.opt(E_u / n, P / n, N / 20, f, seed=k) for k in (0, 1, 2)), key=lambda q: q["tco"] if q["ok"] else 1e99)
    x = o["x"]; c = loops(x, o["NI"]); pit = 2 * x[0] * x[1] * gap; ctr = np.array([[a * pit, b * pit, 0] for a, b in pts], float); cs = [dict(c, w=c["w"] * q) for q in sg]
    # energy: self + signed mutual (coupling), so the current is corrected for the total energy
    Ms = sum(sg[i] * sg[j] * mutual(c, np.array([ctr[i], ctr[j]]), 1) * o["NI"] for i in range(n) for j in range(i)) if n > 1 else 0.0
    ratio = 1 + Ms / (n * o["E"]); sc = 1 / math.sqrt(ratio)
    def far(B):
        ang = np.linspace(0, 2 * math.pi, 48, endpoint=False); lo, hi = pit * .5 * max(1, math.sqrt(n)), 500.
        for _ in range(40):
            mid = math.sqrt(lo * hi); p = np.stack([mid * np.cos(ang), mid * np.sin(ang), 0 * ang], 1); v = np.linalg.norm(total(cs, ctr, p), axis=1).max() * sc
            lo, hi = (mid, hi) if v > B else (lo, mid)
        return hi
    # peak field in coil 0 and net horizontal force on a corner coil
    th = 2 * math.pi * np.arange(64) / 64; rr = np.repeat(c["r"], 64); zz = np.repeat(c["z"], 64); tt = np.tile(th, len(c["r"]))
    k = 0; p = np.stack([ctr[k][0] + rr * np.cos(tt), ctr[k][1] + rr * np.sin(tt), zz], 1); oth = [i for i in range(n) if i != k]
    Bx = sum(B_at(cs[i], p, ctr[i]) for i in oth) * sc if oth else np.zeros_like(p); dl = np.stack([-np.sin(tt), np.cos(tt), 0 * tt], 1) * (rr * 2 * math.pi / 64)[:, None]
    F = (np.cross(dl, Bx) * (np.repeat(c["w"], 64) * sg[k] * sc)[:, None]).sum(0)
    return dict(n=n, unit=o, energy_factor=ratio, current_factor=sc, conductor_MAm=n * o["NI"] * sc * 2 * math.pi * x[0] * (1 + x[1]) / 2 / 1e6, R_5mT=far(5e-4),
                peak_external_T=float(np.linalg.norm(Bx, axis=1).max()), force_MN=(F / 1e6).tolist(), magnet_usd=n * o["mag"] * sc, tco_magnet=n * o["tco"] / 1e6, pitch=pit)

def main():
    out = {}
    for nm, (E, P, N, f) in {"100MW_3s_1e8": (3e8, 1e8, 1e8, 1 / 6), "AI": (29.6e6, 18.9e6, 1e8, .2)}.items():
        R = [run(E, P, N, f, n) for n in (1, 2, 4, 9)]; out[nm] = R
        for r in R:
            r["cost"] = {}
            for land in (50, 500): r["cost"][land] = (r["magnet_usd"] + math.pi * r["R_5mT"] ** 2 * land) / 1e6
            print(nm, r["n"], "R %.1f m" % r["R_5mT"], "conductor %.1f MA.m (x%.2f)" % (r["conductor_MAm"], r["conductor_MAm"] / R[0]["conductor_MAm"]), "energy factor %.3f" % r["energy_factor"],
                  "B ext %.2f T" % r["peak_external_T"], "force MN", np.round(r["force_MN"], 2), "magnet+land $M 50/500:", round(r["cost"][50], 2), round(r["cost"][500], 2), "total TCO", round(r["tco_magnet"], 1))
    json.dump(out, open_output("cluster.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
