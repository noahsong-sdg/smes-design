"""Post-process Code_Aster B2 outputs: stats per part, winding-pack stresses in the coil frame, plots."""
import sys, json, glob, math
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
from geom import load_geometry
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from smes.campaigns.aster_paths import analysis_publication
def pack_local(x, s):
    u = x[:, 0] - R; ps = np.arctan2(x[:, 2], u)
    er = np.stack([np.cos(ps), 0 * ps, np.sin(ps)], 1); et = np.stack([-np.sin(ps), 0 * ps, np.cos(ps)], 1)
    S = np.zeros((len(s), 3, 3)); comps = [(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]
    for k, (i, j) in enumerate(comps): S[:, i, j] = S[:, j, i] = s[:, k]
    q = lambda e1, e2: np.einsum("ni,nij,nj->n", e1, S, e2)
    ey = np.tile([0, 1., 0], (len(s), 1))
    return dict(psi_deg=np.degrees(ps), s_rho=q(er, er), s_hoop=q(et, et), s_y=q(ey, ey), t_rho_hoop=q(er, et), t_rho_y=q(er, ey))
def stats(v):
    return dict(max=float(v.max() / 1e6), p99=float(np.percentile(v, 99) / 1e6), min=float(v.min() / 1e6))
def run(fn):
    d = np.load(fn); x = d["xyz"]; r = {}
    uc = list(d["u_comps"]); u = d["u"][:, [uc.index(c) for c in ("DX", "DY", "DZ")]]
    r["max_disp_mm"] = float(np.linalg.norm(u, axis=1).max() * 1e3)
    for g in ("CASE", "NOSE", "BUCK", "PACK"):
        m = d["m_" + g].astype(bool)
        r["vm_" + g + "_raw"] = stats(d["vm_" + g][m])
        m = m & (np.linalg.norm(x - SPRING, axis=1) > 0.03)   # drop the 1 kN-class spring point-load artifact
        r["vm_" + g] = stats(d["vm_" + g][m])
        where = x[m][np.argmax(d["vm_" + g][m])]; r["vm_" + g]["argmax_xyz"] = where.round(4).tolist()
    m = (d["m_CASE"].astype(bool) | d["m_NOSE"].astype(bool)) & (np.linalg.norm(x - SPRING, axis=1) > 0.03)
    vm_cn = np.where(d["m_CASE"].astype(bool), d["vm_CASE"], d["vm_NOSE"])[m]; r["vm_CASE+NOSE"] = stats(vm_cn)  # interface nodes: case value
    m = d["m_PACK"].astype(bool); L = pack_local(x[m], d["s_PACK"][m])
    for k in ("s_rho", "s_hoop", "s_y", "t_rho_hoop", "t_rho_y"): r["pack_" + k] = stats(L[k])
    i = np.argmax(L["s_rho"]); r["pack_s_rho"]["argmax_psi_deg"] = float(L["psi_deg"][i]); r["pack_s_rho"]["argmax_xyz"] = x[m][i].round(4).tolist()
    r["pack_tension_rho_gt_10MPa_node_frac"] = float((L["s_rho"] > 10e6).mean())
    if "LAGS_C" in uc:
        lc = d["u"][:, uc.index("LAGS_C")]; mm = d["u_mask"][:, uc.index("LAGS_C")].astype(bool)
        r["contact_pressure_max_MPa"] = float(-lc[mm].min() / 1e6); r["contact_nodes_in_compression"] = int((lc[mm] < -1e3).sum()); r["contact_nodes"] = int(mm.sum())
    return r, d, x, L
def main():
    with analysis_publication() as ANALYSIS:
        globals().update(load_geometry(Path.cwd() / "params.json"))
        global SPRING
        SPRING = np.array([R + a + pr / 2 + ct, 0, 0])
        allr = {}
        for fn in sorted(glob.glob("out_*.npz")):
            tag = fn[4:-4]
            if "orient" in tag: continue
            r, d, x, L = run(fn); allr[tag] = r
            # plot: pack transverse stress vs psi; vm in case/buck near contact
            fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
            ax[0].scatter(L["psi_deg"], L["s_rho"] / 1e6, s=1, c=x[d["m_PACK"].astype(bool)][:, 1] * 1e3, cmap="viridis")
            ax[0].axhline(10, color="r", ls="--", lw=.8); ax[0].axhline(50, color="r", ls=":", lw=.8)
            ax[0].set_xlabel("coil poloidal angle psi (deg; 180 = inner leg)"); ax[0].set_ylabel("sigma_rho (MPa), + = tension"); ax[0].set_title("winding pack transverse (tape-normal) stress")
            ax[1].scatter(L["psi_deg"], L["s_hoop"] / 1e6, s=1); ax[1].set_xlabel("psi (deg)"); ax[1].set_ylabel("sigma_hoop (MPa)"); ax[1].set_title("winding pack hoop stress")
            for g, c in (("CASE", "C0"), ("NOSE", "C1"), ("BUCK", "C2")):
                m = d["m_" + g].astype(bool); xx = x[m]
                ax[2].scatter(xx[:, 2] * 1e3, d["vm_" + g][m] / 1e6, s=1, c=c, label=g)
            ax[2].set_xlabel("z (mm)"); ax[2].set_ylabel("von Mises (MPa)"); ax[2].legend(markerscale=8); ax[2].set_title("structure von Mises vs height")
            fig.suptitle(tag); fig.tight_layout(); fig.savefig(ANALYSIS / f"plot_{tag}.png", dpi=110); plt.close(fig)
        json.dump(allr, open(ANALYSIS / "results.json", "w"), indent=1); print(json.dumps(allr, indent=1))


if __name__ == "__main__":
    main()
