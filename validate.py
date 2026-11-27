"""Independent cross-checks of every model in this repo. Writes out/validation.json; see VALIDATION.md.

V1  stored energy: field-energy integral of the 3D magpylib model vs analytic L I^2 / 2 (sizing.py)
V2  tape fits: hold out B > 5 T, refit, predict the held-out data (extrapolation error)
V3  compare.py: reproduce one TCO line by hand
V4  quench B3: closed-form MIITs sizing vs time-stepped hot-spot integration
V5  3D stress: Code_Aster winding-pack stress vs magnetic-pressure / hoop estimate
V6  AC-loss formula: full-penetration slab derivation vs the Brandt-Indenbom thin-strip result
V7  Monte Carlo convergence: two seeds / sample sizes (out/uncertainty*.json)
V8  power_design: geometry consistency (econ.cost now sees the 3 T preset)
"""
import contextlib
import io
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

HERE = Path(__file__).parent
OUT = HERE / "out"
MU0 = 4e-7 * math.pi
V = {}

# ---------------------------------------------------------------- V1
with contextlib.redirect_stdout(io.StringIO()):
    import analysis as A
P = json.loads((HERE / "params.json").read_text())
nr, nz, nphi = 70, 70, 10
r = np.linspace(A.R - A.a - 0.35, A.R + A.a + 0.35, nr)
z = np.linspace(-A.a - 0.35, A.a + 0.35, nz)
phi = (np.arange(nphi) + 0.5) * (2 * math.pi / 18) / nphi
RR, ZZ, PP = np.meshgrid(r, z, phi, indexing="ij")
pts = np.c_[(RR * np.cos(PP)).ravel(), (RR * np.sin(PP)).ravel(), ZZ.ravel()]
B2 = np.sum(A.B(pts) ** 2, axis=1).reshape(RR.shape)
dV = (r[1] - r[0]) * (z[1] - z[0]) * (2 * math.pi / 18 / nphi) * RR
E_field = 18 * float(np.sum(B2 / (2 * MU0) * dV))
E_analytic = 0.5 * P["inductance_H"] * A.I**2
V["V1_energy"] = {"E_field_integral_MJ": E_field / 1e6, "E_analytic_MJ": E_analytic / 1e6,
                  "rel_diff": E_field / E_analytic - 1}

# ---------------------------------------------------------------- V2
kim = lambda B, Ic0, B0, al: Ic0 / (1 + B / B0) ** al
errs = {}
for d in sorted((HERE / "data" / "robinson").glob("[0-9]*")):
    s = pd.read_excel(d / "Minimum Ic field dependences.xlsx", sheet_name="20K")
    s = s[s["Field (T)"] >= 0.5]
    tr, te = s[s["Field (T)"] <= 5], s[s["Field (T)"] > 5]
    if len(te) == 0:
        continue
    p, _ = curve_fit(kim, tr["Field (T)"], tr["Ic/w (A/cm)"], p0=(tr["Ic/w (A/cm)"].max() * 2, 1, 0.8),
                     bounds=([0, 1e-3, 0.05], [1e6, 50, 3]), maxfev=20000)
    e = kim(te["Field (T)"].to_numpy(), *p) / te["Ic/w (A/cm)"].to_numpy() - 1
    errs[d.name] = {"max_abs_pct": float(100 * np.abs(e).max()), "mean_pct": float(100 * e.mean())}
V["V2_kim_holdout_5to8T"] = errs

# ---------------------------------------------------------------- V3
with contextlib.redirect_stdout(io.StringIO()):
    import compare
app = compare.APPS["Fab voltage-sag ride-through"]; t = compare.TECH["Supercapacitor"]
Pk = app["P_MW"] * 1e3; E = Pk * app["t_s"] / 3600
E_inst = max(E / t["dod"], Pk / t["C_rate"])
capex = t["c_kW"] * Pk + t["c_kWh"] * E_inst
life = min(t["cal_years"], t["cycles"] / app["cycles_yr"]); repl = math.ceil(20 / life) - 1
loss = E * app["cycles_yr"] * (1 - t["eff"]) + t["standby_frac_per_h"] * E_inst * 8760
hand = capex + repl * (capex - t["c_kW"] * Pk) + 20 * (loss * 0.10 + t["om_frac"] * capex)
model = compare.tco(app, "Supercapacitor")["tco20_musd"] * 1e6
V["V3_compare_hand"] = {"hand_usd": hand, "model_usd": model, "rel_diff": model / hand - 1}

