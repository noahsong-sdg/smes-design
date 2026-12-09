"""B7 ring post-processing: case stress vs the fit, base-metal fatigue on local FE stress (L01 rule) -> implied Kf,
bolt (plug) forces -> seam leak and bolt SF (L01 rule), slip per cycle at the seam and at the wedged leg."""
from pathlib import Path

def bolt_components(data, far, bolt_xz, seam_y, major_radius, step):
    """Sum selected-run upper-plug reactions in the local bolt frame."""
    import numpy as np
    from scipy.spatial import cKDTree
    x = data["xyz"]
    upb = data["m_PLUGU"].astype(bool) & far & (np.abs(x[:, 1] - seam_y) < 1e-6)
    lab = cKDTree(bolt_xz).query(x[upb][:, [0, 2]])[1]
    force = np.zeros((len(bolt_xz), 3))
    np.add.at(force, lab, data[f"rn_{step}"][upb])
    bps = np.arctan2(bolt_xz[:, 1], bolt_xz[:, 0] - major_radius)
    et = np.stack([-np.sin(bps), np.cos(bps)], 1)
    er = np.stack([np.cos(bps), np.sin(bps)], 1)
    return {"axial_y": force[:, 1], "shear_hoop": (force[:, [0, 2]] * et).sum(1),
            "shear_rho": (force[:, [0, 2]] * er).sum(1)}


