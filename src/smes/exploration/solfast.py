"""Fast NbTi solenoid: the physics and costs of archs.evaluate_solenoid, with the field of each shape in a table.

A shape (alpha = r2/r1, beta = half height / r1) is solved once at r1 = 1 m and NI = 1 A.t. Energy scales as r1 NI^2, field
as NI/r1. `check()` compares with evaluate_solenoid. The duty here is N full swings (I0 -> s I0 -> I0), not the AI trace.
"""



import math
import sys
from pathlib import Path
import numpy as np
from scipy.interpolate import RectBivariateSpline
from smes.paths import PROJECT_ROOT

ROOT = PROJECT_ROOT

from smes.integrated.architectures import axisym as X
from smes.integrated.architectures import archs as A
from smes.integrated.architectures import common as C

M, MU0 = C.M, C.MU0

AL = np.geomspace(1.03, 3.0, 14)

BE = np.geomspace(0.08, 3.0, 14)

CACHE = ROOT / 'studies/exploration/evidence/solfast.npz'

NAMES = ("E", "Bmax", "hoop", "Fz", "Bmean", "Brmean", "Req")

def shape(al, be, nf=144):
    def one(n):
        c = X.coil(1.0, al, -be, be, 1.0, n); pr, pz, Br, Bz = X.winding_field([c], c); B = np.hypot(Br, Bz)
        return c, pr, pz, Br, Bz, B
    c, pr, pz, Br, Bz, B = one(nf); _, pr4, _, _, Bz4, B4 = one(nf // 4)
    J = 1 / c["area"]; up = pz >= 0
    R = lambda f, g: max(f, 2 * f - g)
    return (X.energy([c]), R(B.max(), B4.max()), J * R(abs(Bz * pr).max(), abs(Bz4 * pr4).max()) ,
            abs(float(np.sum((J * Br * 2 * math.pi * pr)[up])) * c["area"] / (2 * up.sum())), B.mean(), abs(Br).mean(),
            math.pi * (1 + al + al * al) / 3)

def table():
    # Reuse the reviewed table. A missing cache must not launch 196 field solves.
    with np.load(CACHE) as data:
        return data['T'].copy()

from functools import lru_cache

def splines():
    values = table()
    return tuple(RectBivariateSpline(np.log(AL), np.log(BE), np.log(values[..., k]))
                 for k in range(values.shape[2]))

def evaluate(x, E_u, P, N_yr, f_cyc, tau_c=0.005, usd_mult=None, strict=None):
    """strict: None, or dict(Rc, stekly): strand coupling loss, strand stability and cooling layers (cable.py, transient.py).
    x: r1, alpha, beta, I_kA, A_cu_mm2, n_sect, V_kV, s (arrays). Returns dict of arrays."""
    (r1, al, be, I, Acu, ns, V, s) = x
    I = I * 1000.0
    V = V * 1000.0
    Acu = Acu * 1e-06
    ns = np.round(ns)
    q = [np.exp(S.ev(np.log(al), np.log(be))) for S in splines()]
    E = E_u / (1 - s * s)
    NI = np.sqrt(E / (q[0] * r1))
    B = q[1] * NI / r1
    je = np.maximum(5700000000.0 * (1 - B / 10.5), 100000.0) / 3
    Ac = I / (A.LOAD_FRAC * je)
    Nt = NI / I
    area = (al - 1) * 2 * be * r1 ** 2
    L = math.pi * r1 * (1 + al)
    s_al = np.minimum(600000000.0, 300000000.0 / (1 - s * s))
    fc = Nt * (Ac + Acu) / M.FILL / area
    fs = q[2] * NI ** 2 / r1 ** 2 / s_al
    Fz = q[3] * NI ** 2
    sz = Fz / (math.pi * r1 ** 2 * (al ** 2 - 1)) / np.maximum(1 - fs, 0.1)
    Vc = Nt * Ac * L
    Bm = 0.5 * (1 - s) * q[4] * NI / r1
    jc = je * 3
    d = 1e-05
    bp = MU0 * jc * d / math.pi
    xx = np.minimum(Bm / bp, 1)
    qh = 8 / (3 * math.pi) * jc * d * Bm / 3 * np.where(xx < 1, xx ** 2, 1)
    wt = 2 * math.pi * f_cyc * tau_c
    qc = Bm ** 2 / MU0 * 2 * math.pi * wt / (1 + wt ** 2)
    Wac = (qh + qc) * Vc * N_yr / 31560000.0
    st_ = np.full_like(B, 1.0)
    lay = np.zeros_like(B)
    if strict:
        N = np.maximum(2, np.ceil(Ac / (math.pi * 0.0008 ** 2 / 4)))
        w = N * 0.00042
        dB = 2 * Bm * 2 * f_cyc * np.sqrt(np.minimum(N_yr / f_cyc / 31560000.0, 1))
        Wac = Wac + dB ** 2 / strict['Rc'] / 120 * (w / 2 / 0.00075) * N * (N - 1) * 0.1 * Vc
        rho = 1.6e-10 + 2.5e-10
        tc = 9.2 * (1 - np.minimum(B, 14) / 14.5) ** 0.59
        st_ = 1 - rho * I * I / ((Ac * 2 / 3 + Acu) * 1500 * 0.5 * (2 * w + 0.003) * (tc - 4.2)) / strict['stekly']
        lay = np.ceil((al - 1) * r1 / np.sqrt(8 * 0.05 * 0.25 / np.maximum(Wac / (area * L), 0.001)))
        fc = fc + lay * 0.005 / ((al - 1) * r1)
    rin = np.maximum(r1 - 0.15, 0)
    ro = r1 * al + 0.15
    H = 2 * be * r1 + 0.3
    Acr = 2 * math.pi * (rin + ro) * H + 2 * math.pi * (ro ** 2 - rin ** 2)
    Qj = (ns + 1) * C.JOINT_R_OHM * I ** 2
    Q = Wac + C.STATIC_W_M2 * Acr + Qj + 2 * M.LEAD_20 * I / 1000.0
    Q60 = 2 * M.LEAD_60 * I / 1000.0 + C.SHIELD_W_M2 * Acr
    wpw = lambda Q, T: (300 - T) / T / np.minimum(0.35, 0.045 * np.maximum(Q, 1) ** 0.22)
    usd = lambda Q: 75000.0 * (np.maximum(Q, 1) / 25) ** 0.7
    wp = Q * wpw(Q, 4.2) + Q60 * wpw(Q60, 60)
    cap = M.REDUNDANCY * (usd(Q) * wpw(Q, 4.2) / wpw(Q, 20) + 0.25 * usd(Q60))
    tau = 2 * E / (ns * V * I)
    AcuT = Ac * 2 / 3 + Acu
    Th = np.interp(I * I * (M.T_DETECT['cowound'] + tau / 2) / AcuT ** 2, M._Zg, M._Tg)
    Req = np.maximum((1e-07 * q[6] * NI * r1 ** 2 / 0.0005) ** (1 / 3), r1 * al * 1.05)
    Pp = C.P
    parts = np.array([Vc * 1500000.0 * 1.35, Nt * Acu * L * 8960 * 12, fs * area * L * 1600 * 1.15 * 40, Acr * M.CRYOSTAT_USD_PER_M2 + (lay * L * 2 * be * r1 * 1000 if strict else 0)])
    land = math.pi * Req ** 2 * Pp['land_usd_m2']
    mag = parts.sum(0) if usd_mult is None else np.maximum(parts.sum(0), usd_mult(E / 1000000.0))
    thru = E_u * N_yr / 3600000.0
    pcs = 0.7 * 0.25 * P + 0.3 * 0.25 * P / s
    conv = M.CHOP_LOSS * P / s * np.sqrt(0.5 * (1 + s * s)) + M.INV_LOSS * 2 * thru / 8.76
    capex = C.MULT * (mag + land + pcs + M.CONTROLS_USD + M.SECTION_USD * ns + cap)
    opex = (wp + conv) * 8.76 * 0.1 + 0.02 * capex + 0.05 * cap
    cons = np.array([1 - fc - fs, 1 - sz / A.SIGMA_Z_ALLOW, V * s * I / P - 1, 1 - Th / M.T_HOT_MAX, 1 - Req / A.FENCE_MAX_M, 1 - B / 9.5, st_])
    return dict(tco=capex + 20 * opex, cons=cons, E=E, B=B, NI=NI, Wac=Wac, Q=Q, mag=mag, parts=parts, capex=capex, Th=Th, Req=Req, Vc=Vc, fs=fs, fc=fc, sz=sz, Nt=Nt, Ac=Ac, L=L, conv=conv)

BND = np.array([(.15, 12), (1.03, 3), (.08, 3), (.5, 60), (0, 2000), (1, 40), (.5, 10), (.3, .95)])

LOG = np.array([1, 0, 1, 1, 0, 0, 1, 0], bool)

def opt(E_u, P, N_yr, f, n_pop=96, gens=350, seed=0, **kw):
    """Vectorised differential evolution."""
    rng = np.random.default_rng(seed); lo, hi = BND[:, 0].copy(), BND[:, 1].copy(); lo[LOG], hi[LOG] = np.log(lo[LOG]), np.log(hi[LOG])
    def ev(u):
        x = lo + u * (hi - lo); x = np.where(LOG, np.exp(np.where(LOG, x, 0)), x).T; r = evaluate(x, E_u, P, N_yr, f, **kw)
        return r["tco"] * (1 + 20 * np.maximum(-r["cons"], 0).sum(0)) + 1e7 * np.maximum(-r["cons"], 0).sum(0), x, r
    U = rng.random((n_pop, 8)); F, _, _ = ev(U)
    for g in range(gens):
        a, b, c = (rng.permutation(n_pop) for _ in range(3)); best = U[F.argmin()]
        base = np.where(rng.random((n_pop, 1)) < .5, U + .5 * (best - U), U[a])
        W = base + rng.uniform(.4, .9, (n_pop, 1)) * (U[b] - U[c]); W = np.where((W < 0) | (W > 1), rng.random(W.shape), W)
        W = np.where(rng.random(W.shape) < .85, W, U); G, _, _ = ev(W); k = G < F; U[k], F[k] = W[k], G[k]
    i = F.argmin(); f_, x, r = ev(U[i:i + 1])
    return dict(tco=float(r["tco"][0]), ok=bool((r["cons"] >= -1e-3).all()), x=x[:, 0].tolist(),
                **{k: float(r[k][0]) for k in ("E", "B", "NI", "Wac", "Q", "mag", "Th", "Req", "Nt", "Ac", "L", "Vc", "fs", "conv")})

def check():
    out = []; rng = np.random.default_rng(3); d = C.duty(.2)
    for _ in range(12):
        x = [rng.uniform(.8, 3), rng.uniform(1.06, 1.6), rng.uniform(.15, 1.2), rng.uniform(3, 10), rng.uniform(20, 120), 4, 4.9, rng.uniform(.5, .85)]
        r = A.evaluate_solenoid(dict(zip(("r1", "alpha", "beta", "I_kA", "A_cu_mm2", "n_sect", "V_kV", "s_min"), x)) | {"n_fil": 20}, d, "NbTi_4K", "cfrp")
        if r is None: continue
        f = evaluate(np.array(x)[:, None], d["E_u"], d["P"], 1e5, .5)
        out.append([f["B"][0] / r["B_peak_T"] - 1, f["NI"][0] / r["NI_MA"] / 1e6 - 1, f["Vc"][0] / r["cond_m3"] - 1, f["Req"][0] / r["fence_m"][1] - 1,
                    f["parts"][2][0] / r["parts"]["structure"] - 1, f["parts"][3][0] / r["parts"]["cryostat"] - 1, f["Th"][0] / r["T_hot_K"] - 1,
                    f["sz"][0] / ((1 - r["constraints"]["axial_0"]) * A.SIGMA_Z_ALLOW) - 1])
    return np.abs(out).max(0)

def main():
    print("largest difference (B, NI, conductor, fence, structure, cryostat, T_hot, axial):", np.round(check(), 4))

if __name__ == '__main__':
    main()
