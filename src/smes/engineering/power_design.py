"""Re-optimize the coil for power (AI-load smoothing / pulsed duty) instead of energy.

Why the energy design is wrong for power:
- P = V * I. At the 2 kV terminal limit, the 2 kA coil only reaches 4 MW. For 20 MW we need >= 10 kA,
  i.e. a cable (stacked/Roebel/CORC tapes), not 2-kA turns.
- Fast cycling makes AC (hysteresis) loss in the REBCO the dominant heat load at 20 K, not radiation.
  Each cycle with perpendicular field amplitude Bm (>> the penetration field ~0.04 T) dissipates
      Q / length ~= Ic * w_f * Bm        (thin strip, full penetration; w_f = filament width)
  so loss scales with field swing, tape length and filament width. Striating the tape into n
  filaments divides w_f by n.
- Lower peak field means a bigger coil but less tape per kA (Ic rises), smaller swings, lower stress.

CAUTION (B3 magpylib check, data/catalog/phaseB3_power/peak_check.json): sizing.py reuses the 8 T energy design's
peak_factor, which does not hold here. At 1.27 MA per coil the pack's own field dominates: a compact
64x68 mm pack reaches 8.0 T. The "3 T" design needs a flat ~20 x 400 mm pack (J ~ 158 A/mm^2) to really be 3 T.
That pack fits the ~0.66 m inner-leg chord. Tape count is unchanged (Ic-limited); case/structure volume grows.

Sweep: I_op x B_peak x striation, at fixed usable energy and power. Score by 20-yr cost of ownership.
Writes out/power_design.json and out/power_design.png.
"""
from smes.engineering.paths import case_root, PROJECT_ROOT

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from smes.engineering import econ
from smes.engineering import sizing
OUT = case_root() / "out"
band = json.loads((OUT / "tape_band.json").read_text())
FFJ = band["fits"][next(k for k in band["fits"] if k.startswith("Faraday"))]["20"]
IC_TAPE_WORST_8T = next(r for r in band["tapes"] if r["tape"].startswith("Faraday"))["worst_point_Ic_per_tape_A"]
BPERP_OVER_BPEAK = band["field_map"]["B_perp_max_T"] / band["field_map"]["B_max_T"]  # ~0.63, geometry fixed

APP = dict(P_MW=20, E_usable_MJ=40, swing_frac=0.5, cycles_per_yr=5e6, years=20)  # AI smoothing case
V_MAX = 2e3
W_TAPE = 4e-3
TAPE_USD_PER_M = 24.0
CRYO_USD_PER_W, CRYO_W_PER_W, ELEC = 3_000, 40, 0.10
BPERP_MEAN_OVER_MAX = 0.4  # winding-averaged |B_perp| / max (from the B1 field map, rounded)
AC_DUTY_MULT = 1.0        # load_profile.py: real-trace AC loss / sine assumption
HYST_MULT = 1.0            # uncertainty on the winding-averaged field swing
TAU_COUPLING_S = 3e-3      # inter-filament coupling time constant of a twisted/transposed striated cable
F_SWING_HZ = 0.5           # characteristic frequency of the power swings (dB/dt for coupling loss)
MU0 = 4e-7 * math.pi
# ---- audit fixes (FIDELITY-AUDIT.md) ----
# Ic degradation: winding strain/bending, tape-to-tape Ic scatter (min-of-length spec), joints, handling.
IC_DERATE = 0.88
# Current leads, per lead, conduction + Joule optimum (Wilson / McFee): ~42 W/kA for Cu 300 K -> ~60 K intercept;
# HTS section 60 K -> 20 K: ~0.3-1 W/kA at the cold end (CERN LHC HTS leads, conduction-cooled designs).
LEAD_W_PER_KA_60K = 42.0
LEAD_W_PER_KA_20K = 0.6
CRYO_MAINT_FRAC = 0.05      # cryocooler service / spares, per year of cryo capex (GM: ~10-20 kh service interval)
BOP_FRAC = 0.20             # building, installation, commissioning, grid tie for the SMES plant
REDUNDANCY = 1.25           # N+1 cryocooler capacity so one unit can be serviced without warm-up


def cryo_wpw(Q_W, T_K):
    """Wall-plug W per cold W: Carnot / Strobridge-type efficiency that rises with capacity."""
    eta = min(0.35, 0.045 * max(Q_W, 1.0) ** 0.22)
    return (300 - T_K) / T_K / eta


def cryo_usd(Q_W, usd_per_W_at_25W):
    """Capital cost scaling ~ Q^0.7 (Strobridge / ter Brake), anchored at a 25 W, 20 K GM unit."""
    return usd_per_W_at_25W * 25 * (max(Q_W, 1.0) / 25) ** 0.7


