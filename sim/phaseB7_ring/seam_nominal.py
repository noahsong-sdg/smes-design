"""Nominal (gross-section) stress range at the bolted seam lines, away from the bolt holes, for a detail-category check;
and the seam shear flow normalised by the fitted case stress (for scaling the joint to other designs)."""
from pathlib import Path

def compute(run_dir):
    run_dir = Path(run_dir).resolve(strict=True)
    import json, math, sys
    import numpy as np
    from scipy.spatial import cKDTree
    from geom3 import load_geometry
    geometry = load_geometry(run_dir / "design.json")
    D, DB, PITCH, R, RHO_BI, RHO_BO, Y_SEAM, bolt_psi, ct = (geometry[k] for k in ('D', 'DB', 'PITCH', 'R', 'RHO_BI', 'RHO_BO', 'Y_SEAM', 'bolt_psi', 'ct'))
    d = np.load(run_dir / "out_mu0.npz"); x = d["xyz"]
    rho = np.hypot(x[:, 0] - R, x[:, 2]); psi = np.arctan2(x[:, 2], x[:, 0] - R); y = x[:, 1]
    bolt_xz = np.array([(R + r * math.cos(p), r * math.sin(p)) for r in (RHO_BI, RHO_BO) for p in bolt_psi(r)])
    dbolt = cKDTree(bolt_xz).query(x[:, [0, 2]])[0]
    def T(s):
        S = np.zeros((len(s), 3, 3))
        for k, (i, j) in enumerate([(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]): S[:, i, j] = S[:, j, i] = s[:, k]
        return S
    out = {}
    for g in ("COVER", "CHAN"):
        mm = d["m_" + g].astype(bool)
        for side, rb in (("inner", RHO_BI), ("outer", RHO_BO)):
            band = mm & (np.abs(rho - rb) < ct / 2 + 1e-4) & (np.abs(y - Y_SEAM) < 2 * DB) & (np.abs(np.degrees(psi)) > 3) & (np.abs(np.degrees(psi)) < 177)
            for lab, sel in (("gross(>1.5d from holes)", band & (dbolt > 1.5 * DB)), ("net(<1.5d)", band & (dbolt <= 1.5 * DB))):
                i = np.where(sel)[0]
                S3, S4 = T(d[f"s_{g}_3"][i]), T(d[f"s_{g}_4"][i])
                et = np.stack([-np.sin(psi[i]), 0 * i, np.cos(psi[i])], 1)
                hoop3 = np.einsum("ni,nij,nj->n", et, S3, et); hoop4 = np.einsum("ni,nij,nj->n", et, S4, et)
                dS = S3 - S4; w = np.linalg.eigvalsh(dS); prange = np.max(np.abs(w), 1)
                out[f"{g}_{side}_{lab}"] = {"n": int(len(i)), "hoop_range_p50_MPa": float(np.median(np.abs(hoop3 - hoop4)) / 1e6),
                                            "hoop_range_p95_MPa": float(np.percentile(np.abs(hoop3 - hoop4), 95) / 1e6),
                                            "hoop_I0_p95_MPa": float(np.percentile(np.abs(hoop3), 95) / 1e6),
                                            "principal_range_p95_MPa": float(np.percentile(prange, 95) / 1e6),
                                            "principal_range_max_MPa": float(prange.max() / 1e6)}
    from post7 import bolt_components
    springs = json.loads((run_dir / "springs.json").read_text())
    far = np.ones(len(x), bool)
    for point in springs.values(): far &= np.linalg.norm(x - np.array(point), axis=1) > 0.015
    components = bolt_components(d, far, bolt_xz, Y_SEAM, R, 3)
    pb = [{"shear_I0_kN": float(value / 1e3)} for value in np.hypot(components["shear_hoop"], components["shear_rho"])]
    q_max = max(p["shear_I0_kN"] for p in pb) * 1e3 / PITCH; q_mean = np.mean([p["shear_I0_kN"] for p in pb]) * 1e3 / PITCH
    sig = D["fit_prediction"]["case_sigma_bare_fit_MPa"] * 1e6
    out["seam_shear_flow"] = {"pitch_mm": PITCH * 1e3, "q_max_kN_per_m": q_max / 1e3, "q_mean_kN_per_m": q_mean / 1e3,
                              "q_max_over_sigfit_t": q_max / (sig * ct), "q_mean_over_sigfit_t": q_mean / (sig * ct),
                              "total_seam_shear_halfcoil_MN": sum(p["shear_I0_kN"] for p in pb) / 1e3}
    d.close()
    return out


def main():
    import json
    from analysis_paths import analysis_publication
    with analysis_publication() as output:
        result = compute(Path.cwd())
        (output / 'seam_nominal.json').write_text(json.dumps(result, indent=1))
        print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
