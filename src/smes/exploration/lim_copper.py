"""Added after L4: the 3D copper stress of option T is about half of the model limit. The same optimization with a higher limit in the model, then 3D."""

from smes.exploration.files import open_output
import json
import math
from smes.exploration import best
from smes.exploration import best_structure as ST
from smes.exploration import best_repair as R

def main():
    out = {}
    for n in "AB":
        P, t, N = best.CELLS[n]
        for lim in (200e6, 250e6, 300e6, 350e6):
            w = min((z for z in (R.opt(P * t, P, N / 20, .5 / t, seed=k, gens=600, q_rec=800., wind="central", prot="T central", scu_max=lim) for k in (0, 1)) if z["ok"]), key=lambda z: z["tco"]); x = w["x"]
            s = x["s"]; r1, r2, h = x["r1"], x["r1"] * x["alpha"], x["r1"] * x["beta"]; area = (r2 - r1) * 2 * h; Es, As = R.STRUCT["steel"][:2]; fc, fs = w["Nt"] * (x["Acu_mm2"] * 1e-6 + w["Ac"]) / area, x["fs"]; fe = 1 - fc - fs; Eh = fc * R.ECU + fs * Es + fe * R.EEP; ah = (fc * R.ECU * R.ACU + fs * Es * As + fe * R.EEP * R.AEP) / Eh
            d = dict(name=n, r1=r1, r2=r2, h=h, I=x["I_A"], s=s, B=w["B"], NI=w["NI"], Nt=w["Nt"], area=area, J=w["NI"] / area, fcu=fc, fs=fs, lay=5, pack=dict(Eh=Eh, Et=8e9, nu=.25, G=3e9, ah=ah, at=-4e-3), rho=fc * 8960 + fs * 7900 + fe * 1500, struct=(Es, As)); r = ST.solve(d, 2, 6, 24); out[f"{n} {lim:g}"] = dict(tco=w["tco"], x=x, cu3d=max(r["hoop_cu_full"]), rng3d=max(r["hoop_cu_range"]), smag=w["smag"]); print(n, lim / 1e6, "tco %.2f" % (w["tco"] / 1e6), "copper 3D", r["hoop_cu_full"], "range", r["hoop_cu_range"], "fs %.3f alpha %.2f model magnetic %.0f" % (fs, x["alpha"], w["smag"] / 1e6), flush=True)
    json.dump(out, open_output("lim_copper.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
