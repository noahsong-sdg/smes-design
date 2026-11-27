"""B3: quench protection by energy extraction: dump resistors + adiabatic hot spot.

When a quench is detected, the supply switch opens and current is forced through
dump resistor(s). With k independent sections (each with its own switch and
resistor), each section sees at most V_max across its terminals:

    R_total = k * V_max / I0,   tau = L / R_total,   I(t) = I0 exp(-(t - t_d)/tau)

The hot spot (the turn where the quench started) heats adiabatically:

    integral(I^2 dt) = A_cu^2 * Z(T_max),   Z(T) = integral_{T0}^{T} gamma*c_p(T') / rho_e(T') dT'

The worst case has all the current in the copper stabilizer. Copper only: Hastelloy
and REBCO heat capacity are ignored, which is conservative. Magnetoresistance at
5-8 T is not modelled, which is non-conservative, so RRR is set low (50) to
compensate. The MIITs integral is
    I0^2 * (t_d + tau/2)
where t_d is the detection + switch delay.

Copper properties: NIST cryogenic material fits (OFHC copper).
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import cumulative_trapezoid

HERE = Path(__file__).parent
OUT = HERE / "out"
P = json.loads((HERE / "params.json").read_text())
band = json.loads((OUT / "tape_band.json").read_text())

L = P["inductance_H"]
I0 = P["inputs"]["I_op_A"]
E = 0.5 * L * I0**2
T0 = 20.0
RRR = 50
CU_PER_TAPE_MM2 = 4.0 * 0.040  # 4 mm wide x (2 x 20 um) copper
T_LIMIT = 150.0                # common hot-spot limit for REBCO coils (avoid degradation / thermal strain)


def cp_cu(T):  # J/(kg K), NIST OFHC copper fit, valid 4-300 K
    a = [-1.91844, -0.15973, 8.61013, -18.996, 21.9661, -12.7328, 3.54322, -0.3797, 0.0]
    lt = np.log10(T)
    return 10 ** sum(c * lt**i for i, c in enumerate(a))


def rho_cu(T, rrr=RRR):  # ohm m, NIST/Matula-type fit
    P1, P2, P3, P4, P5, P6 = 1.171e-17, 4.49, 3.841e10, 1.14, 50.0, 6.428
    rho_i = P1 * T**P2 / (1 + P1 * P3 * T ** (P2 - P4) * np.exp(-(P5 / T) ** P6))
    return 1.553e-8 / rrr + rho_i


Tg = np.linspace(T0, 400, 4000)
Zg = np.concatenate([[0], cumulative_trapezoid(8960 * cp_cu(Tg) / rho_cu(Tg), Tg)])  # A^2 s / m^4


def T_hot(miits, A_cu_m2):
    z = miits / A_cu_m2**2
    return float(np.interp(z, Zg, Tg, right=np.inf))


def A_needed(miits, Tmax=T_LIMIT):
    return math.sqrt(miits / np.interp(Tmax, Tg, Zg))


cases = []
for V_max in (2e3, 5e3):
    for k in (1, 18):
        for t_d in (0.02, 0.1, 0.5):
            R_tot = k * V_max / I0
            tau = L / R_tot
            miits = I0**2 * (t_d + tau / 2)
            cases.append({"V_max_kV": V_max / 1e3, "sections": k, "t_detect_s": t_d, "R_total_ohm": R_tot,
                          "tau_s": tau, "MIITs_A2s": miits,
                          "Cu_needed_mm2_for_150K": A_needed(miits) * 1e6})

tape_rows = []
for r in band["tapes"]:
    A_cu = r["tapes_per_turn"] * CU_PER_TAPE_MM2 * 1e-6
    row = {"tape": r["tape"], "tapes_per_turn": r["tapes_per_turn"], "Cu_in_tapes_mm2": A_cu * 1e6}
    for c in cases:
        if c["V_max_kV"] == 2 and c["t_detect_s"] == 0.1:
            row[f"T_hot_K_{c['sections']}sec"] = T_hot(c["MIITs_A2s"], A_cu)
    tape_rows.append(row)

res = {"L_H": L, "I0_A": I0, "E_MJ": E / 1e6, "RRR": RRR, "T_limit_K": T_LIMIT,
       "Z_at_150K_A2s_per_m4": float(np.interp(T_LIMIT, Tg, Zg)), "cases": cases, "tapes": tape_rows}
(OUT / "protection.json").write_text(json.dumps(res, indent=2, default=float))

# Transient plot for the 18-section, 2 kV, 100 ms detection case, with the copper needed
c = next(c for c in cases if c["sections"] == 18 and c["V_max_kV"] == 2 and c["t_detect_s"] == 0.1)
A_cu = A_needed(c["MIITs_A2s"])
t = np.linspace(0, 6 * c["tau_s"] + 0.1, 2000)
I = np.where(t < 0.1, I0, I0 * np.exp(-(t - 0.1) / c["tau_s"]))
miits_t = cumulative_trapezoid(I**2, t, initial=0)
Th = np.interp(miits_t / A_cu**2, Zg, Tg)
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot(t, I, label="current (A)"); ax.set_xlabel("time after quench (s)"); ax.set_ylabel("A")
ax2 = ax.twinx(); ax2.plot(t, Th, color="C3", label="hot spot (K)"); ax2.set_ylabel("K")
ax.set_title(f"18 sections, 2 kV each, 100 ms detection, {A_cu*1e6:.1f} mm² Cu per turn")
fig.tight_layout(); fig.savefig(OUT / "protection_transient.png", dpi=140); plt.close(fig)

print(f"L={L:.2f} H, I0={I0} A, E={E/1e6:.1f} MJ, Z(150K)={res['Z_at_150K_A2s_per_m4']:.3g}")
print(f"{'V kV':>5}{'sec':>4}{'t_d':>6}{'R ohm':>7}{'tau s':>7}{'MIITs':>10}{'Cu mm2':>8}")
for c in cases:
    print(f"{c['V_max_kV']:5g}{c['sections']:4d}{c['t_detect_s']:6g}{c['R_total_ohm']:7.2f}{c['tau_s']:7.3f}{c['MIITs_A2s']:10.3g}{c['Cu_needed_mm2_for_150K']:8.1f}")
for r in tape_rows:
    print(r)
