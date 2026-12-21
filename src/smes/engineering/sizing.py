"""First-order sizing for a modular toroidal SMES coil.

Model: an ideal toroid with circular winding cross-section (minor radius a,
major radius R), approximated in hardware by n_coils discrete solenoid modules.

    L     = mu0 * N^2 * (R - sqrt(R^2 - a^2))
    B_pk  = mu0 * N * I / (2*pi*(R - a))        (inner bore edge)
    E     = 1/2 * L * I^2
    M_str >= rho * E / sigma_allow               (virial theorem lower bound)

Edit TARGET below, run, and model.py picks up params.json.
"""
import json
import math
from pathlib import Path

MU0 = 4e-7 * math.pi

# Conductor presets. Modern SMES work uses REBCO tape at ~20 K, cooled through
# solid conductors by cryocoolers with no liquid helium. NbTi at 4.2 K in a
# liquid-helium bath is the legacy baseline, kept for comparison.
CONDUCTORS = {
    "REBCO_20K": {"B_peak_T": 8.0, "J_eng_A_per_mm2": 250.0, "T_op_K": 20.0},
    "NbTi_4K":   {"B_peak_T": 5.0, "J_eng_A_per_mm2": 120.0, "T_op_K": 4.2},
}
CONDUCTOR = "REBCO_20K"

TARGET = {
    "conductor": CONDUCTOR,
    "energy_MJ": 10.0,        # stored energy
    **CONDUCTORS[CONDUCTOR],
    "I_op_A": 2000.0,         # operating current per turn
    "aspect_R_over_a": 3.0,   # major / minor radius
    "n_coils": 18,            # discrete modules approximating the toroid
    "sigma_allow_MPa": 300.0, # allowable stress in stainless/Al structure
    "rho_struct_kg_m3": 7900.0,
    "cryostat_gap_m": 0.15,   # thermal shield + MLI + vacuum gap each side
}

# Peak-field factor = (3D peak on conductor) / (ideal-toroid inner-leg field).
# calibrate.py measures it with the magpylib model and stores it per conductor and coil count.
from smes.engineering.paths import REFERENCE_ROOT
CAL_FILE = REFERENCE_ROOT / "calibration.json"


def peak_factor(t, calibration=CAL_FILE):
    calibration = Path(calibration)
    if calibration.exists():
        return json.loads(calibration.read_text()).get(f"{t['conductor']}_{t['n_coils']}", 1.0)
    return 1.0


def size(t, calibration=CAL_FILE):
    E = t["energy_MJ"] * 1e6
    kpk = t.get("peak_factor", peak_factor(t, calibration))
    B = t["B_peak_T"] / kpk  # nominal ideal-toroid field that yields B_peak_T on the conductor
    I, k = t["I_op_A"], t["aspect_R_over_a"]
    # Express everything in a: N*I = 2*pi*(R-a)*B/mu0, L = mu0 N^2 a (k - sqrt(k^2-1))
    # E = 1/2 L I^2 = 1/2 mu0 (NI)^2 a g,  NI = 2 pi a (k-1) B / mu0
    g = k - math.sqrt(k * k - 1)
    coef = 0.5 * MU0 * g * (2 * math.pi * (k - 1) * B / MU0) ** 2  # E = coef * a^3
    a = (E / coef) ** (1 / 3)
    R = k * a
    NI = 2 * math.pi * (R - a) * B / MU0
    N = math.ceil(NI / I)
    L = MU0 * N**2 * (R - math.sqrt(R * R - a * a))
    E_act = 0.5 * L * I**2

    per_coil_turns = math.ceil(N / t["n_coils"])
    pack_area_m2 = per_coil_turns * I / (t["J_eng_A_per_mm2"] * 1e6)
    pack_radial = math.sqrt(pack_area_m2 / 2)  # 2:1 axial:radial winding pack
    pack_axial = 2 * pack_radial
    conductor_km = N * 2 * math.pi * a / 1000
    M_struct = t["rho_struct_kg_m3"] * E_act / (t["sigma_allow_MPa"] * 1e6)
    # Each module must fit in its toroidal sector on the inner leg
    sector_chord = 2 * (R - a) * math.sin(math.pi / t["n_coils"])

    return {
        "inputs": t,
        "peak_factor": kpk,
        "B_nominal_T": B,
        "minor_radius_m": a,
        "major_radius_m": R,
        "total_turns": N,
        "turns_per_coil": per_coil_turns,
        "ampere_turns_MA": NI / 1e6,
        "inductance_H": L,
        "energy_MJ_actual": E_act / 1e6,
        "winding_pack_radial_m": pack_radial,
        "winding_pack_axial_m": pack_axial,
        "conductor_length_km": conductor_km,
        "virial_min_structure_kg": M_struct,
        "inner_leg_sector_chord_m": sector_chord,
        "fits_inner_leg": pack_axial < 0.8 * sector_chord,
        "cryostat_outer_radius_m": R + a + pack_radial + t["cryostat_gap_m"] * 2,
        "dump_voltage_kV_for_10s": L * I / 10 / 1000,
    }


if __name__ == "__main__":
    from smes.engineering.paths import case_root
    case = case_root()
    target = json.loads((case / "target.json").read_text())
    p = size(target, case / "calibration.json")
    (case / "params.json").write_text(json.dumps(p, indent=2))
    for k, v in p.items():
        if k != "inputs":
            print(f"{k:32s} {v:.4g}" if isinstance(v, float) else f"{k:32s} {v}")
