"""Domain 4: realistic AI-training power profile + closed-loop SMES control, replacing the 0.5 Hz sine.

Load: synthetic 20 MW-swing training cluster at 1 kHz for 20 min, built from published behaviour of
synchronous data-parallel training (compute/communication alternation at the iteration period, jitter,
stragglers, periodic checkpoints that drop to near idle, occasional job restarts).
Control: grid draw = low-pass of the load (fc = 0.05 Hz) + state-of-charge correction toward 80 % current;
SMES power = load - grid, through a converter current loop (1st order, 1 ms) with |P| <= V_max * I.
Outputs (per year, scaled from the 20 min trace):
- grid ripple and ramp rate vs the raw load (does the controller do its job?)
- rainflow cycles of the SMES current -> AC-loss multiplier vs the sine assumption, fatigue-equivalent cycles
- the same power trace through a supercap (depth spectrum -> Miner life multiplier vs the sine assumption)
Writes out/load_profile.json, out/load_profile.png.
"""
from smes.engineering.paths import case_root, PROJECT_ROOT

import contextlib
import io
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rainflow

with contextlib.redirect_stdout(io.StringIO()):
    from smes.engineering import power_design as pdz
from smes.engineering import aging
OUT = case_root() / "out"
rng = np.random.default_rng(42)
FS, T_END = 1000, 1200.0
t = np.arange(0, T_END, 1 / FS)
P_SWING = 20e6

# ---------------------------------------------------------------- load
P = np.empty_like(t)
k, ti = 0, 0.0
while ti < T_END:
    it = rng.normal(1.2, 0.08)                         # iteration period ~1.2 s
    comp = it * rng.uniform(0.55, 0.75)                 # compute phase share
    i0, i1, i2 = int(ti * FS), int((ti + comp) * FS), int((ti + it) * FS)
    P[i0:i1] = 1.0 + rng.normal(0, 0.02)
    P[i1:i2] = 0.35 + rng.normal(0, 0.03)              # all-reduce / communication
    if rng.random() < 0.02:                             # straggler stall
        i3 = int((ti + it + rng.uniform(1, 4)) * FS); P[i2:i3] = 0.3; ti += (i3 - i2) / FS
    ti += it
P = P[: t.size]
for tc in np.arange(300, T_END, 300):                  # checkpoints every 5 min: ~10 s near idle
    P[(t >= tc) & (t < tc + 10)] = 0.15
P[(t >= 900) & (t < 960)] = 0.1                         # one job restart, 60 s
P = np.convolve(P, np.ones(20) / 20, mode="same")      # GPU power slew ~20 ms
P_load = 0.5e6 + P_SWING * P                            # MW-scale

# ---------------------------------------------------------------- SMES + controller
D = pdz.design(20e3, 3.0, 40)
L, I0, VMAX = D["L_H"], 20e3, pdz.V_MAX
E_max = 0.5 * L * I0**2
dt = 1 / FS
a_lp = dt / (dt + 1 / (2 * math.pi * 0.2))
RAMP = 10e6                                             # grid ramp-rate limit, W/s (utility interconnect spec)
P_grid, Ps_act, I = np.empty_like(t), 0.0, 0.75 * I0
I_tr, Pf, Pg = np.empty_like(t), P_load[0], P_load[0]
lim_hits = 0
for n in range(t.size):
    Pf += a_lp * (P_load[n] - Pf)
    soc = (I / I0 - 0.75) / 0.25                       # -1 at 50 %, +1 at 100 % current
    target = Pf - 8e6 * soc                             # stored energy low -> draw more from grid
    Pg += max(-RAMP * dt, min(RAMP * dt, target - Pg))  # ramp-limited grid set-point
    Ps_cmd = P_load[n] - Pg
    Plim = VMAX * I
    sat = abs(Ps_cmd) > Plim or (I <= 0.5 * I0 and Ps_cmd > 0) or (I >= I0 and Ps_cmd < 0)
    if sat:                                             # SMES cannot absorb it: the grid must take the excess now
        lim_hits += 1
        Ps_cmd = 0.0 if (I <= 0.5 * I0 and Ps_cmd > 0) or (I >= I0 and Ps_cmd < 0) else math.copysign(Plim, Ps_cmd)
    Ps_act += (Ps_cmd - Ps_act) * dt / 1e-3
    E = 0.5 * L * I**2 - Ps_act * dt
    I = min(math.sqrt(max(2 * E / L, 0)), I0); I_tr[n] = I
    P_grid[n] = P_load[n] - Ps_act


def band_rms(x, f_lo):
    X = np.fft.rfft(x - x.mean()); f = np.fft.rfftfreq(x.size, dt)
    return float(np.sqrt(2 * np.sum(np.abs(X[f >= f_lo]) ** 2)) / x.size)


