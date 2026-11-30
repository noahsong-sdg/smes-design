"""Fit V(t) = L*dI/dt + R*I + A1 exp(-t/t1) + A2 exp(-t/t2) to the test ramps; R fixed at the analytic two-layer value.
python analyze_shorted.py -> results_shorted.json"""
import json, glob, math, numpy as np
from scipy.optimize import curve_fit
out = {}
for tag, rho in (("1e-9", 1e-9), ("1e-3", 1e-3), ("3e-3", 3e-3)):
    f = glob.glob(f"runs/st_{tag}/Geometry_1/Mesh_1/*/VoltageBetweenTerminals-*.csv")
    if not f: continue
    t, V = np.genfromtxt(f[0], delimiter=",", comments="#")[:, :2].T; k = 400.0
    R = rho * 1e-4 / (2 * math.pi * 0.004) * (1 / 0.2605 + 1 / 0.2674)
    W = V - R * k * t; r = dict(R_contact_uohm=R * 1e6, L_at_end_uH=W[-1] / k * 1e6)
    if rho > 1e-6:
        m = t >= 0.05; g = lambda t, L, A, tau: k * L * 1e-6 - A * np.exp(-t / tau)
        p, _ = curve_fit(g, t[m], W[m], p0=(47, .01, .1)); r.update(L_fit_uH=p[0], tau_s=p[2], rms_mV=float(np.std(W[m] - g(t[m], *p)) * 1e3))
    out[tag] = r
print(json.dumps(out, indent=1)); json.dump(out, open("results_shorted.json", "w"), indent=1)
