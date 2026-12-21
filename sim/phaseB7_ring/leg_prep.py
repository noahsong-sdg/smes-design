"""Wedged-leg friction, step 1 (host): nose slave nodes, their isoparametric TRIA6 interpolation on the bucking-cylinder face,
and the local contact frame. The contact face is the cylinder r = r_bo about the torus axis z, so it is flattened exactly to
(s = r_bo * atan2(y, x), z) for the inversion. Local frame per slave node: c0 = circumferential (tangent), c1 = -radial
(normal, slave nose -> master bucking cylinder; g_n > 0 = penetration, as ss_dual.py), c2 = z (tangent).
  python leg_prep.py -> leg_B.npz (read by leg_mat.comm and leg_dual.py)"""
from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    import meshio, numpy as np
    m = meshio.read("b7f.msh"); x = m.points


    def tris(name):
        i = m.field_data[name][0]
        return np.vstack([c.data[t == i] for c, t in zip(m.cells, m.cell_data["gmsh:physical"]) if c.type == "triangle6"])


    def shp(r, s_):
        t = 1 - r - s_
        return (np.array([t * (2 * t - 1), r * (2 * r - 1), s_ * (2 * s_ - 1), 4 * t * r, 4 * r * s_, 4 * s_ * t]),
                np.array([1 - 4 * t, 4 * r - 1, 0, 4 * (t - r), 4 * s_, -4 * s_]), np.array([1 - 4 * t, 0, 4 * s_ - 1, -4 * r, 4 * r, 4 * (t - s_)]))


    TS, TM = tris("NOSE_C"), tris("BUCK_C")
    S = np.unique(TS); n = len(S)
    rb = np.hypot(x[S, 0], x[S, 1]).mean(); assert np.ptp(np.hypot(x[np.unique(TM), 0], x[np.unique(TM), 1])) < 1e-9
    P2 = lambda ids: np.stack([rb * np.arctan2(x[ids, 1], x[ids, 0]), x[ids, 2]], -1)
    cen = P2(TM[:, :3]).mean(1); Mi = np.zeros((n, 6), int); W = np.zeros((n, 6))
    for k, p in enumerate(P2(S)):
        best = None
        for e in np.argsort(np.hypot(*(cen - p).T))[:12]:
            X = P2(TM[e]); r, s_ = 1 / 3, 1 / 3
            for _ in range(30):
                Nn, dr, ds = shp(r, s_); dx = np.linalg.solve(np.array([dr @ X, ds @ X]).T, -(Nn @ X - p)); r += dx[0]; s_ += dx[1]
                if np.abs(dx).max() < 1e-13:
                    break
            mn = min(r, s_, 1 - r - s_)
            if best is None or mn > best[0]:
                best = (mn, e, r, s_)
            if mn > -1e-9:
                break
        assert best[0] > -1e-6, (k, best); W[k] = shp(best[2], best[3])[0]; Mi[k] = TM[best[1]]
    err = np.abs((W[..., None] * x[Mi]).sum(1) - x[S]).max()
    print("nose slave", n, "master tris", len(TM), "interp reproduction err %.2e m (3D, chordal)" % err)
    rad = np.stack([x[S, 0], x[S, 1], 0 * S], 1) / np.hypot(x[S, 0], x[S, 1])[:, None]
    E = np.stack([np.stack([-rad[:, 1], rad[:, 0], 0 * S], 1), -rad, np.tile([0., 0., 1.], (n, 1))], 1)   # (n, 3 local, 3 global)
    symz = np.abs(x[S, 2]) < 1e-9
    np.savez("leg_B.npz", S=S, Mi=Mi, W=W, E=E, symz=symz, xS=x[S], TS=TS, TM=TM, rb=rb)
    print("symz slave nodes", symz.sum(), "r_bo", rb)


if __name__ == "__main__":
    main()