per_yr = 3.156e7 / T_END
# ---------------------------------------------------------------- SMES current cycles -> AC loss and fatigue
cyc = list(rainflow.extract_cycles(I_tr[::10]))        # (range, mean, count, i_start, i_end) at 100 Hz
rng_I = np.array([c[0] for c in cyc]); cnt = np.array([c[2] for c in cyc])
per_dur = np.array([(c[4] - c[3]) / 100 * 2 for c in cyc])  # full-cycle period (s)
Bm_full = 0.25 * pdz.bperp_ratio(3.0) * 3.0 * pdz.BPERP_MEAN_OVER_MAX   # field amplitude for the 1.0 -> 0.5 swing


def q_cycle(dI, period):
    Bm = Bm_full * (dI / (0.5 * I0))
    q_h = 40 * pdz.brandt_q(pdz.ic_tape(3.0) / 40, pdz.W_TAPE / 40, Bm)
    wt = 2 * math.pi / max(period, 1e-3) * pdz.TAU_COUPLING_S
    q_c = (Bm**2 / pdz.MU0) * 2 * math.pi * 2 * wt / (1 + wt**2) * (pdz.W_TAPE * 95e-6)
    return q_h + q_c


q_trace = sum(c * q_cycle(r, p) for r, c, p in zip(rng_I, cnt, per_dur)) * per_yr      # J/m/yr
q_sine = 5e6 * q_cycle(0.5 * I0, 2.0)                                                      # the old assumption
ac_mult = q_trace / q_sine
# fatigue: stress range ~ I^2 range at that mean; Basquin m = 3 (weld detail) -> equivalent full swings
s_rng = np.array([((c[1] + c[0] / 2) ** 2 - (c[1] - c[0] / 2) ** 2) for c in cyc]) / (I0**2 - (0.5 * I0) ** 2)
eq_full_cycles_yr = float(np.sum(cnt * s_rng**3) * per_yr)

# ---------------------------------------------------------------- supercap on the same SMES power trace
Ps_trace = P_load - P_grid
E_sc = np.cumsum(-Ps_trace) * dt; E_used = E_sc.max() - E_sc.min()
E_inst = E_used / 0.75
cycE = list(rainflow.extract_cycles(E_sc[::10]))
depths = np.array([c[0] / E_inst for c in cycE]); cE = np.array([c[2] for c in cycE])
life_ratio = {}
for kk in (1.0, 1.5, 2.0):
    dmg_trace = np.sum(cE * per_yr / (1e6 * np.maximum(depths, 1e-3) ** -kk))
    dmg_sine = 5e6 / aging.cycle_life(0.5 / 0.75 * 0.75, k=kk)  # the old D = swing at 75 % DoD sizing
    life_ratio[f"k={kk}"] = float(dmg_sine / dmg_trace)

res = {"load": {"swing_MW": P_SWING / 1e6, "raw_ripple_above_0.1Hz_MW_rms": band_rms(P_load, 0.1) / 1e6,
                "max_ramp_MW_per_s": float(np.abs(np.diff(P_load)).max() * FS / 1e6)},
       "grid_after_smes": {"ripple_above_0.1Hz_MW_rms": band_rms(P_grid, 0.1) / 1e6,
                           "max_ramp_MW_per_s": float(np.abs(np.diff(P_grid)).max() * FS / 1e6),
                           "limit_hits_pct": 100 * lim_hits / t.size,
                           "ramp_limit_MW_per_s": RAMP / 1e6, "p99.9_ramp_MW_per_s": float(np.percentile(np.abs(np.diff(P_grid)) * FS, 99.9) / 1e6)},
       "smes": {"I_min_over_I0": float(I_tr.min() / I0), "I_max_over_I0": float(I_tr.max() / I0),
                "energy_used_MJ": float(E_used / 1e6), "E_stored_max_MJ": E_max / 1e6,
                "rainflow_cycles_per_yr": float(cnt.sum() * per_yr),
                "ac_loss_multiplier_vs_sine": float(ac_mult),
                "fatigue_equivalent_full_swings_per_yr": eq_full_cycles_yr,
                "fatigue_equiv_vs_sine_5M": eq_full_cycles_yr / 5e6},
       "supercap_life_multiplier_vs_sine": life_ratio}
(OUT / "load_profile.json").write_text(json.dumps(res, indent=2))

fig, ax = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
sl = (t > 280) & (t < 340)
ax[0].plot(t[sl], P_load[sl] / 1e6, lw=0.6, label="cluster load"); ax[0].plot(t[sl], P_grid[sl] / 1e6, lw=1.2, label="grid draw")
ax[0].set_ylabel("MW"); ax[0].legend(fontsize=8)
ax[1].plot(t[sl], I_tr[sl] / I0); ax[1].set_ylabel("SMES I / I0"); ax[1].axhline(0.5, color="r", ls=":")
ax[2].plot(t[sl], (P_load - P_grid)[sl] / 1e6, lw=0.6); ax[2].set_ylabel("SMES power (MW)"); ax[2].set_xlabel("s")
fig.suptitle("Synthetic AI-training load (incl. checkpoint at 300 s) with closed-loop SMES smoothing")
fig.tight_layout(); fig.savefig(OUT / "load_profile.png", dpi=140); plt.close(fig)
print(json.dumps(res, indent=1))
