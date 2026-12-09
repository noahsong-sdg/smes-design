"""Defect-triggered quench (case a, Jc 30 % over 2 cm). Post-hoc realistic detection: VoltageBetweenTerminals minus
its pre-quench baseline, plus 50 mV Gaussian white noise sampled at 1 kHz; threshold = max(0.1 V, 3 sigma) held 10 ms;
Monte Carlo over noise. Then hybrid hot spot: FiQuS T at detection + adiabatic dump (I0 e^-t/tau, tau=0.278 s).
NZPV from the voltage rise: V = I rho_eff l / A_cond, l = 2 v t  ->  v = (dV/dt) A_cond / (2 I rho_eff).
usage: python analyze_defect.py -> results_defect.json, defect.png"""
import numpy as np, json, os, math
from campaign_paths import arguments
ARGS = arguments(analysis=True)
CAMPAIGN = str(ARGS.campaign_dir)
ANALYSIS = str(ARGS.output_dir)
from quench_model import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = f"{CAMPAIGN}/runs/a_defect/Geometry_1/Mesh_1/Solution_defect"; TAU = 0.278; SIG = 0.05; VTH = max(0.1, 3 * SIG); HOLD = 0.01
A_CU = 3.2e-6; TH, H = 1.127e-3, 4e-3; A_COND = TH * H
# turn composition (relative thickness, from the YAML): Cu .710, Hastelloy .266, Ag .016 -> parallel resistivity
def rho_hast(T): return 1.24e-6    # ~flat, 1.22-1.26e-6 Ohm m at 20-300 K
def rho_ag(T, rrr=20): return 1.59e-8 * (T / 293) ** 1.2 + 1.59e-8 / rrr  # rough
def rho_eff(T): return 1 / (0.710 / rho_cu(T) + 0.266 / rho_hast(T) + 0.016 / rho_ag(T))
T = rd(f"{D}/maximumTemperature(TimeSeriesPlot)-TimeTableFormat.csv"); V = rd(f"{D}/VoltageBetweenTerminals-TimeTableFormat.csv")
I = rd(f"{D}/CurrentThroughCoil_quenchDetection-TimeTableFormat.csv")
t_on = float(T[np.argmax(T[:, 1] > T_CS), 0])                     # hot spot passes T_cs: quench onset
base = V[(V[:, 0] > 0.6) & (V[:, 0] < 0.8), 1]   # after the 0.5 s ramp (no L dI/dt), before NZ voltage; v0 = float(np.median(base)) if len(base) else float(np.interp(t_on, V[:, 0], V[:, 1]))
v0 = float(np.median(base))
tg = np.arange(0.6, V[-1, 0], 1e-3); dv = np.interp(tg, V[:, 0], V[:, 1]) - v0
rng = np.random.default_rng(0); n_hold = int(round(HOLD / 1e-3)); dets = []
for k in range(500):
    s = dv + rng.normal(0, SIG, tg.size); a = (s > VTH).astype(int)
    run = np.convolve(a, np.ones(n_hold, int), "valid"); idx = np.where(run == n_hold)[0]
    dets.append(tg[idx[0] + n_hold - 1] if len(idx) else np.nan)
dets = np.array(dets); t_det = float(np.nanmedian(dets))
# false-alarm check on noise alone over 1 h at 1 kHz
pfa_window = (1 - 0.5 * math.erfc(VTH / SIG / math.sqrt(2))) ** 0 * (0.5 * math.erfc(VTH / SIG / math.sqrt(2))) ** n_hold
Tdet = float(np.interp(t_det, T[:, 0], T[:, 1])); Idet = float(np.interp(t_det, I[:, 0], I[:, 1]))
Zof = lambda x: float(np.interp(x, Tg, Zg))
Thot = float(np.interp(Zof(Tdet) + Idet**2 * TAU / 2 / A_CU**2, Zg, Tg, right=np.inf))
m = (I[:, 0] >= t_on) & (I[:, 0] <= t_det); miits_pre = float(np.trapezoid(I[m, 1]**2, I[m, 0])); miits = miits_pre + Idet**2 * TAU / 2
# Cu area for 150 K: (i) B3-style uniform adiabatic with this detection delay; (ii) keeping FiQuS's local preheating
# ratio (Z(T_det) scales as 1/A^2 with the same pre-detection MIITs)
A150_b3 = math.sqrt(miits / Zof(150.0))
A150_local = math.sqrt((Zof(Tdet) * A_CU**2 + Idet**2 * TAU / 2) / Zof(150.0))
# NZ length lower bound: all resistance at the hot-spot temperature -> l_min = dV A / (I rho_eff(Tmax)); v ~ d l_min/dt / 2
tt = V[:, 0]; dvv = V[:, 1] - v0; Tt_ = np.interp(tt, T[:, 0], T[:, 1]); Ii = np.interp(tt, I[:, 0], I[:, 1])
lmin = np.where(dvv > 0.02, dvv * A_COND / (Ii * np.array([rho_eff(x) for x in Tt_])), np.nan)
# upper bound: resistance at the mean of T_cs and Tmax
lmax = np.where(dvv > 0.02, dvv * A_COND / (Ii * np.array([rho_eff(0.5 * (T_CS + x)) for x in Tt_])), np.nan)
nz = dict(t=tt.tolist(), l_min_m=np.nan_to_num(lmin).tolist(), l_max_m=np.nan_to_num(lmax).tolist())
for lab, l in (("lower", lmin), ("upper", lmax)):
    w = np.isfinite(l) & (tt >= t_det - 0.05) & (tt <= min(tt[-1], t_det + 0.25))
    nz[f"v_{lab}_m_per_s"] = float(np.polyfit(tt[w], l[w], 1)[0] / 2) if w.sum() > 3 else None
