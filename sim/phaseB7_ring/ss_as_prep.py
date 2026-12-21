"""Inputs for the active-set friction solve (ss_as.comm): closed slave nodes after preload (from ss_lin), their preload
interface forces, and quadratic (TRIA6) interpolation of the master face at each slave point (weights + 6 master nodes).
Same weights are used to put the equal-and-opposite friction force onto the cover, so the pair is consistent.
  python ss_as_prep.py -> as_in.npz"""
from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    import meshio, numpy as np

    d = np.load("out_ss_lin.npz"); x = d["xyz"]
    msh = meshio.read("ss.msh")
    assert np.abs(msh.points - x).max() < 1e-12
    mid = msh.field_data["SEAM_M"][0]
    TM = np.vstack([c.data[t_ == mid] for c, t_ in zip(msh.cells, msh.cell_data["gmsh:physical"]) if c.type == "triangle6"])
    C = np.asarray(d["closed"], int)
    P = x[C][:, [0, 2]]
    A = x[TM[:, 0]][:, [0, 2]]; B = x[TM[:, 1]][:, [0, 2]]; Cc = x[TM[:, 2]][:, [0, 2]]
    Mi = np.zeros((len(C), 6), int); W = np.zeros((len(C), 6))


    def shp(r, s_):                                    # TRIA6, gmsh order (corners, then mid-edges 1-2, 2-3, 3-1); L1 = 1 - r - s
        t = 1 - r - s_
        N = np.array([t * (2 * t - 1), r * (2 * r - 1), s_ * (2 * s_ - 1), 4 * t * r, 4 * r * s_, 4 * s_ * t])
        dNr = np.array([1 - 4 * t, 4 * r - 1, 0, 4 * (t - r), 4 * s_, -4 * s_])
        dNs = np.array([1 - 4 * t, 0, 4 * s_ - 1, -4 * r, 4 * r, 4 * (t - s_)])
        return N, dNr, dNs


    cen = (A + B + Cc) / 3
    for k, p in enumerate(P):
        best = None
        for e in np.argsort(np.hypot(*(cen - p).T))[:12]:          # isoparametric inversion on the nearest candidates
            X = x[TM[e]][:, [0, 2]]; r, s_ = 1 / 3, 1 / 3
            for _ in range(30):
                N, dr, ds = shp(r, s_); f = N @ X - p
                J = np.array([dr @ X, ds @ X]).T; dx = np.linalg.solve(J, -f); r += dx[0]; s_ += dx[1]
                if np.abs(dx).max() < 1e-13:
                    break
            m = min(r, s_, 1 - r - s_)
            if best is None or m > best[0]:
                best = (m, e, r, s_)
            if m > -1e-9:
                break
        m, e, r, s_ = best
        assert m > -1e-6, f"slave node {C[k]} not inside any master triangle ({m})"
        W[k] = shp(r, s_)[0]; Mi[k] = TM[e]
    assert np.allclose(W.sum(1), 1)
    err = np.abs((W[..., None] * x[Mi][:, :, [0, 2]]).sum(1) - P).max(1)
    print("position reproduction error: max %.2e m" % err.max())
    assert err.max() < 1e-9
    sid = msh.field_data["SEAM_S"][0]
    TS = np.vstack([c.data[t_ == sid] for c, t_ in zip(msh.cells, msh.cell_data["gmsh:physical"]) if c.type == "triangle6"])
    corner = np.isin(C, np.unique(TS[:, :3]))         # TRIA6 corner nodes carry ~0 of a distributed traction -> frictionless
    np.savez("as_in.npz", C=C, Fpre=d["f_pre"][C], W=W, Mi=Mi, nn=len(x), corner=corner)
    print("closed", len(C), "master tris", len(TM))


if __name__ == "__main__":
    main()
