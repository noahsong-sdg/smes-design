"""Phase C post-processing: read FiQuS Pancake3D TimeTable CSVs, build table + plots.
Run on host: /Users/noahs/omega/explorations/smes-design/.venv/bin/python analyze.py [SOL]"""
import numpy as np, glob, json, sys, os, math
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.integrate import cumulative_trapezoid
SOL = sys.argv[1] if len(sys.argv) > 1 else "h200"
CASES = {"a_ins_3p2": ("insulated, Cu 3.2 mm²/turn", 3.2e-6), "b_ins_1p0": ("insulated, tapes-only Cu ~1 mm²", 0.96e-6),
         "c_NI_3p2": ("metal-insulated (1e-3 Ω·m SS), Cu 3.2 mm²", 3.2e-6)}
T_HEAT = 5.5; T_CS = 30.8
# B3 adiabatic model (copied from b3_protection.py: NIST Cu, RRR 50)
def cp_cu(T):
    a = [-1.91844, -0.15973, 8.61013, -18.996, 21.9661, -12.7328, 3.54322, -0.3797, 0.0]
    lt = np.log10(T); return 10 ** sum(c * lt**i for i, c in enumerate(a))
def rho_cu(T, rrr=50):
    P1, P2, P3, P4, P5, P6 = 1.171e-17, 4.49, 3.841e10, 1.14, 50.0, 6.428
    return 1.553e-8 / rrr + P1 * T**P2 / (1 + P1 * P3 * T ** (P2 - P4) * np.exp(-(P5 / T) ** P6))
Tg = np.linspace(20, 1500, 20000); Zg = np.concatenate([[0], cumulative_trapezoid(8960 * cp_cu(np.minimum(Tg,300)) / rho_cu(np.minimum(Tg,300)), Tg)])
def T_adiab(miits, A): return float(np.interp(miits / A**2, Zg, Tg, right=np.inf))
def rd(p):
    try: a = np.genfromtxt(p, delimiter=",")
    except Exception: return None
    return a[:, :2] if a.ndim == 2 else None
rows = []; fig, ax = plt.subplots(3, 1, figsize=(7, 9), sharex=True)
for c, (lab, Acu) in CASES.items():
    D = f"runs/{c}/Geometry_1/Mesh_1/Solution_{SOL}"
    T = rd(f"{D}/maximumTemperature(TimeSeriesPlot)-TimeTableFormat.csv"); I = rd(f"{D}/CurrentThroughCoil_quenchDetection-TimeTableFormat.csv")
    V = rd(f"{D}/resistiveVoltage_0-TimeTableFormat.csv"); S = np.genfromtxt(f"{D}/Resistance_DOM_switches-TimeTableFormat.csv", delimiter=",") if os.path.exists(f"{D}/Resistance_DOM_switches-TimeTableFormat.csv") else None
    if T is None or I is None: continue
    t = T[:, 0]; tq = None
    if S is not None and S.ndim == 2:
        flip = np.where(S[:, 1] < 1e3)[0]; tq = float(S[flip[0], 0]) if len(flip) else None
    # MIITs from heater on (I(t) from model)
    m = (I[:, 0] >= T_HEAT) & (True if tq else (I[:, 0] < 0)); miits = float(np.trapezoid(I[m, 1]**2, I[m, 0])) if m.sum() > 1 else 0
    tail = 0.0
    if tq and I[-1, 1] > 1:   # sim stopped before current reached 0: add exponential tail I^2 tau/2 (tau=0.278 s)
        tail = I[-1, 1]**2 * 0.278 / 2
    Tpk = float(T[:, 1].max()); ex = t[-1]
    t_cs = t[np.argmax((t >= T_HEAT) & (T[:, 1] > T_CS))] if ((t >= T_HEAT) & (T[:, 1] > T_CS)).any() else None
    wall = open(f"runs/{c}.time").read().split("=")[1].strip() if os.path.exists(f"runs/{c}.time") else "running"
    rows.append(dict(case=c, label=lab, t_end=ex, quenched=bool(tq is not None or T[-1, 1] > T_CS), T_final=float(T[-1, 1]), t_detect=(tq - T_HEAT) if tq else None,
                     Vmax=float(np.abs(V[:, 1]).max()) if V is not None else None, Tpeak=Tpk, I_end=float(I[-1, 1]),
                     MIITs_sim=miits, MIITs_tail=tail, T_adiab_same_MIITs=T_adiab(miits + tail, Acu),
                     T_adiab_B3=T_adiab(2000**2 * (0.1 + 0.278 / 2), Acu), wall_s=wall))
    ax[0].plot(t - T_HEAT, T[:, 1], label=c); ax[1].plot(I[:, 0] - T_HEAT, I[:, 1], label=c)
    if V is not None: ax[2].semilogy(V[:, 0] - T_HEAT, np.abs(V[:, 1]) + 1e-9, label=c)
ax[0].axhline(150, ls="--", c="k", lw=.8); ax[0].set_ylabel("max T (K)"); ax[1].set_ylabel("coil current (A)")
ax[2].axhline(0.1, ls="--", c="r", lw=.8); ax[2].set_ylabel("resistive voltage (V)"); ax[2].set_xlabel("time after heater start (s)")
for a in ax: a.grid(alpha=.3); a.legend(fontsize=8)
ax[0].set_xlim(-0.2, None); plt.tight_layout(); plt.savefig(f"quench_{SOL}.png", dpi=140)
json.dump(rows, open(f"results_{SOL}.json", "w"), indent=1)
for r in rows: print({k: (float('%.4g' % v) if isinstance(v, float) else v) for k, v in r.items()})
