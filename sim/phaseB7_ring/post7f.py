"""B7f friction run post-processing: real slip per cycle at the seam and the wedged leg (last full cycle t6 = I0 <-> t7 = 0.5 I0,
and the previous one t4 <-> t5 for shakedown), contact status, local base-metal fatigue at the last cycle (L01 rule, same zones as
calib.py), and the nose with a fretting knockdown where the leg slips. Checks design.json friction_prediction kill criteria."""
from pathlib import Path


def main():
    from analysis_paths import analysis_publication
    run_dir = Path.cwd().resolve()
    with analysis_publication() as ANALYSIS:
        import json, math, sys
        import numpy as np
        from scipy.spatial import cKDTree
        from geom3 import load_geometry
        geometry = load_geometry(run_dir / "design.json")
        D, DB, R, RHO_BI, RHO_BO, Y_SEAM, Y_TOP, a, bolt_psi, ct, pr, r_bo = (geometry[k] for k in ('D', 'DB', 'R', 'RHO_BI', 'RHO_BO', 'Y_SEAM', 'Y_TOP', 'a', 'bolt_psi', 'ct', 'pr', 'r_bo'))
        TOP = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(TOP / "integrated/levers/L01_weldfree")); sys.path.insert(0, str(TOP / "integrated"))
        import weldfree as WF
        TAG = sys.argv[1] if len(sys.argv) > 1 else "f_mu03"
        d = np.load(f"out_{TAG}.npz"); x = d["xyz"]
        SP = json.load(open("springs.json")); far = np.ones(len(x), bool)
        for p in SP.values(): far &= np.linalg.norm(x - np.array(p), axis=1) > 0.015
        SE, UTS = WF.base_allow_amp(5e7, False), WF.UTS_RT
        rho = np.hypot(x[:, 0] - R, x[:, 2]); psi = np.degrees(np.arctan2(x[:, 2], x[:, 0] - R)); y = x[:, 1]
        bolt_xz = np.array([(R + r * math.cos(p), r * math.sin(p)) for r in (RHO_BI, RHO_BO) for p in bolt_psi(r)])
        dbolt = cKDTree(bolt_xz).query(x[:, [0, 2]])[0]
        near_bolt = (dbolt < 1.5 * DB) & (y > Y_SEAM - 2.5 * DB)
        m = lambda g: d["m_" + g].astype(bool) & far
        FR = D["friction_prediction"]
        out = {"tag": TAG, "prediction": FR}


        def slip(sl, ma, normal, ta, tb):
            _, j = cKDTree(x[ma]).query(x[sl]); mj = ma[j]
            rel = lambda t: d[f"u_{t}"][sl] - d[f"u_{t}"][mj]
            du = rel(ta) - rel(tb); dn = (du * normal).sum(1); dt = du - dn[:, None] * normal
            return np.linalg.norm(dt, axis=1), (rel(ta) * normal).sum(1)


        def summ(s, op):
            return {"slip_range_max_um": float(s.max() * 1e6), "slip_range_p95_um": float(np.percentile(s, 95) * 1e6),
                    "slip_range_p50_um": float(np.median(s) * 1e6), "frac_nodes_gt_10um": float((s > 10e-6).mean()),
                    "frac_nodes_gt_5um": float((s > 5e-6).mean()), "opening_I0_max_um": float(op.max() * 1e6)}


        # seam: cover side (incl. upper-plug disks) vs flange side (incl. lower-plug disks), outside the pack footprint
        cov_s = np.where((m("COVER") | m("PLUGU")) & (np.abs(y - Y_SEAM) < 1e-6) & (np.abs(rho - a) > pr / 2 + 1e-6))[0]
        fla_s = np.where((m("CHAN") | m("PLUGL")) & (np.abs(y - Y_SEAM) < 1e-6) & (np.abs(rho - a) > pr / 2 - 1e-6))[0]
        ny = np.tile([0, 1., 0], (len(cov_s), 1))
        rc = np.hypot(x[:, 0], x[:, 1])
        nc = np.where(m("NOSE") & (np.abs(rc - r_bo) < 1e-6))[0]; bc_ = np.where(m("BUCK") & (np.abs(rc - r_bo) < 1e-6))[0]
        nrm = np.stack([x[nc, 0] / rc[nc], x[nc, 1] / rc[nc], 0 * nc], 1)
        S = {}
        for lab, (ta, tb) in {"last_cycle_t6_t7": (6, 7), "prev_cycle_t4_t5": (4, 5), "ratchet_I0_t4_t6": (4, 6)}.items():
            s1, o1 = slip(cov_s, fla_s, ny, ta, tb); s2, o2 = slip(nc, bc_, nrm, ta, tb)
            S[lab] = {"seam": summ(s1, o1), "wedged_leg": summ(s2, o2)}
        out["slip"] = S
        leg_slip, _ = slip(nc, bc_, nrm, 6, 7)
        # contact status (CONT_NOEU 'CONT': 0 open, 1 stick, 2 slip in Code_Aster CONTINUE)
        if "cont_cmp" in d.files:
            cc = list(d["cont_cmp"]); ic = cc.index("CONT")
            st = {}
            for t in (6, 7):
                c = d[f"cont_{t}"][:, ic]
                for nm, idx in (("seam_slave", fla_s), ("leg_slave", nc)):
                    v = np.round(c[idx]); st[f"{nm}_t{t}"] = {"open": float((v == 0).mean()), "stick": float((v == 1).mean()), "slip": float((v == 2).mean())}
            out["contact_status"] = st


        def T(s):
            Z = np.zeros((len(s), 3, 3))
            for k, (i, j) in enumerate([(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]): Z[:, i, j] = Z[:, j, i] = s[:, k]
            return Z


        def vm(Z):
            dv = Z - np.trace(Z, axis1=1, axis2=2)[:, None, None] / 3 * np.eye(3); return np.sqrt(1.5 * np.einsum("nij,nij->n", dv, dv))


        SF = np.full(len(x), np.inf); part = np.full(len(x), "", dtype=object)
        for g in ("CHAN", "COVER", "NOSE", "BUCK", "PLUGU", "PLUGL"):
            mm = m(g); i = np.where(mm)[0]
            A, B = T(d[f"s_{g}_6"][i]), T(d[f"s_{g}_7"][i])
            sa = vm((A - B) / 2); smv = vm((A + B) / 2) * np.sign(np.trace(A + B, axis1=1, axis2=2))
            sf = 1.0 / (sa / 1e6 / SE + np.clip(smv, 0, None) / 1e6 / UTS)
            better = sf < SF[i]; SF[i[better]] = sf[better]; part[i[better]] = g
        fin = np.isfinite(SF)
        seam_band = fin & (np.minimum(np.abs(rho - RHO_BI), np.abs(rho - RHO_BO)) < ct / 2 + 1e-4) & (np.abs(y - Y_SEAM) < 2 * DB)
        plug_ends = (np.abs(y - Y_TOP) < 0.4 * DB) | (np.abs(y - (Y_SEAM - 2 * DB)) < 0.4 * DB)     # preload load-introduction artefact
        zones = {"body(outside bolt zones)": fin & ~near_bolt, "seam gross (>1.5d)": seam_band & (dbolt > 1.5 * DB),
                 "bolt holes (<1.5d, excl. preload faces)": fin & near_bolt & ~plug_ends, "nose": fin & m("NOSE")}
        fat = {}
        for z, msk in zones.items():
            if not msk.any(): continue
            k = np.where(msk)[0][np.argmin(SF[msk])]
            fat[z] = {"SF_min": float(SF[k]), "SF_p01": float(np.percentile(SF[msk], 1)), "part": part[k], "xyz": x[k].round(3).tolist()}
        # nose contact face with fretting knockdown 2 where the leg slip amplitude (half range) > 10 um
        amp = leg_slip / 2
        fret = np.where(amp > 10e-6, 2.0, 1.0)
        sfn = SF[nc] / fret
        fat["nose contact face, fretting KD 2 where amp > 10 um"] = {"SF_min": float(sfn.min()), "SF_p01": float(np.percentile(sfn, 1)),
                                                                     "frac_face_amp_gt_10um": float((amp > 10e-6).mean())}
        out["base_fatigue_last_cycle"] = fat
        vcase = np.concatenate([d["vm_CHAN_6"][m("CHAN") & ~near_bolt], d["vm_COVER_6"][m("COVER") & ~near_bolt]])
        out["case_body_p99_I0_MPa"] = float(np.percentile(vcase, 99) / 1e6)
        sm = S["last_cycle_t6_t7"]
        out["kill"] = {"seam_rule_fails": bool(sm["seam"]["frac_nodes_gt_10um"] > 0.05),
                       "leg_needs_fretting_KD": bool(sm["wedged_leg"]["slip_range_max_um"] / 2 > 10),
                       "nose_fails_with_KD": bool(fat["nose contact face, fretting KD 2 where amp > 10 um"]["SF_min"] < 1)}
        json.dump(out, open(ANALYSIS / f"results_{TAG}.json", "w"), indent=1)
        print(json.dumps({k: v for k, v in out.items() if k != "prediction"}, indent=1))


if __name__ == "__main__":
    main()
