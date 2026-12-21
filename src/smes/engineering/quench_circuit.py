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
from smes.engineering.paths import case_root, PROJECT_ROOT

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import solve_ivp

HERE = case_root()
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


# ---------------------------------------------------------------- forces between the coils at full current (Biot-Savart, N)
TH = 2 * np.pi * np.arange(n) / n
E_RAD, E_TOR = np.c_[np.cos(TH), np.sin(TH), 0 * TH], np.c_[-np.sin(TH), np.cos(TH), 0 * TH]
FK = np.zeros((n, n, 3))
for i in range(n):
    for j in range(n):
        if i != j:
            d_ = loops[i][0][:, None] - loops[j][0][None]
            FK[i, j] = np.cross(loops[i][1], (np.cross(loops[j][1][None], d_) / np.linalg.norm(d_, axis=2, keepdims=True) ** 3).sum(1)).sum(0)
FK *= 1e-7 * (N * I0) ** 2
(OUT / "quench_force_matrix.json").write_text(json.dumps(FK.round(3).tolist()))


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
    # Forces from the Biot-Savart matrix: F_i = I_i sum_j I_j K_ij. The net force on the closed set of coils is zero (Newton's third law).
    s_i = I / I0
    F = np.einsum("it,jt,ijk->tik", s_i, s_i, FK)
    F_tor = np.einsum("tik,ik->ti", F, E_TOR); F_rad = np.einsum("tik,ik->ti", F, E_RAD)
    return {"t": t, "I": I, "V": V, "Fnet": F.sum(axis=1)[:, :2], "F_net_peak_N": float(np.linalg.norm(F.sum(axis=1), axis=1).max()),
            "F_tor": F_tor, "F_toroidal_peak_MN": float(np.abs(F_tor).max() / 1e6), "F_radial_peak_MN": float(np.abs(F_rad).max() / 1e6),
            "V_peak_kV": float(np.abs(V).max() / 1e3), "I_peak_A": float(np.abs(I).max()),
            "tau_eff_s": float(t[np.argmin(np.abs(I[1] - I0 / math.e))]),
            "coil0_I_over_mean_max": float((I[0] / I.mean(axis=0)).max())}


sc = {"nominal": run(1.0), "R0_failed_low_0.1x": run(0.1), "R0_varistor_3x": run(3.0)}

# ---------------------------------------------------------------- quench-back: eddy heating of the stainless case
B_nom, tau = P["B_nominal_T"], sc["nominal"]["tau_eff_s"]
d_case = 0.02; rho_ss = 5e-7
E_vol = (B_nom**2 / (2 * tau)) * d_case**2 / (12 * rho_ss)  # J/m^3, thin-plate eddy ONLY (valid with insulated poloidal break)
def ss_warm_to(q_J_per_kg, T0=20.0):     # 304 stainless steel, NIST polynomial, from T0 with q_J_per_kg of heat
    c = (22.0061, -127.5528, 303.647, -381.0098, 274.0328, -112.9212, 24.7593, -2.239153)
    Tg = np.linspace(T0, 300, 20001); cp = 10 ** sum(k * np.log10(Tg) ** i for i, k in enumerate(c))
    return float(np.interp(q_J_per_kg, np.r_[0, np.cumsum((cp[1:] + cp[:-1]) / 2 * np.diff(Tg))], Tg))


dT_case_slotted = ss_warm_to(E_vol / 8000.0) - 20
# A case that is closed around the winding is a shorted one-turn secondary. Full coupling is an upper bound: E = E_coil tau_case / tau.
wr, wa = P["winding_pack_radial_m"], P["winding_pack_axial_m"]
A_case = (wr + 2 * d_case) * (wa + 2 * d_case) - wr * wa
tau_case = (L_TOT / n / N**2) / (rho_ss * 2 * math.pi * a / A_case)
E_coil = P["inputs"]["energy_MJ"] * 1e6 / n
dT_case_closed = ss_warm_to(E_coil * tau_case / tau / (8000.0 * 2 * math.pi * a * A_case)) - 20
quench_back = {"case_eddy_energy_J_per_m3_slotted": E_vol, "case_dT_K_slotted_break": dT_case_slotted,
               "tau_case_s": tau_case, "case_dT_K_closed_poloidal_loop_upper_bound": dT_case_closed}

res = {"M_self_H": float(M[0, 0]), "M_neighbour_H": float(M[0, 1]), "coupling_k_neighbour": float(k01),
       "coupling_k_opposite": float(M[0, n // 2] / M[0, 0]), "filament_model_scale": float(scale), "R_d_ohm": R_d,
       "scenarios": {k: {kk: v[kk] for kk in ("F_net_peak_N", "F_toroidal_peak_MN", "F_radial_peak_MN", "V_peak_kV", "I_peak_A", "tau_eff_s", "coil0_I_over_mean_max")}
                     for k, v in sc.items()},
       "quench_back": quench_back}
(OUT / "quench_circuit.json").write_text(json.dumps(res, indent=2, default=float))
(OUT / "quench_circuit_currents.json").write_text(json.dumps(
    {k: {"t": v["t"].tolist()[::10], "scale": (v["I"][:, ::10] / I0).T.round(5).tolist()} for k, v in sc.items()}))

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for k, v in sc.items():
    ax[0].plot(v["t"], v["I"][0] / 1e3, label=f"coil 0, {k}")
ax[0].plot(sc["nominal"]["t"], sc["nominal"]["I"][9] / 1e3, "k:", label="coil 9 (nominal)")
ax[0].set_xlabel("time after detection (s)"); ax[0].set_ylabel("current (kA)"); ax[0].legend(fontsize=7)
for k, v in sc.items():
    ax[1].plot(v["t"], v["F_tor"][:, 1] / 1e3, label=k)
ax[1].set_xlabel("time after detection (s)"); ax[1].set_ylabel("toroidal force on coil 1 (kN)"); ax[1].legend(fontsize=7)
fig.suptitle("Coupled 18-coil dump: currents, and force between the coils")
fig.tight_layout(); fig.savefig(OUT / "quench_circuit.png", dpi=140); plt.close(fig)
print(json.dumps(res, indent=1, default=float))