nz["fit_window_s"] = [t_det - 0.05, t_det + 0.25]
# Wilson adiabatic NZPV with the same composite (consistency benchmark): v = J/C * sqrt(rho k / (T_t - T0)), T_t=(T_cs+T_c)/2
def k_cu(Tk): return 1500.0 if Tk < 40 else 1000.0     # RRR 50 copper, 20-40 K (approx, NIST)
Tt = 0.5 * (T_CS + 92.0); J = 2000.0 / A_COND; C = 0.710 * 8960 * cp_cu(Tt) + 0.266 * 8890 * 100 * (Tt / 50)  # J/m3K approx
kc = 0.710 * k_cu(Tt); v_wilson = J / C * math.sqrt(rho_eff(Tt) * kc / (Tt - 20.0))
res = dict(defect="Jc x0.30 over 2 cm of turn 3 (FiQuS localDefects; active from t=0; ramp 0->2 kA in 0.5 s, hold)",
           t_quench_onset_s=t_on, V_baseline=v0, noise_sigma_V=SIG, threshold_V=VTH, hold_s=HOLD,
           t_detect_s=t_det, detect_delay_from_onset_s=t_det - t_on, detect_delay_p5_p95_s=[float(np.nanpercentile(dets, 5) - t_on), float(np.nanpercentile(dets, 95) - t_on)],
           false_alarm_prob_per_10ms_window=pfa_window, T_at_detection_K=Tdet, I_at_detection_A=Idet,
           MIITs_onset_to_detect=miits_pre, MIITs_total=miits, Thot_hybrid_K=Thot, T_adiab_same_MIITs_K=T_adiab(miits, A_CU),
           Tpeak_fiqus_noDump=float(T[:, 1].max()), A_cu_for_150K_uniform_adiabatic_mm2=A150_b3 * 1e6,
           A_cu_for_150K_with_local_preheat_mm2=A150_local * 1e6, NZPV_from_voltage=nz, NZPV_wilson_adiabatic_m_per_s=v_wilson,
           wall_s=float(open(f"{CAMPAIGN}/runs/a_defect.time").read().split("=")[1]) if os.path.exists(f"{CAMPAIGN}/runs/a_defect.time") else None)
json.dump(res, open(f"{ANALYSIS}/results_defect.json", "w"), indent=1, default=float)
fig, ax = plt.subplots(3, 1, figsize=(7, 9), sharex=True)
ax[0].plot(T[:, 0], T[:, 1]); td = np.linspace(0, 1.5, 300)
ax[0].plot(t_det + td, np.interp(Zof(Tdet) + Idet**2 * TAU / 2 * (1 - np.exp(-2 * td / TAU)) / A_CU**2, Zg, Tg), "--", label="hybrid with dump")
ax[0].axhline(150, ls=":", c="k"); ax[0].set_ylabel("hot-spot T (K)"); ax[0].legend()
ax[1].plot(I[:, 0], I[:, 1]); ax[1].plot(t_det + td, Idet * np.exp(-td / TAU), "--"); ax[1].set_ylabel("I (A)")
ax[2].plot(tg, dv + np.random.default_rng(1).normal(0, SIG, tg.size), lw=.3, c="0.6", label="with 50 mV noise")
ax[2].plot(V[:, 0], V[:, 1] - v0, label="FiQuS"); ax[2].axhline(VTH, c="r", ls=":"); ax[2].axvline(t_det, c="r")
ax[2].set_ylim(-0.3, 2); ax[2].set_ylabel("V - baseline (V)"); ax[2].set_xlabel("t (s)"); ax[2].legend()
for a in ax: a.grid(alpha=.3)
plt.tight_layout(); plt.savefig(f"{ANALYSIS}/defect.png", dpi=140)
print(json.dumps(res, indent=1, default=lambda v: float('%.4g' % v)))
