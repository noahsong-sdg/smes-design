"""Wedged-leg friction, step 3 (host): exact interface solve of the nose / bucking-cylinder contact with Coulomb friction, on the
condensed flexibility from leg_mat.comm (same method as the seam, ss_dual.py; see its docstring).
  g = g_ext + H l   (local frame per nose slave node: c0 circumferential, c1 normal (slave -> master), c2 z)
Path: cool-down (2 steps), Lorentz 0 -> I0 (4), then 3 cycles I0 -> 0.5 I0 (Lorentz x 0.25) -> I0 (2 + 2 steps).
On z = 0 (symmetry plane, DZ imposed on both sides) the z-tangent traction is zero by symmetry and that row is dropped.
  python leg_dual.py [mu ...] -> out_leg_dual_mu<mu>.npz"""
from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    import sys, time
    import numpy as np, scipy.linalg as sla

    z = np.load("out_leg_H.npz"); H = z["H"]; n = len(z["S"]); symz = z["symz"]; assert int(z["done"]) == 3 * n, "H incomplete"
    H = 0.5 * (H + H.T)
    e = np.load("out_leg_ext.npz"); gx = {"th": e["g_th"], "lor": e["g_lor"]}
    IX, IY, IZ = 3 * np.arange(n), 3 * np.arange(n) + 1, 3 * np.arange(n) + 2
    zfree = ~symz


    def solve_step(gext, gprev_t, lam, MU, r, tol=1.0, itmax=100):
        def resid(l):
            g = gext + H @ l
            p = -l[IY]; h = -g[IY]; sig = p - r * h
            t = np.stack([l[IX], l[IZ] * zfree], 1); s = (np.stack([g[IX], g[IZ]], 1) - gprev_t) * np.stack([np.ones(n), zfree], 1)
            tau = t - r * s; tn = np.hypot(*tau.T); b = MU * np.maximum(sig, 0.)
            closed = sig > 0; stick = closed & (tn <= b); slip = closed & ~stick
            F = np.zeros(3 * n)
            F[IY] = np.where(closed, r * h, p)
            nv = tau / np.maximum(tn, 1e-300)[:, None]
            Ft = np.where(stick[:, None], r * s, np.where(slip[:, None], t - b[:, None] * nv, t))
            F[IX] = Ft[:, 0]; F[IZ] = np.where(zfree, Ft[:, 1], l[IZ])
            return F, g, (closed, stick, slip, nv, tn, b, tau)
        F, g, st = resid(lam); hist = []
        for it in range(itmax):
            nf = np.abs(F).max(); hist.append(nf)
            if nf < tol:
                break
            closed, stick, slip, nv, tn, b, tau = st
            J = np.zeros((3 * n, 3 * n))
            J[IY[closed]] = -r * H[IY[closed]]
            J[IY[~closed], IY[~closed]] = -1.
            op = ~closed
            J[IX[op], IX[op]] = 1.; J[IZ[op], IZ[op]] = 1.
            J[IX[stick]] = r * H[IX[stick]]; J[IZ[stick]] = r * H[IZ[stick]]
            k = np.where(slip)[0]
            if len(k):
                Ht = np.stack([H[IX[k]], H[IZ[k]] * zfree[k][:, None]], 1)
                dtau = -r * Ht; dtau[np.arange(len(k)), 0, IX[k]] += 1.; dtau[np.arange(len(k)), 1, IZ[k]] += zfree[k]
                dsig = r * H[IY[k]]; dsig[np.arange(len(k)), IY[k]] -= 1.
                nk = nv[k]; P_ = np.eye(2)[None] - nk[:, :, None] * nk[:, None, :]
                Jt = -MU * nk[:, :, None] * dsig[:, None, :] - (b[k] / tn[k])[:, None, None] * np.einsum("kab,kbj->kaj", P_, dtau)
                Jt[np.arange(len(k)), 0, IX[k]] += 1.; Jt[np.arange(len(k)), 1, IZ[k]] += 1.
                J[IX[k]] = Jt[:, 0]; J[IZ[k]] = Jt[:, 1]
            sz = np.where(symz)[0]                                   # z-tangent rows on z = 0: F = t_z
            J[IZ[sz]] = 0.; J[IZ[sz], IZ[sz]] = 1.
            dl = sla.solve(J, -F, check_finite=False)
            a = 1.; m0 = (F ** 2).sum()
            while a > 1e-4:
                F2, g2, st2 = resid(lam + a * dl)
                if (F2 ** 2).sum() < (1 - 1e-4 * a) * m0:
                    break
                a *= 0.5
            lam = lam + a * dl; F, g, st = F2, g2, st2
        closed, stick, slip = st[0], st[1], st[2]
        return lam, g, dict(it=it, resid=float(np.abs(F).max()), closed=int(closed.sum()), stick=int(stick.sum()), slip=int(slip.sum()))


    def steps():
        s = [(0.5, 0., "cool"), (1., 0., "cool")] + [(1., a, "load") for a in (0.25, 0.5, 0.75, 1.0)]
        for c in range(3):
            s += [(1., 1 - 0.75 * a, "unload%d" % c) for a in (0.5, 1.)] + [(1., 0.25 + 0.75 * a, "reload%d" % c) for a in (0.5, 1.)]
        return s


    def run(MU, path):
        r = 1.0 / np.median(np.diag(H)[IY])
        lam = np.zeros(3 * n); gprev = np.zeros((n, 2)); out = {"mu": MU, "r": r}
        for k, (ath, alor, lab) in enumerate(steps()):
            if MU == 0 and k > 5 and lab.startswith("reload1"):
                break                                            # frictionless: path-independent, 1 cycle is enough
            gext = ath * gx["th"] + alor * gx["lor"]; t0 = time.time()
            lam, g, info = solve_step(gext, gprev, lam, MU, r)
            gprev = np.stack([g[IX], g[IZ]], 1)
            print("mu %.2f step %2d %-8s th %.2f lor %.3f | it %2d resid %.2e N closed %d stick %d slip %d  sumP %.0f  sumT(c0) %.0f sumT(z) %.0f  %.0f s" % (
                MU, k, lab, ath, alor, info["it"], info["resid"], info["closed"], info["stick"], info["slip"], -lam[IY].sum(), lam[IX].sum(), lam[IZ].sum(),
                time.time() - t0), flush=True)
            out[f"lam_{k}"] = lam.copy(); out[f"g_{k}"] = g.copy(); out[f"info_{k}"] = np.array([info["it"], info["resid"], info["closed"], info["stick"], info["slip"]])
            out[f"fac_{k}"] = np.array([ath, alor])
            np.savez(path, nsteps=k + 1, **out)



    for MU in [float(a) for a in sys.argv[1:]] or [0.0, 0.3, 0.2]:
        run(MU, "out_leg_dual_mu%s.npz" % ("%g" % MU).replace(".", ""))


if __name__ == "__main__":
    main()
