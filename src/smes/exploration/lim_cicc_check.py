"""Change 3, checks of the cable-in-conduit designs (LIMITS.md): all cells, flow, fine grid, quench (L2, no helium flow), strand network (L3), limits sensitivity."""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
import numpy as np
from smes.exploration import lim_cicc as K
from smes.exploration import best
from smes.exploration import best_quench as Q
from smes.integrated.model import _cp_cu

def cable(stages, pitch, d=.8e-3):
    off = np.zeros((1, 0, 3)); r, p = [], []; pos = np.zeros((1, 0, 2)); Rb = d / 2
    lay = [np.zeros((1, 0))]; ang = np.zeros((1, 0)); rad = []
    for n_, pt in zip(stages, pitch): rr = Rb / math.sin(math.pi / n_); rad.append(rr); ang = np.concatenate([np.repeat(ang, n_, 0), np.tile(2 * math.pi * np.arange(n_) / n_, len(ang))[:, None]], 1); Rb = (Rb + rr) * (.9 if len(rad) > 1 else 1.)
    return ang, np.array(rad), np.array(pitch), Rb

def ntau(stages, pitch, Rc, d=.8e-3, nx=600):
    """Loss from dB/dt = 1 T/s. Rc: contact resistance for one metre of touching length, ohm m."""
    a, r, p, _ = cable(stages, pitch, d); tot = 0.; Lz = p[-1]
    for x in (np.arange(nx) + .5) / nx * Lz:
        th = a + 2 * math.pi * x / p; Y = (r * np.sin(th)).sum(1); Z = (r * np.cos(th)).sum(1); u = -(r * p / (2 * math.pi) * np.cos(th)).sum(1); D = np.hypot(Y[:, None] - Y, Z[:, None] - Z); c = np.triu((D < 1.1 * d), 1); tot += ((u[:, None] - u) ** 2 * c).sum() / Rc
    P_ = tot / nx; return P_ / (len(a) * math.pi * d * d / 4 / MU0)

