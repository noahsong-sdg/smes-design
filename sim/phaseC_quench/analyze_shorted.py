"""Terminal voltage of the three test ramps (400 A/s). Two readings of V(t) for the inductance:
 A  V = R k t + L k - A exp(-t/tau), R fixed at the analytic resistance of the two contact layers (the reading that was assumed before the test)
 B  V = R k t + L k - A exp(-t/tau), R free
The readings must agree for a useful result. python analyze_shorted.py -> results_shorted.json"""
import json, glob, math, numpy as np
from campaign_paths import arguments
ARGS = arguments(analysis=True)
CAMPAIGN = str(ARGS.campaign_dir)
ANALYSIS = str(ARGS.output_dir)
from scipy.optimize import curve_fit
k = 400.0; out = {}
for tag, rho in (("1e-9", 1e-9), ("1e-3", 1e-3), ("3e-3", 3e-3)):
    t, V = np.genfromtxt(glob.glob(f"{CAMPAIGN}/runs/st_{tag}/Geometry_1/Mesh_1/*/VoltageBetweenTerminals-*.csv")[0], delimiter=",", comments="#")[:, :2].T
    R = rho * 1e-4 / (2 * math.pi * 0.004) * (1 / 0.2605 + 1 / 0.2674)
    r = dict(R_analytic_uohm=R * 1e6, V_end_mV=V[-1] * 1e3, slope_end_uohm=(V[-1] - V[-2]) / (t[-1] - t[-2]) / k * 1e6, L_at_end_if_R_analytic_uH=(V[-1] - R * k * t[-1]) / k * 1e6, L_at_end_if_R_zero_uH=V[-1] / k * 1e6)
    if rho > 1e-6:
        m = t >= 0.05; f = lambda t, L, A, tau, Rf: Rf * 1e-6 * k * t + k * L * 1e-6 - A * np.exp(-t / tau)
        p, c = curve_fit(f, t[m], V[m], p0=(47, .02, .15, 5), bounds=([0, 0, .01, 0], [200, 1, 2, 200])); r["free_fit"] = dict(L_uH=p[0], tau_s=p[2], R_uohm=p[3], sd=np.sqrt(np.diag(c)).tolist())
    out[tag] = r
print(json.dumps(out, indent=1)); json.dump(out, open(f"{ANALYSIS}/results_shorted.json", "w"), indent=1)
