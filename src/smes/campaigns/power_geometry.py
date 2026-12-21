"""B3–B6 quarter-sector geometry from an explicit design snapshot.

B3 retains its original 18-coil, 20 x 400 mm pack and case rule. The other
profiles use the selected snapshot's coil count, pack dimensions and case.
"""
import json
from pathlib import Path

def load_geometry(design_path, *, fixed_pack=False):
    """Read the selected run snapshot; never regenerate missing scientific inputs."""
    D = json.loads(Path(design_path).read_text())
    R, a = D["R_m"], D["a_m"]; n = 18 if fixed_pack else D["n"]
    I0 = D["I_op_kA"] * 1e3
    NI = D["turns"] * I0 / n                      # ampere-turns per coil (1141 turns / 18 coils)
    TAPES = D["tapes_per_turn"]
    # cable: 18 x (4 mm x 0.1 mm) REBCO tapes = 7.2 mm^2 of tape; + Cu stabilizer + co-wound steel/metal insulation.
    # Flat pack (coordinator decision after peak_check.py): 20 mm radial x 400 mm axial, which gives the 3 T design peak.
    # Turn cell 10 mm (radial, tape-normal stacking) x 12.5 mm (axial) = 125 mm^2 -> J_eng(cell) ~ 158 A/mm^2;
    # tape fraction 5.8 %, the rest Cu stabilizer + co-wound steel / metal insulation.
    CELL_R, CELL_A = 10.0e-3, 12.5e-3
    NT_R, NT_A = 2, 32                            # 64 cells ~ 63.4 turns/coil (2 layers x 32 turns axially)
    pr, pa = (NT_R * CELL_R, NT_A * CELL_A) if fixed_pack else (D["pr_m"], D["pa_m"])
    J0 = NI / (pr * pa)
    NB = 2                                        # radial turn layers, contact between them
    ct = max(0.02, 0.15 * pr) if fixed_pack else D["t_case_m"]
    r_b0 = R - a - pr / 2 - ct
    NOSE_MIN, NOSE_HALF_DEG = 0.015, 25.0
    r_bo = r_b0 - NOSE_MIN
    t_b = 2 * ct
    h_b = 2 * (a + pr) * 0.9
    SECT_DEG = 360.0 / n / 2
    rho_k = [a - pr / 2 + k * pr / NB for k in range(NB + 1)]
    return dict(design_path=design_path, D=D, R=R, a=a, n=n, I0=I0,
                NI=NI, TAPES=TAPES, CELL_R=CELL_R, CELL_A=CELL_A,
                NT_R=NT_R, NT_A=NT_A, pr=pr, pa=pa, J0=J0, NB=NB,
                ct=ct, r_b0=r_b0, NOSE_MIN=NOSE_MIN,
                NOSE_HALF_DEG=NOSE_HALF_DEG, r_bo=r_bo, t_b=t_b,
                h_b=h_b, SECT_DEG=SECT_DEG, rho_k=rho_k)
