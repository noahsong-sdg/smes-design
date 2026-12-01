"""Domain 3: cryostat thermal network for the power design (20 kA, 3 T, 40 filaments) + cryocooler-trip transient.

Nodes: 300 K vessel -> 60 K shield/lead intercept -> 20 K cold mass. Every heat path is computed from geometry and
material property integrals instead of a lumped 25 W:
- radiation through MLI (300->60 K) and from shield to cold mass (60->20 K)
- conduction through the G10 support struts (thermal-conductivity integrals, NIST)
- current leads (optimum Cu to 60 K, HTS 60->20 K), cable joints (n * R * I^2), AC loss (power_design)
Transient: all cryocoolers trip; how long until the winding reaches its current-sharing temperature?
Bands are sampled (Monte Carlo).
Writes out/thermal_network.json, out/thermal_network.png.
"""
import contextlib
import io
import json
import math
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

with contextlib.redirect_stdout(io.StringIO()):
    import power_design as pdz

OUT = Path(__file__).with_name("out")
D = pdz.design(20e3, 3.0, 40)
R, a, I = D["R_m"], D["a_m"], 20e3
r_c = a * 1.25 + 0.15                     # cryostat minor radius: pack + case + gap (power design)
A_vessel = 4 * math.pi**2 * R * r_c       # m^2
A_shield = 4 * math.pi**2 * R * (r_c - 0.075)

# G10 thermal-conductivity integrals (normal direction), NIST cryogenic material database, W/m
G10_INT = {(20, 60): 7.0, (60, 300): 108.0}
# 316 stainless (not used for struts; reference): 20-60 K ~ 95, 60-300 ~ 2900 W/m


def steady(p):
    n_struts = 12 * max(1.0, (R / 0.85) ** 1.5)       # struts scale with cold mass (~R^1.5..2)
    A_strut, L_seg = math.pi * 0.04**2, 0.35
    q = {}
    q["MLI_300_60"] = p["mli_W_m2"] * A_vessel
    q["struts_300_60"] = n_struts * A_strut * G10_INT[(60, 300)] / L_seg
    q["leads_60"] = 2 * p["lead60_W_kA"] * I / 1e3
    q["rad_60_20"] = p["rad20_W_m2"] * A_shield
    q["struts_60_20"] = n_struts * A_strut * G10_INT[(20, 60)] / L_seg
    q["leads_20"] = 2 * p["lead20_W_kA"] * I / 1e3
    q["joints_20"] = p["n_joints"] * p["R_joint_nohm"] * 1e-9 * (0.8 * I) ** 2   # rms current ~0.8 I0 in the swing
    q["ac_loss_20"] = D["ac_loss_cold_kW"] * 1e3 * p["ac_mult"]
    Q60 = q["MLI_300_60"] + q["struts_300_60"] + q["leads_60"]
    Q20 = q["rad_60_20"] + q["struts_60_20"] + q["leads_20"] + q["joints_20"] + q["ac_loss_20"]
    W = Q20 * pdz.cryo_wpw(Q20, 20) + Q60 * pdz.cryo_wpw(Q60, 60)
    return q, Q20, Q60, W


BANDS = {"mli_W_m2": (0.6, 1.0, 1.6), "rad20_W_m2": (0.02, 0.05, 0.12), "lead60_W_kA": (38, 42, 50),
         "lead20_W_kA": (0.3, 0.6, 1.2), "n_joints": (36, 54, 90), "R_joint_nohm": (1, 2.5, 6), "ac_mult": (0.6, 1, 1.8)}
MODE = {k: v[1] for k, v in BANDS.items()}
q0, Q20_0, Q60_0, W0 = steady(MODE)
random.seed(3)
mc = [steady({k: random.triangular(lo, hi, md) for k, (lo, md, hi) in BANDS.items()}) for _ in range(4000)]
Q20s = np.array([m[1] for m in mc]); Q60s = np.array([m[2] for m in mc]); Ws = np.array([m[3] for m in mc])