def brandt_q(Ic, w, Bm):
    """Hysteresis loss per cycle per metre of a thin strip in perpendicular AC field (Brandt-Indenbom 1993)."""
    Jcd = Ic / w
    Bd = MU0 * Jcd / math.pi
    x = Bm / Bd
    g = 2 * math.log(math.cosh(x)) - x * math.tanh(x) if x < 300 else x - 2 * math.log(2)
    return (w / 2) ** 2 * 4 * Jcd * Bd * g


def kim(B, f):
    return f["Ic0"] / (1 + B / f["B0"]) ** f["alpha"]


# Flat-pack power design (B3, Code_Aster/magpylib): B_perp max = 2.81 T at a nominal 3 T (pack edge, 76 deg off-plane),
# not 0.63 x 3 = 1.88 T as the compact 8 T pack's ratio would give. Used for B_peak <= FLAT_PACK_MAX_T.
FLAT_PACK_MAX_T = 4.0
BPERP_FLAT_PER_T = 2.81 / 3.0
# B3 steel: 20 mm 316LN case around the 20 x 400 mm pack (0.0184 m^2) x 2 for nose + bucking cylinder, 7900 kg/m^3
FLAT_STRUCT_M2_PER_COIL_SECTION = 2 * 0.0184


def bperp_ratio(B_peak):
    return BPERP_FLAT_PER_T if B_peak <= FLAT_PACK_MAX_T else BPERP_OVER_BPEAK


def ic_tape(B_peak):
    """Worst-point Ic per 4 mm tape, scaled from the measured FFJ point at 8 T along the Kim fit, after degradation."""
    return IC_DERATE * IC_TAPE_WORST_8T * kim(bperp_ratio(B_peak) * B_peak, FFJ) / kim(BPERP_OVER_BPEAK * 8.0, FFJ)


def design(I_op, B_peak, n_filaments):
    E_inst = APP["E_usable_MJ"] / 0.75  # discharge to 50 % current
    t = {**sizing.TARGET, "energy_MJ": E_inst, "I_op_A": I_op, "B_peak_T": B_peak}
    p = sizing.size(t)
    tapes = math.ceil(I_op / (0.7 * ic_tape(B_peak)))
    tape_m = tapes * p["total_turns"] * 2 * math.pi * p["minor_radius_m"]
    P_max = V_MAX * I_op * 0.5  # at the bottom of the swing (I = 50 %), the binding case
    # AC loss per full swing: current goes 100 % -> 50 % -> 100 %, field amplitude = 25 % of peak
    Bm = 0.25 * bperp_ratio(B_peak) * B_peak * BPERP_MEAN_OVER_MAX
    Bm *= HYST_MULT
    q_hyst = n_filaments * brandt_q(ic_tape(B_peak) / n_filaments, W_TAPE / n_filaments, Bm)  # J/m/cycle
    # coupling loss through the stabilizer between filaments (n ~ 2 shape factor), per cycle per m of tape:
    wt = 2 * math.pi * F_SWING_HZ * (TAU_COUPLING_S if n_filaments > 1 else 0.0)
    q_coup = (Bm**2 / MU0) * 2 * math.pi * 2 * wt / (1 + wt**2) * (W_TAPE * 95e-6)
    f_cyc = APP["cycles_per_yr"] / 3.156e7
    ac_W = (q_hyst + q_coup) * tape_m * f_cyc * AC_DUTY_MULT
    # costs: tape priced directly; rest of the coil from econ.cost with this TARGET
    # econ.cost() re-applies the conductor preset (8 T), so patch the preset too
    old, oldB = dict(econ.TARGET), econ.CONDUCTORS["REBCO_20K"]["B_peak_T"]
    econ.TARGET.update(t); econ.CONDUCTORS["REBCO_20K"]["B_peak_T"] = B_peak
    try:
        c = econ.cost(E_inst, "REBCO_20K")
    finally:
        econ.TARGET.clear(); econ.TARGET.update(old); econ.CONDUCTORS["REBCO_20K"]["B_peak_T"] = oldB
    k = 1 + econ.COSTS["epc_contingency_frac"]
    it = c["items"]
    striation_premium = 1 + 0.15 * (n_filaments > 1)  # laser striation + Cu re-plating, assumed +15 %
    # cryogenic loads: static (radiation + supports, from econ) + current leads + AC loss
    # static paths from thermal_network.py at the 3 T design (radiation, struts, joints), scaled by cryostat area
    area = (p["major_radius_m"] / 2.85) * (p["minor_radius_m"] / 0.95)
    Q_static = 14.5 * area + 34.6 * (I_op / 20e3) ** 2
    Q20 = Q_static + 2 * LEAD_W_PER_KA_20K * I_op / 1e3 + ac_W
    Q60 = 2 * LEAD_W_PER_KA_60K * I_op / 1e3 + 265.0 * area
    cryo_capex = REDUNDANCY * (cryo_usd(Q20, CRYO_USD_PER_W) + cryo_usd(Q60, CRYO_USD_PER_W) * 0.25)
    wallplug_W = Q20 * cryo_wpw(Q20, 20) * CRYO_W_PER_W / 40 + Q60 * cryo_wpw(Q60, 60) * CRYO_W_PER_W / 40
    structure = it["structure"]
    if B_peak <= FLAT_PACK_MAX_T:   # B3 flat pack: steel from the as-modelled case, not the virial minimum x 3
        n_coils = t.get("n_coils", 18)
        m_flat = FLAT_STRUCT_M2_PER_COIL_SECTION * 2 * math.pi * p["minor_radius_m"] * n_coils * 7900
        structure = max(structure, m_flat * econ.COSTS["structure_usd_per_kg"])
    capex = k * (1 + BOP_FRAC) * (tape_m * TAPE_USD_PER_M * striation_premium * 1.35  # +35 % winding fabrication
                 + structure + it["cryostat"] + it["controls_protection"]
                 + econ.COSTS["pcs_usd_per_kW"] * APP["P_MW"] * 1e3
                 + cryo_capex)
    opex = wallplug_W * 8760 / 1e3 * ELEC + 0.02 * capex + CRYO_MAINT_FRAC * cryo_capex
    return {"I_op_kA": I_op / 1e3, "B_peak_T": B_peak, "filaments": n_filaments,
            "R_m": p["major_radius_m"], "a_m": p["minor_radius_m"], "turns": p["total_turns"],
            "L_H": p["inductance_H"], "tapes_per_turn": tapes, "tape_km": tape_m / 1e3,
            "P_max_MW": P_max / 1e6, "meets_power": P_max >= APP["P_MW"] * 1e6,
            "ac_loss_cold_kW": ac_W / 1e3, "ac_coupling_share": q_coup / (q_hyst + q_coup), "ac_loss_wallplug_MW": ac_W * cryo_wpw(Q20, 20) / 1e6,
            "Q20_W": Q20, "Q60_W": Q60, "lead_share_20K": 2 * LEAD_W_PER_KA_20K * I_op / 1e3 / Q20, "cryo_wallplug_kW": wallplug_W / 1e3, "cryo_capex_musd": cryo_capex / 1e6,
            "capex_musd": capex / 1e6, "opex_musd_yr": opex / 1e6,
            "tco20_musd": (capex + APP["years"] * opex) / 1e6}


