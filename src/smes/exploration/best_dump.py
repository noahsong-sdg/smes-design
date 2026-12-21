"""Dump of one winding: circuit of m coupled windings (one above the other), force, field, loss and hot spot. Limits in BEST-TWO.md.

The filament grid gives the inductance matrix and the field of each winding at the cell corners. Implicit Euler steps. Case 4: cells of the failed
winding above their critical current (or above Tc) become normal and stay normal; adiabatic, current in the copper (copper heat capacity only).
Cases 1-4 were set before the first results. Cases 5 and 6 were added AFTER the first results: case 5, four series switches for each winding, one fails (3/4 of
R stays); case 6, one winding dumps and the trip of its converter makes all windings dump 20 ms later. A nested layout is not used: its matrix is not positive definite.
"""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
import numpy as np
from smes.exploration import best
from smes.exploration import best_repair as R
from smes.exploration import best_quench as Q
from smes.integrated.model import _cp_cu

X, MU0 = best.X, best.MU0

CP = lambda T: 8960 * np.maximum(_cp_cu(np.maximum(T, 4.)), .08)

def build(w, fine=1):
    x = w["x"]; r1, r2, h = x["r1"], x["r1"] * x["alpha"], x["r1"] * x["beta"]; m = max(1, round(x["m"])); dr, H = r2 - r1, 2 * h
    kz = fine * max(2, math.ceil(40 / m)); nz = m * kz; nr = max(2, round(dr / (H / nz)))
    e, g = np.linspace(r1, r2, nr + 1), np.linspace(-h, h, nz + 1); rc, zc = .5 * (e[1:] + e[:-1]), .5 * (g[1:] + g[:-1]); RR, ZZ = np.meshgrid(rc, zc, indexing="ij"); own = np.repeat(np.arange(nz)[None, :] // kz, nr, 0)
    cell = (dr / nr) * (H / nz); gm = .2235 * (dr / nr + H / nz); o = own.ravel(); nt = np.bincount(o).astype(float); Nw = w["Nt"] / m; wt = Nw / nt[o]; r, z = RR.ravel(), ZZ.ravel(); L = np.zeros((m, m)); A, B_ = np.meshgrid(r, r, indexing="ij"); M = X._mutual(A, B_, z[:, None] - z[None, :]); np.fill_diagonal(M, MU0 * r * (np.log(8 * r / gm) - 2)); P = np.zeros((m, r.size)); P[o, np.arange(r.size)] = wt; L = P @ M @ P.T
    pr, pz = np.meshgrid(e, g, indexing="ij"); Gr, Gz = [], []
    for j in range(m):
        k = o == j; br, bz = X.field([dict(r=r[k], z=z[k], w=wt[k])], pr.ravel(), pz.ravel()); Gr.append(br.reshape(pr.shape)); Gz.append(bz.reshape(pr.shape))
    Gr, Gz = np.array(Gr), np.array(Gz); mid = lambda a: .25 * (a[:, 1:, 1:] + a[:, 1:, :-1] + a[:, :-1, 1:] + a[:, :-1, :-1])
    Es, As = R.STRUCT["steel"][:2]; fc = w["Nt"] * (x["Acu_mm2"] * 1e-6 + w["Ac"]) / w_area(x); fe = max(0, 1 - fc - x["fs"]); Eh = fc * R.ECU + x["fs"] * Es + fe * R.EEP; ap = (fc * R.ECU * R.ACU + x["fs"] * Es * As + fe * R.EEP * R.AEP) / Eh
    return dict(m=m, L=L, r=r, z=z, o=o, wt=wt, Br=mid(Gr).reshape(m, -1), Bz=mid(Gz).reshape(m, -1), Aax=math.pi * (r2 ** 2 - r1 ** 2) * (1 - x["fs"]), I0=x["I_A"], V=x["V_kV"] * 1e3, Acu=x["Acu_mm2"] * 1e-6 + w["Ac"] * 2 / 3, Ac=w["Ac"], a=w["a"], len_cell=2 * math.pi * r * wt, J=w["Nt"] / w_area(x), hf=R.ECU / Eh, cool=R.ECU * (ap - R.ACU), R0=x["V_kV"] * 1e3 / x["I_A"])

def w_area(x): return x["r1"] ** 2 * (x["alpha"] - 1) * 2 * x["beta"]

def state(d, I, dI):
    Br, Bz = I @ d["Br"], I @ d["Bz"]; B = np.hypot(Br, Bz); Ic = np.maximum(5700e6 * (1 - B / 10.5), 1e5) / 3 * d["Ac"]; own = I[d["o"]]; F = np.bincount(d["o"], own * d["wt"] * -Br * 2 * math.pi * d["r"], d["m"]); Bd = np.hypot(dI @ d["Br"], dI @ d["Bz"])
    q = d["Ac"] * (Bd ** 2 / MU0 * 1e-2 + 2 / (3 * math.pi) * 5700e6 / 3 * np.maximum(1 - B / 10.5, .05) * 1e-5 * Bd) + d["Acu"] * Bd ** 2 * d["a"] ** 2 / (12 * Q.rhoT(4.2, B)); load = np.abs(own) / Ic; hoop = own * d["J"] * Bz * d["r"] * d["hf"] + d["cool"]
    sz = np.cumsum(F)[:-1] / d["Aax"] if d["m"] > 1 else np.zeros(1)
    return B, Ic, load, np.bincount(d["o"], load, d["m"]) / np.bincount(d["o"]), sz, hoop, q / (2 * d["a"])

def run(d, case, i, T0, ndt, keep=.75, delay=.02, clamp=False):
    m, L, R0 = d["m"], d["L"], d["R0"]; I = np.full(m, d["I0"]); r = np.zeros(m); t = 0.; out = dict(case=case, winding=i, load=0., load_winding=None, V=0., sz_max=-1e9, sz_min=1e9, flux=0., I_ratio=1., copper=0.)
    if case in (1, 2): r[i] = R0
    if case == 3: r[:] = R0
    if case == 4: r[:] = R0; r[i] = 0
    if case == 5: r[:] = R0; r[i] = keep * R0
    if case == 6: r[i] = R0
    tall = L.sum() / m / R0
    Th = T0; T = np.full(d["r"].size, 4.2); nrm = np.zeros(d["r"].size, bool); k4 = d["o"] == i; tau = tall if case in (3, 4, 5) else L[i, i] / R0; dt = tau / ndt; n = 0; first = None
    while t < 12 * (tall if case == 6 else tau) and n < 40 * ndt:
        if case == 6 and t >= delay and not r.all(): r[:] = R0; dt = tall / ndt
        Rk = 0.
        if case == 4:
            rho = Q.rhoT(T, d["Bc"] if "Bc" in d else 4.); Rk = float((rho * d["len_cell"] * nrm / d["Acu"])[k4].sum()); r[i] = Rk
        if clamp:                                                                                                # varistor: V = V0 (I / I0)^(1/30); tail below 1 % of I0 is a resistance
            act = r > 0; mag = np.maximum(np.abs(I), .01 * d["I0"]); rv = R0 * d["I0"] * (mag / d["I0"]) ** (1 / 30) / mag; r = np.where(act, rv, 0.)
            if case == 5: r[i] *= keep
            if case == 4: r[i] = Rk
        hold = case == 1
        if hold: Inew = I.copy(); Inew[i] = I[i] / (1 + dt * r[i] / L[i, i])
        else: Inew = np.linalg.solve(L + dt * np.diag(r), L @ I)
        dI = (Inew - I) / dt; I = Inew; t += dt; n += 1; V = np.abs(L @ dI) if hold else np.abs(r * I)
        if hold: V[i] = r[i] * I[i]
        if case == 4: V[i] = 0.; out["V_internal"] = max(out.get("V_internal", 0), abs(Rk * I[i]))
        if n % 4 == 1 or case == 4 and n < 2 * ndt:
            B, Ic, load, _, sz, hoop, fl = state(d, I, dI); d["Bc"] = np.maximum(B, .1); cold = (d["o"] != i) if case not in (3, 5, 6) else np.ones(load.size, bool)
            if case == 4:
                nrm |= k4 & ((load > 1) | (T > 9)); first = first or (t if nrm.any() else None); cold = ~k4
            mx = load[cold].max() if cold.any() else 0.
            if mx > out["load"]: out["load"], out["load_winding"] = float(mx), int(d["o"][cold][load[cold].argmax()])
            out["flux"] = max(out["flux"], float(fl[cold].max()) if cold.any() else 0); out["copper"] = max(out["copper"], float(hoop.max()) / 1e6); out["sz_max"] = max(out["sz_max"], float(sz.max()) / 1e6); out["sz_min"] = min(out["sz_min"], float(sz.min()) / 1e6); out["I_ratio"] = max(out["I_ratio"], float(np.abs(I).max() / d["I0"]))
        out["V"] = max(out["V"], float(np.delete(V, i).max()) if m > 1 and case not in (3, 5, 6) else float(V.max()))
        if case != 4: Th += dt * (I[i] / d["Acu"]) ** 2 * float(Q.rhoT(Th, 4.)) / float(CP(np.array(Th)))
        else:
            s = k4 & nrm; T[s] += dt * (I[i] / d["Acu"]) ** 2 * rho[s] / CP(T[s])
            if T.max() > 1000: out["stopped_1000K"] = True; break
    out.update(T_hot=float(Th if case != 4 else T.max()), tau=tau, I_i_end=float(I[i] / d["I0"]), t_first_normal=first)
    out["limits"] = dict(load=out["load"] <= .9 or case == 4, V=out["V"] <= 1.001e4, sz=out["sz_max"] <= 60, tension=out["sz_min"] >= -5, copper=out["copper"] <= 200, flux=out["flux"] <= 800, hot=out["T_hot"] <= 150); out["ok"] = all(out["limits"].values()); return out

def main():
    src = sys.argv[1:] or ["best_repair.json:A:flux 0.8 kW/m2", "best_repair.json:B:flux 0.8 kW/m2"]
    res = {}
    for s in src:
        f, n, c = s.split(":"); w = json.load(open_input(f)); w = w[n]["cases"][c] if f == "best_repair.json" else w["designs"][f"{n} {c}"]
        T0 = Q.run(dict(I=w["x"]["I_A"], Acu=w["x"]["Acu_mm2"] * 1e-6, Ac=w["Ac"], B=w["B"], V=w["x"]["V_kV"] * 1e3, L=w["L"], L_H=2 * w["E"] / w["x"]["I_A"] ** 2 / max(1, round(w["x"]["m"]))), n=3, dx=.01, t_end=4., stop=True)["T_hot"]; print(s, "hot spot at the switch, K:", T0, flush=True)
        for fine, ndt in ((1, 400), (2, 400), (1, 1200)):
            d = build(w, fine)
            m = d["m"]; e = d["L"].sum() * d["I0"] ** 2 / 2; _, _, l0, _, s0, h0, _ = state(d, np.full(m, d["I0"]), np.zeros(m)); k = [0, m // 2, m // 4]; key = s + f" fine={fine} ndt={ndt}"; res[key] = dict(eig_min=float(np.linalg.eigvalsh(d["L"])[0]), E_check=e / w["E"] - 1, load0=float(l0.max()), sz0=float(s0.max()) / 1e6, copper0=float(h0.max()) / 1e6, k_adjacent=float(d["L"][m // 2, m // 2 - 1] / d["L"][m // 2, m // 2]) if m > 1 else None, L_total=float(d["L"].sum()), L_one=float(d["L"][m // 2, m // 2]), runs=[]); print(key, {a: b for a, b in res[key].items() if a != "runs"}, flush=True)
            for case in (1, 2, 3, 4, 5, 6):
                for i in sorted(set(k if case != 3 else k[:1])):
                    r = run(d, case, i, T0, ndt); res[key]["runs"].append(r); print("  ", {a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items() if a != "limits"}, "FAIL:", [a for a, b in r["limits"].items() if not b], flush=True)
    w = json.load(open_input("best_wind.json"))["designs"]["A central 800"]
    d = build(w, 2)
    i = d["m"] // 2
    res["added scan, A central 800, fine=2"] = scan = []
    for kw in [dict(case=5, keep=1 - 1 / n) for n in (4, 6, 8, 12, 20)] + [dict(case=6, delay=q) for q in (.02, .01, .005, .002)] + [dict(case=5, keep=.75, ndt=4000), dict(case=6, delay=.02, ndt=4000)] + [dict(case=4, ndt=n, win=q) for q in (0, i) for n in (2000, 6000, 12000)]:
        r = run(d, kw["case"], kw.get("win", i), 22.7, kw.get("ndt", 1200), kw.get("keep", .75), kw.get("delay", .02)); scan.append(dict(kw=kw, **r)); print(kw, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items() if a != "limits"}, "FAIL:", [a for a, b in r["limits"].items() if not b], flush=True)
    json.dump(res, open_output("best_dump.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
