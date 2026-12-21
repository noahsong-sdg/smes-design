"""Design change 3 (LIMITS.md): cable-in-conduit at 5-20 kA. Own cost and limit model; the same cost rules and constants as best_repair.py.

ASSUMED: 0.8 mm strands, 2:1 copper in the strand plus extra copper strands, void 33 %, square 304L jacket (fraction fs of the pack, not less than 1.5 mm wall),
1.5 mm insulation on each face; coupling loss n tau dB/dt^2 / mu0 for all strands; jacket eddy loss g^2 a^2 / (4 rho), rho 5e-7; forced-flow helium:
pump and transfer loss 25 % of the cold heat; an open centre channel (friction 0.03) carries all flow with 0.3 K mean rise; not more than 160 parallel paths, $5k each; recovery limit q_rec on 5/6 of the strand surface; cable and jacket work $100 for each metre
(low 50, high 250) plus the central winding cost; n_w windings, each with two sections of the converter; $ for each winding protection as option T.
"""

from smes.exploration.files import open_output
import json
import math
import numpy as np
from smes.exploration import best
from smes.exploration import best_repair as R
from smes.exploration import duty_map as D

A, C, M, MU0, S = R.A, R.C, R.M, R.MU0, R.S

NM = ("r1", "alpha", "beta", "I_kA", "extra_cu", "n_w", "s", "fs", "hc", "nh")

BND = np.array([(.5, 14), (1.05, 1.8), (.08, 3), (5, 20), (0, 10), (1, 12), (.3, .95), (.05, .7), (0, 1.), (1, 160)])

LOG = np.array([1, 0, 1, 1, 0, 0, 0, 0, 0, 1], bool)

FAB = dict(low=50., central=100., high=250.)

