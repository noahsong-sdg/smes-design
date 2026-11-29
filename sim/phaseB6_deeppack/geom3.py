"""B6 deep-pack (pr/a 0.3) variant of the orbital optimum (integrated/optimize.json); was B3 power-design geometry (power_design.design(20e3, 3.0, 40)) for the quarter-sector Code_Aster model."""
import json, math, sys
from pathlib import Path
TOP = Path(__file__).resolve().parents[2]
_cache = Path(__file__).with_name("design.json")
if not _cache.exists():
    sys.path.insert(0, str(TOP)); import power_design
    _cache.write_text(json.dumps(power_design.design(20e3, 3.0, 40), indent=1))
D = json.loads(_cache.read_text())
R, a = D["R_m"], D["a_m"]; n = D["n"]
I0 = D["I_op_kA"] * 1e3
NI = D["turns"] * I0 / n                      # ampere-turns per coil (1141 turns / 18 coils)
TAPES = D["tapes_per_turn"]
# cable: 18 x (4 mm x 0.1 mm) REBCO tapes = 7.2 mm^2 of tape; + Cu stabilizer + co-wound steel/metal insulation.
# Flat pack (coordinator decision after peak_check.py): 20 mm radial x 400 mm axial, which gives the 3 T design peak.
# Turn cell 10 mm (radial, tape-normal stacking) x 12.5 mm (axial) = 125 mm^2 -> J_eng(cell) ~ 158 A/mm^2;
# tape fraction 5.8 %, the rest Cu stabilizer + co-wound steel / metal insulation.
CELL_R, CELL_A = 10.0e-3, 12.5e-3
NT_R, NT_A = 2, 32                            # 64 cells ~ 63.4 turns/coil (2 layers x 32 turns axially)
pr, pa = D["pr_m"], D["pa_m"]   # B4: navy optimum pack from the integrated model
J0 = NI / (pr * pa)
NB = 2                                        # radial turn layers, contact between them
ct = D["t_case_m"]
r_b0 = R - a - pr / 2 - ct
NOSE_MIN, NOSE_HALF_DEG = 0.015, 25.0
r_bo = r_b0 - NOSE_MIN
t_b = 2 * ct
h_b = 2 * (a + pr) * 0.9
SECT_DEG = 360.0 / n / 2
rho_k = [a - pr / 2 + k * pr / NB for k in range(NB + 1)]
