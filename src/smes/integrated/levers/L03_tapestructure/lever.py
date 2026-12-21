"""Lever 3: the winding (Hastelloy substrate + co-wound steel) as a structural member, reduced case.

Wraps integrated/model.py read-only. The Code_Aster-calibrated case stress sigma_fit (model.py) is split with the thin-ring
model (ring.py) into
  - a uniform hoop-membrane part, shared with the pack by axial stiffness EA (this is all the winding can take when it is
    dry-wound / frictionless: no shear transfer, so no bending and no psi-varying tension), and
  - the rest (bending from the 1/r^2 load + nose reaction, varying membrane), carried by the case.
Baseline pack = Code_Aster's homogenised E_hoop 110 GPa over the pack area. Lever pack = per-turn stiffness sum:
  tapes x A_tape x E_tape + A_cu x E_cu + A_fill x E_steel  (A_fill is reinterpreted as co-wound steel / extra Hastelloy).
Membrane calibration KAPPA_M = 0.70 from B2: Code_Aster pack hoop p99 22 MPa (Lorentz only) vs 31 MPa from ring.py.
'bonded' = impregnated pack acting as a composite section in bending too (steelman; delamination risk, FIDELITY-AUDIT item 2).

New constraints: peak tape strain <= EPS_ALLOW (ASSUMED fatigue-derated, swept), case weld fatigue as before.
Structure mass: case + max(case, minimum bucking cylinder for the centring force) instead of 2 x case.
"""
from smes.integrated.levers.paths import evidence_dir, output_path
import math
import sys
from pathlib import Path

from smes.integrated import model as M  # noqa: E402
from smes.integrated.levers.L03_tapestructure.ring import ring  # noqa: E402

E_TAPE = 150e9        # Barth, Mondonico, Senatore, SuST 28 (2015) 045011 / arXiv:1502.06713: 149-186 GPa, lowest = SuperPower 50 um Hastelloy
E_CU = 80e9           # ASSUMED: extra Cu stabiliser, partly yielded after cool-down (Barth sec. 4.2)
E_STEEL = 200e9       # co-wound 316LN / Hastelloy C-276 strip, ~200-210 GPa at 20 K (ASSUMED round value; NIST 316LN ~205)
E_PACK_BASE = 110e9   # Code_Aster B2/B3/B4 homogenised pack hoop modulus (sim/phaseB2_aster/RESULTS.md)
KAPPA_M = 0.70        # B2 calibration (see docstring)
EPS_COOL = 1e-4       # pack vs 316LN hoop CTE mismatch in Code_Aster inputs (-3.0e-3 vs -2.9e-3)
SIGMA_BUCK = 200.0    # MPa, ASSUMED: forged (weld-free) bucking cylinder, compressive, cycling 0.75 of full load
A_TAPE = M.W_TAPE * M.T_TAPE


def evaluate(x, app, eps_allow=0.0025, bonded=False, lever=True, *, tape_modulus=E_TAPE):
    r = M.evaluate(x, app)
    if not lever:
        r["eps_tape"] = None
        return r
    x = r["x"]; A = M.APPS[app]
    I = x["I_kA"] * 1e3; a, R = r["a_m"], r["R_m"]; Nc = r["turns_per_coil"]; n = int(round(x["n"]))
    pr, pa = r["pack_mm"][0] / 1e3, r["pack_mm"][1] / 1e3; t = x["t_case_mm"] / 1e3
    EA_base = E_PACK_BASE * pr * pa
    EA_lev = Nc * (r["tapes_per_turn"] * A_TAPE * tape_modulus + x["A_cu_mm2"] * 1e-6 * E_CU + x["A_fill_mm2"] * 1e-6 * E_STEEL)
    rb = ring(a, R, Nc, n, I, pr, pa, t, EA_base, bonded=False)
    rl = ring(a, R, Nc, n, I, pr, pa, t, EA_lev, bonded=bonded)
    sig_fit = r["case_sigma_MPa"]
    mem_b = KAPPA_M * rb["sigma_mem"]
    bend_fit = max(sig_fit - mem_b, 0.0)                     # what Code_Aster says the case carries beyond membrane
    kb = bend_fit / rb["sigma_bend"]                          # bending calibration (ring over-predicts flat packs)
    if not bonded:
        sigma = bend_fit + KAPPA_M * rl["sigma_mem"]
        eps = KAPPA_M * rl["eps_pack"] + EPS_COOL
    else:
        sigma = KAPPA_M * rl["sigma_mem"] + bend_fit * rl["sigma_bend"] / rb["sigma_bend"]
        # tape outer-fibre strain: membrane x kappa_m, bending part x kb
        e0 = rl["N0"] / (205e9 * ((pr + 2 * t) * (pa + 2 * t) - pr * pa) + EA_lev)
        eps = KAPPA_M * e0 + kb * (rl["eps_pack"] - e0) + EPS_COOL
    d_sigma = sigma * (1 - A["s_min"] ** 2)
    weld_sf = M.iiw_allow(A["cycles_per_yr"] * A["years"]) / d_sigma
    # structure: case + max(case, bucking cylinder floor)
    case_xs = (pr + 2 * t) * (pa + 2 * t) - pr * pa
    m_case = case_xs * 2 * math.pi * a * n * M.RHO_SS
    N = r["N"]
    F_R = 0.5 * I ** 2 * M.MU0 * N ** 2 * (R / math.sqrt(R * R - a * a) - 1)   # total centring force, -dE/dR
    R_b = R - a - pr / 2 - t
    m_buck = M.RHO_SS * R_b * F_R / (SIGMA_BUCK * 1e6)
    m_struct = m_case + max(m_case, m_buck)
    mass = r["mass_t"] * 1e3 - r["struct_t"] * 1e3 + m_struct
    con = dict(r["constraints"])
    con["case_static"] = 1 - sigma / M.SIGMA_ALLOW
    con["weld_fatigue"] = weld_sf - 1
    con["tape_strain"] = 1 - eps / eps_allow
    r.update(case_sigma_MPa=sigma, case_dsigma_MPa=d_sigma, weld_sf=weld_sf, struct_t=m_struct / 1e3,
             mass_t=mass / 1e3, eps_tape=eps, m_buck_t=m_buck / 1e3, EA_ratio=EA_lev / EA_base,
             mem_frac_base=mem_b / sig_fit, constraints=con, feasible=all(v >= 0 for v in con.values()),
             kJ_per_kg=A["E_usable_MJ"] * 1e3 / mass)
    return r