def evaluate(d, geometry, springs, tag="mu0"):
    import json, math, sys
    import numpy as np
    from scipy.spatial import cKDTree
    D, DB, NOSE_HALF_DEG, R, RF, RHO_BI, RHO_BO, Y_SEAM, a, bolt_psi, ct, pa, pr, r_bo = (geometry[k] for k in ('D', 'DB', 'NOSE_HALF_DEG', 'R', 'RF', 'RHO_BI', 'RHO_BO', 'Y_SEAM', 'a', 'bolt_psi', 'ct', 'pa', 'pr', 'r_bo'))
    TOP = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(TOP / "integrated")); sys.path.insert(0, str(TOP / "integrated/levers/L01_weldfree"))
    import weldfree as WF
    TAG = tag
    x = d["xyz"]
    SP = springs; far = np.ones(len(x), bool)
    for p in SP.values(): far &= np.linalg.norm(x - np.array(p), axis=1) > 0.015
    N_CYC, S_MIN = 5e7, 0.5
    SE, UTS = WF.base_allow_amp(N_CYC, False), WF.UTS_RT
    PRED = D["fit_prediction"]
    def T(s):
        S = np.zeros((len(s), 3, 3))
        for k, (i, j) in enumerate([(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]): S[:, i, j] = S[:, j, i] = s[:, k]
        return S
    def vm(S):
        dv = S - np.trace(S, axis1=1, axis2=2)[:, None, None] / 3 * np.eye(3); return np.sqrt(1.5 * np.einsum("nij,nij->n", dv, dv))
    rho = np.hypot(x[:, 0] - R, x[:, 2]); psi = np.degrees(np.arctan2(x[:, 2], x[:, 0] - R)); y = x[:, 1]
    # zones (cross-section coordinates rho, y)
    fil_c = [(a - pr / 2 + RF, -pa / 2 + RF), (a + pr / 2 - RF, -pa / 2 + RF)]
    dfil = np.min([np.hypot(rho - rc, y - yc) - RF for rc, yc in fil_c], axis=0)
    in_fil = (np.abs(dfil) < 0.006) & (y < -pa / 2 + RF + 1e-4) & (np.abs(rho - a) > pr / 2 - RF - 1e-4)
    bolt_xz = [(R + r * math.cos(math.radians(0) + p), r * math.sin(p)) for r in (RHO_BI, RHO_BO) for p in bolt_psi(r)]
    bolt_xz = np.array([(R + r * math.cos(p), r * math.sin(p)) for r in (RHO_BI, RHO_BO) for p in bolt_psi(r)])
    dbolt = cKDTree(bolt_xz).query(x[:, [0, 2]])[0]
    near_bolt = (dbolt < 1.5 * DB) & (y > Y_SEAM - 2.5 * DB)
    zn = (a + pr / 2 + ct) * math.sin(math.radians(NOSE_HALF_DEG))
    nose_end = (np.abs(x[:, 2] - zn) < 0.015) & (x[:, 0] < R)
    seam_edge = (np.abs(y - Y_SEAM) < 0.01) & ~near_bolt
    m = lambda g: d["m_" + g].astype(bool) & far
    CASE = ["CHAN", "COVER", "PLUGU", "PLUGL"]; STRUCT = CASE + ["NOSE", "BUCK"]
    out = {"tag": TAG, "design": {k: D[k] for k in ("R_m", "a_m", "n", "pr_m", "pa_m", "t_case_m", "fillet_m", "bolt_d_m")}, "prediction": PRED}
    # ---------- 1. stress at I0 (t=3)
    def stats(v): return {"max": float(v.max() / 1e6), "p99": float(np.percentile(v, 99) / 1e6)} if len(v) else None
    vmI0 = {}
    for g in STRUCT + ["B0", "B1"]:
        vmI0[g] = stats(d[f"vm_{g}_3"][m(g)])
    # whole case (channel + cover + plugs): node-level union, take max over parts for shared nodes
    def union(fn, groups):
        v = np.full(len(x), -np.inf); mk = np.zeros(len(x), bool)
        for g in groups:
            mm = m(g); v[mm] = np.maximum(v[mm], fn(g)[mm]); mk |= mm
        return v, mk
    vcase, mcase = union(lambda g: d[f"vm_{g}_3"], CASE)
    vmI0["CASE_all"] = stats(vcase[mcase]); vmI0["CASE_excl_bolts_noseend"] = stats(vcase[mcase & ~near_bolt & ~nose_end])
    out["vm_I0_MPa"] = vmI0
    p99 = vmI0["CASE_all"]["p99"]
    out["fit_check"] = {"fe_case_p99_MPa": p99, "fit_bare_MPa": PRED["case_sigma_bare_fit_MPa"], "fe_over_fit_bare": p99 / PRED["case_sigma_bare_fit_MPa"],
                        "fit_with_margin_MPa": PRED["case_sigma_with_margin_MPa"], "fe_over_fit_margin": p99 / PRED["case_sigma_with_margin_MPa"]}
    # ---------- 2. base-metal fatigue on local stress (L01 Goodman rule, RT ANL curve, no cryo credit), I0 (t=3) <-> 0.5 I0 (t=4)
    fat = {}; worst = {}
    for g in STRUCT:
        mm = m(g); S3, S4 = T(d[f"s_{g}_3"][mm]), T(d[f"s_{g}_4"][mm])
        sa = vm((S3 - S4) / 2); smv = vm((S3 + S4) / 2) * np.sign(np.trace(S3 + S4, axis1=1, axis2=2))
        sf = 1.0 / (sa / 1e6 / SE + np.clip(smv, 0, None) / 1e6 / UTS)
        idx = np.where(mm)[0]
        for zname, z in (("all", np.ones(len(x), bool)), ("fillet", in_fil), ("bolt_holes", near_bolt), ("nose_end_corner", nose_end),
                         ("seam_edge", seam_edge), ("rest", ~in_fil & ~near_bolt & ~nose_end & ~seam_edge)):
            zz = z[idx]
            if not zz.any(): continue
            i = int(np.argmin(np.where(zz, sf, np.inf)))
            fat.setdefault(g, {})[zname] = {"SF_min": float(sf[i]), "sigma_a_MPa": float(sa[i] / 1e6), "sigma_m_MPa": float(smv[i] / 1e6),
                                            "vm_I0_MPa": float(d[f"vm_{g}_3"][idx[i]] / 1e6), "xyz": x[idx[i]].round(3).tolist(), "psi_deg": float(psi[idx[i]]),
                                            "SF_p01": float(np.percentile(sf[zz], 1))}
    out["base_fatigue_local"] = fat
    sf_nom = WF.base_sf(p99, S_MIN, N_CYC, False, kf=1.0)       # model rule on the FE p99, no notch
    def implied_kf(sf_local): return sf_nom / sf_local
    out["kf"] = {"model_rule_SF_on_FE_p99_kf1": sf_nom,
                 "model_rule_SF_on_FE_p99_kf1.5": WF.base_sf(p99, S_MIN, N_CYC, False, kf=1.5),
                 "model_SF_design_basis(fit x1.15, Kf1.5)": PRED["base_sf_model_with_margin"],
                 **{f"implied_Kf_{g}_{z}": implied_kf(v["SF_min"]) for g in ("CHAN", "COVER", "NOSE", "BUCK") for z, v in fat.get(g, {}).items()}}
    # ---------- 3. bolts: tie reactions summed over each upper-plug disk
    bps = np.arctan2(bolt_xz[:, 1], bolt_xz[:, 0] - R)
    c3 = bolt_components(d, far, bolt_xz, Y_SEAM, R, 3)
    c4 = bolt_components(d, far, bolt_xz, Y_SEAM, R, 4)
    As = 0.78 * math.pi / 4 * DB**2; preload = 0.7 * WF.BOLT_RP02 * 1e6 * As
    dFax = np.abs(c3["axial_y"] - c4["axial_y"])
    sh3 = np.hypot(c3["shear_hoop"], c3["shear_rho"]); dsh = np.hypot(c3["shear_hoop"] - c4["shear_hoop"], c3["shear_rho"] - c4["shear_rho"])
    case_xs = (pr + 2 * ct) * (pa + 2 * ct) - pr * pa
    n_b_coil = 2 * math.pi * a / (5 * DB) * 2
    sig_design = PRED["case_sigma_with_margin_MPa"] * 1e6
    L01_peak_dF = 2 * WF.PHI_N * 0 + 2 * 0.10 * sig_design * case_xs * (1 - S_MIN**2) / n_b_coil      # L01 external range per bolt incl x2 peaking
    dsb = WF.PHI_N * dFax.max() / As / 1e6
    out["bolts"] = {"n_modelled": int(len(bolt_xz)), "d_mm": DB * 1e3, "preload_kN(0.7Rp02)": preload / 1e3,
                    "axial_I0_kN": {"max_tension": float(c3["axial_y"].max() / 1e3), "min": float(c3["axial_y"].min() / 1e3)},
                    "axial_range_kN": {"max": float(dFax.max() / 1e3), "mean": float(dFax.mean() / 1e3), "at_psi_deg": float(np.degrees(bps[np.argmax(dFax)]))},
                    "shear_I0_kN_max": float(sh3.max() / 1e3), "shear_range_kN_max": float(dsh.max() / 1e3),
                    "friction_capacity_kN(mu0.2,preload)": 0.2 * preload / 1e3,
                    "L01_assumed_external_range_per_bolt_kN": L01_peak_dF / 1e3,
                    "implied_leak_fraction(L01 basis, x2 peaking)": float(0.10 * dFax.max() / L01_peak_dF),
                    "bolt_stress_range_MPa(PHI_N 0.25)": dsb, "bolt_allow_range_MPa": WF.bolt_allow_range(N_CYC, DB),
                    "bolt_SF_FE": WF.bolt_allow_range(N_CYC, DB) / max(dsb, 1e-9), "bolt_SF_model": PRED["bolt_sf_model"],
                    "per_bolt": [{"rho": float(np.hypot(*(bolt_xz[i] - [R, 0]))), "psi_deg": float(np.degrees(bps[i])), "Fy_I0_kN": float(c3["axial_y"][i] / 1e3),
                                  "dFy_kN": float(dFax[i] / 1e3), "shear_I0_kN": float(sh3[i] / 1e3), "dshear_kN": float(dsh[i] / 1e3)} for i in range(len(bolt_xz))]}
    # ---------- 4. slip per cycle (t=3 vs t=4) and opening
    def pair_slip(sl, ma, normal):
        _, j = cKDTree(x[ma]).query(x[sl]); mj = ma[j]
        rel = lambda t: d[f"u_{t}"][sl] - d[f"u_{t}"][mj]
        du = rel(3) - rel(4); dn = (du * normal).sum(1); dt = du - dn[:, None] * normal
        s = np.linalg.norm(dt, axis=1)
        return {"slip_range_max_um": float(s.max() * 1e6), "slip_range_p95_um": float(np.percentile(s, 95) * 1e6),
                "at_psi_deg": float(psi[sl][np.argmax(s)]), "opening_I0_max_um": float((rel(3) * normal).sum(1).max() * 1e6),
                "closing_I0_max_um": float(-(rel(3) * normal).sum(1).min() * 1e6)}
    ey = np.tile([0, 1., 0], (1, 1))
    seam_c = np.where(m("COVER") & (np.abs(y - Y_SEAM) < 1e-6) & (np.abs(rho - a) > pr / 2 + 1e-6) & (dbolt > DB / 2 + 1e-4))[0]
    seam_f = np.where(m("CHAN") & (np.abs(y - Y_SEAM) < 1e-6) & (np.abs(rho - a) > pr / 2 - 1e-6))[0]
    out_ = {"seam_cover_vs_flange": pair_slip(seam_c, seam_f, np.tile([0, 1., 0], (len(seam_c), 1)))}
    rc = np.hypot(x[:, 0], x[:, 1])
    nc = np.where(m("NOSE") & (np.abs(rc - r_bo) < 1e-6))[0]; bc_ = np.where(m("BUCK") & (np.abs(rc - r_bo) < 1e-6))[0]
    nrm = np.stack([x[nc, 0] / rc[nc], x[nc, 1] / rc[nc], 0 * nc], 1)
    out_["wedged_leg_nose_vs_bucking"] = pair_slip(nc, bc_, nrm)
    pc = np.where(m("B1") & (np.abs(y - Y_SEAM) < 1e-6))[0]; cvm = np.where(m("COVER") & (np.abs(y - Y_SEAM) < 1e-6))[0]
    # B1 lies at y < Y_SEAM below COVER -> opening is slave moving in -y relative to COVER
    out_["pack_vs_cover"] = pair_slip(pc, cvm, np.tile([0, -1., 0], (len(pc), 1)))
    out["slip"] = out_
    out["max_disp_mm"] = float(np.linalg.norm(d["u_3"], axis=1).max() * 1e3)
    return out


def compute(run_dir, tag="mu0"):
    import json
    import numpy as np
    from geom3 import load_geometry
    run_dir = Path(run_dir).resolve(strict=True)
    geometry = load_geometry(run_dir / "design.json")
    springs = json.loads((run_dir / "springs.json").read_text())
    with np.load(run_dir / f"out_{tag}.npz") as data:
        return evaluate(data, geometry, springs, tag)


def main():
    import json, sys
    from analysis_paths import analysis_publication
    with analysis_publication() as output:
        tag = sys.argv[1] if len(sys.argv) > 1 else "mu0"
        result = compute(Path.cwd(), tag)
        (output / f"results_{tag}.json").write_text(json.dumps(result, indent=1))
        print(json.dumps({k: v for k, v in result.items() if k != "design"}, indent=1, default=lambda o: None)[:8000])


if __name__ == "__main__":
    main()