def evaluate(x, E_u, P, N_yr, f, ntau, q_rec=800.0, fab='central', V=10000.0, load=1.0):
    (r1, al, be, I, ec, m, s, fs, hc, nh) = x
    I = I * 1000.0
    m = np.round(m)
    q = [np.exp(k.ev(np.log(al), np.log(be))) for k in S.splines()]
    E = E_u / (1 - s * s)
    NI = np.sqrt(E / (q[0] * r1))
    B = 1.035 * q[1] * NI / r1
    jc = np.maximum(5700000000.0 * (1 - B / 10.5), 100000.0)
    Ac = I / (load * A.LOAD_FRAC * jc / 3)
    Nt = NI / I
    L = math.pi * r1 * (1 + al)
    area = (al - 1) * 2 * be * r1 ** 2
    Ast = Ac * (1 + ec)
    d = 0.0008
    nst = Ast / (math.pi * d * d / 4)
    bun = Ast / 0.67
    cab = bun * (1 + hc)
    b = np.sqrt(cab)
    turn_area = area / Nt
    a_in = np.sqrt(turn_area) - 0.003
    wall = 0.5 * (np.sqrt(np.maximum(a_in, 1e-06) ** 2 * 1.0) - b)
    jack = fs * turn_area
    need = (b + 2 * 0.0015) ** 2 - cab
    AcuT = Ast - Ac / 3
    fill = (cab + jack + 4 * (b + np.sqrt(jack + cab)) / 2 * 0.0015) / turn_area
    f_he = 0.33 * bun + hc * bun
    Bm = 0.5 * (1 - s) * q[4] * NI / r1
    g = 4 * Bm * f
    duty = np.minimum(N_yr / f / 31560000.0, 1)
    d_ = 1e-05
    xx = np.minimum(Bm / (MU0 * jc * d_ / math.pi), 1)
    Vc = Nt * Ac * L
    hy = 8 / (3 * math.pi) * jc * d_ * Bm / 3 * np.where(xx < 1, xx ** 2, 1) * Vc * N_yr / 31560000.0
    cp = g ** 2 / MU0 * ntau * Nt * Ast * L * duty * 1.15
    jk = g ** 2 * (b + 0.006) ** 2 / (4 * 5e-07) * fs * area * L * duty * 1.15
    Wac = hy + cp + jk
    rho = 1.6e-10 + 5e-11 * B
    flux = rho * I * I / (AcuT * (5 / 6) * nst * math.pi * d)
    md = Wac / (np.maximum(nh, 1) * 4300 * 0.3)
    Ah = np.maximum(hc * bun, 1e-09)
    Dh = np.sqrt(4 * Ah / math.pi)
    pump = np.maximum(nh, 1) * md / 130 * 0.03 * (Nt * L / np.maximum(nh, 1)) / Dh * 130 * (md / 130 / Ah) ** 2 / 2 / 0.6
    (Es, As, rs, us, srange, smax, _) = R.STRUCT['steel']
    fcu = Nt * AcuT / area
    fe = np.maximum(1 - fcu - fs - f_he * Nt / area, 0)
    Eh = fs * Es + 0.2 * fcu * R.ECU + fe * R.EEP
    hoop = 1.045 * q[2] * NI ** 2 / r1 ** 2
    sst = hoop * Es / Eh
    Fz = q[3] * NI ** 2
    sz = Fz / (math.pi * r1 ** 2 * (al ** 2 - 1)) / np.maximum(fs, 0.1)
    rin = np.maximum(r1 - 0.15, 0)
    ro = r1 * al + 0.15
    H = 2 * be * r1 + 0.3
    Acr = 2 * math.pi * (rin + ro) * H + 2 * math.pi * (ro ** 2 - rin ** 2)
    Q = 1.25 * (Wac + C.STATIC_W_M2 * Acr + 2 * m * C.JOINT_R_OHM * I ** 2 + 2 * m * M.LEAD_20 * I / 1000.0)
    Q60 = 2 * m * M.LEAD_60 * I / 1000.0 + C.SHIELD_W_M2 * Acr
    wpw = lambda Q, T: (300 - T) / T / np.minimum(0.35, 0.045 * np.maximum(Q, 1) ** 0.22)
    usd = lambda Q: 75000.0 * (np.maximum(Q, 1) / 25) ** 0.7
    wp = Q * wpw(Q, 4.2) + Q60 * wpw(Q60, 60)
    cap = M.REDUNDANCY * (usd(Q) * wpw(Q, 4.2) / wpw(Q, 20) + 0.25 * usd(Q60))
    tau = 2 * E / (m * 0.9 * V * I)
    Th = np.interp(I * I * (2.0 + tau / 2) / AcuT ** 2, M._Zg, M._Tg)
    Req = np.maximum((1e-07 * q[6] * NI * r1 ** 2 / 0.0005) ** (1 / 3), r1 * al * 1.05)
    len_ = Nt * L
    kg = Ast * 8900 + fs * turn_area * 7900
    parts = np.array([Vc * 1500000.0 * 1.35, Nt * (Ast - Ac) * L * 8960 * 12, fs * area * L * rs * 1.15 * us, Acr * M.CRYOSTAT_USD_PER_M2 * 2, f_he * len_ * 125 / 125 * 25000.0, len_ * FAB[fab] + 5000.0 * nh + R.winding_usd('central', len_, kg, m)])
    (p0, fa, use, _, drop, res, _, red, _, trip) = R.PROT['central']
    pr = m * (2 * red + 12) * p0 * fa * I / (450 * use) + E / 1000000.0 * res + m * trip
    prw = m * 2 * red * drop * I
    land = math.pi * Req ** 2 * C.P['land_usd_m2']
    mag = parts.sum(0)
    thru = E_u * N_yr / 3600000.0
    pcs = 0.7 * 0.25 * P + 0.3 * 0.25 * P / s
    conv = M.CHOP_LOSS * P / s * np.sqrt(0.5 * (1 + s * s)) + M.INV_LOSS * 2 * thru / 8.76 + prw
    capex = C.MULT * (mag + land + pcs + M.CONTROLS_USD + M.SECTION_USD * m + cap + pr)
    opex = (wp + conv) * 8.76 * 0.1 + 0.02 * capex + 0.05 * cap
    cons = np.array([1 - fill, jack / np.maximum(need, 1e-09) - 1, m * V * s * I / P - 1, 1 - Th / M.T_HOT_MAX, 1 - Req / A.FENCE_MAX_M, 1 - B / 9.5, 1 - flux / q_rec, 1 - sst / 667000000.0, 1 - sst * (1 - s * s) / srange, 1 - sz / 300000000.0, 1 - pump / (0.25 * np.maximum(Wac, 0.001))])
    return dict(tco=capex + 20 * opex, cons=cons, E=E, B=B, NI=NI, hy=hy, cp=cp, jk=jk, Wac=Wac, Q=Q, mag=mag, Th=Th, Ac=Ac, Ast=Ast, km=len_ / 1000.0, flux=flux, wp=wp, tau=tau, capex=capex, Nt=Nt, L=L, f_he=f_he, nst=nst, turn=turn_area, parts=parts)

