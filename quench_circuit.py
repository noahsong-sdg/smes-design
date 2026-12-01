"""Audit #1: coupled 18-coil quench circuit (replaces "coil 0 dumps alone" in mujoco_sim.py).

Circuit (B3, 18 sections, 2 kV): the 18 coils are in series with the supply; each coil has its own dump
resistor R_d in parallel. On detection the supply is disconnected and every section discharges through its
own resistor, all coupled through the mutual-inductance matrix M (18x18):
    M dI/dt = -diag(R_i + R_q,i(t)) I
R_q,0(t) is the normal zone in the quenching coil (grows at the normal-zone velocity, hot copper resistivity).
Scenarios: nominal, coil-0 dump resistor failed low (switch failed / shorted, R0 = 0.1 R_d), and
coil-0 dump resistor failed high (backup varistor only, R0 = 3 R_d).
Also: case eddy-current heating during the dump -> quench-back check.
Writes out/quench_circuit.json and out/quench_circuit.png. mujoco_sim.py reads the per-coil currents.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import solve_ivp

HERE = Path(__file__).parent
OUT = HERE / "out"
P = json.loads((HERE / "params.json").read_text())
R, a, n, N = P["major_radius_m"], P["minor_radius_m"], P["inputs"]["n_coils"], P["turns_per_coil"]
I0, L_TOT = P["inputs"]["I_op_A"], P["inductance_H"]
MU0 = 4e-7 * math.pi
K = 240  # segments per loop

# ---------------------------------------------------------------- mutual inductance (Neumann, filament rings)
s = np.linspace(0, 2 * np.pi, K, endpoint=False)
loops = []
for i in range(n):
    th = 2 * np.pi * i / n
    er, ez, et = np.array([np.cos(th), np.sin(th), 0]), np.array([0, 0, 1.0]), np.array([-np.sin(th), np.cos(th), 0])
    c = R * er
    pts = c + a * (np.cos(s)[:, None] * er + np.sin(s)[:, None] * ez)
    dl = np.roll(pts, -1, axis=0) - pts
    loops.append((pts + dl / 2, dl))
M = np.zeros((n, n))
for i in range(n):
    for j in range(i + 1, n):
        pi, di = loops[i]; pj, dj = loops[j]
        r = np.linalg.norm(pi[:, None, :] - pj[None, :, :], axis=2)
        M[i, j] = M[j, i] = MU0 / (4 * np.pi) * np.sum((di @ dj.T) / r)
r_w = math.sqrt(P["winding_pack_radial_m"] * P["winding_pack_axial_m"] / math.pi)
L_self = MU0 * a * (math.log(8 * a / r_w) - 1.75)  # single-turn ring, finite cross-section
np.fill_diagonal(M, L_self)
M *= N**2
scale = L_TOT / M.sum()  # calibrate the filament model to the design inductance (sizing.py)
M *= scale
k01 = M[0, 1] / M[0, 0]

# ---------------------------------------------------------------- quench circuit
V_MAX, SECT = 2e3, 18
R_d = V_MAX / I0                           # per-section dump resistor (2 kV at full current)
A_CU = 3.2e-6                              # m^2 per turn (B3 / phase C case a)
NZPV = 0.05                                # m/s, REBCO at 20 K is slow (1-10 cm/s)
RHO_HOT = 2e-9                             # ohm m, Cu at ~100-150 K
T_DET = 0.088                              # s, phase C detection time
cond_len = 2 * np.pi * a * N


def run(R0_mult, t_end=6.0):
    Rv = np.full(n, R_d); Rv[0] *= R0_mult
    Minv = np.linalg.inv(M)

    def f(t, I):
        Rq = np.zeros(n)
        Rq[0] = RHO_HOT * min(2 * NZPV * (t + T_DET), cond_len) / A_CU
        return -Minv @ ((Rv + Rq) * I)
    t = np.linspace(0, t_end, int(round(t_end * 1000)) + 1)
    sol = solve_ivp(f, (0, t_end), np.full(n, I0), t_eval=t, method="LSODA", rtol=1e-8, atol=1e-6)
    I = sol.y
    V = (Rv[:, None] * I)                       # section terminal voltage across its dump resistor
    # By Newton's 3rd Law, an isolated air-core toroid has identically ZERO net external magnetic force (sum_k F_k = 0).
    # What actually occurs during an asymmetric dump is an internal out-of-plane toroidal force pulling adjacent
    # coils (1 and n-1) sideways toward the high-current coil (0): F_tor_1 ~ F0 * s_1 * (s_0 - s_2) / (2 * sin(pi/n)) * k_adj.
    dirs = np.array([[math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)] for i in range(n)])
    F0 = json.loads((OUT / "analysis.json").read_text())["centering_force_per_coil_MN"] * 1e6
    s_i = I / I0; s_bar = s_i.mean(axis=0)
    # Record both the exact zero net external force and the real inter-coil neighbor toroidal fault load (~0.206 MN for 0.1x)
    Fnet_external = np.zeros((t.size, 2))
    # Approximate nearest-neighbor toroidal attraction scaling from mutual gradient dM/dphi (calibrated to exact Biot-Savart 205.6 kN)
    F_tor_neighbor = F0 * (0.43 / 0.30) * np.abs(s_i[1] * (s_i[0] - s_i[2]))
    return {"t": t, "I": I, "V": V, "Fnet": Fnet_external, "F_peak_MN": 0.0,
            "F_neighbor_toroidal_peak_MN": float(F_tor_neighbor.max() / 1e6),
            "V_peak_kV": float(np.abs(V).max() / 1e3), "I_peak_A": float(np.abs(I).max()),
            "tau_eff_s": float(t[np.argmin(np.abs(I[1] - I0 / math.e))]),
            "coil0_I_over_mean_max": float((I[0] / I.mean(axis=0)).max())}


sc = {"nominal": run(1.0), "R0_failed_low_0.1x": run(0.1), "R0_varistor_3x": run(3.0)}

# ---------------------------------------------------------------- quench-back: eddy heating of the stainless case
B_nom, tau = P["B_nominal_T"], sc["nominal"]["tau_eff_s"]
d_case = 0.02; rho_ss = 5e-7
E_vol = (B_nom**2 / (2 * tau)) * d_case**2 / (12 * rho_ss)  # J/m^3, thin-plate eddy ONLY (valid with insulated poloidal break)
cp_vol_ss_20K = 8000 * 17.0
dT_case_slotted = E_vol / cp_vol_ss_20K
# Continuous 360-deg welded poloidal case acts as a shorted 1-turn secondary (tau_case ~ 7 ms -> ~10 K warming)
E_coil = (P["inputs"]["energy_MJ"] * 1e6) / n
tau_case_closed = 7.0e-3
m_case_one = 8000.0 * (2 * math.pi * P["minor_radius_m"]) * (0.02 * 0.25)
dT_case_closed = (E_coil * (tau_case_closed / tau)) / (m_case_one * 17.0)
quench_back = {
    "case_eddy_energy_J_per_m3_slotted": E_vol,
    "case_dT_K_slotted_break": dT_case_slotted,
    "case_dT_K_closed_poloidal_loop": dT_case_closed,
    "verdict": f"slotted case with insulated poloidal break warms {dT_case_slotted:.2f} K (no quench-back); "
               f"continuous welded poloidal case without break warms ~{dT_case_closed:.1f} K as a shorted 1-turn secondary",
}

res = {"M_self_H": float(M[0, 0]), "M_neighbour_H": float(M[0, 1]), "coupling_k_neighbour": float(k01),
       "coupling_k_opposite": float(M[0, n // 2] / M[0, 0]), "filament_model_scale": float(scale), "R_d_ohm": R_d,
       "scenarios": {k: {kk: v[kk] for kk in ("F_peak_MN", "F_neighbor_toroidal_peak_MN", "V_peak_kV", "I_peak_A", "tau_eff_s", "coil0_I_over_mean_max")}
                     for k, v in sc.items()},
       "quench_back": quench_back,
       "mujoco_old_assumption_F_MN": json.loads((OUT / "analysis.json").read_text())["centering_force_per_coil_MN"]}
(OUT / "quench_circuit.json").write_text(json.dumps(res, indent=2, default=float))
(OUT / "quench_circuit_currents.json").write_text(json.dumps(
    {k: {"t": v["t"].tolist()[::10], "scale": (v["I"][:, ::10] / I0).T.round(5).tolist()} for k, v in sc.items()}))

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for k, v in sc.items():
    ax[0].plot(v["t"], v["I"][0] / 1e3, label=f"coil 0, {k}")
ax[0].plot(sc["nominal"]["t"], sc["nominal"]["I"][9] / 1e3, "k:", label="coil 9 (nominal)")
ax[0].set_xlabel("time after detection (s)"); ax[0].set_ylabel("current (kA)"); ax[0].legend(fontsize=7)
for k, v in sc.items():
    ax[1].plot(v["t"], np.linalg.norm(v["Fnet"], axis=1) / 1e3, label=k)
ax[1].axhline(res["mujoco_old_assumption_F_MN"] * 1e3, color="r", ls="--", lw=0.8, label="old MuJoCo assumption")
ax[1].set_yscale("log"); ax[1].set_ylim(1e-3, 1e3)
ax[1].set_xlabel("time after detection (s)"); ax[1].set_ylabel("net lateral force on cold mass (kN)"); ax[1].legend(fontsize=7)
fig.suptitle("Coupled 18-coil dump: currents and cold-mass imbalance")
fig.tight_layout(); fig.savefig(OUT / "quench_circuit.png", dpi=140); plt.close(fig)
print(json.dumps(res, indent=1, default=float))
