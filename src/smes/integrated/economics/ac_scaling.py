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
  no-insulation (NI) contact loss: azimuthal inductance L in parallel with radial contact resistance R_c, tau_c = L / R_c.
    Delivering power p at coil current I_th needs terminal voltage u with p = u I_th - u^2/R_c, loss u^2/R_c. Exactly,
    with x = p tau_c / (2E):  z = (1 - sqrt(1 - 4x)) / 2,  loss/p = z / (1 - z);  small x: loss/p ~ x.
    x > 1/4 cannot be delivered at all (max deliverable power E / (2 tau_c)). Simulated on the trace with SoC recharge,
    reporting delivered vs commanded power separately and closing the energy balance.
Sensitivity of the 3 -> 25 T ratio: B_perp fraction, swing fraction, operating fraction of Ic, the Ic law above 8 T
(Kim fit extrapolated vs power laws), coil aspect h/r (one at a time and the full factorial).
  .venv/bin/python integrated/economics/ac_scaling.py -> ac_scaling.json
"""

from smes.paths import PROJECT_ROOT
import json
import math
import sys
from pathlib import Path

import numpy as np
import rainflow

HERE = PROJECT_ROOT / "studies/economics/evidence"
from smes.integrated.economics import ai_smoothing as E2  # noqa: E402
from smes.integrated import model as M  # noqa: E402

MU0 = M.MU0
d = E2.make_duty(0.0, True)
E_u = E2.ME * d["E_range_MJ"] * 1e6; E_inst = E_u / 0.75
e = d["_e"]; Ps = d["_Ps"] * E2.MP
En = E_inst * 0.25 + (E_u - (e.max() - e.min())) / 2 + (e - e.min())
I_rel = np.sqrt(En / E_inst)                                  # I / I0 along the trace (window 0.5 .. 1)
cyc = [(r, c, (i1 - i0) / 100 * 2) for r, _, c, i0, i1 in rainflow.extract_cycles(I_rel[::10])]
CRYO_WPW_20K = (300 / 20 - 1) / 0.2                           # 70 W/W wall-plug at 20 K (20 % of Carnot, ASSUMED)


from smes.integrated.parameters import DEFAULTS
from functools import partial


def ic_law(B, law="kim"):
    """Ic per cm width at the worst angle, 20 K. Kim fit (measured to 8 T); above 8 T optionally a power law B^-a."""
    if law == "kim" or B <= 8.0:
        return M.kim(B)
    return M.kim(8.0) * (B / 8.0) ** -float(law[1:])


def coil(B, w_f_mm, n_fil, tau, bp=0.5, sw=0.25, op=0.7, aspect=2.0, law="kim", parts=False):
    r = (E_inst * MU0 / (math.pi * B**2 * aspect)) ** (1 / 3); h = aspect * r
    Am = (B * h / MU0) * 2 * math.pi * r
    Bp = bp * B
    Ic = M.IC_DERATE * ic_law(Bp, law) * 4e-3 * 100 * (w_f_mm * n_fil / 4.0)   # A per tape of width w_f * n_fil
    L_tape = Am / (op * Ic)
    Bm_full = sw * B * 0.5                                    # amplitude for a full 1.0 -> 0.5 -> 1.0 swing (field ~ I)
    Bd = MU0 * (Ic / n_fil) / (w_f_mm * 1e-3) / math.pi       # Brandt penetration scale of one filament
    q = 0.0; q_sub = 0.0
    for rr, c, per in cyc:
        Bm = Bm_full * rr / 0.5
        qh = n_fil * M.brandt_q(Ic / n_fil, w_f_mm * 1e-3, Bm)
        if Bm < Bd:
            q_sub += c * qh
        qc = 0.0
        if n_fil > 1:
            wt = 2 * math.pi / max(per, 1e-3) * tau
            qc = (Bm**2 / MU0) * 2 * math.pi * 2 * wt / (1 + wt**2) * (w_f_mm * n_fil * 1e-3 * M.T_TAPE)
        q += c * (qh + qc)
    W = q * L_tape * E2.PER_YR / 3.156e7
    if parts:
        return W, q_sub / max(q, 1e-30)
    return dict(B=B, r_m=r, tape_km=L_tape / 1e3, Ic_A=Ic, cold_W=W, wallplug_kW=W * CRYO_WPW_20K / 1e3,
                elec_musd_20yr=W * CRYO_WPW_20K * 8760 * 20 * 0.10 / 1e9)


def ni_exact(x):
    """loss / delivered power for an NI coil, x = p tau_c / (2E); None if p cannot be delivered (x > 1/4)."""
    if x > 0.25:
        return None
    z = (1 - math.sqrt(1 - 4 * x)) / 2
    return z / (1 - z)


def ni_loss(tau_c, soc_tau_s=30.0):
    """Simulate an NI coil on the trace. Ps(t) > 0 = commanded discharge into the bus. The stored energy is held near its
    set point by a slow recharge (time constant soc_tau_s) drawn from the bus, so contact losses are paid by the grid
    instead of draining the coil. L = 1 H reference: results depend only on tau_c, E and P."""
    L = 1.0; Rc = L / tau_c; dts = E2.dt * 10
    E0 = 0.5 * (E_inst * 0.25 + E_inst)
    E_th = E0; loss = out = inn = short_E = cmd_out = 0.0; short_n = 0
    for p_cmd in Ps[::10]:
        p = p_cmd - (E0 - E_th) / soc_tau_s                   # SoC feedback: charge back the contact losses
        Ith = math.sqrt(2 * max(E_th, 1e-9) / L)
        if p >= 0:              # deliver p = u I_th - u^2/R_c, u = -V > 0
            disc = Ith**2 - 4 * p / Rc
            if disc < 0:        # beyond E/(2 tau_c): deliver the maximum, count the shortfall
                short_n += 1; disc = 0.0
            u = (Ith - math.sqrt(disc)) * Rc / 2
            delivered = u * Ith - u**2 / Rc
            out += delivered * dts; short_E += (p - delivered) * dts
            E_th -= u * Ith * dts; loss += u**2 / Rc * dts
        else:                   # absorb |p| = V I_th + V^2/R_c
            V = (-Ith + math.sqrt(Ith**2 + 4 * (-p) / Rc)) * Rc / 2
            inn += -p * dts; E_th += V * Ith * dts; loss += V**2 / Rc * dts
        if p >= 0:
            cmd_out += p * dts
    T = Ps.size / 1000
    x_rms = float(np.sqrt(np.mean(Ps**2))) * tau_c / (2 * E0); x_pk = float(np.abs(Ps).max()) * tau_c / (2 * E0)
    return dict(tau_c_s=tau_c, E_set_MJ=E0 / 1e6, shortfall_time_frac=short_n / Ps[::10].size,
                shortfall_energy_frac=short_E / max(cmd_out, 1e-9),
                loss_MW_avg=loss / T / 1e6, loss_over_delivered_plus_loss=loss / (out + loss),
                energy_balance_residual=(inn - out - loss - (E_th - E0)) / max(inn, 1e-9),
                x_rms=x_rms, x_peak=x_pk, exact_loss_ratio_at_rms=ni_exact(x_rms), deliverable=x_pk <= 0.25,
                E_needed_for_peak_MJ=2 * tau_c * float(np.abs(Ps).max()) / 1e6)


def ni_tau_max():
    """Largest contact time constant at which this coil can still deliver the trace's peak power: E0 / (2 P_peak)."""
    return 0.5 * (E_inst * 0.25 + E_inst) / (2 * float(np.abs(Ps).max()))


