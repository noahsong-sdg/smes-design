"""Fast NbTi solenoid: the physics and costs of archs.evaluate_solenoid, with the field of each shape in a table.

A shape (alpha = r2/r1, beta = half height / r1) is solved once at r1 = 1 m and NI = 1 A.t. Energy scales as r1 NI^2, field
as NI/r1. `check()` compares with evaluate_solenoid. The duty here is N full swings (I0 -> s I0 -> I0), not the AI trace.
"""
import math, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import RectBivariateSpline
ROOT = Path(__file__).resolve().parents[1]
for p in ("integrated", "integrated/economics", "integrated/architectures"): sys.path.insert(0, str(ROOT / p))
import axisym as X, archs as A, common as C      # noqa: E402
M, MU0 = C.M, C.MU0
AL = np.geomspace(1.03, 3.0, 14); BE = np.geomspace(0.08, 3.0, 14)
CACHE = Path(__file__).parent / "solfast.npz"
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
            math.pi * (1 + al + al * al) / 3)     # last: dipole moment per A.t, m2


def table():
    if CACHE.exists(): return np.load(CACHE)["T"]
    T = np.array([[shape(a, b) for b in BE] for a in AL]); np.savez(CACHE, T=T); return T


T = table(); SP = [RectBivariateSpline(np.log(AL), np.log(BE), np.log(T[..., k])) for k in range(T.shape[2])]


