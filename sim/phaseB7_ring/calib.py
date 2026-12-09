"""Turn the B7 ring FE into the two numbers the L01 rule needs (Goodman SF scales exactly as 1/Kf, so Kf_eff = SF_rule(fit, Kf=1) / SF_FE):
  Kf_body_eff  - worst local SF anywhere outside the bolt zones (fillet, walls, cover, nose, bucking cylinder)
  Kf_seam_eff  - worst gross-section SF along the bolt lines (> 1.5 d from hole centres) x a joint detail factor
                 KJ = 160/112 = 1.43 (EN 1993-1-9: rolled plate vs preloaded slip-resistant joint, gross section; ASSUMED transferable)
and the seam shear per bolt for the slip-critical requirement."""
from pathlib import Path

def compute(run_dir):
    run_dir = Path(run_dir).resolve(strict=True)
    import json, math, sys
    import numpy as np
    from scipy.spatial import cKDTree
    from geom3 import load_geometry
    geometry = load_geometry(run_dir / "design.json")
    D, DB, PITCH, R, RHO_BI, RHO_BO, Y_SEAM, bolt_psi, ct = (geometry[k] for k in ('D', 'DB', 'PITCH', 'R', 'RHO_BI', 'RHO_BO', 'Y_SEAM', 'bolt_psi', 'ct'))
    TOP = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(TOP / "integrated")); sys.path.insert(0, str(TOP / "integrated/levers/L01_weldfree"))
    import weldfree as WF
    d = np.load(run_dir / "out_mu0.npz"); x = d["xyz"]
    SP = json.load(open(run_dir / "springs.json")); far = np.ones(len(x), bool)
    for p in SP.values(): far &= np.linalg.norm(x - np.array(p), axis=1) > 0.015
    SE, UTS = WF.base_allow_amp(5e7, False), WF.UTS_RT
    rho = np.hypot(x[:, 0] - R, x[:, 2]); psi = np.degrees(np.arctan2(x[:, 2], x[:, 0] - R)); y = x[:, 1]
    bolt_xz = np.array([(R + r * math.cos(p), r * math.sin(p)) for r in (RHO_BI, RHO_BO) for p in bolt_psi(r)])
    dbolt = cKDTree(bolt_xz).query(x[:, [0, 2]])[0]
    near_bolt = (dbolt < 1.5 * DB) & (y > Y_SEAM - 2.5 * DB)
    def T(s):
        S = np.zeros((len(s), 3, 3))
        for k, (i, j) in enumerate([(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]): S[:, i, j] = S[:, j, i] = s[:, k]
        return S
    def vm(S):
        dv = S - np.trace(S, axis1=1, axis2=2)[:, None, None] / 3 * np.eye(3); return np.sqrt(1.5 * np.einsum("nij,nij->n", dv, dv))
    SF = np.full(len(x), np.inf)
    for g in ("CHAN", "COVER", "NOSE", "BUCK"):
        mm = d["m_" + g].astype(bool) & far; i = np.where(mm)[0]
        S3, S4 = T(d[f"s_{g}_3"][i]), T(d[f"s_{g}_4"][i])
        sa = vm((S3 - S4) / 2); smv = vm((S3 + S4) / 2) * np.sign(np.trace(S3 + S4, axis1=1, axis2=2))
        SF[i] = np.minimum(SF[i], 1.0 / (sa / 1e6 / SE + np.clip(smv, 0, None) / 1e6 / UTS))
    fin = np.isfinite(SF)
    body = fin & ~near_bolt
    seam_band = fin & (np.minimum(np.abs(rho - RHO_BI), np.abs(rho - RHO_BO)) < ct / 2 + 1e-4) & (np.abs(y - Y_SEAM) < 2 * DB)
    gross = seam_band & (dbolt > 1.5 * DB)
    fitb = D["fit_prediction"]["case_sigma_bare_fit_MPa"]
    sf_rule = WF.base_sf(fitb, 0.5, 5e7, False, kf=1.0)
    KJ = 160 / 112
    ib = np.where(body)[0][np.argmin(SF[body])]; ig = np.where(gross)[0][np.argmin(SF[gross])]
    from post7 import bolt_components
    components = bolt_components(d, far, bolt_xz, Y_SEAM, R, 3)
    pb = [{"shear_I0_kN": float(value / 1e3)} for value in np.hypot(components["shear_hoop"], components["shear_rho"])]
    V = np.array([p["shear_I0_kN"] for p in pb]) * 1e3
    out = {"sf_rule_bare_fit_Kf1": sf_rule,
           "body": {"SF_min": float(SF[ib]), "SF_p01": float(np.percentile(SF[body], 1)), "at_xyz": x[ib].round(3).tolist(), "psi": float(psi[ib]),
                    "Kf_body_eff(min)": sf_rule / SF[ib], "Kf_body_eff(p01)": sf_rule / np.percentile(SF[body], 1)},
           "seam_gross": {"KJ": KJ, "SF_min_Kf1": float(SF[ig]), "SF_p01_Kf1": float(np.percentile(SF[gross], 1)), "at_xyz": x[ig].round(3).tolist(), "psi": float(psi[ig]),
                          "SF_joint(min)": float(SF[ig] / KJ), "Kf_seam_eff(min)": KJ * sf_rule / SF[ig], "Kf_seam_eff(p01)": KJ * sf_rule / np.percentile(SF[gross], 1)},
           "seam_shear": {"V_max_kN": float(V.max() / 1e3), "V_p90_kN": float(np.percentile(V, 90) / 1e3), "pitch_mm": PITCH * 1e3,
                          "q_max_over_sigfit_t": float(V.max() / PITCH / (fitb * 1e6 * ct))}}
    d.close()
    return out


def main():
    import json
    from analysis_paths import analysis_publication
    with analysis_publication() as output:
        result = compute(Path.cwd())
        (output / 'calib.json').write_text(json.dumps(result, indent=1))
        print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