# ---------------------------------------------------------------- cryocooler trip transient (adiabatic cold mass)
# Use actual structural steel mass from power_design when present (instead of fixed-B R^3 scaling across 8 T -> 3 T)
m_struct = max(float(D.get("struct_t", 2.0)) * 1e3, 2000.0)
m_tape = D["tape_km"] * 1e3 * 4e-3 * 95e-6 * 8000


def cp_ss(T):   # 316LN stainless steel, J/(kg K) (NIST cryogenic interpolation, 10-100 K)
    T_pts = (10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 80.0, 100.0)
    cp_pts = (5.0, 17.0, 38.0, 67.0, 100.0, 134.0, 205.0, 265.0)
    return float(np.interp(T, T_pts, cp_pts))


def cp_cu(T):   # OFHC copper, J/(kg K) (NIST cryogenic interpolation, 10-100 K)
    T_pts = (10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 80.0, 100.0)
    cp_pts = (0.86, 7.5, 27.0, 60.0, 96.0, 137.0, 205.0, 254.0)
    return float(np.interp(T, T_pts, cp_pts))


def cp_tape(T):  # mostly Cu stabiliser + Hastelloy/SS substrate
    return 0.8 * cp_cu(T) + 0.2 * cp_ss(T)


T_CS = 20.0 + 0.30 * (92.0 - 20.0)  # Ic ~ linear in (Tc* - T); at 70 % load line, margin is 30 % of (Tc* - T_op) -> 41.6 K
dt, T, t, trace = 1.0, 20.0, 0.0, []
Q_trip = Q20_0 + 0.0  # shield warms too, which adds radiation; ignore (optimistic)
while T < T_CS and t < 86400 * 3:
    C = m_struct * cp_ss(T) + m_tape * cp_tape(T)
    T += Q_trip * dt / C; t += dt
    trace.append((t, T))
t_ride = t

res = {"geometry": {"A_vessel_m2": A_vessel, "A_shield_m2": A_shield},
       "nominal_W": q0, "Q20_W": Q20_0, "Q60_W": Q60_0, "wallplug_kW": W0 / 1e3,
       "Q20_p10_p50_p90": np.percentile(Q20s, [10, 50, 90]).tolist(),
       "Q60_p10_p50_p90": np.percentile(Q60s, [10, 50, 90]).tolist(),
       "wallplug_kW_p10_p50_p90": (np.percentile(Ws, [10, 50, 90]) / 1e3).tolist(),
       "previous_power_design_Q20_W": D["Q20_W"], "previous_power_design_Q60_W": D["Q60_W"],
       "trip": {"cold_mass_kg": m_struct + m_tape, "T_cs_K": T_CS, "ride_through_s": t_ride,
                "note": "time from total cryocooler loss to current-sharing at the 20 K load; dump must be triggered before this"}}
(OUT / "thermal_network.json").write_text(json.dumps(res, indent=2, default=float))

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ks = list(q0); ax[0].barh(ks, [q0[k] for k in ks], color=["#c0392b" if k.endswith("20") else "#4a7bb7" for k in ks])
ax[0].set_xscale("log"); ax[0].set_xlabel("W (nominal)"); ax[0].set_title("heat paths (red: 20 K, blue: 60 K)", fontsize=10)
tr = np.array(trace); ax[1].plot(tr[:, 0] / 60, tr[:, 1]); ax[1].axhline(T_CS, color="r", ls="--")
ax[1].set_xlabel("minutes after all cryocoolers trip"); ax[1].set_ylabel("cold mass T (K)")
ax[1].set_title(f"ride-through to T_cs = {T_CS:.0f} K: {t_ride/60:.0f} min", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "thermal_network.png", dpi=140); plt.close(fig)
print(json.dumps(res, indent=1, default=float))
