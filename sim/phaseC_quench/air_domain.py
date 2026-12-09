"""Inductance of the 6-turn pancake in the FiQuS air cylinder (flux confined, A_phi = 0 on the walls) against free space.
Tests the statement that the truncated air domain causes the 4.7-5.2 uH of FiQuS against 57 uH analytic.
Axisymmetric finite differences for psi = r A_phi on a graded grid.   python air_domain.py -> air_domain.json"""
import json, math
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
from scipy.special import ellipk, ellipe
MU0 = 4e-7 * math.pi
RI, TH, NT, H = 0.2605, 1.127e-3, 6, 4e-3
RO = RI + NT * TH


def edges(lo, hi, a, b, n_in, grow=1.15):
    d = (b - a) / n_in; x = list(np.linspace(a, b, n_in + 1))
    s = d
    while x[-1] < hi:
        s *= grow; x.append(min(x[-1] + s, hi))
    s = d; y = [a]
    while y[-1] > lo:
        s *= grow; y.append(max(y[-1] - s, lo))
    x = np.array(y[:0:-1] + x)
    return np.unique(np.round(x, 12))


def L_box(R, Z, n=24):
    r, z = edges(0, R, RI, RO, n), edges(-Z, Z, -H / 2, H / 2, n)
    nr, nz = len(r), len(z); idx = lambda i, j: i * nz + j
    rm, hr, hz = 0.5 * (r[1:] + r[:-1]), np.diff(r), np.diff(z)
    dr = np.r_[hr[0] / 2, 0.5 * (hr[1:] + hr[:-1]), hr[-1] / 2]; dz = np.r_[hz[0] / 2, 0.5 * (hz[1:] + hz[:-1]), hz[-1] / 2]
    J = NT / ((RO - RI) * H); b = np.zeros(nr * nz); I, K, V = [], [], []
    def frac(x, h, a_, b_):
        lo = x - np.r_[0, h / 2]; hi = x + np.r_[h / 2, 0]
        return np.clip(np.minimum(hi, b_) - np.maximum(lo, a_), 0, None)
    W = np.outer(frac(r, hr, RI, RO), frac(z, hz, -H / 2, H / 2))
    for i in range(nr):
        for j in range(nz):
            k = idx(i, j)
            if i in (0, nr - 1) or j in (0, nz - 1):
                I.append(k); K.append(k); V.append(1.0); continue
            d = 0
            for (ii, jj, c) in ((i - 1, j, dz[j] / hr[i - 1] / rm[i - 1]), (i + 1, j, dz[j] / hr[i] / rm[i]),
                                (i, j - 1, dr[i] / hz[j - 1] / r[i]), (i, j + 1, dr[i] / hz[j] / r[i])):
                I.append(k); K.append(idx(ii, jj)); V.append(-c); d += c
            I.append(k); K.append(k); V.append(d); b[k] = MU0 * J * W[i, j]
    psi = sla.spsolve(sp.csc_matrix((V, (I, K))), b).reshape(nr, nz)
    return 2 * math.pi * J * float((psi * W).sum())          # flux linkage at 1 A


def L_free(n=40, m=24):
    """Filament double sum, self terms by the GMD of the cell."""
    rs = RI + (np.arange(n) + .5) * (RO - RI) / n; zs = (np.arange(m) + .5) * H / m
    R, Z = [q.ravel() for q in np.meshgrid(rs, zs, indexing="ij")]; tot = 0.0
    gmd = 0.2235 * ((RO - RI) / n + H / m)
    for r, z in zip(R, Z):
        k2 = 4 * r * R / ((r + R) ** 2 + (z - Z) ** 2); s = (R == r) & (Z == z); kk = np.where(s, 0.5, k2); k = np.sqrt(kk)
        Mu = MU0 * np.sqrt(r * R) * ((2 / k - k) * ellipk(kk) - 2 / k * ellipe(kk))
        tot += np.where(s, MU0 * r * (math.log(8 * r / gmd) - 2), Mu).sum()
    return NT**2 * tot / (n * m) ** 2


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-file", required=True, type=Path)
    args = parser.parse_args()
    from campaign_paths import is_retained
    if is_retained(args.output_file.resolve()):
        parser.error("retained evidence is read-only; choose a separate analysis output")
    out = dict(L_free_uH=L_free() * 1e6, boxes=[])
    for R, Z in ((0.4318, 0.102), (0.4318, 0.5), (1.0, 0.8), (2.0, 2.0), (4.0, 4.0)):
        out["boxes"].append(dict(R_m=R, Z_m=Z, L_uH=L_box(R, Z) * 1e6, L_uH_fine=L_box(R, Z, 40) * 1e6))
        print(out["boxes"][-1], flush=True)
    print(out["L_free_uH"]); json.dump(out, args.output_file.open("w"), indent=1)
