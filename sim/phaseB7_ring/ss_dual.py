"""Seam submodel: exact interface (dual / Schur-complement) solve of unilateral contact + Coulomb friction, on the host.

Why: Code_Aster's CONTINUE / DISCRETE friction contact and a manual primal active-set iteration all failed to converge on
this model (2026-11-30; see RESULTS.md). Here the bodies come from Code_Aster (ss_mat.comm: K with the cover and wall
coupled ONLY through the interface, bottom fixed, periodic-in-x ties; load vectors), and the interface is solved exactly:

  g = B u              relative displacement, slave (flange top) minus TRIA6-interpolated master (cover bottom), per slave node
  u = K^-1 (f + B^T l) l = interface force on the slave (equal-opposite on the cover with the same weights)
  g = g_ext + H l,     H = B K^-1 B^T (dense, 3n x 3n, n = all seam slave nodes)

Per load step, Alart-Curnier augmented-Lagrangian equations (Signorini + incremental Coulomb, history = tangential g at the
previous step) are solved by a semismooth (generalised) Newton method with a dense exact Jacobian and backtracking line
search. Friction is active from the start of the bolt preload (real assembly).
  python ss_dual.py [mu ...]        -> out_ss_dual_mu<mu>.npz, H cached in the scratch dir"""
from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    import json, sys, time, os
    import meshio, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spla, scipy.linalg as sla

    SCR = Path(os.environ.get("SCR", run_dir / ".cache"))
    from smes.campaigns.aster_paths import validate_output
    validate_output(run_dir, SCR.resolve(), analysis=False)
    SCR.mkdir(parents=True, exist_ok=True)
    G = json.load(open("ss_geom.json"))
    m = np.load("out_ss_mat.npz"); x = m["xyz"]; N = int(m["dim"])
    msh = meshio.read("ss.msh"); assert np.abs(msh.points - x).max() < 1e-12


    def tris(name):
        i = msh.field_data[name][0]
        return np.vstack([c.data[t_ == i] for c, t_ in zip(msh.cells, msh.cell_data["gmsh:physical"]) if c.type == "triangle6"])


    TS, TM = tris("SEAM_S"), tris("SEAM_M")
    S = np.unique(TS); n = len(S)
    dof = {c: -np.ones(len(x), int) for c in "XYZ"}
    for c in "XYZ":
        dof[c][m["n_D" + c]] = m["d_D" + c]
    assert all((dof[c][S] >= 0).all() for c in "XYZ")


    def shp(r, s_):
        t = 1 - r - s_
        return (np.array([t * (2 * t - 1), r * (2 * r - 1), s_ * (2 * s_ - 1), 4 * t * r, 4 * r * s_, 4 * s_ * t]),
                np.array([1 - 4 * t, 4 * r - 1, 0, 4 * (t - r), 4 * s_, -4 * s_]), np.array([1 - 4 * t, 0, 4 * s_ - 1, -4 * r, 4 * r, 4 * (t - s_)]))


    cen = x[TM[:, :3]][:, :, [0, 2]].mean(1); Mi = np.zeros((n, 6), int); W = np.zeros((n, 6))
    for k, p in enumerate(x[S][:, [0, 2]]):
        best = None
        for e in np.argsort(np.hypot(*(cen - p).T))[:12]:
            X = x[TM[e]][:, [0, 2]]; r, s_ = 1 / 3, 1 / 3
            for _ in range(30):
                Nn, dr, ds = shp(r, s_); dx = np.linalg.solve(np.array([dr @ X, ds @ X]).T, -(Nn @ X - p)); r += dx[0]; s_ += dx[1]
                if np.abs(dx).max() < 1e-13:
                    break
            mn = min(r, s_, 1 - r - s_)
            if best is None or mn > best[0]:
                best = (mn, e, r, s_)
            if mn > -1e-9:
                break
        assert best[0] > -1e-6; W[k] = shp(best[2], best[3])[0]; Mi[k] = TM[best[1]]
    assert np.abs((W[..., None] * x[Mi][:, :, [0, 2]]).sum(1) - x[S][:, [0, 2]]).max() < 1e-9
    # B: rows 3k + c (c = 0 x, 1 y, 2 z)
    ri, ci, vi = [], [], []
    for c, C in enumerate("XYZ"):
        ri += [3 * np.arange(n) + c]; ci += [dof[C][S]]; vi += [np.ones(n)]
        ri += [np.repeat(3 * np.arange(n) + c, 6)]; ci += [dof[C][Mi].ravel()]; vi += [-W.ravel()]
    B = sp.csr_matrix((np.concatenate(vi), (np.concatenate(ri), np.concatenate(ci))), shape=(3 * n, N))
    f = {k: m[k] for k in ("f_pre", "f_sh", "f_pr")}
    from dual_cache import assembly_identity, cached_response, store_response
    identity = assembly_identity({key: m[key] for key in ("dim", "val", "rows", "cols")},
                                 B, f, Path(__file__))
    hp = SCR / f"ss_H-v2-{identity}.npz"
    cached = cached_response(hp, identity, n, f)
    if cached is not None:
        H, gx = cached
    else:
        t0 = time.time()
        K = sp.coo_matrix((m["val"], (m["rows"], m["cols"])), shape=(N, N)).tocsc()
        assert abs(K - K.T).max() < 1e-6 * abs(K).max(), "K not symmetric"
        lu = spla.splu(K, permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True)); print("LU %.0f s, fill %d" % (time.time() - t0, lu.L.nnz + lu.U.nnz), flush=True)
        gx = {k: B @ lu.solve(v) for k, v in f.items()}
        H = np.zeros((3 * n, 3 * n)); BT = B.T.tocsc()
        for a in range(0, 3 * n, 400):
            H[:, a:a + 400] = B @ lu.solve(BT[:, a:a + 400].toarray())
            print("H cols %d/%d  %.0f s" % (min(a + 400, 3 * n), 3 * n, time.time() - t0), flush=True)
        H = 0.5 * (H + H.T)
        store_response(hp, identity, n, H, gx)
    print("H ready: n", n, "diag y median %.3g m/N" % np.median(np.diag(H)[1::3]), flush=True)

    IX, IY, IZ = 3 * np.arange(n), 3 * np.arange(n) + 1, 3 * np.arange(n) + 2


    def solve_step(gext, gprev_t, lam, MU, r, tol=1.0, itmax=80):
        """Alart-Curnier semismooth Newton. lam = (t_x, -p, t_z) per node (force on slave). Returns lam, g, info."""
        def resid(l):
            g = gext + H @ l
            p = -l[IY]; h = -g[IY]; sig = p - r * h
            t = np.stack([l[IX], l[IZ]], 1); s = np.stack([g[IX], g[IZ]], 1) - gprev_t
            tau = t - r * s; tn = np.hypot(*tau.T); b = MU * np.maximum(sig, 0.)
            closed = sig > 0; stick = closed & (tn <= b); slip = closed & ~stick
            F = np.zeros(3 * n)
            F[IY] = np.where(closed, r * h, p)
            nv = tau / np.maximum(tn, 1e-300)[:, None]
            Ft = np.where(stick[:, None], r * s, np.where(slip[:, None], t - b[:, None] * nv, t))
            F[IX] = Ft[:, 0]; F[IZ] = Ft[:, 1]
            return F, g, (closed, stick, slip, nv, tn, b, tau)
        F, g, st = resid(lam); hist = []
        for it in range(itmax):
            nf = np.abs(F).max(); hist.append(nf)
            if nf < tol:
                break
            closed, stick, slip, nv, tn, b, tau = st
            J = np.zeros((3 * n, 3 * n))
            # normal rows
            J[IY[closed]] = -r * H[IY[closed]]
            J[IY[~closed], IY[~closed]] = -1.
            # tangential rows, open: F = t
            op = ~closed
            J[IX[op], IX[op]] = 1.; J[IZ[op], IZ[op]] = 1.
            # stick: F = r s
            J[IX[stick]] = r * H[IX[stick]]; J[IZ[stick]] = r * H[IZ[stick]]
            # slip: F = t - b nv;  d tau = E_t - r H_t ;  d sig = -e_y + r H_y ; d b = mu d sig
            k = np.where(slip)[0]
            if len(k):
                Ht = np.stack([H[IX[k]], H[IZ[k]]], 1)                        # (k, 2, 3n)
                dtau = -r * Ht; dtau[np.arange(len(k)), 0, IX[k]] += 1.; dtau[np.arange(len(k)), 1, IZ[k]] += 1.
                dsig = r * H[IY[k]]; dsig[np.arange(len(k)), IY[k]] -= 1.
                nk = nv[k]; P_ = np.eye(2)[None] - nk[:, :, None] * nk[:, None, :]
                Jt = -MU * nk[:, :, None] * dsig[:, None, :] - (b[k] / tn[k])[:, None, None] * np.einsum("kab,kbj->kaj", P_, dtau)
                Jt[np.arange(len(k)), 0, IX[k]] += 1.; Jt[np.arange(len(k)), 1, IZ[k]] += 1.
                J[IX[k]] = Jt[:, 0]; J[IZ[k]] = Jt[:, 1]
            dl = sla.solve(J, -F, check_finite=False)
            a = 1.; m0 = (F ** 2).sum()
            while a > 1e-4:
                F2, g2, st2 = resid(lam + a * dl)
                if (F2 ** 2).sum() < (1 - 1e-4 * a) * m0:
                    break
                a *= 0.5
            lam = lam + a * dl; F, g, st = F2, g2, st2
        closed, stick, slip = st[0], st[1], st[2]
        return lam, g, dict(it=it, resid=float(np.abs(F).max()), hist=hist, closed=int(closed.sum()), stick=int(stick.sum()), slip=int(slip.sum()))


    def run(MU, path):
        r = 1.0 / np.median(np.diag(H)[IY])                   # augmentation ~ local normal stiffness
        fq, fp = G["Q_HALF"] / G["Q_I0"], G["PRY_HALF"] / G["PRY_I0"]
        steps = [(a, 0., 0., "pre") for a in (0.25, 0.5, 0.75, 1.0)] + [(1., a, a, "load") for a in (0.25, 0.5, 0.75, 1.0)]
        for cyc in range(3):
            steps += [(1., 1 + (fq - 1) * a, 1 + (fp - 1) * a, "unload%d" % cyc) for a in (0.5, 1.0)]
            steps += [(1., fq + (1 - fq) * a, fp + (1 - fp) * a, "reload%d" % cyc) for a in (0.5, 1.0)]
        lam = np.zeros(3 * n); gprev = np.zeros((n, 2)); out = {"S": S, "W": W, "Mi": Mi, "mu": MU, "r": r}
        for k, (ap, aq, apr, lab) in enumerate(steps):
            if MU == 0 and lab != "pre":
                break
            gext = ap * gx["f_pre"] + aq * gx["f_sh"] + apr * gx["f_pr"]
            t0 = time.time()
            lam, g, info = solve_step(gext, gprev, lam, MU, r)
            gprev = np.stack([g[IX], g[IZ]], 1)
            print("mu %.2f step %2d %-8s pre %.2f q %.3f pry %.3f | it %2d resid %.2e N  closed %d stick %d slip %d  sumP %.0f sumTx %.0f  %.0f s" % (
                MU, k, lab, ap, aq, apr, info["it"], info["resid"], info["closed"], info["stick"], info["slip"], -lam[IY].sum(), lam[IX].sum(),
                time.time() - t0), flush=True)
            out[f"lam_{k}"] = lam.copy(); out[f"g_{k}"] = g.copy(); out[f"info_{k}"] = np.array([info["it"], info["resid"], info["closed"], info["stick"], info["slip"]])
            out[f"lab_{k}"] = np.array(lab); out[f"fac_{k}"] = np.array([ap, aq, apr])
            np.savez(path, nsteps=k + 1, **out)



    mus = [float(a) for a in sys.argv[1:]] or [0.0, 0.3]
    for MU in mus:
        run(MU, "out_ss_dual_mu%s.npz" % ("%g" % MU).replace(".", ""))


if __name__ == "__main__":
    main()
