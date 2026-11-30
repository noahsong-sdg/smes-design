"""Axisymmetric coil engine: rectangular-section coils as grids of coaxial filament loops.

Mutual inductance and loop fields come from the exact elliptic-integral formulas; self-inductance of each
sub-filament uses the round-wire formula with the geometric mean distance of its rectangular cell.
`selftest()` checks the engine against the analytic thick-solenoid centre field and Lorenz/Nagaoka inductance.
"""
import math

import numpy as np
from scipy.special import ellipe, ellipk

MU0 = 4e-7 * math.pi


def coil(r1, r2, z1, z2, NI, nf=144):
    """Filaments of a rectangular winding (r1..r2, z1..z2) carrying total ampere-turns NI (sign = direction).

    About nf filaments on near-square cells: a fixed nr x nz grid lets an optimiser exploit tall, thin cells whose
    filaments are far apart (the first competition run did exactly that)."""
    nr = int(min(nf, max(1, round(math.sqrt(nf * (r2 - r1) / (z2 - z1))))))
    nz = int(max(1, round(nf / nr)))
    dr, dz = (r2 - r1) / nr, (z2 - z1) / nz
    r = r1 + dr * (np.arange(nr) + 0.5); z = z1 + dz * (np.arange(nz) + 0.5)
    R, Z = np.meshgrid(r, z, indexing="ij")
    return dict(r=R.ravel(), z=Z.ravel(), w=np.full(nr * nz, NI / (nr * nz)), gmd=0.2235 * (dr + dz),
                box=(r1, r2, z1, z2), NI=NI, area=(r2 - r1) * (z2 - z1), nr=nr, nz=nz)


def _mutual(a, b, dz):
    m = 4 * a * b / ((a + b) ** 2 + dz ** 2)
    m = np.clip(m, 0, 1 - 1e-12); k = np.sqrt(m)
    return MU0 * np.sqrt(a * b) * ((2 / k - k) * ellipk(m) - 2 / k * ellipe(m))


def energy(coils):
    """Stored energy (J) of a set of coils carrying their NI. Returns (E, L_per_NI2) with L defined per (NI_ref)^2 = 1."""
    r = np.concatenate([c["r"] for c in coils]); z = np.concatenate([c["z"] for c in coils])
    w = np.concatenate([c["w"] for c in coils]); g = np.concatenate([np.full(len(c["r"]), c["gmd"]) for c in coils])
    A, B = np.meshgrid(r, r, indexing="ij"); DZ = z[:, None] - z[None, :]
    M = _mutual(A, B, DZ)
    np.fill_diagonal(M, MU0 * r * (np.log(8 * r / g) - 2.0))       # ring of rectangular section, GMD form
    return 0.5 * float(w @ M @ w)


def field(coils, pr, pz):
    """(Br, Bz) at points (pr, pz) from all filaments."""
    r = np.concatenate([c["r"] for c in coils]); z = np.concatenate([c["z"] for c in coils])
    w = np.concatenate([c["w"] for c in coils])
    a = r[None, :]; rho = np.maximum(pr[:, None], 1e-9); dz = pz[:, None] - z[None, :]
    q = (a + rho) ** 2 + dz ** 2
    m = np.clip(4 * a * rho / q, 0, 1 - 1e-12)
    K, E = ellipk(m), ellipe(m)
    den = (a - rho) ** 2 + dz ** 2
    pre = MU0 * w / (2 * math.pi * np.sqrt(q))
    Bz = pre * (K + (a * a - rho * rho - dz * dz) / den * E)
    Br = pre * dz / rho * (-K + (a * a + rho * rho + dz * dz) / den * E)
    return Br.sum(1), Bz.sum(1)


def winding_field(coils, c):
    """Field at the cell corners of coil c's winding (edges included; corners sit between filaments)."""
    r1, r2, z1, z2 = c["box"]
    pr, pz = np.meshgrid(np.linspace(r1, r2, c["nr"] + 1), np.linspace(z1, z2, c["nz"] + 1), indexing="ij")
    pr, pz = pr.ravel(), pz.ravel()
    Br, Bz = field(coils, pr, pz)
    return pr, pz, Br, Bz


def stray_radius(coils, B_lim=5e-4, r_hi=2000.0):
    """Distance from the centre to the B_lim contour along the axis and the midplane (bisection on |B|)."""
    out = []
    for ax in (0, 1):
        lo = max(max(c["box"][1] for c in coils), max(abs(c["box"][3]) for c in coils)) * 1.05; hi = r_hi

        def b(d):
            Br, Bz = field(coils, np.array([0.0 if ax == 0 else d]), np.array([d if ax == 0 else 0.0]))
            return math.hypot(Br[0], Bz[0])
        if b(hi) > B_lim:
            out.append(hi); continue
        if b(lo) < B_lim:
            out.append(lo); continue
        for _ in range(40):
            mid = math.sqrt(lo * hi)
            lo, hi = (mid, hi) if b(mid) > B_lim else (lo, mid)
        out.append(hi)
    return tuple(out)          # (axial, equatorial)


def selftest():
    """Engine vs analytic: thick-solenoid centre field and Lorenz/Nagaoka inductance of a short single-layer coil."""
    r1, r2, h, NI = 1.0, 1.4, 1.2, 1e6
    J = NI / ((r2 - r1) * 2 * h)
    bz_an = MU0 * J * h * math.log((r2 + math.hypot(r2, h)) / (r1 + math.hypot(r1, h)))
    c = coil(r1, r2, -h, h, NI, 256)
    bz = field([c], np.array([0.0]), np.array([0.0]))[1][0]
    # thin single-layer solenoid: L = Nagaoka k * mu0 N^2 pi a^2 / l
    a, l = 1.0, 2.0
    kk = 4 * a * a / (4 * a * a + l * l); k = math.sqrt(kk)
    from scipy.special import ellipe as E_, ellipk as K_
    nag = 4 / (3 * math.pi) / math.sqrt(1 - kk) * ((1 - kk) / kk * K_(kk) - (1 - 2 * kk) / kk * E_(kk) - k)
    L_an = nag * MU0 * math.pi * a * a / l
    t = coil(a - 0.0005, a + 0.0005, -l / 2, l / 2, 1.0, 400)
    L_num = 2 * energy([t])
    # convergence of energy and winding peak field for a thin tall coil (the shape the optimiser likes)
    conv = {}
    for nf in (36, 144, 576, 2304):
        cc = coil(0.6, 0.62, -2.4, 2.4, 1.0, nf)
        pr, pz, Br, Bz = winding_field([cc], cc)
        conv[nf] = (energy([cc]), float(np.hypot(Br, Bz).max()))
    ref = conv[2304]
    return dict(Bz_centre_rel_err=bz / bz_an - 1, L_thin_rel_err=L_num / L_an - 1,
                thin_coil_conv={nf: (e / ref[0] - 1, b / ref[1] - 1) for nf, (e, b) in conv.items()})


if __name__ == "__main__":
    print(selftest())
