"""Thin-ring model of one circular toroid coil: winding pack + 316LN case as parallel structural members.

Load: in-plane J x B on the pack, f(psi) = Nc*I*B(r)/2 per unit arc (pack-averaged field, B ~ 1/r, ideal toroid),
outward from the coil's minor axis. psi = pi is the inner leg. The net centring force is reacted by the nose bearing,
modelled as a uniform pressure over +/-25 deg of coil angle (the B2/B3 Code_Aster nose arc).

Thin-ring equilibrium for p(psi) = sum p_k cos k psi (outward):
  k = 0 : pure hoop tension N0 = a p0, M = 0
  k >= 2: M_k = -a^2 p_k / (k^2 - 1), N_k = M_k / a      (inextensional ring, closed-ring compatibility)
  k = 1 : cancelled by the nose reaction (net force zero)
Load sharing:
  - uniform hoop N0 is shared by axial stiffness EA between pack and case (strain compatibility);
  - a dry-wound, frictionless pack carries only uniform tension (no shear transfer along its length), so the
    psi-varying part N_var and the bending moment M go to the case alone (EI_pack ~ 0 for unbonded tape stacks);
  - 'bonded' (impregnated) variant: the pack metal joins the case as a composite section in bending as well.
"""
from smes.integrated.levers.paths import evidence_dir, output_path
import math

import numpy as np

MU0 = 4e-7 * math.pi
E_SS = 205e9
NOSE_HALF = math.radians(25.0)
_PSI = np.linspace(0, 2 * math.pi, 721)[:-1]
_K = np.arange(0, 61)
_COS = np.cos(np.outer(_K, _PSI))                                   # (k, psi)
_W = np.where(_K == 0, 1.0, 2.0)[:, None] / _PSI.size
_GM = np.where(_K >= 2, -1.0 / np.maximum(_K * _K - 1, 1), 0.0)     # M_k = a^2 p_k * _GM


def ring(a, R, Nc, n_coils, I, pr, pa, t, EA_pack, bonded=False):
    """Return dict: case stress peak (MPa) split into parts, pack strain, N0 (N)."""
    N_tot = Nc * n_coils
    r = R + a * np.cos(_PSI)
    f = Nc * I * MU0 * N_tot * I / (2 * math.pi * r) / 2            # N/m along the coil, outward (minor-radial)
    nose = np.abs(((_PSI - math.pi + math.pi) % (2 * math.pi)) - math.pi) < NOSE_HALF
    # nose reaction s (inward minor-radial over the arc) chosen to cancel the cos(psi) resultant
    c1_f = np.mean(f * np.cos(_PSI))
    c1_n = np.mean(nose * np.cos(_PSI))                               # negative (arc around psi = pi)
    s = c1_f / c1_n
    p = f - s * nose
    pk = (_W * _COS) @ p
    N0 = a * pk[0]
    M = (a * a * pk * _GM) @ _COS; Nv = M / a
    A_case = (pr + 2 * t) * (pa + 2 * t) - pr * pa
    I_case = ((pa + 2 * t) * (pr + 2 * t) ** 3 - pa * pr ** 3) / 12
    c = (pr + 2 * t) / 2
    EA_case = E_SS * A_case
    if not bonded:
        share = EA_case / (EA_case + EA_pack)
        sig_m = N0 * share / A_case + Nv / A_case
        sig_b = np.abs(M) * c / I_case
        eps_pack = N0 / (EA_case + EA_pack)                           # uniform in a frictionless pack
    else:
        EAt = EA_case + EA_pack
        EI = E_SS * I_case + (EA_pack / (pr * pa)) * pa * pr ** 3 / 12
        sig_m = E_SS * (N0 + Nv) / EAt
        sig_b = E_SS * np.abs(M) * c / EI
        eps_pack = np.max((N0 + Nv) / EAt + np.abs(M) * (pr / 2) / EI)
    sig = np.abs(sig_m) + sig_b
    i = int(np.argmax(sig))
    return dict(sigma=sig[i] / 1e6, sigma_mem=float(np.abs(sig_m[i])) / 1e6, sigma_bend=float(sig_b[i]) / 1e6,
                psi_deg=math.degrees(_PSI[i]), eps_pack=float(eps_pack), N0=N0, nose_load=s * 2 * NOSE_HALF * a,
                mem_uniform_frac=float(abs(N0 * EA_case / (EA_case + EA_pack) / A_case) / sig[i]))


if __name__ == "__main__":
    # Code_Aster anchors (integrated/model.py ANCHORS), pack homogenised with E_hoop = 110 GPa
    for name, an, ref in (("B2", dict(a=0.2828, pr=0.0449, pa=0.0898, k=3.0, n=18, NI=504 * 2000, t=0.02, I=2000.0),
                           "case vM p99/max 176/199 MPa, pack hoop p99 22 MPa (Lorentz only, contact)"),
                          ("B3", dict(a=0.9503, pr=0.020, pa=0.400, k=3.0, n=18, NI=1141 * 20000 / 18, t=0.02, I=20000.0),
                           "case vM p99 175 MPa excl. corner (incl. cool-down), pack B0 vM p99 32")):
        Nc = an["NI"] / an["I"]
        r = ring(an["a"], an["k"] * an["a"], Nc, an["n"], an["I"], an["pr"], an["pa"], an["t"],
                 110e9 * an["pr"] * an["pa"])
        print(name, {k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()},
              "pack hoop MPa", round(r["eps_pack"] * 110e3, 1), "| Code_Aster:", ref)
