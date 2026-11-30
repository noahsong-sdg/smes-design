"""How cycling loss scales with field: is a ~25 T pancake SMES a bad fit for AI-load smoothing?

Fixed duty: the real training trace after rack caps (ai_smoothing duty floor 0, rack on), 1.5x energy margin, 20 MW class.
Generic solenoid-like coil at fixed aspect (h = 2r) storing E_inst at central field B (scaling estimate, not a design):
  E = B^2/(2 mu0) * pi r^2 h            -> r = (E mu0 / (pi B^2))^(1/3)
  ampere-metres  A.m = N I * 2 pi r = (B h / mu0) * 2 pi r = 4 E / (B r)  ~  E^(2/3) B^(-1/3)
  B_perp (radial field on the tape face at the pancake ends) = 0.5 B (ASSUMED), winding-mean swing 0.25 B (ASSUMED)
  tape per A.m: operate at 0.7 Ic(B_perp) (Kim fit to Robinson FFJ 20 K data; above 8 T extrapolated)
Losses per year, summed over the rainflow cycles of the coil current:
  hysteresis (Brandt-Indenbom thin strip, per filament):  Q' ~ Ic w_f B_m   (large swing), ~ B_m^4 (small swing)
  coupling (striated only), tau bracket
  no-insulation (NI) contact loss: L dI_theta/dt = R_c (I - I_theta);  loss = (I - I_theta)^2 R_c, tau_c = L / R_c
    -> for power P at stored energy E, loss/P ~ P tau_c / (2E) when omega tau_c >> 1 (simulated on the trace below)
  .venv/bin/python integrated/economics/ac_scaling.py -> ac_scaling.json
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import rainflow

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "integrated"))
import ai_smoothing as E2  # noqa: E402
import model as M  # noqa: E402

MU0 = M.MU0
d = E2.make_duty(0.0, True)
E_u = E2.ME * d["E_range_MJ"] * 1e6; E_inst = E_u / 0.75
e = d["_e"]; Ps = d["_Ps"] * E2.MP
En = E_inst * 0.25 + (E_u - (e.max() - e.min())) / 2 + (e - e.min())
I_rel = np.sqrt(En / E_inst)                                  # I / I0 along the trace (window 0.5 .. 1)
cyc = [(r, c, (i1 - i0) / 100 * 2) for r, _, c, i0, i1 in rainflow.extract_cycles(I_rel[::10])]
CRYO_WPW_20K = 300 / 20 / 0.2 - 1                             # ~74 W/W wall-plug at 20 K (20 % of Carnot, ASSUMED)


def coil(B, w_f_mm, n_fil, tau):
    r = (E_inst * MU0 / (math.pi * B**2)) ** (1 / 3); h = 2 * r
    Am = (B * h / MU0) * 2 * math.pi * r
    Bp = 0.5 * B
    Ic = M.IC_DERATE * M.kim(Bp) * 4e-3 * 100 * (w_f_mm * n_fil / 4.0)   # A per tape of width w_f * n_fil
    L_tape = Am / (0.7 * Ic)
    Bm_full = 0.25 * B * 0.5                                  # amplitude for a full 1.0 -> 0.5 -> 1.0 swing (field ~ I)
    q = 0.0
    for rr, c, per in cyc:
        Bm = Bm_full * rr / 0.5
        qh = n_fil * M.brandt_q(Ic / n_fil, w_f_mm * 1e-3, Bm)
        qc = 0.0
        if n_fil > 1:
            wt = 2 * math.pi / max(per, 1e-3) * tau
            qc = (Bm**2 / MU0) * 2 * math.pi * 2 * wt / (1 + wt**2) * (w_f_mm * n_fil * 1e-3 * M.T_TAPE)
        q += c * (qh + qc)
    W = q * L_tape * E2.PER_YR / 3.156e7
    return dict(B=B, r_m=r, tape_km=L_tape / 1e3, Ic_A=Ic, cold_W=W, wallplug_kW=W * CRYO_WPW_20K / 1e3,
                elec_musd_20yr=W * CRYO_WPW_20K * 8760 * 20 * 0.10 / 1e9)


def ni_loss(tau_c):
    """Simulate an NI coil on the trace: terminal power Ps(t) is commanded; I_theta carries the stored energy."""
    It = math.sqrt(2 * E_inst / 1.0 * 0.85)                   # L = 1 H reference (result depends only on tau_c, E, P)
    L = 1.0; Rc = L / tau_c
    E_th = 0.5 * L * It**2; loss = 0.0; dts = E2.dt * 10; short = 0
    for p in Ps[::10]:          # p > 0: store discharging into the bus
        # azimuthal inductor L || radial contact R_c: V = L dI_th/dt = R_c I_r, terminal I = I_th + I_r, loss V^2 / R_c
        Ith = math.sqrt(2 * max(E_th, 1e-9) / L)
        if p >= 0:              # deliver p = -V (I_th + V/R_c)  -> u = -V solves u^2/R_c - I_th u + p = 0
            disc = Ith**2 - 4 * p / Rc
            if disc < 0:
                short += 1; disc = 0.0          # cannot deliver p at all: radial shunt eats it (counted)
            V = -(Ith - math.sqrt(disc)) * Rc / 2
        else:                   # absorb |p| = V (I_th + V/R_c)
            V = (-Ith + math.sqrt(Ith**2 + 4 * (-p) / Rc)) * Rc / 2
        loss += V**2 / Rc * dts
        E_th += V * Ith * dts
    T = Ps.size / 1000
    return dict(tau_c_s=tau_c, power_shortfall_frac=short / Ps[::10].size,
                loss_MW_avg=loss / T / 1e6, loss_frac_of_throughput=loss / (np.sum(np.abs(Ps)) * E2.dt / 2),
                estimate_P_tau_over_2E=float(np.sqrt(np.mean(Ps**2))) * tau_c / (2 * E_inst))


if __name__ == "__main__":
    BS = (3, 5, 8, 12, 16, 20, 25)
    out = {"duty": E2.strip(d), "E_inst_MJ": E_inst / 1e6, "rainflow_cycles_per_yr": sum(c for _, c, _ in cyc) * E2.PER_YR,
           "plain_4mm": [coil(B, 4.0, 1, 0) for B in BS],
           "plain_12mm": [coil(B, 12.0, 1, 0) for B in BS],
           "striated_40x0.1mm_tau3ms": [coil(B, 0.1, 40, 3e-3) for B in BS],
           "striated_40x0.1mm_tau300ms": [coil(B, 0.1, 40, 0.3) for B in BS],
           "ni_contact": [ni_loss(tc) for tc in (0.01, 0.1, 1.0, 10.0, 100.0)]}
    (HERE / "ac_scaling.json").write_text(json.dumps(out, indent=1, default=float))
    for k in ("plain_4mm", "plain_12mm", "striated_40x0.1mm_tau3ms", "striated_40x0.1mm_tau300ms"):
        print(k); [print("  B %4.0f T  r %.2f m  tape %6.0f km  cold %8.1f W  wall %8.2f kW  $%.2fM/20yr" %
                         (c["B"], c["r_m"], c["tape_km"], c["cold_W"], c["wallplug_kW"], c["elec_musd_20yr"])) for c in out[k]]
    for n in out["ni_contact"]:
        print("NI tau_c %6.2f s: loss %.3f MW avg, %.1f %% of throughput (estimate P tau/2E %.2f)" %
              (n["tau_c_s"], n["loss_MW_avg"], 100 * n["loss_frac_of_throughput"], n["estimate_P_tau_over_2E"]))
