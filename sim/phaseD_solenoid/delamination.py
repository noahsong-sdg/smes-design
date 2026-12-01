"""Axisymmetric orthotropic thermo-elastic + Lorentz FE delamination mitigation study for REBCO coils.

Resolves SCOPE.md Gap #6 ("Transverse tension in REBCO: Code_Aster calculates approximately 40 MPa,
which is in the delamination range. A test or a better winding model must resolve this.").

Models the Phase B2 REBCO winding pack geometry (a = 0.2828 m, dr = 44.9 mm, dz = 89.8 mm, 20 mm
316LN steel box case on all four sides, 293 K -> 20 K cool-down + 8 T Lorentz body force) using
quadratic axisymmetric quadrilateral elements (ElementQuad2 in scikit-fem), verified against two
independent analytic benchmarks:
  1. Uniform isotropic thermal contraction (identically zero stress, < 1e-8 MPa).
  2. Two-ring bonded thermal shrink-fit exact Lame radial stress (< 1e-4 relative error).

Compares four engineering configurations:
  Baseline : Fully bonded 4-sided 316LN steel box case, epoxy-rich pack (eps_r = eps_z = -4.0e-3).
             Reproduces the Phase B2 Code_Aster triaxial cool-down tension (~40 MPa radial, ~47-50 MPa axial).
  Mitig. A : Low-CTE alumina/silica-filled epoxy sweep (eps_r = eps_z from -4.0e-3 to -2.8e-3) in
             the bonded 4-sided box case; identifies the contraction threshold for sigma_r < 10 MPa.
  Mitig. B : Bonded inner-only vs outer-only vs unbonded/slip-plane release liner (PTFE/Kapton
             slip layer on inner and axial case walls) so the pack is free to contract off the case.
  Mitig. C : Dry-wound / slip-plane pack with external 316LN steel or CFRP overband (t = 10-30 mm,
             winding hoop preload 0-200 MPa) under full 8 T Lorentz load.

Run:
  .venv/bin/python sim/phaseD_solenoid/delamination.py
Outputs:
  sim/phaseD_solenoid/delamination_results.json
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import numpy as np
from skfem import Basis, BilinearForm, ElementQuad2, ElementVector, LinearForm, MeshQuad, condense, solve
from skfem.helpers import grad

HERE = Path(__file__).parent

# Phase B2 baseline geometry and material properties (sim/phaseB2_aster/RESULTS.md)
A_MEAN = 0.2828
DR_PACK = 0.0449
DZ_PACK = 0.0898
R_IN = A_MEAN - DR_PACK / 2.0      # 0.26035 m
R_OUT = A_MEAN + DR_PACK / 2.0     # 0.30525 m
CASE_T = 0.020                     # 20 mm 316LN steel box case wall
J_PACK = 250e6                     # 250 A/mm^2
B_IN = 8.0                         # T at inner radius (Phase B2 nominal peak 8.0-8.56 T)
B_OUT = -0.8                       # T at outer radius (self-field reversal)

# Material properties (20 K; Phase B2 & Phase D conventions)
E_STEEL, NU_STEEL, EPS_STEEL = 205e9, 0.30, -2.9e-3
E_PACK_T, E_PACK_R, E_PACK_Z, G_PACK, NU_PACK = 110e9, 35e9, 35e9, 12e9, 0.30
EPS_PACK_T, EPS_PACK_R_BASE = -3.0e-3, -4.0e-3
# Filament-wound T800/epoxy CFRP overband (along-fibre hoop, transverse r/z; NIST/Cryocomp range)
E_CFRP_T, E_CFRP_R, G_CFRP, NU_CFRP = 150e9, 8e9, 5e9, 0.30
EPS_CFRP_T, EPS_CFRP_R = 0.0, -3.5e-3


def isotropic_D(E: float, nu: float) -> tuple[np.ndarray, float]:
    c = E / ((1.0 + nu) * (1.0 - 2.0 * nu))
    D = c * np.array([
        [1.0 - nu, nu, nu],
        [nu, 1.0 - nu, nu],
        [nu, nu, 1.0 - nu],
    ])
    return D, E / (2.0 * (1.0 + nu))


def orthotropic_D(Er: float, Et: float, Ez: float, nu_major: float) -> np.ndarray:
    """Symmetric 3x3 (r, theta, z) stiffness matrix following Phase B2 / Phase D conventions."""
    S = np.array([
        [1.0 / Er, -nu_major / Et, -nu_major / max(Er, Ez)],
        [-nu_major / Et, 1.0 / Et, -nu_major / Et],
        [-nu_major / max(Er, Ez), -nu_major / Et, 1.0 / Ez],
    ])
    return np.linalg.inv(S)


def lorentz_fr(r: np.ndarray) -> np.ndarray:
    """Linear B_z(r) profile across the REBCO winding pack: B_in = 8 T to B_out = -0.8 T."""
    frac = (r - R_IN) / (R_OUT - R_IN)
    Bz = B_IN + (B_OUT - B_IN) * frac
    return J_PACK * Bz


def _solve_axisym_grid(
    r_nodes: np.ndarray,
    z_nodes: np.ndarray,
    prop_fn: Callable[[np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]],
    plane_stress: bool = False,
    fix_top_z: bool = False,
    p_outer_fn: Callable[[np.ndarray], np.ndarray] | None = None,
) -> dict:
    """Solve 2D axisymmetric thermo-elastic + body-force problem on a tensor-product Quad2 mesh.

    prop_fn(rc, zc) returns per-element arrays (D_el[n_el,3,3], G_el[n_el], eps0_el[n_el,3], fr_flag[n_el], tag[n_el])
    evaluated at element centroids (rc, zc).
    """
    mesh = MeshQuad.init_tensor(r_nodes, z_nodes)
    basis = Basis(mesh, ElementVector(ElementQuad2()), intorder=5)

    p = mesh.p
    t = mesh.t
    rc = p[0, t].mean(axis=0)
    zc = p[1, t].mean(axis=0)
    D_el, G_el, eps0_el, has_lorentz, tags = prop_fn(rc, zc)

    if plane_stress:
        # Condense out sigma_z = 0 for plane-stress analytic verification
        D_ps = np.zeros_like(D_el)
        for k in range(len(rc)):
            D3 = D_el[k]
            D2 = D3[:2, :2] - np.outer(D3[:2, 2], D3[2, :2]) / D3[2, 2]
            D_ps[k, :2, :2] = D2
        D_use = D_ps
    else:
        D_use = D_el

    n_el = mesh.nelements
    n_qp = basis.dx.shape[1]
    D_qp = np.broadcast_to(D_use[:, None, :, :], (n_el, n_qp, 3, 3))
    G_qp = np.broadcast_to(G_el[:, None], (n_el, n_qp))
    eps0_qp = np.broadcast_to(eps0_el[:, None, :], (n_el, n_qp, 3))
    lor_qp = np.broadcast_to(has_lorentz[:, None], (n_el, n_qp))

    r_qp, z_qp = basis.global_coordinates().value
    fr_qp = np.where(lor_qp, lorentz_fr(r_qp), 0.0)

    def strain(u, w):
        g = grad(u)
        return (g[0, 0], u[0] / w.x[0], g[1, 1], g[0, 1] + g[1, 0])

    @BilinearForm
    def a_form(u, v, w):
        eu = strain(u, w)
        ev = strain(v, w)
        val = 0.0
        for i in range(3):
            for j in range(3):
                val = val + w.D[:, :, i, j] * eu[j] * ev[i]
        val = val + w.G * eu[3] * ev[3]
        return val * w.x[0]

    @LinearForm
    def l_form(v, w):
        ev = strain(v, w)
        th = 0.0
        for i in range(3):
            for j in range(3):
                th = th + w.D[:, :, i, j] * w.eps0[:, :, j] * ev[i]
        return (th + w.fr * v[0]) * w.x[0]

    K = a_form.assemble(basis, D=D_qp, G=G_qp)
    f = l_form.assemble(basis, D=D_qp, eps0=eps0_qp, fr=fr_qp)

    # Optional external compressive radial pressure p_o on outer boundary r = r_nodes[-1]
    if p_outer_fn is not None:
        r_max = float(r_nodes[-1])
        f_out = mesh.facets_satisfying(lambda x: np.isclose(x[0], r_max))
        fb = basis.boundary(facets=f_out)

        @LinearForm
        def p_form(v, w):
            return -w.p_o * v[0] * w.x[0]

        rf_qp, zf_qp = fb.global_coordinates().value
        f = f + p_form.assemble(fb, p_o=p_outer_fn(zf_qp))

    # Symmetry at z = 0: u_z = 0
    fix = basis.get_dofs(lambda x: np.isclose(x[1], 0.0)).all("u^2")
    if fix_top_z:
        z_max = float(z_nodes[-1])
        fix = np.union1d(fix, basis.get_dofs(lambda x: np.isclose(x[1], z_max)).all("u^2"))

    u = solve(*condense(K, f, D=fix))

    uh = basis.interpolate(u)
    w_eval = type("W", (), dict(x=basis.global_coordinates().value))
    e_tot = np.array(strain(uh, w_eval))  # (4, n_el, n_qp)
    e_el = np.transpose(e_tot[:3], (1, 2, 0)) - eps0_qp
    sig = np.einsum("eqij,eqj->eqi", D_use[:, None, :, :], e_el)  # (n_el, n_qp, 3)

    out = {}
    for tag_name in sorted(set(tags)):
        idx = np.array([k for k, tg in enumerate(tags) if tg == tag_name], dtype=int)
        sr = sig[idx, :, 0] / 1e6
        st = sig[idx, :, 1] / 1e6
        sz = sig[idx, :, 2] / 1e6
        r_sub = r_qp[idx, :]
        z_sub = z_qp[idx, :]
        w_sub = basis.dx[idx, :] * r_sub  # axisymmetric volume weight
        i_max = int(np.argmax(sr))
        sr_flat = sr.ravel()
        w_flat = w_sub.ravel()
        frac_gt10 = float(w_flat[sr_flat > 10.0].sum() / w_flat.sum())
        out[tag_name] = dict(
            sr_max_MPa=float(sr.max()),
            sr_max_r_m=float(r_sub.ravel()[i_max]),
            sr_max_z_m=float(z_sub.ravel()[i_max]),
            sr_p99_MPa=float(np.percentile(sr_flat, 99)),
            sr_min_MPa=float(sr.min()),
            sr_frac_gt10MPa=frac_gt10,
            st_max_MPa=float(st.max()),
            st_p99_MPa=float(np.percentile(st.ravel(), 99)),
            st_min_MPa=float(st.min()),
            sz_max_MPa=float(sz.max()),
            sz_min_MPa=float(sz.min()),
        )
    return out


def solve_multilayer(
    layers: list[dict],
    height: float = DZ_PACK,
    nz: int = 8,
    plane_stress: bool = False,
    p_outer_Pa: float = 0.0,
) -> dict:
    """Concentric cylindrical layers without axial end-plates."""
    r_parts = []
    for i, lay in enumerate(layers):
        seg = np.linspace(lay["r0"], lay["r1"], lay["nr"] + 1)
        r_parts.append(seg if i == 0 else seg[1:])
    r_nodes = np.concatenate(r_parts)
    z_nodes = np.linspace(0.0, height / 2.0, nz + 1)

    def prop_fn(rc, zc):
        n_el = len(rc)
        D_el = np.zeros((n_el, 3, 3))
        G_el = np.zeros(n_el)
        eps0_el = np.zeros((n_el, 3))
        lor = np.zeros(n_el, dtype=bool)
        tags = []
        for k, r in enumerate(rc):
            for lay in layers:
                if lay["r0"] - 1e-12 <= r <= lay["r1"] + 1e-12:
                    D_el[k] = lay["D"]
                    G_el[k] = lay["G"]
                    eps0_el[k] = lay["eps0"]
                    lor[k] = bool(lay.get("lorentz", False))
                    tags.append(lay["name"])
                    break
        return D_el, G_el, eps0_el, lor, tags

    p_fn = (lambda z: np.full_like(z, p_outer_Pa)) if p_outer_Pa != 0.0 else None
    return _solve_axisym_grid(r_nodes, z_nodes, prop_fn, plane_stress=plane_stress, p_outer_fn=p_fn)


def solve_box_case(
    eps_r: float = EPS_PACK_R_BASE,
    eps_z: float | None = None,
    eps_t: float = EPS_PACK_T,
    cool: bool = True,
    lorentz: bool = False,
    include_inner_wall: bool = True,
    include_outer_wall: bool = True,
    include_axial_wall: bool = True,
    nr_pack: int = 12,
    nz_pack: int = 12,
) -> dict:
    """Phase B2 4-sided 20 mm 316LN steel coil case around the REBCO winding pack (half-height z >= 0)."""
    if eps_z is None:
        eps_z = eps_r
    D_st, G_st = isotropic_D(E_STEEL, NU_STEEL)
    D_pk = orthotropic_D(E_PACK_R, E_PACK_T, E_PACK_Z, NU_PACK)
    e_st = np.array([EPS_STEEL, EPS_STEEL, EPS_STEEL]) if cool else np.zeros(3)
    e_pk = np.array([eps_r, eps_t, eps_z]) if cool else np.zeros(3)

    r_segs = []
    if include_inner_wall:
        r_segs.append(np.linspace(R_IN - CASE_T, R_IN, 5))
    r_segs.append(np.linspace(R_IN, R_OUT, nr_pack + 1))
    if include_outer_wall:
        r_segs.append(np.linspace(R_OUT, R_OUT + CASE_T, 5))
    r_nodes = np.concatenate([s if i == 0 else s[1:] for i, s in enumerate(r_segs)])

    z_segs = [np.linspace(0.0, DZ_PACK / 2.0, nz_pack + 1)]
    if include_axial_wall:
        z_segs.append(np.linspace(DZ_PACK / 2.0, DZ_PACK / 2.0 + CASE_T, 5))
    z_nodes = np.concatenate([s if i == 0 else s[1:] for i, s in enumerate(z_segs)])

    def prop_fn(rc, zc):
        n_el = len(rc)
        D_el = np.zeros((n_el, 3, 3))
        G_el = np.zeros(n_el)
        eps0_el = np.zeros((n_el, 3))
        lor = np.zeros(n_el, dtype=bool)
        tags = []
        for k in range(n_el):
            in_pack = (R_IN <= rc[k] <= R_OUT) and (zc[k] <= DZ_PACK / 2.0)
            if in_pack:
                D_el[k] = D_pk
                G_el[k] = G_PACK
                eps0_el[k] = e_pk
                lor[k] = lorentz
                tags.append("pack")
            else:
                D_el[k] = D_st
                G_el[k] = G_st
                eps0_el[k] = e_st
                lor[k] = False
                tags.append("case")
        return D_el, G_el, eps0_el, lor, tags

    return _solve_axisym_grid(r_nodes, z_nodes, prop_fn)


def analytic_two_ring_shrink_fit(
    a: float, b: float, c: float,
    E1: float, nu1: float, eps1: float,
    E2: float, nu2: float, eps2: float,
    r: float | None = None,
) -> float:
    """Exact plane-stress Lame radial stress sigma_r(r) in bonded inner ring [a,b] with outer ring [b,c]."""
    k1 = ((b**2 + a**2) / (b**2 - a**2) - nu1) / E1
    k2 = ((c**2 + b**2) / (c**2 - b**2) + nu2) / E2
    sig_b = (eps2 - eps1) / (k1 + k2)
    if r is None:
        return sig_b
    return sig_b * (b**2 / (b**2 - a**2)) * (1.0 - a**2 / r**2)


def verify_solver() -> dict:
    """Two independent analytic verification checks before running engineering studies."""
    D1, G1 = isotropic_D(E_STEEL, NU_STEEL)
    D2, G2 = isotropic_D(100e9, 0.30)

    # Check 1: uniform isotropic thermal contraction -> identically zero stress
    s_free = solve_multilayer(
        [dict(name="ring", r0=0.2, r1=0.3, nr=8, D=D1, G=G1, eps0=[-3e-3, -3e-3, -3e-3])],
        height=0.08, nz=4,
    )
    free_max = max(abs(s_free["ring"]["sr_max_MPa"]), abs(s_free["ring"]["st_max_MPa"]), abs(s_free["ring"]["sz_max_MPa"]))

    # Check 2: 2-layer bonded plane-stress thermal mismatch vs exact Lame solution at Gauss point r
    a, b, c = 0.25, 0.30, 0.34
    s_pair = solve_multilayer(
        [
            dict(name="inner", r0=a, r1=b, nr=24, D=D2, G=G2, eps0=[-4.0e-3, -4.0e-3, -4.0e-3]),
            dict(name="outer", r0=b, r1=c, nr=20, D=D1, G=G1, eps0=[-2.9e-3, -2.9e-3, -2.9e-3]),
        ],
        height=0.04, nz=2, plane_stress=True,
    )
    r_sample = s_pair["inner"]["sr_max_r_m"]
    sig_exact_MPa = analytic_two_ring_shrink_fit(a, b, c, 100e9, 0.30, -4.0e-3, E_STEEL, NU_STEEL, -2.9e-3, r=r_sample) / 1e6
    rel_err = abs(s_pair["inner"]["sr_max_MPa"] - sig_exact_MPa) / abs(sig_exact_MPa)
    return dict(
        free_contraction_max_stress_MPa=free_max,
        two_ring_r_sample_m=r_sample,
        two_ring_exact_MPa=sig_exact_MPa,
        two_ring_fe_MPa=s_pair["inner"]["sr_max_MPa"],
        two_ring_rel_err=rel_err,
        passed=bool(free_max < 1e-8 and rel_err < 1e-4),
    )


def run_study(write_json: bool = True) -> dict:
    ver = verify_solver()
    if not ver["passed"]:
        raise RuntimeError(f"Verification failed: {ver}")

    # 1. Phase B2 baseline: 4-sided 20 mm bonded 316LN box case
    base_cool = solve_box_case(eps_r=EPS_PACK_R_BASE, cool=True, lorentz=False)
    base_lorentz = solve_box_case(eps_r=EPS_PACK_R_BASE, cool=False, lorentz=True)
    base_comb = solve_box_case(eps_r=EPS_PACK_R_BASE, cool=True, lorentz=True)

    # 2. Mitigation A: low-CTE filled epoxy sweep inside the 4-sided bonded box case
    cte_sweep = []
    for eps_r_milli in (-4.0, -3.7, -3.4, -3.2, -3.1, -3.0, -2.9, -2.8):
        eps_r = eps_r_milli * 1e-3
        res_cool = solve_box_case(eps_r=eps_r, cool=True, lorentz=False)
        res_comb = solve_box_case(eps_r=eps_r, cool=True, lorentz=True)
        cte_sweep.append(dict(
            eps_r_milli=eps_r_milli,
            cool_sr_max_MPa=res_cool["pack"]["sr_max_MPa"],
            cool_sr_p99_MPa=res_cool["pack"]["sr_p99_MPa"],
            cool_sz_max_MPa=res_cool["pack"]["sz_max_MPa"],
            comb_sr_max_MPa=res_comb["pack"]["sr_max_MPa"],
            comb_sr_p99_MPa=res_comb["pack"]["sr_p99_MPa"],
            comb_sr_frac_gt10MPa=res_comb["pack"]["sr_frac_gt10MPa"],
            comb_st_max_MPa=res_comb["pack"]["st_max_MPa"],
        ))

    # 3. Mitigation B: interface release ablation (which case walls cause the delamination?)
    #    - 4-sided bonded (baseline)
    #    - Axial slip only (inner + outer walls bonded, top/bottom PTFE slip)
    #    - Inner + axial slip (outer wall bonded only — still pulls pack outward on cool-down!)
    #    - Full release / dry-wound (pack free from case on cool-down; reacts Lorentz outward against outer band)
    ablations = {
        "bonded_4sided_cool": base_cool["pack"],
        "bonded_4sided_comb": base_comb["pack"],
        "axial_slip_only_comb": solve_box_case(
            eps_r=EPS_PACK_R_BASE, cool=True, lorentz=True,
            include_inner_wall=True, include_outer_wall=True, include_axial_wall=False,
        )["pack"],
        "outer_bonded_only_comb": solve_box_case(
            eps_r=EPS_PACK_R_BASE, cool=True, lorentz=True,
            include_inner_wall=False, include_outer_wall=True, include_axial_wall=False,
        )["pack"],
    }

    D_st, G_st = isotropic_D(E_STEEL, NU_STEEL)
    D_pk = orthotropic_D(E_PACK_R, E_PACK_T, E_PACK_Z, NU_PACK)
    D_cf = orthotropic_D(E_CFRP_R, E_CFRP_T, E_CFRP_R, NU_CFRP)

    # Unbonded / dry-wound pack under 8 T Lorentz (no case bond -> cool-down stress is 0)
    dry_noband = solve_multilayer(
        [dict(name="pack", r0=R_IN, r1=R_OUT, nr=16, D=D_pk, G=G_PACK, eps0=[0.0, 0.0, 0.0], lorentz=True)],
        nz=10,
    )
    ablations["dry_slip_noband_lorentz"] = dry_noband["pack"]

    # 4. Mitigation C: Dry-wound / slip-plane pack + external overband (316LN steel vs CFRP) + hoop preload
    #    Note: for an unbonded overband, contact closes under Lorentz load (and immediately at cool-down if
    #    band shrinks at least as fast as pack hoop or carries room-temp winding preload sigma_pre).
    #    A thin band of thickness t_b with winding hoop preload sigma_pre applies external pressure
    #    p_pre = sigma_pre * t_b / R_OUT to the pack outer diameter.
    overband_sweep = []
    for band_mat in ("steel", "cfrp"):
        D_b, G_b = (D_st, G_st) if band_mat == "steel" else (D_cf, G_CFRP)
        for t_mm in (10.0, 20.0, 30.0):
            t_b = t_mm * 1e-3
            for sigma_pre_MPa in (0.0, 50.0, 100.0, 150.0, 200.0):
                p_pre_Pa = (sigma_pre_MPa * 1e6) * (t_b / R_OUT)
                res = solve_multilayer(
                    [
                        dict(name="pack", r0=R_IN, r1=R_OUT, nr=16, D=D_pk, G=G_PACK, eps0=[0.0, 0.0, 0.0], lorentz=True),
                        dict(name="band", r0=R_OUT, r1=R_OUT + t_b, nr=8, D=D_b, G=G_b, eps0=[0.0, 0.0, 0.0], lorentz=False),
                    ],
                    nz=10,
                    p_outer_Pa=p_pre_Pa,
                )
                # Total band hoop stress = winding preload + Lorentz-induced delta
                band_hoop_total = sigma_pre_MPa + res["band"]["st_max_MPa"]
                overband_sweep.append(dict(
                    band=band_mat,
                    t_mm=t_mm,
                    sigma_pre_MPa=sigma_pre_MPa,
                    p_pre_MPa=round(p_pre_Pa / 1e6, 2),
                    pack_sr_max_MPa=round(res["pack"]["sr_max_MPa"], 3),
                    pack_sr_min_MPa=round(res["pack"]["sr_min_MPa"], 2),
                    pack_st_max_MPa=round(res["pack"]["st_max_MPa"], 1),
                    band_st_total_MPa=round(band_hoop_total, 1),
                ))

    out = dict(
        verification=ver,
        baseline_bonded_4sided=dict(
            cool=base_cool["pack"],
            lorentz=base_lorentz["pack"],
            comb=base_comb["pack"],
            code_aster_phaseB2_ref=dict(cool_sr_max_MPa=40.0, cool_sz_max_MPa=50.0, comb_sr_max_MPa=39.0, comb_sz_max_MPa=47.0),
        ),
        cte_filler_sweep=cte_sweep,
        interface_ablation=ablations,
        overband_preload_sweep=overband_sweep,
    )
    if write_json:
        (HERE / "delamination_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    r = run_study()
    print("Verification:", r["verification"])
    b = r["baseline_bonded_4sided"]
    print(f"Bonded 4-sided cool    : sr_max={b['cool']['sr_max_MPa']:.2f} MPa (p99={b['cool']['sr_p99_MPa']:.2f}, >10MPa={100*b['cool']['sr_frac_gt10MPa']:.1f}%), sz_max={b['cool']['sz_max_MPa']:.2f} MPa  [Code_Aster: 40 / 50 MPa]")
    print(f"Bonded 4-sided lorentz : sr_max={b['lorentz']['sr_max_MPa']:.2f} MPa, st_max={b['lorentz']['st_max_MPa']:.2f} MPa")
    print(f"Bonded 4-sided comb    : sr_max={b['comb']['sr_max_MPa']:.2f} MPa (p99={b['comb']['sr_p99_MPa']:.2f}, >10MPa={100*b['comb']['sr_frac_gt10MPa']:.1f}%), sz_max={b['comb']['sz_max_MPa']:.2f} MPa  [Code_Aster: 39 / 47 MPa]")
    print("\nMitigation A — Low-CTE filler sweep (bonded 4-sided box):")
    for row in r["cte_filler_sweep"]:
        print(f"  eps_r={row['eps_r_milli']:+.1f}e-3 -> cool sr_max={row['cool_sr_max_MPa']:5.2f} MPa, comb sr_max={row['comb_sr_max_MPa']:5.2f} MPa (p99={row['comb_sr_p99_MPa']:5.2f}, >10MPa={100*row['comb_sr_frac_gt10MPa']:4.1f}%)")
    print("\nMitigation B — Interface release ablation:")
    for k, v in r["interface_ablation"].items():
        print(f"  {k:26s}: sr_max={v['sr_max_MPa']:+6.2f} MPa, sr_min={v['sr_min_MPa']:+6.2f} MPa, st_max={v['st_max_MPa']:6.1f} MPa, sz_max={v['sz_max_MPa']:+6.2f} MPa")
    print("\nMitigation C — Dry/slip + 20 mm overband + hoop preload:")
    for row in r["overband_preload_sweep"]:
        if row["t_mm"] == 20.0:
            print(" ", row)