def hysteresis_sensitivity():
    base = dict(bp=0.5, sw=0.25, op=0.7, aspect=2.0, law="kim")
    grid = dict(bp=(0.3, 0.5, 0.7), sw=(0.15, 0.25, 0.4), op=(0.5, 0.7, 0.85), aspect=(1.0, 2.0, 4.0),
                law=("a0.3", "kim", "a0.8", "a1.2"))

    def ratio(**kw):
        w3, s3 = coil(3, 4.0, 1, 0, parts=True, **kw); w25, s25 = coil(25, 4.0, 1, 0, parts=True, **kw)
        return w25 / w3, w3, w25, s3, s25
    r0 = ratio(**base)
    oat = {k: {str(v): ratio(**{**base, k: v})[0] for v in vals} for k, vals in grid.items()}
    allr = []
    for bp in grid["bp"]:
        for sw in grid["sw"]:
            for op in grid["op"]:
                for asp in grid["aspect"]:
                    for law in grid["law"]:
                        allr.append(ratio(bp=bp, sw=sw, op=op, aspect=asp, law=law)[0])
    return dict(central=dict(ratio=r0[0], cold_W_3T=r0[1], cold_W_25T=r0[2], sub_penetration_loss_share_3T=r0[3],
                             sub_penetration_loss_share_25T=r0[4]),
                one_at_a_time=oat, factorial=dict(n=len(allr), min=min(allr), p10=float(np.percentile(allr, 10)),
                                                  median=float(np.median(allr)), p90=float(np.percentile(allr, 90)), max=max(allr)),
                grid={k: list(v) for k, v in grid.items()})


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    BS = (3, 5, 8, 12, 16, 20, 25)
    out = {"duty": E2.strip(d), "E_inst_MJ": E_inst / 1e6, "rainflow_cycles_per_yr": sum(c for _, c, _ in cyc) * E2.PER_YR,
           "plain_4mm": [coil(B, 4.0, 1, 0) for B in BS],
           "plain_12mm": [coil(B, 12.0, 1, 0) for B in BS],
           "striated_40x0.1mm_tau3ms": [coil(B, 0.1, 40, 3e-3) for B in BS],
           "striated_40x0.1mm_tau300ms": [coil(B, 0.1, 40, 0.3) for B in BS],
           "ni_contact": [ni_loss(tc) for tc in (0.01, 0.1, 1.0, 10.0, 100.0)],
           "ni_tau_c_max_s": ni_tau_max(),
           "hysteresis_sensitivity": hysteresis_sensitivity()}
    (output_dir / "ac_scaling.json").write_text(json.dumps(out, indent=1, default=float))
    for k in ("plain_4mm", "plain_12mm", "striated_40x0.1mm_tau3ms", "striated_40x0.1mm_tau300ms"):
        print(k); [print("  B %4.0f T  r %.2f m  tape %6.0f km  cold %8.1f W  wall %8.2f kW  $%.2fM/20yr" %
                         (c["B"], c["r_m"], c["tape_km"], c["cold_W"], c["wallplug_kW"], c["elec_musd_20yr"])) for c in out[k]]
    for n in out["ni_contact"]:
        print("NI tau_c %6.2f s: loss %.3f MW avg = %.2f %% of (delivered+loss); shortfall %.1f %% of commanded energy, "
              "%.1f %% of time; x_rms %.3g x_pk %.3g exact@rms %s; balance residual %.1e" %
              (n["tau_c_s"], n["loss_MW_avg"], 100 * n["loss_over_delivered_plus_loss"], 100 * n["shortfall_energy_frac"],
               100 * n["shortfall_time_frac"], n["x_rms"], n["x_peak"], n["exact_loss_ratio_at_rms"], n["energy_balance_residual"]))
    hs = out["hysteresis_sensitivity"]
    print("hysteresis 3->25 T ratio: central %.0f, factorial P10/50/90 %.0f/%.0f/%.0f, range %.0f-%.0f" %
          (hs["central"]["ratio"], hs["factorial"]["p10"], hs["factorial"]["median"], hs["factorial"]["p90"], hs["factorial"]["min"], hs["factorial"]["max"]))
    print("  sub-penetration share of loss 3 T %.2f, 25 T %.2f" % (hs["central"]["sub_penetration_loss_share_3T"], hs["central"]["sub_penetration_loss_share_25T"]))
    for k, v in hs["one_at_a_time"].items():
        print("  ", k, {a: round(b) for a, b in v.items()})


if __name__ == "__main__":
    raise SystemExit("Use smes study run ac_scaling --output-dir /absolute/new-run")
