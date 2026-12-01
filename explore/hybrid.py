"""Graded 12-20 T solenoid: each radial layer uses the lowest-cost conductor that can carry the field (NbTi, Nb3Sn at 4.2 K; REBCO).
Loss: filaments 10 um (NbTi), 30 um (Nb3Sn, ASSUMED), Brandt strip with 20 filaments (REBCO, ASSUMED striation). AI duty.
"""
import json, math
import numpy as np
import solfast as S
from scipy.optimize import differential_evolution
A, C, M, X, MU0 = S.A, S.C, S.M, S.X, S.MU0
d = C.duty(.2); rng = np.random.default_rng(0)
JE = dict(NbTi=lambda B: 5700e6 * np.maximum(1 - B / 10.5, 1e-3) / 3,
          Nb3Sn=lambda B: 2.6e4 * 1e6 * B ** -.5 * np.maximum(1 - B / 25, 1e-3) ** 2 / B ** .5 / 2,                # ASSUMED, about 1250 A/mm2 wire at 12 T x 0.5 derate
          REBCO=lambda B: M.IC_DERATE * np.array([M.kim(b) for b in np.atleast_1d(B)]) / (1 if True else 1) * M.W_TAPE * 100 / (M.W_TAPE * M.T_TAPE))
USD = dict(NbTi=1.5e6, Nb3Sn=8e6, REBCO=24 / (M.W_TAPE * M.T_TAPE))      # $/m3; Nb3Sn ASSUMED


def design(v, lim, T=4.2):
    r1, al, be, s = math.exp(v[0]), v[1], math.exp(v[2]), v[3]; E = d["E_u"] / (1 - s * s); app = M.at_s(d["app"], s)
    c = X.coil(r1, r1 * al, -be * r1, be * r1, 1.0, 144); NI = math.sqrt(E / X.energy([c])); J = NI / c["area"]
    rr = r1 * (1 + (al - 1) * (np.arange(16) + .5) / 16); zz = be * r1 * np.array([0, .5, .8, .97]); pr, pz = np.repeat(rr, 4), np.tile(zz, 16)
    Br, Bz = X.field([c], pr + 1e-4, pz + 1e-4); Br, Bz = Br * NI, Bz * NI; B = np.hypot(Br, Bz); perp = np.maximum(abs(Br), B / 3).reshape(16, 4).max(1)
    Bl = B.reshape(16, 4).max(1); sal = min(600e6, 300e6 / (1 - s * s)); fs = np.maximum(J * (Bz.reshape(16, 4) * rr[:, None]).max(1), 0) / sal
    vol = 2 * math.pi * rr * r1 * (al - 1) / 16 * 2 * be * r1; cost = 0; ac = 0; fill = np.empty(16); kind = []; parts = {}
    for k in range(16):
        opt = [n for n in JE if (n == "REBCO" or Bl[k] < dict(NbTi=8.5, Nb3Sn=16)[n]) and (T == 4.2 or n == "REBCO")]
        def f(n): return J / (.7 * float(np.atleast_1d(JE[n](perp[k] if n == "REBCO" else Bl[k]))[0]))
        n = min(opt, key=lambda n: f(n) * USD[n]); fc = f(n); kind.append(n); fill[k] = (fc + J / 250e6) / M.FILL + fs[k]      # copper: 250 A/mm2 stabiliser
        V = fc * vol[k]; cost += V * USD[n] * 1.35; parts[n] = parts.get(n, 0) + V
        Bm = .5 * (1 - s) * B.reshape(16, 4)[k].mean(); Bp = .5 * (1 - s) * abs(Br.reshape(16, 4)[k]).mean()
        if n == "REBCO": q = C.ac_loss_per_m3_cycle("REBCO20", Bp, Bm, perp[k], 20); ac += C.ac_watts(q, V, app)
        else:
            jc = JE[n](Bl[k]) * (3 if n == "NbTi" else 2); dd = 10e-6 if n == "NbTi" else 30e-6; q = 8 / (3 * math.pi) * jc * dd * Bm * (1 / 3 if n == "NbTi" else .5); ac += C.ac_watts(float(q), V, app, True, s)
    Acr = 2 * math.pi * (max(r1 - .15, 0) + r1 * al + .15) * (2 * be * r1 + .3) + 2 * math.pi * ((r1 * al + .15) ** 2 - max(r1 - .15, 0) ** 2); I = d["P"] / s / 5e3
    cr = C.cryo(ac, T, I, Acr, n_joints=4); struct = float((fs * vol).sum()) * 1600 * 1.15 * 40
    cu = float((J / 250e6 * vol).sum()) * 8960 * 12; parts_usd = dict(conductor=cost, copper=cu, structure=struct, cryostat=Acr * 6000, land=0)
    o = C.rollup(parts_usd, d["P"], cr["wallplug"], cr["capex"], 2, s, app["thru_kWh_yr"])
    w = M.W_TAPE; sig_sc = float(max((abs(Br).reshape(16, 4).max(1)[k] * .5 * M.kim(perp[k]) * 100 * (1 / 20) / M.T_TAPE * 1) for k in range(16) if kind[k] == "REBCO")) / 1e6 if "REBCO" in kind else 0
    viol = max(0, fill.max() - 1) + max(0, Bl.max() / lim - 1) + max(0, 1 - Bl.max() / (lim - .5))
    return o["tco_musd"] * (1 + 20 * viol) + 10 * viol, dict(tco=o["tco_musd"], viol=viol, B=float(Bl.max()), E=E / 1e6, vol_m3=float(vol.sum()), layers={n: kind.count(n) for n in set(kind)}, cond_usd=cost, struct_usd=struct, ac_W=ac,
        static_W=C.STATIC_W_M2 * Acr, Q=cr["Q_cold"], dims=(r1, al, be), s=s, J=J / 1e6, energy_density_MJ_m3=E / 1e6 / float(vol.sum()), sc_stress_MPa=sig_sc)


if __name__ == "__main__":
    out = []
    for T in (4.2, 20):
        for lim in (6, 8, 12, 16, 20):
            res = min((differential_evolution(lambda v: design(v, lim, T)[0], [(math.log(.15), math.log(2)), (1.03, 3.5), (math.log(.1), math.log(3)), (.3, .95)], seed=k, maxiter=50, popsize=10, polish=False) for k in (1, 2)), key=lambda r: r.fun)
            o = design(res.x, lim, T)[1]; out.append(dict(T=T, lim=lim, **o)); print(T, lim, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in o.items()}, "AC/static %.1f" % (o["ac_W"] / o["static_W"]), flush=True)
            json.dump(out, open("hybrid.json", "w"), indent=1, default=float)