# ---------------------------------------------------------------- V4
with contextlib.redirect_stdout(io.StringIO()):
    import b3_protection as B3
c = next(c for c in B3.cases if c["sections"] == 18 and c["V_max_kV"] == 2 and c["t_detect_s"] == 0.1)
A_cu = B3.A_needed(c["MIITs_A2s"])
tt = np.linspace(0, 0.1 + 12 * c["tau_s"], 200_000); I = np.where(tt < 0.1, B3.I0, B3.I0 * np.exp(-(tt - 0.1) / c["tau_s"]))
T = np.empty_like(tt); T[0] = 20.0
for i in range(1, tt.size):  # explicit time stepping of gamma c_p dT/dt = rho J^2
    J = I[i - 1] / A_cu
    T[i] = T[i - 1] + B3.rho_cu(T[i - 1]) * J**2 / (8960 * B3.cp_cu(T[i - 1])) * (tt[i] - tt[i - 1])
V["V4_hotspot"] = {"closed_form_T_K": 150.0, "time_stepped_T_K": float(T[-1]), "A_cu_mm2": A_cu * 1e6}

# ---------------------------------------------------------------- V5
aster = json.loads((HERE / "sim/phaseB2_aster/b2/results.json").read_text())["comb_bonded"]
Bn = P["B_nominal_T"]
p_mag = Bn**2 / (2 * MU0)  # magnetic pressure at the inner leg
hoop = p_mag * A.a / P["winding_pack_radial_m"] / 2  # thin-ring order-of-magnitude
V["V5_stress"] = {"magnetic_pressure_MPa": p_mag / 1e6, "hoop_estimate_MPa": hoop / 1e6,
                  "aster_pack_vm_max_MPa": aster["vm_PACK"]["max"], "aster_case_vm_max_MPa": aster["vm_CASE"]["max"],
                  "aster_case_vm_raw_singular_MPa": aster["vm_CASE_raw"]["max"]}

# ---------------------------------------------------------------- V6
# Slab/full penetration (power_design.py): Q = Jc d w^2 Bm = Ic w Bm  (per cycle, per metre).
# Brandt-Indenbom thin strip, x = Bm/Bd, Bd = mu0 Jc d / pi:
#   Q = 4 a^2 (Jc d) Bd [2 ln cosh x - x tanh x],  a = w/2   -> Ic w Bm for x >> 1, ~x^4 for x << 1
def brandt(Ic, w, Bm):
    Jcd = Ic / w; Bd = MU0 * Jcd / math.pi; x = Bm / Bd
    return (w / 2) ** 2 * 4 * Jcd * Bd * (2 * math.log(math.cosh(x)) - x * math.tanh(x))
with contextlib.redirect_stdout(io.StringIO()):
    import power_design as pdz
Ic3 = pdz.ic_tape(3.0); w_f = 4e-3 / 40; Ic_f = Ic3 / 40; Bm = 0.25 * pdz.BPERP_OVER_BPEAK * 3 * 0.4
V["V6_ac_loss"] = {"Bm_T": Bm, "Bd_T": MU0 * (Ic_f / w_f) / math.pi,
                   "slab_J_per_m_per_filament": Ic_f * w_f * Bm,
                   "brandt_J_per_m_per_filament": brandt(Ic_f, w_f, Bm),
                   "slab_over_brandt": Ic_f * w_f * Bm / brandt(Ic_f, w_f, Bm), "note": "x=Bm/Bd near 1-2: slab form is an upper bound"}

# ---------------------------------------------------------------- V7
try:
    u1 = json.loads((OUT / "uncertainty.json").read_text())["results"]
    u2 = json.loads((OUT / "uncertainty_seed7.json").read_text())["results"]
    V["V7_mc_convergence"] = {a: {"p_smes_cheapest": [u1[a]["p_cheapest"]["SMES (power design)"], u2[a]["p_cheapest"]["SMES (power design)"]],
                                  "smes_p50": [u1[a]["pct"]["SMES (power design)"][1], u2[a]["pct"]["SMES (power design)"][1]]} for a in u1}
except FileNotFoundError:
    pass

# ---------------------------------------------------------------- V8
r3 = pdz.design(20e3, 3.0, 40); r8 = pdz.design(20e3, 8.0, 40)
V["V8_power_geometry"] = {"R_3T_m": r3["R_m"], "R_8T_m": r8["R_m"], "capex_3T": r3["capex_musd"], "capex_8T": r8["capex_musd"]}

(OUT / "validation.json").write_text(json.dumps(V, indent=2, default=float))
print(json.dumps(V, indent=1, default=float))
