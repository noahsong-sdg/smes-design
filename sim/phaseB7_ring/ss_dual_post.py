"""Post-process the exact interface friction solve (ss_dual.py).
Steps: 0-3 preload, 4-7 load to I0 (7 = I0), then 3 cycles: 0.5 I0 at 9 / 13 / 17, I0 at 11 / 15 / 19.
Per-cycle slip range at a slave node = |g_t(I0) - g_t(0.5 I0)| of that cycle (exact stick: no penalty compliance), counted
only where the node is in contact at both states (open = no fretting). Area weighting: per slave triangle, mean of its 6 nodes.
  python ss_dual_post.py 03  -> results_ss_dual_mu03.json"""
from pathlib import Path


def main():
    from analysis_paths import analysis_publication
    run_dir = Path.cwd().resolve()
    with analysis_publication() as ANALYSIS:
        import json, sys
        import meshio, numpy as np

        tag = sys.argv[1] if len(sys.argv) > 1 else "03"
        G = json.load(open("ss_geom.json")); D = json.load(open("design.json"))
        d = np.load(f"out_ss_dual_mu{tag}.npz"); S = d["S"]; MU = float(d["mu"]); ns = int(d["nsteps"])
        msh = meshio.read("ss.msh"); x = msh.points
        sid = msh.field_data["SEAM_S"][0]
        TS = np.vstack([c.data[t_ == sid] for c, t_ in zip(msh.cells, msh.cell_data["gmsh:physical"]) if c.type == "triangle6"])
        pos = -np.ones(len(x), int); pos[S] = np.arange(len(S)); TL = pos[TS]; assert (TL >= 0).all()
        p3 = x[TS[:, :3]]; area = 0.5 * np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1); cen = p3.mean(1)
        P = G["P"]; centre = (cen[:, 0] > P) & (cen[:, 0] < 2 * P); REG = (("centre_pitch", centre), ("whole_strip", np.ones_like(centre)))
        share = np.bincount(TL.ravel(), minlength=len(S)).astype(float)


        def gt(k):
            g = d[f"g_{k}"]; return np.stack([g[0::3], g[2::3]], 1)


        def pr(k):
            return -d[f"lam_{k}"][1::3]


        def tstat(v, msk):                                 # v per triangle
            a = area[msk]; v = v[msk]; o = np.argsort(v); cw = np.cumsum(a[o]) / a.sum()
            return {"p50_area_um": float(v[o][np.searchsorted(cw, .5)] * 1e6), "p95_area_um": float(v[o][np.searchsorted(cw, .95)] * 1e6),
                    "max_tri_um": float(v.max() * 1e6), "area_frac_gt_5um": float(a[v > 5e-6].sum() / a.sum()),
                    "area_frac_gt_10um": float(a[v > 10e-6].sum() / a.sum()), "area_frac_gt_2um": float(a[v > 2e-6].sum() / a.sum())}


        out = {"tag": f"ss_dual_mu{tag}", "mu": MU, "method": "exact interface solve: H = B K^-1 B^T (all 3213 seam slave nodes), "
               "Alart-Curnier semismooth Newton per load step, friction active from preload; periodic in x; bodies from Code_Aster (ss_mat.comm)",
               "steps_done": ns, "convergence": {int(k): {"it": int(d[f"info_{k}"][0]), "resid_N": float(d[f"info_{k}"][1])} for k in range(ns)},
               "slip_range": {}, "state": {}}
        for lab, (a_, b_) in {"cycle1": (11, 9), "cycle2": (15, 13), "cycle3": (19, 17), "ratchet_c2_c3_I0": (19, 15), "first_load_0_to_I0": (7, 3)}.items():
            if max(a_, b_) >= ns:
                continue
            s = np.hypot(*(gt(a_) - gt(b_)).T); inc = (pr(a_) > 0) & (pr(b_) > 0)
            v = np.where(inc, s, 0.)[TL].mean(1)
            out["slip_range"][lab] = {reg: tstat(v, mk) for reg, mk in REG}
            out["slip_range"][lab]["max_node_in_contact_um"] = float(s[inc].max() * 1e6)
        for k, lab in ((3, "preload"), (7, "I0_first"), (9, "half_c1"), (19, "I0_c3"), (17, "half_c3")):
            if k >= ns:
                continue
            p = pr(k); t = np.hypot(d[f"lam_{k}"][0::3], d[f"lam_{k}"][2::3])
            closed = p > 0; stick = closed & (t < MU * p * (1 - 1e-6)) if MU > 0 else closed & False
            st = {"sum_P_N": float(p.sum()), "sum_Tx_N": float(d[f"lam_{k}"][0::3].sum())}
            for reg, mk in REG:
                A = area[mk].sum()
                st[reg] = {"contact_area_frac": float(area[mk & (closed[TL].mean(1) > .5)].sum() / A),
                           "stick_area_frac": float(area[mk & (stick[TL].mean(1) > .5)].sum() / A),
                           "mean_pressure_contact_MPa": float(((p / share)[TL].sum(1))[mk & (closed[TL].mean(1) > .5)].sum() /
                                                              area[mk & (closed[TL].mean(1) > .5)].sum() / 1e6)}
            out["state"][lab] = st
        # fretting damage parameter (Ruiz-type): max over contact of tau * slip range, last cycle; tau from pooled triangle traction
        if "cycle3" in out["slip_range"]:
            t19 = np.hypot(d["lam_19"][0::3], d["lam_19"][2::3]); s = np.hypot(*(gt(19) - gt(17)).T); inc = (pr(19) > 0) & (pr(17) > 0)
            tau_tri = (t19 / share)[TL].sum(1) / area; sl_tri = np.where(inc, s, 0.)[TL].mean(1)
            out["fretting_tau_x_slip_max_MPa_um"] = float((tau_tri * sl_tri).max() / 1e6 * 1e6)
        c = out["slip_range"].get("cycle3", out["slip_range"].get("cycle1"))
        if c:
            out["kill"] = {"basis": "cycle3" if "cycle3" in out["slip_range"] else "cycle1", "area_frac_gt_10um_centre": c["centre_pitch"]["area_frac_gt_10um"],
                           "seam_rule_fails": bool(c["centre_pitch"]["area_frac_gt_10um"] > 0.05)}
        out["prediction"] = D.get("seam_submodel_prediction")
        json.dump(out, open(ANALYSIS / f"results_ss_dual_mu{tag}.json", "w"), indent=1)
        print(json.dumps({k: v for k, v in out.items() if k not in ("prediction", "convergence")}, indent=1))
        print("convergence max resid N:", max(v["resid_N"] for v in out["convergence"].values()), "max it:", max(v["it"] for v in out["convergence"].values()))


if __name__ == "__main__":
    main()
