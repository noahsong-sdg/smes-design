"""L4 (LIMITS.md): 3D winding of option T (0.8 kW/m2), and loss in space. Dump states that the plant permits never exceed the full current (lim_protT.json), so full current is the worst load."""
import json, math
import numpy as np
import best, best_structure as ST, best_repair as R
out = {}
for n in "AB":
    w = json.load(open("lim_design.json"))["T"][f"{n} T central 800"]; x = w["x"]; P, t, N = best.CELLS[n]; s = x["s"]; r1, r2, h = x["r1"], x["r1"] * x["alpha"], x["r1"] * x["beta"]; area = (r2 - r1) * 2 * h; Es, As = R.STRUCT["steel"][:2]; Acu = x["Acu_mm2"] * 1e-6; fc, fs = w["Nt"] * (Acu + w["Ac"]) / area, x["fs"]; fe = 1 - fc - fs; Eh = fc * R.ECU + fs * Es + fe * R.EEP; ah = (fc * R.ECU * R.ACU + fs * Es * As + fe * R.EEP * R.AEP) / Eh
    d = dict(name=n, r1=r1, r2=r2, h=h, I=x["I_A"], s=s, B=w["B"], NI=w["NI"], Nt=w["Nt"], area=area, J=w["NI"] / area, fcu=fc, fs=fs, lay=5, pack=dict(Eh=Eh, Et=8e9, nu=.25, G=3e9, ah=ah, at=-4e-3), rho=fc * 8960 + fs * 7900 + fe * 1500, struct=(Es, As)); out[n] = []
    for ms in ((2, 6, 12), (2, 6, 24), (4, 6, 24), (4, 6, 36)): out[n].append(dict(mesh=ms, r=ST.solve(d, *ms))); print(n, "model copper %.0f MPa" % (w["scu"] / 1e6), out[n][-1], flush=True)
json.dump(out, open("lim_struct.json", "w"), indent=1, default=float)
