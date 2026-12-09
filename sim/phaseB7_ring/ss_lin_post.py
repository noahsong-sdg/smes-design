"""Stick-consistency check of the slip-critical seam (ss_lin.comm output).

State at load factor (a, b) = preload + a * shear(I0) + b * prying(I0), with the preload-closed slave set bonded.
A Coulomb friction solution is the bonded one iff, on every closed patch, F_n > 0 and |F_t| <= mu F_n, and no open
point penetrates. Nodal forces on TRIA6 faces are not pressures (corner nodes carry ~0 of a uniform load), so forces are
pooled per slave triangle (each node's force split equally among the triangles sharing it) and checked per triangle,
area-weighted.   python ss_lin_post.py -> results_ss_lin.json"""
from pathlib import Path


def main():
    from analysis_paths import analysis_publication
    run_dir = Path.cwd().resolve()
    with analysis_publication() as ANALYSIS:
        import json
        import meshio, numpy as np
        from scipy.interpolate import LinearNDInterpolator

        G = json.load(open("ss_geom.json")); D = json.load(open("design.json"))
        d = np.load("out_ss_lin.npz"); x = d["xyz"]
        msh = meshio.read("ss.msh")
        assert np.abs(msh.points - x).max() < 1e-12, "gmsh / Code_Aster node order differ"


        def tris(name):
            i = msh.field_data[name][0]
            return np.vstack([c.data[t_ == i] for c, t_ in zip(msh.cells, msh.cell_data["gmsh:physical"]) if c.type == "triangle6"])


        TS, TM = tris("SEAM_S"), tris("SEAM_M")
        S, M = np.unique(TS), np.unique(TM)
        assert set(S.tolist()) == set(d["slave"].tolist()), "slave set differs between mesh and Code_Aster"
        closed = np.zeros(len(x), bool); closed[d["closed"]] = True
        p3 = x[TS[:, :3]]; area = 0.5 * np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1)
        cen = p3.mean(1)
        share = np.bincount(TS.ravel(), minlength=len(x)).astype(float)


        def pooled(F):                                     # per-triangle force = sum of node forces / node multiplicity
            return (F[TS] / share[TS][..., None]).sum(1)


        P, L = G["P"], G["L"]
        centre = (cen[:, 0] > P) & (cen[:, 0] < 2 * P)
        tri_closed = closed[TS].mean(1) >= 0.5            # triangle counts as closed if most of its nodes are
        Fpre = pooled(d["f_pre"]); sgn = np.sign(Fpre[tri_closed, 1].sum())   # sign that makes the preload clamping force positive
        fq, fp = G["Q_HALF"] / G["Q_I0"], G["PRY_HALF"] / G["PRY_I0"]
        MU = 0.3


        def gap(u):                                        # master minus slave normal displacement at slave points (opening > 0)
            um = LinearNDInterpolator(x[M][:, [0, 2]], u[M])(x[S][:, [0, 2]])
            return um[:, 1] - u[S][:, 1], u[S] - um


        out = {"tag": "ss_lin", "method": "preload with frictionless contact; preload-closed slave set bonded (LIAISON_MAIL); "
               "linear superposition of B7 shear and prying; Coulomb consistency check per slave triangle",
               "n_slave_nodes": int(len(S)), "closed_node_frac": float(closed[S].mean()), "mu": MU, "states": {}}
        g_pre, _ = gap(d["u_pre"])
        for lab, (a, b) in {"I0": (1.0, 1.0), "half_I0": (fq, fp)}.items():
            F = Fpre + a * pooled(d["f_shear"]) + b * pooled(d["f_pry"])
            Fn = sgn * F[:, 1]; Ft = np.hypot(F[:, 0], F[:, 2])
            st = {}
            for reg, msk in (("centre_pitch", centre), ("whole_strip", np.ones_like(centre))):
                c = msk & tri_closed; A = area[msk].sum()
                util = np.where(Fn > 0, Ft / (MU * np.maximum(Fn, 1e-30)), np.inf)
                ac = area[c]; u_c = util[c]; o = np.argsort(u_c); cw = np.cumsum(ac[o]) / ac.sum()
                st[reg] = {"closed_area_frac": float(ac.sum() / A),
                           "tension_area_frac_of_faying": float(area[c & (Fn <= 0)].sum() / A),
                           "coulomb_violated_area_frac_of_faying": float(area[c & (util > 1)].sum() / A),
                           "util_p50": float(u_c[o][np.searchsorted(cw, 0.5)]), "util_p95": float(u_c[o][np.searchsorted(cw, 0.95)]),
                           "util_max_finite": float(u_c[np.isfinite(u_c)].max()),
                           "resultant_Ft_over_muFn": float(np.hypot(F[c, 0].sum(), F[c, 2].sum()) / (MU * Fn[c].sum()))}
            gs, gsh = gap(d["u_shear"]); gp, _ = gap(d["u_pry"]); gt = g_pre + a * gs + b * gp
            op = ~closed[S]
            st["open_nodes_min_gap_um"] = float(gt[op].min() * 1e6) if op.any() else None
            st["open_nodes_penetrating_frac"] = float((gt[op] < -0.5e-6).mean()) if op.any() else 0.0
            out["states"][lab] = st
        # elastic tangential relative displacement range over a cycle, closed nodes (bonded -> only master/slave interpolation noise)
        _, rs = gap(d["u_shear"]); _, rp = gap(d["u_pry"])
        dr = (1 - fq) * rs + (1 - fp) * rp
        out["bonded_rel_tangential_range_max_um"] = float(np.hypot(dr[closed[S], 0], dr[closed[S], 2]).max() * 1e6)
        # per-pitch balance from raw nodal sums (no pooling): with periodic BCs each pitch should carry q*P
        pb = {}
        for k in range(G["NP"]):
            m = S[(x[S, 0] >= k * P - 1e-9) & (x[S, 0] < (k + 1) * P - 1e-9)] if k < G["NP"] - 1 else S[x[S, 0] >= k * P - 1e-9]
            clamp = sgn * (d["f_pre"][m, 1].sum() + d["f_pry"][m, 1].sum())
            ft = np.hypot(d["f_shear"][m, 0].sum() + d["f_pry"][m, 0].sum(), d["f_shear"][m, 2].sum() + d["f_pry"][m, 2].sum())
            pb[f"pitch{k + 1}"] = {"clamp_I0_N": float(clamp), "shear_I0_N": float(ft), "Ft_over_muFn": float(ft / (MU * clamp))}
        out["pitch_balance_I0"] = pb; out["qP_N"] = G["Q_I0"] * P
        c = out["states"]["I0"]["centre_pitch"]
        out["verdict"] = {"stick_consistent": bool(c["coulomb_violated_area_frac_of_faying"] == 0 and c["tension_area_frac_of_faying"] == 0
                                                    and out["states"]["I0"]["open_nodes_penetrating_frac"] == 0),
                          "micro_slip_zone_area_frac_centre_I0": c["coulomb_violated_area_frac_of_faying"],
                          "kill_rule": "slip range > 10 um over > 5 % of faying area (design.json seam_submodel_prediction)"}
        json.dump(out, open(ANALYSIS / "results_ss_lin.json", "w"), indent=1)
        print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
