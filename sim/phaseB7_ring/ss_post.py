"""Seam submodel post-processing: per-cycle slip range on the faying surface (slave flange top vs interpolated cover
displacement), area-weighted over the centre pitch (and the whole strip), contact status, kill check.
  python ss_post.py ss_mu03 -> results_ss_mu03.json"""
from pathlib import Path


def main():
    from analysis_paths import analysis_publication
    run_dir = Path.cwd().resolve()
    with analysis_publication() as ANALYSIS:
        import json, sys
        import meshio, numpy as np
        from scipy.interpolate import LinearNDInterpolator
        from scipy.spatial import cKDTree

        TAG = sys.argv[1] if len(sys.argv) > 1 else "ss_mu03"
        G = json.load(open("ss_geom.json")); D = json.load(open("design.json"))
        d = np.load(f"out_{TAG}.npz"); x = d["xyz"]
        msh = meshio.read("ss.msh")
        assert np.abs(msh.points - x).max() < 1e-12, "gmsh / Code_Aster node order differ"


        def nodes_of(name):
            i = msh.field_data[name][0]
            return np.unique(np.vstack([c.data[t_ == i] for c, t_ in zip(msh.cells, msh.cell_data["gmsh:physical"]) if c.type == "triangle6"]))


        S, M = nodes_of("SEAM_S"), nodes_of("SEAM_M")
        P, L = G["P"], G["L"]
        rel = {}
        for t in range(1, 8):
            ui = LinearNDInterpolator(x[M][:, [0, 2]], d[f"u_{t}"][M])
            um = ui(x[S][:, [0, 2]])
            assert np.isfinite(um).all(), "slave point outside master hull"
            rel[t] = d[f"u_{t}"][S] - um                   # slave minus master (x, y, z)
        # triangle areas on the slave face (meshio) mapped to slave node indices by coordinate
        sid = msh.field_data["SEAM_S"][0]
        tri = np.vstack([c.data[t_ == sid] for c, t_ in zip(msh.cells, msh.cell_data["gmsh:physical"]) if c.type == "triangle6"])[:, :3]
        kd = cKDTree(x[S]); dist, mp = kd.query(msh.points)
        p3 = msh.points[tri]; area = 0.5 * np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1)
        cen = p3.mean(1)
        assert dist[np.unique(tri)].max() < 1e-9


        def tri_val(v):                                   # element value = mean of its 3 corner nodes
            return v[mp[tri]].mean(1)


        centre = (cen[:, 0] > P) & (cen[:, 0] < 2 * P)
        out = {"tag": TAG, "geom": G, "prediction": D.get("seam_submodel_prediction")}
        for lab, (ta, tb) in {"last_cycle_t6_t7": (6, 7), "prev_cycle_t4_t5": (4, 5), "ratchet_I0_t4_t6": (4, 6)}.items():
            dr = rel[ta] - rel[tb]; s = np.hypot(dr[:, 0], dr[:, 2])
            st = tri_val(s); res = {}
            for reg, msk in (("centre_pitch", centre), ("whole_strip", np.ones_like(centre))):
                a = area[msk]; v = st[msk]; o = np.argsort(v); cw = np.cumsum(a[o]) / a.sum()
                res[reg] = {"slip_range_max_um": float(s[np.isin(np.arange(len(S)), np.unique(mp[tri[msk]]))].max() * 1e6),
                            "slip_range_p95_area_um": float(v[o][np.searchsorted(cw, 0.95)] * 1e6),
                            "slip_range_p50_area_um": float(v[o][np.searchsorted(cw, 0.50)] * 1e6),
                            "area_frac_gt_10um": float(a[v > 10e-6].sum() / a.sum()), "area_frac_gt_5um": float(a[v > 5e-6].sum() / a.sum())}
            out.setdefault("slip", {})[lab] = res
        # absolute relative displacement at I0 (gross slip / opening) and the mean cover-vs-flange sliding
        out["rel_I0_t6"] = {"mean_dx_um": float(rel[6][:, 0].mean() * 1e6), "max_abs_tangential_um": float(np.hypot(rel[6][:, 0], rel[6][:, 2]).max() * 1e6),
                            "max_opening_um": float(rel[6][:, 1].max() * 1e6)}
        if "cont_cmp" in d.files:
            cc = list(d["cont_cmp"]); ic = cc.index("CONT")
            for t in (6, 7):
                c = np.round(d[f"cont_{t}"][S, ic]); ct = tri_val(c)
                for reg, msk in (("centre_pitch", centre), ("whole_strip", np.ones_like(centre))):
                    a = area[msk]; v = ct[msk]
                    out.setdefault("contact_status_area", {})[f"{reg}_t{t}"] = {
                        "open(<0.5)": float(a[v < 0.5].sum() / a.sum()), "stick(0.5-1.5)": float(a[(v >= 0.5) & (v < 1.5)].sum() / a.sum()),
                        "slip(>=1.5)": float(a[v >= 1.5].sum() / a.sum())}
        out["penalty_stick_compliance_note_um"] = "tau/k_t <= 0.3 um at k_t 1e14 Pa/m and tau 30 MPa"
        c = out["slip"]["last_cycle_t6_t7"]["centre_pitch"]
        out["kill"] = {"seam_rule_fails": bool(c["area_frac_gt_10um"] > 0.05)}
        json.dump(out, open(ANALYSIS / f"results_{TAG}.json", "w"), indent=1)
        print(json.dumps({k: v for k, v in out.items() if k not in ("geom", "prediction")}, indent=1))


if __name__ == "__main__":
    main()
