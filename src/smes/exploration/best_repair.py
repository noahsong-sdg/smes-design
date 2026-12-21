"""Repair of designs A and B: many separate windings with a small ventilated conductor, all losses in the cost, non-metal vessels.

Rules (BEST-TWO.md): the missing physics is in the model and the cells are optimized again. ASSUMED values:
 m electrically separate windings, each with its own converter section (not more than 10 kV); one NbTi wire (not more than 2 mm2) in a square copper
 channel with side a; 0.15 mm turn insulation, 1 mm helium channel on one face of each turn; half of the perimeter is wet;
 recovery limit 3 kW/m2 (no propagating normal zone); no closed metal shell (G10 vessels, cost x2, shield with breaks);
 copper hoop stress, cool-down plus magnetic: 200 MPa or less; alpha 1.1 to 1.6 (3D copper stress is above this model in thick coils: 229 against 200 MPa at alpha 2.75),
 field and hoop force x1.035 and x1.045 (fine-grid check of a slender coil), range 90 MPa or less; structure is CFRP or 1 mm 304L strip, amount is free;
 the volume that has no conductor, structure or helium channel is G10 spacer, $15/kg; elastic moduli and contractions as in best_structure.py;
 axial compression 60 MPa or less (half of the project limit, because of the channels); helium $25 per litre, 25 % of the pack volume.
 Option 'usd_m': a fixed cost of the winding work per metre of conductor. Option 'prot': 'S low' ... 'V high', dump protection of BEST-TWO.md. Option 'wind': low, central or high winding cost of BEST-TWO.md.
"""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
import numpy as np
from smes.exploration import solfast as S
from smes.exploration import best

A, C, M, MU0 = S.A, S.C, S.M, S.MU0

NM = ("r1", "alpha", "beta", "I_A", "Acu_mm2", "m", "V_kV", "s", "fs")

BND = np.array([(.5, 12), (1.1, 1.6), (.08, 3), (50, 12000), (.5, 1000), (1, 200), (.5, 10), (.3, .95), (0, .4)])

LOG = np.array([1, 0, 1, 1, 1, 1, 1, 0, 0], bool)

ECU, ACU, EEP, AEP = 130e9, -3.26e-3, 15e9, -2.5e-3

STRUCT = dict(cfrp=(140e9, -.1e-3, 1600, 40, 300e6, 600e6, 0.), steel=(207e9, -2.95e-3, 7900, 40, 300e6, 700e6, 1 / 5e-7))

WIND = dict(low=(.003, .0234, 90, .2, 4, 40), central=(.015, .0375, 130, .5, 8, 80), high=(.075, .0375, 180, 1.5, 16, 160))

def winding_usd(wind, length, kg_m, m):
    h0, h1, usd, fab, hj, hs = WIND[wind]; return length * ((h0 + h1 * kg_m) * usd + fab) + ((length / 5e3 + 2 * m) * hj + m * hs) * usd

PROT = dict(low=(95, 2, .8, 12, 1.2, 100, 500, 1, 1.3, 5e3), central=(105, 3, .7, 12, 1.6, 300, 1500, 2, 1.5, 15e3), high=(110, 5, .6, 20, 2., 1e3, 5e3, 4, 1.8, 4e4))