def main():
    global MU0
    X, MU0, R = best.X, K.MU0, K.R
    o = json.load(open_input("lim_cicc.json"))
    out = {}
    RHO, CP, MUV = 130., 4300., 3.3e-6
    for n in "AB":
        for nt in (2, 10, 40):
            w = o[f"{n} ntau {nt} ms central 800"]; x = w["x"]; P, t, N = best.CELLS[n]; r1, r2, h = x["r1"], x["r1"] * x["alpha"], x["r1"] * x["beta"]; g = []; e = {}
            for nf in (576, 2304):
                c = X.coil(r1, r2, -h, h, w["NI"], nf); pr, pz, Br, Bz = X.winding_field([c], c); g.append((X.energy([c]), np.hypot(Br, Bz).max()))
            e["fine"] = dict(E=g[1][0] / w["E"] - 1, B=g[1][1] / w["B"] - 1, change=g[1][1] / g[0][1] - 1); B = g[1][1]
            A = w["f_he"]; L = w["km"] * 1e3; wet = (5 / 6) * w["nst"] * math.pi * .8e-3; Dh = 4 * A / wet; best_ = None
            best_ = dict(cons=w['cons'][-1], channels=x['nh'], hole_fraction=x['hc'])
            e["flow"] = best_; Tc = 9.2 * (1 - B / 14.5) ** .59; e["Tcs_margin_K"] = Tc - 4.5 - (Tc - 4.5) * .7 - .6; iop = x["I_kA"] * 1e3 / (w["Ac"] * max(5700e6 * (1 - B / 10.5), 1) / 3); e["load"] = iop; e["Tcs_margin_K"] = (Tc - 4.2) * (1 - iop) - .3 - .6
            for M_ in (400, 800):                                                                       # L2: conductor and its own helium (constant volume, 3.1 kJ/kg K), conduction, copper rho, detection 0.1 V for 0.2 s
                Ln = 20.; dx = Ln / M_; T = np.full(M_, 4.5); T[:max(1, int(.5 / dx))] = 12.; I = x["I_kA"] * 1e3; Acu = w["Ast"] - w["Ac"] / 3; Aj = x["fs"] * w["turn"]; tt = 0.; td = None; I0 = I; Lm = 2 * w["E"] / I ** 2; Rd = 9000 / I
                while (I > .02 * I0 or td is None) and tt < 200:
                    rho = np.array(Q.rhoT(T, B)); n_ = T > Tc - (Tc - 4.5) * iop; qv = np.where(n_, rho * I * I / Acu, 0.); C_ = w["Ast"] * 8960 * np.maximum(np.array([float(v) for v in _cp_cu(np.maximum(T, 4.))]), .1) + A * RHO * 3100 + Aj * 7900 * np.interp(T, [4, 20, 50, 100, 300], [2, 12, 100, 250, 470]); k = 2.44e-8 * T / rho * Acu; G = np.concatenate([[0], .5 * (k[1:] + k[:-1]) * (T[:-1] - T[1:]) / dx, [0]]); dt = min(.02, .3 * float((C_ * dx * dx / k).min())) if td is None else min(.05, .3 * float((C_ * dx * dx / k).min())); T = T + dt * (qv + (G[:-1] - G[1:]) / dx) / C_; tt += dt
                    V = 2 * float((rho * n_).sum()) * dx * I / Acu
                    if td is None and V > .1: td = tt + .2
                    if td and tt > td: I *= math.exp(-dt * Rd / Lm)
                e[f"quench {M_}"] = dict(T=float(T.max()), t_detect=td, normal_m=float((T > 9).sum() * dx), p_MPa_bound=RHO * 2077 * float(T.max()) / 1e6)
            e["quench_change"] = e["quench 800"]["T"] / e["quench 400"]["T"] - 1; out[f"{n} {nt} ms"] = e; print(n, nt, json.dumps(e, default=float), flush=True)
    d, p = .8e-3, .05
    ana = d * d * p * p / (8 * math.pi ** 2) / 1e-6 / (2 * math.pi * d * d / 4 / MU0)
    num = ntau((2,), (p,), 1e-6)
    print("L3 two-strand check", num / ana - 1)
    out["L3_check"] = num / ana - 1
    out["L3"] = {}
    for nm, st, pi_ in (("ITER-like pitches", (3, 4, 4, 5), (.045, .085, .145, .25)), ("short pitches", (3, 4, 4, 5), (.02, .04, .07, .12)), ("plus last stage 4", (3, 4, 4, 5, 4), (.02, .04, .07, .12, .4))):
        v = ntau(st, pi_, 1e-6); z = {f"{t} ms": v * 1e-6 / t / 1e-3 for t in (2, 10, 40)}; v2 = ntau(st, pi_, 1e-6, nx=1200); out["L3"][nm] = dict(ntau_at_1uohm_m=v, step=v2 / v - 1, Rc_needed_ohm_m={k: q * 1 for k, q in z.items()}); print(nm, out["L3"][nm], flush=True)
    rows = json.load(open_input("best_map.json"))
    out["cells"] = {}
    for nt in (.002, .01, .04):
        z = []
        for e in rows:
            c = [K.opt(k, E_u=1e8 * e["t"], P=1e8, N_yr=e["N"] / 20, f=min(.5 / e["t"], 1e3), ntau=nt, gens=500) for k in (0, 1)]; c = min((q for q in c if q["ok"]), key=lambda q: q["tco"], default=None); z.append(dict(t=e["t"], N=e["N"], tco=c and c["tco"] / 1e6, low=e["low"], central=e["central"]))
        out["cells"][nt] = z; print(nt, "central", [(c["t"], c["N"], round(c["tco"], 1), round(c["central"], 1), round(c["low"], 1)) for c in z if c["tco"] and c["tco"] < c["central"]], "low", sum(bool(c["tco"]) and c["tco"] < c["low"] for c in z), flush=True)
    json.dump(out, open_output("lim_cicc_check.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
