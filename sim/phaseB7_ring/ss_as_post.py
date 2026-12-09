"""Post-process the active-set friction solve (ss_as.comm -> out_ss_as.npz).
Increments: 0: 0 -> I0, 1: -> 0.5 I0, 2: -> I0, 3: -> 0.5 I0, 4: -> I0.
Per-cycle slip range at each closed slave node = |g(I0) - g(0.5 I0)| of the same cycle; ratchet = g_4 - g_2.
Area weighting per slave triangle: mean over its closed nodes (open nodes are not in contact -> no fretting).
  python ss_as_post.py -> results_ss_as.json"""
from pathlib import Path


def main():
    from analysis_paths import analysis_publication
    run_dir = Path.cwd().resolve()
    with analysis_publication() as ANALYSIS:
        import json
        import meshio, numpy as np

        G = json.load(open("ss_geom.json")); D = json.load(open("design.json"))
        d = np.load("out_ss_as.npz"); C = d["C"]; x = d["xyz"]
        msh = meshio.read("ss.msh"); assert np.abs(msh.points - x).max() < 1e-12
        sid = msh.field_data["SEAM_S"][0]
        TS = np.vstack([c.data[t_ == sid] for c, t_ in zip(msh.cells, msh.cell_data["gmsh:physical"]) if c.type == "triangle6"])
        p3 = x[TS[:, :3]]; area = 0.5 * np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1); cen = p3.mean(1)
        P = G["P"]; centre = (cen[:, 0] > P) & (cen[:, 0] < 2 * P)
        pos = -np.ones(len(x), int); pos[C] = np.arange(len(C))
        inC = pos[TS] >= 0
        n_inc = max(int(k.split("_")[1]) for k in d.files if k.startswith("g_")) + 1
        log = d["log"]


        def tri_mean(v):                                   # v: per-closed-node value -> per-triangle mean over closed nodes
            vv = np.where(inC, v[np.maximum(pos[TS], 0)], 0.)
            return np.where(inC.any(1), vv.sum(1) / np.maximum(inC.sum(1), 1), 0.)


        def stats(s, msk):
            a = area[msk]; v = tri_mean(s)[msk]; o = np.argsort(v); cw = np.cumsum(a[o]) / a.sum()
            return {"max_node_um": float(s[np.isin(C, np.unique(TS[msk]))].max() * 1e6),
                    "p95_area_um": float(v[o][np.searchsorted(cw, 0.95)] * 1e6), "p50_area_um": float(v[o][np.searchsorted(cw, 0.50)] * 1e6),
                    "area_frac_gt_5um": float(a[v > 5e-6].sum() / a.sum()), "area_frac_gt_10um": float(a[v > 10e-6].sum() / a.sum())}


        out = {"tag": "ss_as", "method": "active-set Coulomb iteration (mu 0.3) with linear solves; preload-closed set, bilateral normal; periodic in x",
               "n_increments_done": n_inc, "converged": {k: bool(d[k]) for k in d.files if k.startswith("conv_")},
               "iterations_per_increment": {int(n): int((log[:, 0] == n).sum()) for n in np.unique(log[:, 0])}, "slip": {}, "state": {}}
        pairs = {"cycle1_g2_minus_g1": (2, 1), "cycle2_g4_minus_g3": (4, 3), "ratchet_I0_g4_minus_g2": (4, 2), "first_load_g0": (0, None)}
        for lab, (a_, b_) in pairs.items():
            if a_ >= n_inc:
                continue
            dg = d[f"g_{a_}"] - (d[f"g_{b_}"] if b_ is not None else 0.)
            s = np.hypot(*dg.T)
            out["slip"][lab] = {reg: stats(s, m) for reg, m in (("centre_pitch", centre), ("whole_strip", np.ones_like(centre)))}
        for n in range(n_inc):
            sl = d[f"slip_{n}"].astype(float); fn = d[f"Fn_{n}"]
            st = {}
            for reg, m in (("centre_pitch", centre), ("whole_strip", np.ones_like(centre))):
                A = area[m].sum(); stick_tri = (tri_mean(1 - sl) > 0.5) & inC.any(1); ten = (tri_mean((fn <= 0).astype(float)) > 0.5) & inC.any(1)
                st[reg] = {"stick_area_frac_of_faying": float(area[m & stick_tri].sum() / A), "closed_area_frac": float(area[m & inC.any(1)].sum() / A),
                           "tension_area_frac_of_faying": float(area[m & ten].sum() / A)}
            st["slip_nodes"] = int(sl.sum()); st["sum_Fn_N"] = float(fn.sum())
            T = d[f"T_{n}"]; st["sum_Tx_N"] = float(T[:, 0].sum())
            out["state"][f"inc{n}"] = st
        k = "cycle2_g4_minus_g3" if "cycle2_g4_minus_g3" in out["slip"] else ("cycle1_g2_minus_g1" if "cycle1_g2_minus_g1" in out["slip"] else None)
        if k:
            c = out["slip"][k]["centre_pitch"]
            out["kill"] = {"basis": k, "area_frac_gt_10um_centre": c["area_frac_gt_10um"], "seam_rule_fails": bool(c["area_frac_gt_10um"] > 0.05)}
        out["prediction"] = D.get("seam_submodel_prediction")
        json.dump(out, open(ANALYSIS / "results_ss_as.json", "w"), indent=1)
        print(json.dumps({k_: v for k_, v in out.items() if k_ != "prediction"}, indent=1))


if __name__ == "__main__":
    main()
