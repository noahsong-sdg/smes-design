"""L10(b,c,d): first-principles topology screen against the integrated-model baseline (orbital_dc, 40 MJ usable / 53.4 MJ installed).

Every topology is costed with ONE accounting that re-uses model.py's constants (read-only import) and is calibrated by
reproducing the baseline toroid's mass from its own parts. Structure = virial bound x realisation factor:
    M_struct = X * rho * (T_int / sigma_t + C_int / sigma_c),   T_int - C_int = W  (magnetostatic virial theorem)
with T_int, C_int from the homogeneity of L:  T_int = W * dlnL/dlnR_hoop,  C_int = -W * dlnL/dln(other dims).
  .venv/bin/python integrated/levers/L10_topologies/l10_screen.py  -> screen.json
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

import magpylib as mp
import numpy as np
from scipy.optimize import brentq
from scipy.special import ellipe, ellipk

ROOT = PROJECT_ROOT
from smes.integrated import model as M  # noqa: E402

MU0 = M.MU0
_opt = json.loads((PROJECT_ROOT / "studies/magnet/evidence/optimize.json").read_text())["orbital_dc/plain"]
BASE = {**M.evaluate(_opt["x"], "orbital_dc"), "x": {**M.DEFAULT, **_opt["x"]}}   # re-evaluated: full output incl. pack size
E_USE = 40e6
W = BASE["E_MJ"] * 1e6                                    # installed energy, same swing s=0.5 for every topology
I_OP = BASE["x"]["I_kA"] * 1e3                            # same lead current for every topology (leads dominate Q60)

# ------------------------------------------------------------------ materials: (rho kg/m3, design allowable Pa for 5e7 cycles, $/kg)
MAT = {
    # baseline: 316LN welded case, IIW FAT90 range at 5e7 cycles / (1 - s^2) -> ~65 MPa peak (model.py)
    "316LN_welded": (7900, M.iiw_allow(5e7) / 0.75 * 1e6, M.STRUCT_USD_PER_KG),
    # unwelded / static-limited 316LN: model.py SIGMA_ALLOW
    "316LN_static": (7900, M.SIGMA_ALLOW * 1e6, M.STRUCT_USD_PER_KG),
    # UD carbon/epoxy hoop overwrap: T700S composite ~2.5 GPa, 1.55 g/cc (Toray T700S datasheet, toraycma.com);
    # 800 MPa design for 5e7 cycles at cryo with matrix-crack margin ASSUMED; $60/kg wound ASSUMED
    # STRAIN CAP: the structure shares strain with the REBCO, so sigma <= E_struct x 0.3 % (REBCO irreversible strain ~0.45-0.7 %,
    # 0.3 % design ASSUMED). UD T700S/epoxy ~135 GPa (Toray datasheet) -> 400 MPa binds before the 800 MPa fatigue figure.
    "CFRP_hoop": (1550, min(800e6, 135e9 * 0.003), 60.0),
    # Zylon PBO: 5.8 GPa, 1.56 g/cc (Avient/Toyobo data; en.wikipedia.org/wiki/Zylon); 1.5 GPa allowable ASSUMED
    # (creep, stress-rupture, UV loss ~65 % after 6 months daylight -> must be shaded inside MLI); $150/kg ASSUMED
    # Zylon HM modulus ~270 GPa (Toyobo) -> strain cap 810 MPa binds before the 1.5 GPa figure
    "Zylon": (1560, min(1.5e9, 270e9 * 0.003), 150.0),
    # axial / bucking compression members, CFRP with buckling margin: 300 MPa ASSUMED
    "CFRP_comp": (1550, 300e6, 60.0),
}

# ------------------------------------------------------------------ shared accounting (model.py constants, space rules)
NORM = 4 * math.pi**2 * 2.85 * (0.95 * 1.25 + 0.15)       # model.py's thermal_network area normaliser
TAPE_A = M.W_TAPE * M.T_TAPE
# stabiliser + fill volume per joule installed, taken from the baseline winding (sized there for the 150 K hot spot)
bx = BASE["x"]; Nturn_m = BASE["tape_km"] * 1e3 / BASE["tapes_per_turn"]
V_CU_PER_J = (bx["A_cu_mm2"] + bx["A_fill_mm2"]) * 1e-6 * Nturn_m / W
AC_W_PER_TAPE_M = 13.388 / (BASE["tape_km"] * 1e3)        # baseline AC loss per tape metre (conservative at low field)


def account(tape_m, A_cryo, m_struct, struct_usd, space=True):
    sp = M.SPACE_STATIC if space else 1.0
    Q20 = sp * 14.5 * A_cryo / NORM + 34.6 * (I_OP / 20e3) ** 2 + 2 * M.LEAD_20 * I_OP / 1e3 + AC_W_PER_TAPE_M * tape_m
    Q60 = 2 * M.LEAD_60 * I_OP / 1e3 + sp * 265.0 * A_cryo / NORM
    wp = Q20 * M.cryo_wpw(Q20, 20) + Q60 * M.cryo_wpw(Q60, 60)
    m_wind = tape_m * TAPE_A * 8900 + V_CU_PER_J * W * 8500
    parts = dict(struct=m_struct, wind=m_wind, cryostat=A_cryo * (M.SPACE_CRYOSTAT_KG_PER_M2 if space else M.CRYOSTAT_KG_PER_M2),
                 cryo=(M.SPACE_CRYO_KG_PER_W20 if space else M.CRYO_KG_PER_W20) * (Q20 + Q60 / 8),
                 pcs=20e3 / M.PCS_KW_PER_KG, power=M.SPACE_POWER_KG_PER_KW * wp / 1e3 if space else 0.0)
    capex = (1 + M.CONTINGENCY) * (1 + M.BOP) * (tape_m * M.TAPE_USD_PER_M * 1.15 * (1 + M.WIND_FAB) + struct_usd
             + A_cryo * M.CRYOSTAT_USD_PER_M2 + M.PCS_USD_PER_KW * 20e3 + M.CONTROLS_USD + M.SECTION_USD * bx["n_sect"]
             + M.REDUNDANCY * (M.cryo_usd(Q20) + 0.25 * M.cryo_usd(Q60)))
    mass = sum(parts.values())
    return dict(mass_t=mass / 1e3, kJ_per_kg=E_USE / mass / 1e3, usd_per_kJ=capex / (E_USE / 1e3), capex_musd=capex / 1e6,
                Q20_W=Q20, tape_km=tape_m / 1e3, parts_t={k: v / 1e3 for k, v in parts.items()})


def struct(T_int, C_int, mt, mc, X):
    (rt, st, ct), (rc, sc, cc) = MAT[mt], MAT[mc]
    mT, mC = X * rt * T_int / st, X * rc * C_int / sc
    return mT + mC, mT * ct + mC * cc


def main():
    global A_c, A_cryo_b, B, B0, B2, Bchk, Bperp, Bpk, Bsurf, Bw, Bz, Bz2, C_int, C_tor, Ej, I, It, L_an, L_ext, L_tot, Lam, Lp, Lr, M12, NI, NI_unit, R, Rl, Rs, T_int, T_tor, X_CAL, _, a, aa, al, b, bus, cS, coll, d, dR, d_ax, d_eq, dl, ell, eps, far, g, grid, i, ideal, j, k, k2, kk, loopobj, loops, mS, mT, m_dip, other, out, pa, pitch, pr, r, r2, rho, rr, s, sig, sols, t, tag, tape_m, usd, v, x, xs, y, ymax, yy, z, zs, zz
    out = {}
    # ------------------------------------------------------------------ 0. baseline toroid: calibration of the accounting
    k, a = BASE["x"]["k"], BASE["a_m"]; R = k * a; pr, pa = BASE["pack_mm"][0] / 1e3, BASE["pack_mm"][1] / 1e3; t = bx["t_case_mm"] / 1e3
    A_cryo_b = 4 * math.pi**2 * R * (a + pr / 2 + t + 0.15)
    # ideal toroid L ~ R - sqrt(R^2 - a^2): hoop tension = a dW/da, centering compression = -R dW/dR (sum = W)
    g = R - math.sqrt(R * R - a * a)
    T_tor = W * (a * a / math.sqrt(R * R - a * a)) / g; C_tor = W * -(R - R * R / math.sqrt(R * R - a * a)) / g
    ideal = MAT["316LN_welded"][0] * (T_tor + C_tor) / MAT["316LN_welded"][1]
    X_CAL = BASE["struct_t"] * 1e3 / ideal                    # realisation factor implied by the Code_Aster-fitted case
    b = account(BASE["tape_km"] * 1e3, A_cryo_b, BASE["struct_t"] * 1e3, BASE["struct_t"] * 1e3 * M.STRUCT_USD_PER_KG)
    out["baseline_toroid"] = dict(**b, model_mass_t=BASE["mass_t"], Q_T=T_tor / W, Q_C=C_tor / W, X_cal=X_CAL,
                                  m_dipole_Am2=I_OP * math.pi * R**2)
    print(f"baseline: accounting {b['mass_t']:.1f} t vs model {BASE['mass_t']:.1f} t | Q_T {T_tor/W:.2f} Q_C {C_tor/W:.2f} "
          f"| realisation X = {X_CAL:.2f} | {b['kJ_per_kg']:.2f} kJ/kg, ${b['usd_per_kJ']:.0f}/kJ")
    # same toroid with weld-free CFRP hoop case + CFRP bucking cylinder (what the topology alone can buy)
    mS, cS = struct(T_tor, C_tor, "CFRP_hoop", "CFRP_comp", X_CAL)
    out["toroid_CFRP"] = account(BASE["tape_km"] * 1e3, A_cryo_b, mS, cS)

    # ------------------------------------------------------------------ (b) superconducting DC bus inductance (VEIR-type)
    # VEIR STAR demo: >3 MW per cable at up to 800 V (businesswire.com 2025-11-12) -> I ~ P/V = 3.75 kA (our arithmetic).
    # L' (H/m): coaxial bipolar HTS cable mu0/2pi ln(b/a), ln ~0.25 -> 0.05 uH/m; separated go/return mu0/pi ln(d/r), d/r ~ 12 -> 1 uH/m.
    bus = {}
    for Lp, tag in ((0.05e-6, "coax"), (1.0e-6, "separated")):
        for I in (3.75e3, 20e3):
            Ej = 0.5 * Lp * I**2
            bus[f"{tag}_{I/1e3:g}kA"] = dict(J_per_m=Ej, km_for_40MJ=E_USE / 0.75 / Ej / 1e3, ride_through_ms_per_km_at_3MW=Ej * 1e3 * 0.75 / 3e6 * 1e3)
    out["dc_bus"] = bus
    for kk, v in bus.items():
        print(f"bus {kk:16s} {v['J_per_m']:8.2f} J/m  -> {v['km_for_40MJ']:9.0f} km for 40 MJ; {v['ride_through_ms_per_km_at_3MW']:.3f} ms/km at 3 MW")


    # ------------------------------------------------------------------ (c) large low-field tension loop in orbit
    def loop_design(Rl, mat="Zylon"):
        """single bundle of NI at major radius Rl, bundle radius a; B = mu0 NI / (2 pi a) at the bundle surface (Ic taken there)."""
        def bundle(NI):
            B = 1.0
            for _ in range(40):                                     # fixed point: tapes at Ic(B) <-> area <-> B
                It = 0.7 * M.ic_tape(B)
                aa = math.sqrt((NI / It * TAPE_A + V_CU_PER_J * W / (2 * math.pi * Rl)) / M.FILL / math.pi)
                B = 0.5 * B + 0.5 * MU0 * NI / (2 * math.pi * aa)
            return aa, B, It

        def resid(lnNI):
            NI = math.exp(lnNI); aa, B, It = bundle(NI)
            return 0.5 * MU0 * Rl * (math.log(8 * Rl / aa) - 1.75) * NI**2 - W
        NI = math.exp(brentq(resid, math.log(1e4), math.log(1e9)))
        aa, B, It = bundle(NI); Lam = math.log(8 * Rl / aa) - 1.75
        T_int, C_int = W * (Lam + 1) / Lam, W / Lam                 # hoop tension; minimum compression = cross-section pinch
        rho, sig, usd = MAT[mat]; mT = X_CAL * rho * T_int / sig
        A_c = 4 * math.pi**2 * Rl * (aa + 0.05)                     # MLI + thin shield, 5 cm stand-off ASSUMED
        r = account(2 * math.pi * Rl * NI / It, A_c, mT, mT * usd)
        m_dip = NI * math.pi * Rl**2
        return dict(B_T=B, R_m=Rl, a_m=aa, NI_MA=NI / 1e6, Lambda=Lam, Q_T=T_int / W, C_over_W=C_int / W,
                    pinch_MPa=B * B / (2 * MU0) / 1e6, hoop_tension_kN=T_int / (2 * math.pi * Rl) / 1e3, A_cryo_m2=A_c,
                    m_dipole_Am2=m_dip, LEO_torque_kNm=m_dip * 30e-6 / 1e3, **r)


    loops = [loop_design(R) for R in (3, 10, 30, 100, 300, 1000)]
    out["orbital_loop"] = loops
    for d in loops:
        print(f"loop B={d['B_T']:.1f} T R={d['R_m']:.1f} m a={d['a_m']*100:.1f} cm NI={d['NI_MA']:.2f} MA Lam={d['Lambda']:.1f} "
              f"C/W={d['C_over_W']:.3f} mass={d['mass_t']:.2f} t ({d['kJ_per_kg']:.1f} kJ/kg) ${d['usd_per_kJ']:.0f}/kJ "
              f"cryostat {d['A_cryo_m2']:.0f} m2 Q20 {d['Q20_W']:.0f} W torque {d['LEO_torque_kNm']:.0f} kN m  parts {d['parts_t']}")

    # magpylib check of the loop inductance formula (flux through the disc inside the bundle)
    d = loops[3]; Rl, aa = d["R_m"], d["a_m"]
    loopobj = mp.current.Circle(current=1.0, diameter=2 * Rl)
    rr = np.linspace(0, Rl - aa, 4001)[:-1] + (Rl - aa) / 8000
    Bz = loopobj.getB(np.c_[rr, np.zeros_like(rr), np.zeros_like(rr)])[:, 2]
    L_ext = float(np.sum(Bz * 2 * math.pi * rr) * (Rl - aa) / 4000)
    L_an = MU0 * Rl * (math.log(8 * Rl / aa) - 2)
    Bsurf = mp.current.Circle(current=d["NI_MA"] * 1e6, diameter=2 * Rl).getB([Rl - 1.0001 * aa, 0, 0])[2]
    far = mp.current.Circle(current=d["NI_MA"] * 1e6, diameter=2 * Rl).getB([0, 0, 10 * Rl])[2]
    out["loop_magpylib_check"] = dict(L_ext_magpylib_uH=L_ext * 1e6, L_ext_analytic_uH=L_an * 1e6,
                                      B_surface_T=float(abs(Bsurf)), B_surface_target_T=d["B_T"],
                                      B_axis_10R_uT=float(far) * 1e6, B_axis_10R_dipole_uT=MU0 * d["m_dipole_Am2"] / (2 * math.pi * (10 * Rl) ** 3) * 1e6)
    print("loop magpylib:", out["loop_magpylib_check"])
    # counter-dipole fix: two coplanar loops with opposite current, centre spacing 3R, net dipole 0; energy kept ~ (1 - M/L)
    Rl = d["R_m"]; xs = np.linspace(-Rl, Rl, 801)
    yy = np.sqrt(np.maximum(Rl**2 - xs**2, 0))
    other = mp.current.Circle(current=1.0, diameter=2 * Rl, position=(3 * Rl, 0, 0))
    grid = [(x, y, 0) for x, ymax in zip(xs[::8], yy[::8]) for y in np.linspace(-ymax, ymax, 41) if ymax > 0]
    Bz2 = other.getB(np.array(grid))[:, 2]
    M12 = float(np.mean(Bz2) * math.pi * Rl**2)
    L_tot = 2 * W / (d["NI_MA"] * 1e6) ** 2
    out["loop_pair_mutual_fraction"] = abs(M12) / L_tot
    print(f"anti-parallel coplanar pair at 3R: |M|/L = {abs(M12)/L_tot:.4f} (energy penalty ~ that fraction), net dipole 0")


    # ------------------------------------------------------------------ (d) solenoid + composite overwrap
    def Lmut(r, z):
        k2 = 4 * r * r / (4 * r * r + z * z); kk = math.sqrt(k2)
        return MU0 * r * ((2 / kk - kk) * ellipk(k2) - 2 / kk * ellipe(k2))


    def L_sheet(Rs, ell, n=240):
        """inductance per (total turns)^2 of a thin current sheet: n filaments, Maxwell coaxial-loop mutuals."""
        z = (np.arange(n) + 0.5) * ell / n; pitch = ell / n; s = 0.0
        for i in range(n):
            for j in range(n):
                s += (MU0 * Rs * (math.log(8 * Rs / (pitch / 2)) - 1.75)) if i == j else Lmut(Rs, z[i] - z[j])
        return s / n**2


    def solenoid(B0, alpha, mat="CFRP_hoop", space=True):
        """alpha = length / diameter. B0 = central field. Sized to W; virial split by numeric dlnL/dln(dim)."""
        Rs = 1.0; ell = 2 * alpha * Rs; Lr = L_sheet(Rs, ell)
        eps = 0.02
        dR = (math.log(L_sheet(Rs * (1 + eps), ell)) - math.log(L_sheet(Rs * (1 - eps), ell))) / (2 * eps)
        dl = (math.log(L_sheet(Rs, ell * (1 + eps))) - math.log(L_sheet(Rs, ell * (1 - eps)))) / (2 * eps)
        NI_unit = B0 * math.sqrt(ell**2 + 4 * Rs**2) / MU0       # NI giving B0 at centre for Rs = 1
        # E scales as size^3 at fixed B0: W = 0.5 Lr s (NI_unit s)^2
        s = (W / (0.5 * Lr * NI_unit**2)) ** (1 / 3); Rs, ell, NI = s, ell * s, NI_unit * s
        coll = mp.Collection(*[mp.current.Circle(current=NI / 200, diameter=2 * Rs, position=(0, 0, zz))
                               for zz in (np.arange(200) + 0.5) * ell / 200 - ell / 2])
        zs = np.linspace(-ell / 2, ell / 2, 81); Bw = coll.getB(np.c_[0.98 * Rs * np.ones_like(zs), 0 * zs, zs])
        Bpk = float(np.max(np.linalg.norm(Bw, axis=1))); Bperp = float(np.max(np.abs(Bw[:, 0])))
        It = 0.7 * M.ic_tape(Bperp); tape_m = NI / It * 2 * math.pi * Rs
        T_int, C_int = W * dR, -W * dl                               # dR + dl = 1 (homogeneity) -> T - C = W
        mS, cS = struct(T_int, C_int, mat, "CFRP_comp", X_CAL)
        A_c = 2 * math.pi * (Rs + 0.2) * (ell + 0.4) + 2 * math.pi * (Rs + 0.2) ** 2
        r = account(tape_m, A_c, mS, cS, space=space)
        m_dip = NI * math.pi * Rs**2
        # 0.5 mT (ICNIRP 2009 static-field guidance for implanted devices) distance, dipole far field, axis and equator
        d_ax, d_eq = (MU0 * m_dip / (2 * math.pi * 5e-4)) ** (1 / 3), (MU0 * m_dip / (4 * math.pi * 5e-4)) ** (1 / 3)
        Bchk = float(np.linalg.norm(coll.getB([0, 0, d_ax])))
        return dict(B0_T=B0, alpha=alpha, R_m=Rs, len_m=ell, NI_MA=NI / 1e6, B_peak_T=Bpk, B_perp_T=Bperp, Q_T=dR, Q_C=-dl,
                    m_dipole_Am2=m_dip, r_0p5mT_axis_m=d_ax, r_0p5mT_equator_m=d_eq, B_at_r_axis_magpylib_mT=Bchk * 1e3,
                    LEO_torque_kNm=m_dip * 30e-6 / 1e3, **r)


    sols = [solenoid(B0, al) for B0 in (4, 8) for al in (0.5, 1.0, 2.0)]
    out["solenoid_CFRP"] = sols
    for d in sols:
        print(f"solenoid B0={d['B0_T']} a={d['alpha']} R={d['R_m']:.2f} m l={d['len_m']:.2f} Bpk={d['B_peak_T']:.1f} Bperp={d['B_perp_T']:.1f} "
              f"Q_T={d['Q_T']:.2f} Q_C={d['Q_C']:.2f} mass={d['mass_t']:.1f} t ({d['kJ_per_kg']:.2f} kJ/kg) ${d['usd_per_kJ']:.0f}/kJ "
              f"0.5mT axis {d['r_0p5mT_axis_m']:.0f} m (magpylib {d['B_at_r_axis_magpylib_mT']:.2f} mT) eq {d['r_0p5mT_equator_m']:.0f} m "
              f"torque {d['LEO_torque_kNm']:.0f} kN m parts {d['parts_t']}")
    # active shield (outer counter-solenoid, R2 = 1.6 R1, long-solenoid limit): net dipole 0, stored energy for the same inner B
    r2 = 1.6; B2 = 1 / r2**2
    out["shield_energy_fraction"] = (1 - B2) ** 2 + B2**2 * (r2**2 - 1)
    out["shield_extra_conductor_fraction"] = B2 * r2      # outer NI x circumference relative to inner
    print(f"active shield R2=1.6R1: energy kept {out['shield_energy_fraction']:.2f}x, extra tape {out['shield_extra_conductor_fraction']:.2f}x")
    (output_path(Path(evidence_dir("L10_topologies") / "screen.json").name)).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
