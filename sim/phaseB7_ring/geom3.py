"""Selected-snapshot geometry for the B7 full-width bolted ring model."""
import json, math
from pathlib import Path

def load_geometry(design_path):
    D = json.loads((design_path).read_text())
    R, a = D["R_m"], D["a_m"]; n = D["n"]
    I0 = D["I_op_kA"] * 1e3
    NI = D["turns"] * I0 / n
    TAPES = D["tapes_per_turn"]
    pr, pa = D["pr_m"], D["pa_m"]
    J0 = NI / (pr * pa)
    NB = 2
    ct = D["t_case_m"]
    RF = D["fillet_m"]                 # channel inner-corner fillet radius (web side); pack corners rounded to match
    DB = D["bolt_d_m"]                 # cover bolt diameter; plugs of this diameter tie cover to flange
    PITCH = 5 * DB
    r_b0 = R - a - pr / 2 - ct
    NOSE_MIN, NOSE_HALF_DEG = 0.015, 25.0
    r_bo = r_b0 - NOSE_MIN
    t_b = 2 * ct
    h_b = 2 * (a + pr) * 0.9
    SECT_DEG = 360.0 / n / 2
    rho_k = [a - pr / 2 + k * pr / NB for k in range(NB + 1)]
    Y_WEB = -(pa / 2 + ct)             # web outer face (channel bottom)
    Y_SEAM = pa / 2                    # flange ends / cover underside
    Y_TOP = pa / 2 + ct                # cover outer face
    RHO_BI, RHO_BO = a - pr / 2 - ct / 2, a + pr / 2 + ct / 2   # bolt circle radii (mid flange)
    def bolt_psi(rho):
        nb = max(1, round(math.pi * rho / PITCH)); return [(j + 0.5) * math.pi / nb for j in range(nb)]
    return locals()