def opt(seed, n_pop=120, gens=800, **kw):
    rng = np.random.default_rng(seed); lo, hi = BND.T.copy(); lo[LOG], hi[LOG] = np.log(lo[LOG]), np.log(hi[LOG])
    def ev(u): x = lo + u * (hi - lo); x = np.where(LOG, np.exp(np.where(LOG, x, 0)), x).T; r = evaluate(x, **kw); v = np.maximum(-r["cons"], 0).sum(0); return r["tco"] * (1 + 20 * v) + 1e7 * v, x, r
    U = rng.random((n_pop, len(BND))); F, _, _ = ev(U)
    for g in range(gens):
        a, b, c = (rng.permutation(n_pop) for _ in range(3)); bst = U[F.argmin()]; base = np.where(rng.random((n_pop, 1)) < .5, U + .5 * (bst - U), U[a]); W = base + rng.uniform(.4, .9, (n_pop, 1)) * (U[b] - U[c]); W = np.where((W < 0) | (W > 1), rng.random(W.shape), W); W = np.where(rng.random(W.shape) < .85, W, U); G, _, _ = ev(W); k = G < F; U[k], F[k] = W[k], G[k]
    _, x, r = ev(U[[F.argmin()]]); return dict(ok=bool((r["cons"] >= -1e-3).all()), x=dict(zip(NM, map(float, x[:, 0]))), cons=[float(v) for v in r["cons"][:, 0]], parts=[float(v) for v in r["parts"][:, 0]], **{k: float(r[k][0]) for k in r if k not in ("cons", "parts")})

def main():
    out = {}
    for n, (P, t, N) in best.CELLS.items():
        for nt in (.002, .01, .04, .1):
            w = min((z for z in (opt(k, E_u=P * t, P=P, N_yr=N / 20, f=.5 / t, ntau=nt, load=.6) for k in (0, 1)) if z["ok"]), key=lambda z: z["tco"], default=None); out[f"{n} ntau {nt * 1e3:g} ms load 0.6"] = w; print(n, nt, "lower load:", w and round(w["tco"] / 1e6, 1))
            for fab in ("central",) + (("low", "high") if nt == .04 else ()):
                for q in (800., 3e3):
                    o = [opt(k, E_u=P * t, P=P, N_yr=N / 20, f=.5 / t, ntau=nt, q_rec=q, fab=fab) for k in (0, 1)]; w = min((z for z in o if z["ok"]), key=lambda z: z["tco"], default=None); k = f"{n} ntau {nt * 1e3:g} ms {fab} {q:g}"; out[k] = w
                    print(k, "none" if w is None else "%.1f seeds %s I %.1f kA m %d s %.2f B %.1f km %.1f hy %.0f cp %.0f jk %.0f mag %.1f wp kW %.0f E %.0f fs %.2f ec %.1f hc %.2f nh %d" % (w["tco"] / 1e6, [round(z["tco"] / 1e6, 1) for z in o], w["x"]["I_kA"], round(w["x"]["n_w"]), w["x"]["s"], w["B"], w["km"], w["hy"], w["cp"], w["jk"], w["mag"] / 1e6, w["wp"] / 1e3, w["E"] / 1e6, w["x"]["fs"], w["x"]["extra_cu"], w["x"]["hc"], w["x"]["nh"]), flush=True)
    json.dump(out, open_output("lim_cicc.json", "w"), indent=1)

if __name__ == '__main__':
    main()
