"""Shared geometry for the B2 quarter-sector model (coil at theta=0, plane y=0; model y>=0, z>=0)."""
import json, math
from pathlib import Path

def load_geometry(params_path):
    """Read only the explicitly selected parameter snapshot."""
    P = json.loads(Path(params_path).read_text())
    a, R = P["minor_radius_m"], P["major_radius_m"]
    n = P["inputs"]["n_coils"]; I = P["inputs"]["I_op_A"]; Nc = P["turns_per_coil"]
    pr, pa = P["winding_pack_radial_m"], P["winding_pack_axial_m"]
    ct = max(0.02, 0.15 * pr)                    # case wall
    r_b0 = R - a - pr / 2 - ct                   # analysis.py bucking-cylinder outer radius (point contact)
    NOSE_MIN = 0.010                             # min thickness of the bearing nose at psi=180 deg
    NOSE_HALF_DEG = 25.0                         # nose arc half-angle (same as 2D support arc)
    r_bo = r_b0 - NOSE_MIN                       # bucking cylinder outer radius in this model
    t_b = 2 * ct                                 # bucking cylinder wall (analysis.py)
    h_b = 2 * (a + pr) * 0.9                     # bucking cylinder height (analysis.py)
    SECT_DEG = 360.0 / n / 2                     # half sector (mirror at 10 deg)
    J0 = Nc * I / (pr * pa)                      # A/m^2
    return locals()