def evaluate(x, E_u, P, N_yr, f, usd_mult=None, usd_m=0.0, q_rec=3000.0, vent=0.001, cryo=2.0, rrr=1.0, struct='steel', wind=None, prot=None, scu_max=200000000.0, r_max=1000000000.0):
    (r1, al, be, I, Acu, m, V, s, fs) = x
    Acu = Acu * 1e-06
    V = V * 1000.0
    m = np.round(m)
    q = [np.exp(k.ev(np.log(al), np.log(be))) for k in S.splines()]
    E = E_u / (1 - s * s)
    NI = np.sqrt(E / (q[0] * r1))
    B = 1.035 * q[1] * NI / r1
    jc = np.maximum(5700000000.0 * (1 - B / 10.5), 100000.0)
    Ac = I / (A.LOAD_FRAC * jc / 3)
    Nt = NI / I
    L = math.pi * r1 * (1 + al)
    area = (al - 1) * 2 * be * r1 ** 2
    a = np.sqrt(Acu + Ac)
    turn = (a + 0.0003) * (a + 0.0003 + vent)
    fp = Nt * turn / area
    Vc = Nt * Ac * L
    Bm = 0.5 * (1 - s) * q[4] * NI / r1
    g = 4 * Bm * f
    duty = np.minimum(N_yr / f / 31560000.0, 1)
    d_ = 1e-05
    xx = np.minimum(Bm / (MU0 * jc * d_ / math.pi), 1)
    hy = 8 / (3 * math.pi) * jc * d_ * Bm / 3 * np.where(xx < 1, xx ** 2, 1) * Vc * N_yr / 31560000.0
    st = g ** 2 / MU0 * 2 * 0.005 * Vc * duty
    rho = 1.6e-10 * rrr + 5e-11 * B
    ed = g ** 2 * a ** 2 / (12 * (1.6e-10 * rrr + 5e-11 * q[4] * NI / r1)) * Nt * Acu * L * duty * 1.15
    Wac = hy + st + ed
    AcuT = Acu + Ac * 2 / 3
    flux = rho * I * I / (AcuT * 2 * a)
    hoop = 1.045 * q[2] * NI ** 2 / r1 ** 2
    fcu = Nt * (Acu + Ac) / area
    (Es, As, rs, us, srange, smax, sig) = STRUCT[struct]
    fe = np.maximum(1 - fcu - fs, 0)
    Eh = fcu * ECU + fs * Es + fe * EEP
    ap = (fcu * ECU * ACU + fs * Es * As + fe * EEP * AEP) / Eh
    smag = hoop * ECU / Eh
    scool = ECU * (ap - ACU)
    scu = smag + scool
    sst = hoop * Es / Eh
    Wac = Wac + g ** 2 * 1e-06 / 12 * sig * fs * area * L * duty
    Fz = q[3] * NI ** 2
    sz = Fz / (math.pi * r1 ** 2 * (al ** 2 - 1)) / np.maximum(1 - fs, 0.1)
    rin = np.maximum(r1 - 0.15, 0)
    ro = r1 * al + 0.15
    H = 2 * be * r1 + 0.3
    Acr = 2 * math.pi * (rin + ro) * H + 2 * math.pi * (ro ** 2 - rin ** 2)
    Q = Wac + C.STATIC_W_M2 * Acr + 2 * m * C.JOINT_R_OHM * I ** 2 + 2 * m * M.LEAD_20 * I / 1000.0
    Q60 = 2 * m * M.LEAD_60 * I / 1000.0 + C.SHIELD_W_M2 * Acr
    wpw = lambda Q, T: (300 - T) / T / np.minimum(0.35, 0.045 * np.maximum(Q, 1) ** 0.22)
    usd = lambda Q: 75000.0 * (np.maximum(Q, 1) / 25) ** 0.7
    wp = Q * wpw(Q, 4.2) + Q60 * wpw(Q60, 60)
    cap = M.REDUNDANCY * (usd(Q) * wpw(Q, 4.2) / wpw(Q, 20) + 0.25 * usd(Q60))
    tau = 2 * E / (m * V * I)
    Th = np.interp(I * I * (2.0 + tau / 2) / AcuT ** 2, M._Zg, M._Tg)
    Req = np.maximum((1e-07 * q[6] * NI * r1 ** 2 / 0.0005) ** (1 / 3), r1 * al * 1.05)
    parts = np.array([Vc * 1500000.0 * 1.35, Nt * Acu * L * 8960 * 12, fs * area * L * rs * 1.15 * us, Acr * M.CRYOSTAT_USD_PER_M2 * cryo, Nt * (a + 0.0003) * vent * L * 1000.0 * 25.0 + 0.25 * np.maximum(1 - fp - fs, 0) * area * L * 1000.0 * 25.0, np.maximum(1 - fp - fs, 0) * 0.75 * area * L * 1900 * 15, Nt * L * usd_m + (winding_usd(wind, Nt * L, (Acu + Ac) * 8900, m) if wind else 0)])
    land = math.pi * Req ** 2 * C.P['land_usd_m2']
    mag = parts.sum(0) if usd_mult is None else np.maximum(parts.sum(0), usd_mult(E / 1000000.0))
    thru = E_u * N_yr / 3600000.0
    pcs = 0.7 * 0.25 * P + 0.3 * 0.25 * P / s
    conv = M.CHOP_LOSS * P / s * np.sqrt(0.5 * (1 + s * s)) + M.INV_LOSS * 2 * thru / 8.76
    (pr_usd, pr_w, Vop, Vd) = (0.0, 0.0, V, V)
    if prot:
        (o, lev) = prot.split()
        (p0, fa, use, ns, drop, res, var, red, ratio, trip) = PROT[lev]
        k = ns if o == 'S' else 2 * red
        hw = k + (12 if o == 'T' else 0)
        pr_usd = m * hw * p0 * fa * np.maximum(I / (450 * use), 0.25) + E / 1000000.0 * (var if o == 'V' else res) + m * trip
        pr_w = m * k * drop * I
        conv = conv + pr_w
        if o in 'ST':
            Vd = 0.9 * V
        else:
            Vop = V / ratio
    tau = 2 * E / (m * Vd * I)
    Th = np.interp(I * I * (2.0 + tau / 2) / AcuT ** 2, M._Zg, M._Tg)
    capex = C.MULT * (mag + land + pcs + M.CONTROLS_USD + M.SECTION_USD * m + cap + pr_usd)
    opex = (wp + conv) * 8.76 * 0.1 + 0.02 * capex + 0.05 * cap
    cons = np.array([1 - fp - fs, 1 - sz / 60000000.0, m * Vop * s * I / P - 1, 1 - Th / M.T_HOT_MAX, 1 - Req / A.FENCE_MAX_M, 1 - B / 9.5, 1 - flux / q_rec, 1 - Ac / 2e-06, 1 - scu / scu_max, 1 - smag * (1 - s * s) / 90000000.0, 1 - sst * (1 - s * s) / srange, 1 - sst / smax, 1 - (r1 * al + 0.15) / r_max])
    return dict(tco=capex + 20 * opex, cons=cons, E=E, B=B, NI=NI, Wac=Wac, hy=hy, st=st, ed=ed, Q=Q, mag=mag, parts=parts, capex=capex, Th=Th, Req=Req, Vc=Vc, fs=fs, Nt=Nt, Ac=Ac, L=L, flux=flux, scu=scu, smag=smag, sst=sst, a=a, fp=fp, sz=sz, km=Nt * L / 1000.0, t_copper=Nt * L * Acu * 8.96, tau=tau, wp=wp, conv=conv, prot_usd=pr_usd + 0 * E, prot_w=pr_w + 0 * E)

