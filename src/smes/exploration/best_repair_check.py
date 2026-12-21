"""The repaired designs of best_repair.json through the fine grid, 3D structure, loss in space and quench (limits of BEST-TWO.md).

Structure: 6 sub-packs, hoop stiffness from copper, steel and G10; transverse modulus 8 GPa (ASSUMED: spacers cover half of each channel).
Loss: local field; heat goes from each turn to its own helium channel. Margin = Tcs - 4.2 K - bath superheat (q / 5 kW/m2/K).
Quench: 3 x 3 turns, propagation to detection, then adiabatic hot spot with the exponential dump (no more growth of resistance: conservative).
"""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
import numpy as np
from smes.exploration import best
from smes.exploration import best_structure as ST
from smes.exploration import best_quench as Q
from smes.exploration import best_repair as R
from smes.integrated.model import _cp_cu

def main():
    X, MU0 = best.X, best.MU0
    out = {}
    for n, case in (("A", "base"), ("B", "base"), ("A", "flux 0.8 kW/m2"), ("B", "flux 0.8 kW/m2")):
        w = json.load(open_input("best_repair.json"))[n]["cases"][case]; x = w["x"]; P, t, N = best.CELLS[n]; s = x["s"]; r1, r2, h = x["r1"], x["r1"] * x["alpha"], x["r1"] * x["beta"]; m = round(x["m"]); area = (r2 - r1) * 2 * h
        Es, As = R.STRUCT["steel"][:2]; Acu = x["Acu_mm2"] * 1e-6; fc, fs = w["Nt"] * (Acu + w["Ac"]) / area, x["fs"]; fe = 1 - fc - fs; Eh = fc * R.ECU + fs * Es + fe * R.EEP; ah = (fc * R.ECU * R.ACU + fs * Es * As + fe * R.EEP * R.AEP) / Eh
        d = dict(name=n, r1=r1, r2=r2, h=h, I=x["I_A"], Acu=Acu, Ac=w["Ac"], V=x["V_kV"] * 1e3, s=s, t=t, f=.5 / t, duty=min(1, N / 20 * 2 * t / 3.156e7), E=w["E"], B=w["B"], NI=w["NI"], Nt=w["Nt"], L=w["L"], area=area, J=w["NI"] / area, fcu=fc, fs=fs, lay=5,
                 pack=dict(Eh=Eh, Et=8e9, nu=.25, G=3e9, ah=ah, at=-4e-3), rho=fc * 8960 + fs * 7900 + fe * 1500, struct=(Es, As), L_H=2 * w["E"] / (m * x["I_A"] ** 2))
        o = out[n + " " + case] = dict(tco=w["tco"], m=m)
        g = []
        for nf in (576, 2304): c = X.coil(r1, r2, -h, h, d["NI"], nf); pr, pz, Br, Bz = X.winding_field([c], c); g.append((X.energy([c]), np.hypot(Br, Bz).max(), d["J"] * abs(Bz * pr).max(), d["J"] * float((Bz * pr).mean())))
        hf = 1.045 * math.exp(R.S.SP[2].ev(math.log(x["alpha"]), math.log(x["beta"]))) * d["NI"] ** 2 / r1 ** 2; o["fine"] = dict(E=g[1][0] / d["E"] - 1, B=g[1][1] / d["B"] - 1, hoop=g[1][2] / hf - 1, grid_change=[g[1][k] / g[0][k] - 1 for k in range(3)]); print(n, {k: round(v, 3) for k, v in x.items()}, o["fine"], flush=True)
        pr, pz, Br, Bz, cell = __import__("best_loss").fields(d); dV = 2 * math.pi * pr * cell; B = np.hypot(Br, Bz); Bd = (1 - s) / t * B; fw = d["Nt"] * d["Ac"] / area; fu = d["Nt"] * Acu / area; a = math.sqrt(Acu + d["Ac"]); df = 10e-6; jc = 5700e6 * (1 - B / 10.5); Bm = .5 * (1 - s) * B; xx = np.minimum(Bm / (MU0 * jc * df / math.pi), 1)
        q = dict(hysteresis=fw / 3 * 2 / (3 * math.pi) * jc * df * Bd * np.where(xx < 1, xx ** 2, 1), strand=fw * Bd ** 2 / MU0 * 2 * 5e-3, copper_eddy=fu * Bd ** 2 * a * a / (12 * Q.rhoT(4.2, B)), steel=fs * Bd ** 2 * 1e-6 / (12 * 5e-7))
        W = {k: float((v * dV).sum()) * d["duty"] for k, v in q.items()}; qt = sum(q.values()); pm = qt * area / d["Nt"]; tc = 9.2 * (1 - B / 14.5) ** .59; mar = .3 * (tc - 4.2) - pm / (2 * a) / 5000
        o["loss"] = dict(terms_W=W, total_W=sum(W.values()), model_W=w["Wac"], ratio=sum(W.values()) / w["Wac"], W_per_m_max=float(pm.max()), margin_K=float(mar.min())); print(o["loss"], flush=True)
        o["structure"] = []
        for ms in ((2, 6, 12), (2, 6, 24), (4, 6, 24), (4, 6, 36)): o["structure"].append(ST.solve(d, *ms)); print(o["structure"][-1], flush=True)
        o["quench"] = []
        for kw in (dict(), dict(dx=.005), dict(thr=10.), dict(thr=.1), dict(B=.5), dict(helium="bath"), dict(helium="bath", zone=3., T0=20.), dict(helium="bath", zone=10., T0=30.)):
            r = Q.run(d, **(dict(n=3, dx=.01, t_end=.001) | kw | dict(t_end=kw.get("t_end", 4.), stop=True))); r.pop("hist")
            if r["t_detect"]:
                A = Acu + d["Ac"] * 2 / 3; T, tt, I = r["T_hot"], 0., d["I"]; Rd = d["V"] / d["I"]
                while I > .02 * d["I"]: dt = .002; T += dt * (I / A) ** 2 * float(Q.rhoT(T, kw.get("B", d["B"]))) / (8960 * float(_cp_cu(T))); I -= dt * Rd * I / d["L_H"]
                r["T_final"] = T
            o["quench"].append(dict(case=str(kw), **r)); print(kw, {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()}, flush=True)
        json.dump(out, open_output("best_repair_check.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
