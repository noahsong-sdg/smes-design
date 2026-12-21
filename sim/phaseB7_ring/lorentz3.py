"""f = J x B in coil 0 (power design). Own coil 32 x 34 filaments, field sampled at staggered cell corners; other 17 coils 4 x 4."""
from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    import math, json, time
    import numpy as np, magpylib as magpy
    from geom3 import load_geometry
    geometry = load_geometry(run_dir / "design.json")
    J0, NI, R, a, n, pa, pr = (geometry[k] for k in ('J0', 'NI', 'R', 'a', 'n', 'pa', 'pr'))
    def coil(th, NFr, NFa):
        offr = (np.arange(NFr) + 0.5) / NFr * pr - pr / 2; offa = (np.arange(NFa) + 0.5) / NFa * pa - pa / 2
        out = []
        for dr in offr:
            for da in offa:
                L = magpy.current.Circle(current=NI / (NFr * NFa), diameter=2 * (a + dr))
                L.rotate_from_angax(-90, "x"); L.move((R, da, 0)); L.rotate_from_angax(th, "z", anchor=0); out.append(L)
        return out
    NFr, NFa = 8, 160
    coll = magpy.Collection(*coil(0, NFr, NFa), *sum([coil(360 * k / n, 4, 4) for k in range(1, n)], []))
    psi = np.linspace(0, math.pi, 121); rho = a - pr / 2 + np.arange(NFr + 1) * pr / NFr; yy = np.arange(NFa // 2 + 1) * pa / NFa
    P_, Rh, Y = np.meshgrid(psi, rho, yy, indexing="ij")
    pts = np.stack([R + Rh * np.cos(P_), Y, Rh * np.sin(P_)], -1).reshape(-1, 3)
    t0 = time.time(); B = magpy.getB(coll, pts).reshape(P_.shape + (3,)); print("B s", time.time() - t0)
    t = np.stack([np.sin(P_), 0 * P_, -np.cos(P_)], -1)
    f = J0 * np.cross(t, B)
    w = lambda x: np.r_[0.5, np.ones(len(x) - 2), 0.5] * (x[1] - x[0])
    W = w(psi)[:, None, None] * w(rho)[None, :, None] * w(yy)[None, None, :] * Rh
    Fq = np.array([(f[..., i] * W).sum() for i in range(3)])
    info = {"J0_A_per_mm2": J0 / 1e6, "NI_MA": NI / 1e6, "inward_force_per_coil_MN": float(-4 * Fq[0] / 1e6),
            "quarter_force_N_xyz": Fq.tolist(), "B_max_in_pack_T": float(np.linalg.norm(B, axis=-1).max()),
            "f_max_MN_per_m3": float(np.linalg.norm(f, axis=-1).max() / 1e6)}
    print(json.dumps(info, indent=1)); json.dump(info, open("lorentz_info.json", "w"), indent=1)
    er = np.stack([np.cos(P_), 0 * P_, np.sin(P_)], -1)
    Bperp = np.abs((B * er).sum(-1)); Bpar = np.abs(B[..., 1]); Bmag = np.linalg.norm(B, axis=-1)
    edge = (np.abs(Y - pa / 2) < 1e-9)
    info.update({"tape_normal": "coil radial (rho)", "B_perp_max_T": float(Bperp.max()), "B_par_max_T": float(Bpar.max()),
      "B_perp_max_at_edge_T": float(Bperp[edge].max()), "B_par_at_edge_where_Bperp_max_T": float(Bpar[edge].flat[np.argmax(Bperp[edge])]),
      "B_at_Bmax": {"Bperp": float(Bperp.flat[np.argmax(Bmag)]), "Bpar": float(Bpar.flat[np.argmax(Bmag)]), "psi_deg": float(np.degrees(P_.flat[np.argmax(Bmag)])), "y_m": float(Y.flat[np.argmax(Bmag)])},
      "field_angle_from_tape_plane_at_Bperp_max_deg": float(np.degrees(np.arctan2(Bperp.flat[np.argmax(Bperp)], np.hypot(Bpar.flat[np.argmax(Bperp)], (B*np.stack([-np.sin(P_),0*P_,np.cos(P_)],-1)).sum(-1).flat[np.argmax(Bperp)]))))})
    print(json.dumps(info, indent=1)); json.dump(info, open("lorentz_info.json", "w"), indent=1)
    np.savez("lorentz_grid.npz", psi=psi, rho=rho, y=yy, f=f, B=B)


if __name__ == "__main__":
    main()