def opt(E_u, P, N_yr, f, n_pop=120, gens=700, seed=0, **kw):
    rng = np.random.default_rng(seed); lo, hi = BND.T.copy(); lo[LOG], hi[LOG] = np.log(lo[LOG]), np.log(hi[LOG])
    def ev(u): x = lo + u * (hi - lo); x = np.where(LOG, np.exp(np.where(LOG, x, 0)), x).T; r = evaluate(x, E_u, P, N_yr, f, **kw); v = np.maximum(-r["cons"], 0).sum(0); return r["tco"] * (1 + 20 * v) + 1e7 * v, x, r
    U = rng.random((n_pop, 9)); F, _, _ = ev(U)
    for g in range(gens):
        a, b, c = (rng.permutation(n_pop) for _ in range(3)); bst = U[F.argmin()]; base = np.where(rng.random((n_pop, 1)) < .5, U + .5 * (bst - U), U[a])
        W = base + rng.uniform(.4, .9, (n_pop, 1)) * (U[b] - U[c]); W = np.where((W < 0) | (W > 1), rng.random(W.shape), W); W = np.where(rng.random(W.shape) < .85, W, U); G, _, _ = ev(W); k = G < F; U[k], F[k] = W[k], G[k]
    i = F.argmin(); _, x, r = ev(U[i:i + 1])
    return dict(ok=bool((r["cons"] >= -1e-3).all()), x=dict(zip(NM, map(float, x[:, 0]))), parts=[float(v) for v in r["parts"][:, 0]], cons=[round(float(v), 4) for v in r["cons"][:, 0]], **{k: float(r[k][0]) for k in r if k not in ("parts", "cons")})

def main():
    from smes.integrated.magnet_cost import fit
    from smes.exploration import duty_map as D
    rows = json.load(open_input("duty_map_same_strict.json"))["rows"]
    out = {}
    for n, (P, t, N) in best.CELLS.items():
        r = next(q for q in rows if (q["P"], q["t"], q["N"]) == (P, t, N)); low, cen = min(r[k][1] for k in D.OTH), min(r[k][0] for k in D.OTH); out[n] = dict(low=low, central=cen, fast=r["smes_bottom_up"]["tco"] / 1e6, cases={})
        for nm, kw in (("base", {}), ("cfrp", dict(struct="cfrp")), ("q5", dict(usd_mult=D.built["q5"] or (lambda E: fit.CPI * np.exp(D.a_ + D.b_ * np.log(E) - 1.69 * D.sd) * 1e6 / C.MULT))), ("$5/m", dict(usd_m=5.)), ("$20/m", dict(usd_m=20.)), ("flux 1.5 kW/m2", dict(q_rec=1.5e3)), ("flux 6 kW/m2", dict(q_rec=6e3)), ("flux 0.8 kW/m2", dict(q_rec=800.)), ("cryostat x1", dict(cryo=1.)), ("cryostat x4", dict(cryo=4.)), ("copper RRR 25", dict(rrr=4.))):
            if nm == "q5": kw = dict(usd_mult=lambda E: fit.CPI * np.exp(D.a_ + D.b_ * np.log(E) - 1.69 * D.sd) * 1e6 / C.MULT)
            o = [opt(P * t, P, N / 20, .5 / t, seed=k, **kw) for k in (0, 1, 2)]; w = min([q for q in o if q["ok"]] or o, key=lambda q: q["tco"]); w["seeds"] = [q["tco"] / 1e6 for q in o]; out[n]["cases"][nm] = w
            print(n, nm, "TCO %.2f low %.2f central %.2f fast %.2f" % (w["tco"] / 1e6, low, cen, out[n]["fast"]), w["ok"], [round(v, 2) for v in w["seeds"]], flush=True)
            if nm == "base": print({k: v for k, v in w.items() if k not in ("seeds",)}, flush=True)
    json.dump(out, open_output("best_repair.json", "w"), indent=1)

if __name__ == '__main__':
    main()