rows = [design(I, B, n) for I in (2e3, 5e3, 10e3, 20e3, 40e3) for B in (1, 1.5, 2, 3, 4, 6, 8) for n in (1, 10, 40)]
ok = [r for r in rows if r["meets_power"]]
best = min(ok, key=lambda r: r["tco20_musd"])
energy_design = design(2e3, 8, 1)
(OUT / "power_design.json").write_text(json.dumps({"app": APP, "best": best, "energy_design_in_this_duty": energy_design,
                                                    "rows": rows}, indent=2))

fig, ax = plt.subplots(figsize=(7.5, 4.3))
for n, m in ((1, "o"), (10, "s"), (40, "^")):
    for I in (10e3, 20e3, 40e3):
        rr = [r for r in ok if r["filaments"] == n and r["I_op_kA"] == I / 1e3]
        if rr:
            ax.plot([r["B_peak_T"] for r in rr], [r["tco20_musd"] for r in rr], m + "-",
                    label=f"{I/1e3:.0f} kA, {n} filament{'s' if n > 1 else ''}")
ax.set_yscale("log"); ax.set_xlabel("peak field (T)"); ax.set_ylabel("20-yr cost of ownership ($M)")
ax.set_title("Power-optimized SMES, 20 MW / 40 MJ usable, 5 M cycles/yr")
ax.legend(fontsize=7, ncol=2); fig.tight_layout(); fig.savefig(OUT / "power_design.png", dpi=140); plt.close(fig)

print("energy design (2 kA, 8 T, plain tape) in this duty:")
print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in energy_design.items()})
print("best power design:")
print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in best.items()})
for r in sorted(ok, key=lambda r: r["tco20_musd"])[:8]:
    print(f"{r['I_op_kA']:5.0f} kA {r['B_peak_T']:3.1f} T {r['filaments']:3d} fil  R={r['R_m']:.2f} m  "
          f"tape {r['tape_km']:6.0f} km  AC {r['ac_loss_cold_kW']:7.2f} kW cold  TCO ${r['tco20_musd']:.1f}M")
