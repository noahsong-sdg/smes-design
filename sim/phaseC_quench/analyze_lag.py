"""NI charge-lag analysis. Parallel L||R_ct model of a no/metal-insulated pancake: I_az/I_src(ripple) = 1/(1+j w tau).
usage: python analyze_lag.py  -> results_NI_lag.json, NI_lag.png"""
import numpy as np, json, os, math
from campaign_paths import arguments
ARGS = arguments(analysis=True)
CAMPAIGN = str(ARGS.campaign_dir)
ANALYSIS = str(ARGS.output_dir)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
MU0 = 4e-7 * math.pi; F = 0.5; W = 2 * math.pi * F; I0 = 2000.; T0 = 3.0
NT, RI, TH, H, TC = 6, 0.2605, 1.127e-3, 4e-3, 1e-4
def rd(p): a = np.genfromtxt(p, delimiter=",", comments="#"); return a[:, :2]
def L_pancake():   # N^2 single loop with GMD of the rectangular winding section
    rm = RI + NT * TH / 2; gmd = 0.2235 * (NT * TH + H); return MU0 * NT**2 * rm * (math.log(8 * rm / gmd) - 2)
def R_radial(rho):  # NT-1 inter-turn layers in series (thin shell, thickness TC)
    return sum(rho * TC / (2 * math.pi * (RI + k * TH) * H) for k in range(1, NT))
def fit(t, y):     # y = c + a cos(wt') + b sin(wt')
    M = np.c_[np.ones_like(t), np.cos(W * (t - T0)), np.sin(W * (t - T0))]; c, a, b = np.linalg.lstsq(M, y, rcond=None)[0]
    return c, a + 1j * b    # complex phasor (cos-reference)
out = {}; fig, ax = plt.subplots(2, 1, figsize=(7, 7))
for tag, rho in [("c_NI_lag1", 1e-3), ("c_NI_lag10", 1e-2)]:
    D = f"{CAMPAIGN}/runs/{tag}/Geometry_1/Mesh_1/Solution_lag"
    if not os.path.exists(f"{D}/CurrentThroughCoil-TimeTableFormat.csv"): continue
    Ia = rd(f"{D}/CurrentThroughCoil-TimeTableFormat.csv"); Is = rd(f"{D}/Current_DOM_currentSource-TimeTableFormat.csv")
    V = rd(f"{D}/VoltageBetweenTerminals-TimeTableFormat.csv"); tend = Ia[-1, 0]
    ncyc = int((tend - T0) * F); r = dict(rho_contact=rho, t_end=tend, cycles_simulated=(tend - T0) * F)
    L, R = L_pancake(), R_radial(rho); tau_a = L / R
    r.update(L_pancake_analytic_H=L, R_radial_analytic_ohm=R, tau_analytic_s=tau_a,
             az_ripple_amp_ratio_analytic=1 / math.hypot(1, W * tau_a), phase_lag_deg_analytic=math.degrees(math.atan(W * tau_a)))
    if ncyc >= 2:
        t1 = T0 + (ncyc - 2) / F; t2 = T0 + ncyc / F          # last 2 full cycles ("settled")
        g = lambda A: A[(A[:, 0] >= t1) & (A[:, 0] <= t2)]
        cs, ps = fit(*g(Is).T); ca, pa = fit(*g(Ia).T); h = ps / pa if False else pa / ps
        phi = -math.degrees(np.angle(h))          # positive = azimuthal lags terminal
        tau_phase = math.tan(math.radians(phi)) / W; tau_amp = math.sqrt(max(1 / abs(h)**2 - 1, 0)) / W
        Ir = Is[:, 1] - np.interp(Is[:, 0], Ia[:, 0], Ia[:, 1])
        sel = (Is[:, 0] >= t1) & (Is[:, 0] <= t2)
        # dissipation per cycle: (1) cycle integral of V*I_src (stored energy returns), minus joint/terminal Ohmic part
        Vi = np.interp(Is[:, 0], V[:, 0], V[:, 1]); hold = (Is[:, 0] > 2.6) & (Is[:, 0] < 3.0); Rj = float(np.median(Vi[hold] / Is[hold, 1]))
        E_in = np.trapezoid((Vi * Is[:, 1])[sel], Is[sel, 0]) / 2; E_j = np.trapezoid((Rj * Is[:, 1]**2)[sel], Is[sel, 0]) / 2
        E_lump = np.trapezoid((R * Ir**2)[sel], Is[sel, 0]) / 2    # (2) lumped I_r^2 R_ct with the model's I_r
        r.update(I_src_mean=cs, I_src_ripple_amp=abs(ps), I_az_mean=ca, I_az_ripple_amp=abs(pa), az_ripple_amp_ratio=abs(h),
                 phase_lag_deg=phi, tau_fit_phase_s=tau_phase, tau_fit_amp_s=tau_amp, R_joint_terminal_ohm=Rj,
                 bypass_peak_A=float(np.abs(Ir[sel]).max()), bypass_frac_of_ripple=float(np.abs(Ir[sel]).max() / abs(ps)),
                 bypass_frac_of_I0=float(np.abs(Ir[sel]).max() / I0),
                 E_cycle_terminal_J=E_in, E_cycle_joint_J=E_j, E_contact_per_cycle_J=E_in - E_j, E_contact_lumped_J=E_lump)
    out[tag] = r
    ax[0].plot(Is[:, 0], Is[:, 1], "k", lw=.8); ax[0].plot(Ia[:, 0], Ia[:, 1], label=f"I_az, rho={rho:g}")
    ax[1].plot(Is[:, 0], Is[:, 1] - np.interp(Is[:, 0], Ia[:, 0], Ia[:, 1]), label=f"I_radial, rho={rho:g}")
