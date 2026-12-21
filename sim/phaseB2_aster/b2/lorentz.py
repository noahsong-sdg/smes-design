from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from smes.campaigns.aster_paths import validate_working_directory


def main():
    validate_working_directory(Path.cwd().resolve())
    """Lorentz body force f = J x B in coil 0's winding pack on a (psi, rho, y) grid.
    Own coil: 24 x 48 filament grid (uniform J); field sampled at the staggered (cell-corner) points so no
    sample sits on a filament. Other 17 coils: 4 x 4 filaments as in analysis.py."""
    import math, json, time
    import numpy as np, magpylib as magpy
    from geom import load_geometry
    globals().update(load_geometry(Path.cwd() / "params.json"))
    def coil(th, NFr, NFa):
        offr = (np.arange(NFr) + 0.5) / NFr * pr - pr / 2; offa = (np.arange(NFa) + 0.5) / NFa * pa - pa / 2
        Ifil = Nc * I / (NFr * NFa); out = []
        for dr in offr:
            for da in offa:
                L = magpy.current.Circle(current=Ifil, diameter=2 * (a + dr))
                L.rotate_from_angax(-90, "x"); L.move((R, da, 0)); L.rotate_from_angax(th, "z", anchor=0); out.append(L)
        return out
    NFr, NFa = 24, 48
    coll = magpy.Collection(*coil(0, NFr, NFa), *sum([coil(360 * k / n, 4, 4) for k in range(1, n)], []))
    psi = np.linspace(0, math.pi, 91)
    rho = a - pr / 2 + np.arange(NFr + 1) * pr / NFr
    yy = np.arange(NFa // 2 + 1) * pa / NFa
    P_, Rh, Y = np.meshgrid(psi, rho, yy, indexing="ij")
    pts = np.stack([R + Rh * np.cos(P_), Y, Rh * np.sin(P_)], -1).reshape(-1, 3)
    t0 = time.time(); B = magpy.getB(coll, pts).reshape(P_.shape + (3,)); print("B eval s", time.time() - t0)
    t = np.stack([np.sin(P_), 0 * P_, -np.cos(P_)], -1)       # +current direction of a +I loop with axis +y
    f = J0 * np.cross(t, B)
    # integrate over quarter pack (trapezoid), x4 for whole coil
    w = lambda x: np.gradient(x) * 0 + np.r_[0.5, np.ones(len(x) - 2), 0.5] * (x[1] - x[0])
    W = w(psi)[:, None, None] * w(rho)[None, :, None] * w(yy)[None, None, :] * Rh
    F = 4 * np.array([(f[..., i] * W).sum() for i in range(3)])
    Bmag = np.linalg.norm(B, axis=-1)
    info = {"J0_A_per_mm2": J0 / 1e6, "net_force_per_coil_N_xyz": F.tolist(),
            "inward_force_per_coil_MN": float(-F[0] / 1e6), "B_max_in_pack_T": float(Bmag.max()),
            "f_max_MN_per_m3": float(np.linalg.norm(f, axis=-1).max() / 1e6),
            "ref_2D_centering_force_MN": json.load(open(Path.cwd() / "analysis.json"))["centering_force_per_coil_MN"]}
    print(json.dumps(info, indent=1)); json.dump(info, open("lorentz_info.json", "w"), indent=1)
    np.savez("lorentz_grid.npz", psi=psi, rho=rho, y=yy, f=f, B=B)


if __name__ == "__main__":
    main()