def evaluate(x, E_u, P, N_yr, f_cyc, tau_c=5e-3, usd_mult=None, strict=None):
    """strict: None, or dict(Rc, stekly): strand coupling loss, strand stability and cooling layers (cable.py, transient.py).
    x: r1, alpha, beta, I_kA, A_cu_mm2, n_sect, V_kV, s (arrays). Returns dict of arrays."""
    r1, al, be, I, Acu, ns, V, s = x; I = I * 1e3; V = V * 1e3; Acu = Acu * 1e-6; ns = np.round(ns)
    q = [np.exp(S.ev(np.log(al), np.log(be))) for S in SP]
    E = E_u / (1 - s * s); NI = np.sqrt(E / (q[0] * r1)); B = q[1] * NI / r1
    je = np.maximum(5700e6 * (1 - B / 10.5), 1e5) / 3; Ac = I / (A.LOAD_FRAC * je); Nt = NI / I
    area = (al - 1) * 2 * be * r1 ** 2; L = math.pi * r1 * (1 + al)
    s_al = np.minimum(600e6, 300e6 / (1 - s * s))
    fc = Nt * (Ac + Acu) / M.FILL / area; fs = q[2] * NI ** 2 / r1 ** 2 / s_al          # J B r / allowable
    Fz = q[3] * NI ** 2; sz = Fz / (math.pi * r1 ** 2 * (al ** 2 - 1)) / np.maximum(1 - fs, .1)
    Vc = Nt * Ac * L; Bm = .5 * (1 - s) * q[4] * NI / r1
    jc = je * 3; d = 10e-6; bp = MU0 * jc * d / math.pi; xx = np.minimum(Bm / bp, 1)
    qh = 8 / (3 * math.pi) * jc * d * Bm / 3 * np.where(xx < 1, xx ** 2, 1)
    wt = 2 * math.pi * f_cyc * tau_c; qc = Bm ** 2 / MU0 * 2 * math.pi * wt / (1 + wt ** 2)      # coupling, per m3 of wire
    Wac = (qh + qc) * Vc * N_yr / 3.156e7
    st_ = np.full_like(B, 1.); lay = np.zeros_like(B)
    if strict:
        N = np.maximum(2, np.ceil(Ac / (math.pi * .8e-3 ** 2 / 4))); w = N * .42e-3; dB = 2 * Bm * 2 * f_cyc * np.sqrt(np.minimum(N_yr / f_cyc / 3.156e7, 1))
        Wac = Wac + dB ** 2 / strict["Rc"] / 120 * (w / 2 / .75e-3) * N * (N - 1) * .1 * Vc
        rho = 1.6e-10 + 2.5e-10; tc = 9.2 * (1 - np.minimum(B, 14) / 14.5) ** .59
        st_ = 1 - rho * I * I / ((Ac * 2 / 3 + Acu) * 1500 * .5 * (2 * w + 3e-3) * (tc - 4.2)) / strict["stekly"]
        lay = np.ceil((al - 1) * r1 / np.sqrt(8 * .05 * .25 / np.maximum(Wac / (area * L), 1e-3))); fc = fc + lay * .005 / ((al - 1) * r1)      # 5 mm of channel for each layer
    rin = np.maximum(r1 - .15, 0); ro = r1 * al + .15; H = 2 * be * r1 + .3
    Acr = 2 * math.pi * (rin + ro) * H + 2 * math.pi * (ro ** 2 - rin ** 2)
    Qj = (ns + 1) * C.JOINT_R_OHM * I ** 2; Q = Wac + C.STATIC_W_M2 * Acr + Qj + 2 * M.LEAD_20 * I / 1e3
    Q60 = 2 * M.LEAD_60 * I / 1e3 + C.SHIELD_W_M2 * Acr
    wpw = lambda Q, T: (300 - T) / T / np.minimum(.35, .045 * np.maximum(Q, 1) ** .22)
    usd = lambda Q: 75e3 * (np.maximum(Q, 1) / 25) ** .7
    wp = Q * wpw(Q, 4.2) + Q60 * wpw(Q60, 60)
    cap = M.REDUNDANCY * (usd(Q) * wpw(Q, 4.2) / wpw(Q, 20) + .25 * usd(Q60))
    tau = 2 * E / (ns * V * I); AcuT = Ac * 2 / 3 + Acu
    Th = np.interp(I * I * (M.T_DETECT["cowound"] + tau / 2) / AcuT ** 2, M._Zg, M._Tg)
    Req = np.maximum((1e-7 * q[6] * NI * r1 ** 2 / 5e-4) ** (1 / 3), r1 * al * 1.05)
    Pp = C.P; parts = np.array([Vc * 1.5e6 * 1.35, Nt * Acu * L * 8960 * 12, fs * area * L * 1600 * 1.15 * 40,
                                Acr * M.CRYOSTAT_USD_PER_M2 + (lay * L * 2 * be * r1 * 1000 if strict else 0)])
    land = math.pi * Req ** 2 * Pp["land_usd_m2"]
    mag = parts.sum(0) if usd_mult is None else np.maximum(parts.sum(0), usd_mult(E / 1e6))
    thru = E_u * N_yr / 3.6e6
    pcs = .7 * 250e-3 * P + .3 * 250e-3 * P / s
    conv = M.CHOP_LOSS * P / s * np.sqrt(.5 * (1 + s * s)) + M.INV_LOSS * 2 * thru / 8.76
    capex = C.MULT * (mag + land + pcs + M.CONTROLS_USD + M.SECTION_USD * ns + cap)
    opex = (wp + conv) * 8.76 * .1 + .02 * capex + .05 * cap
    cons = np.array([1 - fc - fs, 1 - sz / A.SIGMA_Z_ALLOW, V * s * I / P - 1, 1 - Th / M.T_HOT_MAX, 1 - Req / A.FENCE_MAX_M, 1 - B / 9.5, st_])
    return dict(tco=capex + 20 * opex, cons=cons, E=E, B=B, NI=NI, Wac=Wac, Q=Q, mag=mag, parts=parts, capex=capex, Th=Th, Req=Req,
                Vc=Vc, fs=fs, fc=fc, sz=sz, Nt=Nt, Ac=Ac, L=L, conv=conv)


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


if __name__ == "__main__":
    print("largest difference (B, NI, conductor, fence, structure, cryostat, T_hot, axial):", np.round(check(), 4))