ax[0].set_ylabel("current (A)"); ax[1].set_ylabel("bypass I_src - I_az (A)"); ax[1].set_xlabel("t (s)")
for a in ax: a.grid(alpha=.3); a.legend(fontsize=8)
plt.tight_layout(); plt.savefig(f"{ANALYSIS}/NI_lag.png", dpi=140)
# full power coil scaling (power_design.py best: 20 kA, 3 T, 1141 turns, L 0.267 H, a 0.95 m, 18 tapes/turn)
Lc, N, a = 0.267, 1141, 0.95; Hc = 12e-3   # assumed cable height (18 tapes as 3 x 6-stacks of 4 mm) -- ASSUMPTION
dI = 0.25 * 20e3                            # ripple amplitude (1.0 <-> 0.5 I0)
full = {}
for rho in (1e-3, 1e-2):
    Rc = N * rho * TC / (2 * math.pi * a * Hc); tau = Lc / Rc; x = W * tau
    Ir_amp = dI * x / math.hypot(1, x)                      # radial branch phasor of L||R
    E = 0.5 * Ir_amp**2 * Rc / F                            # J per cycle
    full[f"rho_{rho:g}"] = dict(R_radial_ohm=Rc, tau_s=tau, wtau=x, bypass_amp_A=Ir_amp, E_per_cycle_J=E,
                                P_avg_W_at_continuous_0p5Hz=E * F, E_per_year_J_5Mcyc=E * 5e6, P_avg_W_5Mcyc_per_yr=E * 5e6 / 3.156e7,
                                ratio_to_109W_ACloss=(E * F) / 109.0)
out["full_power_coil_scaling"] = dict(assumptions="L||R_ct lumped; single winding, 1141 turns, perimeter 2*pi*0.95 m, cable height 12 mm (assumed), contact 0.1 mm, ripple 1.0<->0.5 x 20 kA at 0.5 Hz", cases=full)
json.dump(out, open(f"{ANALYSIS}/results_NI_lag.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=lambda v: float('%.4g' % v)))

# ---- terminal-impedance analysis (added after the runs) ----
# FiQuS "currentThroughCoil" equals the terminal current to 0.1 % in both runs (it is not the spiral current), so the
# spiral/radial split is extracted from the terminal impedance Z = V/I at 0.5 Hz instead. Z = R_other + (R_ct || jwL).
# R_other (terminal/joint resistance) is taken from the 10x run, where the contact branch carries almost nothing.
def phasor(A, t1=5.0, t2=9.0):
    m = (A[:, 0] >= t1) & (A[:, 0] <= t2); t = A[m, 0]; M = np.c_[np.ones_like(t), np.cos(W * (t - T0)), np.sin(W * (t - T0))]
    c, a, b = np.linalg.lstsq(M, A[m, 1], rcond=None)[0]; return c, a - 1j * b
Zs = {}
for tag in ("c_NI_lag1", "c_NI_lag10"):
    D = f"{CAMPAIGN}/runs/{tag}/Geometry_1/Mesh_1/Solution_lag"
    V = rd(f"{D}/VoltageBetweenTerminals-TimeTableFormat.csv"); Is = rd(f"{D}/Current_DOM_currentSource-TimeTableFormat.csv")
    Zs[tag] = phasor(V)[1] / phasor(Is)[1]
def split(Zc, R_ct):   # given contact-branch impedance and known R_ct -> L from Im(1/Zc) ; returns L, tau
    y = 1 / Zc; L = -1 / (W * y.imag); return L, L / R_ct, 1 / y.real
# iterate R_other: 10x run contact share is small but not zero
R10 = R_radial(1e-2); R1 = R_radial(1e-3); Rother = Zs["c_NI_lag10"].real
for _ in range(20):
    L1, tau1, Rfit1 = split(Zs["c_NI_lag1"] - Rother, R1)
    Zc10 = 1 / (1 / R10 + 1 / (1j * W * L1)); Rother = Zs["c_NI_lag10"].real - Zc10.real
imp = {}
for tag, Rct in (("c_NI_lag1", R1), ("c_NI_lag10", R10)):
    Zc = Zs[tag] - Rother; Lf, tauf, Rf = split(Zc, Rct)
    h = Rf / (Rf + 1j * W * Lf)                     # I_az / I_src (ripple)
    Ir = 500 * abs(1j * W * Lf / (Rf + 1j * W * Lf))
    imp[tag] = dict(Z_terminal_ohm=[Zs[tag].real, Zs[tag].imag], R_other_ohm=Rother, L_eff_fiqus_H=Lf, R_ct_fit_ohm=Rf,
                    R_ct_analytic_ohm=Rct, tau_fit_s=Lf / Rf, tau_analytic_s=L_pancake() / Rct, tau_analytic_with_fiqus_L_s=Lf / Rct,
                    az_ripple_amp_ratio=abs(h), phase_lag_deg=-math.degrees(np.angle(h)), bypass_amp_A=Ir,
                    bypass_frac_of_ripple=Ir / 500, bypass_frac_of_I0=Ir / I0,
                    E_contact_per_cycle_J=0.5 * Ir**2 * Rf / F, P_contact_W=0.5 * Ir**2 * Rf)
out["impedance_analysis"] = dict(note="FiQuS currentThroughCoil == terminal current (no spiral/radial split exposed); split from V/I phasors over t=5-9 s", **imp)
# full-coil scaling recomputed with the same L||R model (unchanged), plus with FiQuS's L/L_analytic ratio
json.dump(out, open(f"{ANALYSIS}/results_NI_lag.json", "w"), indent=1, default=float)
print(json.dumps(out["impedance_analysis"], indent=1, default=lambda v: float('%.4g' % v)))
