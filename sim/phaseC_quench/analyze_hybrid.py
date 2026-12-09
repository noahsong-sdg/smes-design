"""Hybrid post-processing for the m200 runs: FiQuS 3D transient up to detection (0.1 V over baseline on
VoltageBetweenTerminals, held 10 ms), then an adiabatic Z-integral continuation of the dump (I0 e^-t/tau, tau=0.278 s)
from the FiQuS hot-spot temperature at detection. Usage: python analyze_hybrid.py [SOL]"""
import numpy as np, json, sys, os
from campaign_paths import arguments
ARGS = arguments(analysis=True)
CAMPAIGN = str(ARGS.campaign_dir)
ANALYSIS = str(ARGS.output_dir)
from quench_model import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SOL = ARGS.values[0] if ARGS.values else "m200"; TAU = 0.278; I0 = 2000.; VTH = 0.1; TDISC = 0.01
Zof = lambda T: float(np.interp(T, Tg, Zg))
out = []; fig, ax = plt.subplots(3, 1, figsize=(7, 9), sharex=True)
for c, (lab, A) in CASES.items():
    D = f"{CAMPAIGN}/runs/{c}/Geometry_1/Mesh_1/Solution_{SOL}"
    T = rd(f"{D}/maximumTemperature(TimeSeriesPlot)-TimeTableFormat.csv"); V = rd(f"{D}/VoltageBetweenTerminals-TimeTableFormat.csv")
    I = rd(f"{D}/CurrentThroughCoil_quenchDetection-TimeTableFormat.csv")
    v0 = float(np.median(V[(V[:, 0] > 5.2) & (V[:, 0] < T_HEAT), 1])); dv = V[:, 1] - v0
    above = np.where((V[:, 0] >= T_HEAT) & (dv > VTH))[0]
    wall = float(open(f"{CAMPAIGN}/runs/{c}_{SOL}.time").read().split("=")[1]) if os.path.exists(f"{CAMPAIGN}/runs/{c}_{SOL}.time") else None
    r = dict(case=c, label=lab, Tpeak_fiqus_noDump=float(T[:, 1].max()), V_baseline=v0, wall_s=wall,
             MIITs_B3=I0**2 * (0.1 + TAU / 2), T_B3_adiabatic=T_adiab(I0**2 * (0.1 + TAU / 2), A))
    if len(above):
        t_cross = float(V[above[0], 0]); t_det = t_cross + TDISC
        Tdet = float(np.interp(t_det, T[:, 0], T[:, 1]))
        miits_pre = float(np.trapezoid(I[(I[:, 0] >= T_HEAT) & (I[:, 0] <= t_det), 1]**2, I[(I[:, 0] >= T_HEAT) & (I[:, 0] <= t_det), 0]))
        miits_dump = I0**2 * TAU / 2
        Thot = float(np.interp(Zof(Tdet) + miits_dump / A**2, Zg, Tg, right=np.inf))
        # adiabatic-from-heater-start equivalent (whole history adiabatic) for comparison
        r.update(quenched=True, t_cross_after_heater=t_cross - T_HEAT, t_detect_after_heater=t_det - T_HEAT, T_at_detection=Tdet,
                 MIITs_heater_to_detect=miits_pre, MIITs_dump=miits_dump, MIITs_total=miits_pre + miits_dump,
                 Thot_hybrid=Thot, T_adiab_total_MIITs=T_adiab(miits_pre + miits_dump, A))
        td = np.linspace(0, 1.5, 300); ax[1].plot(t_det - T_HEAT + td, I0 * np.exp(-td / TAU), ls="--", label=f"{c} dump (post-hoc)")
        Zt = Zof(Tdet) + I0**2 * TAU / 2 * (1 - np.exp(-2 * td / TAU)) / A**2
        ax[0].plot(t_det - T_HEAT + td, np.interp(Zt, Zg, Tg), ls="--", label=f"{c} hybrid w/ dump")
    else:
        r.update(quenched=False, T_final=float(T[-1, 1]))
    out.append(r)
    ax[0].plot(T[:, 0] - T_HEAT, T[:, 1], label=f"{c} FiQuS (no dump)"); ax[1].plot(I[:, 0] - T_HEAT, I[:, 1], label=c)
    ax[2].semilogy(V[:, 0] - T_HEAT, np.abs(dv) + 1e-6, label=c)
ax[0].axhline(150, ls=":", c="k"); ax[0].set_ylabel("hot-spot T (K)"); ax[0].set_ylim(0, 450)
ax[1].set_ylabel("coil current (A)"); ax[2].axhline(VTH, ls=":", c="r"); ax[2].set_ylabel("V_terminals - baseline (V)")
ax[2].set_xlabel("time after heater start (s)"); ax[0].set_xlim(-0.1, 1.5)
for a in ax: a.grid(alpha=.3); a.legend(fontsize=7)
plt.tight_layout(); plt.savefig(f"{ANALYSIS}/quench_{SOL}.png", dpi=140); json.dump(out, open(f"{ANALYSIS}/results_{SOL}.json", "w"), indent=1)
for r in out: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
