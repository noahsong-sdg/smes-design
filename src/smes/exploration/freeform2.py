"""Free-form coils without constraints: size and current are removed by scaling, so each shape gives one number (A.m at E0, B0).

E = e lam I^2 and Bmax = b I / lam. Thus lam^3 = E0 b^2 / (e B0^2), I = B0 lam / b and A.m = l lam I. The pack current density is
held at J0 with a penalty. Optimizer: L-BFGS-B. The circle family uses the same code with the gradients of all shape terms set to zero.
"""

from smes.exploration.files import open_output
import json
import math
import sys
import time
import numpy as np
import casadi as ca
from scipy.optimize import minimize
from multiprocessing import Pool
from smes.exploration import freeform as F

E0, B0, J0 = F.E0, F.B0, F.J0

def build(N, K, m=3, zero=False):
    M = F.Model(N, K, m)
    nc = 3 * (2 * m + 1)
    x = ca.MX.sym('x', N * (nc + 1) + 1)
    co = [ca.reshape(x[i * nc:(i + 1) * nc], 2 * m + 1, 3) for i in range(N)]
    I = x[N * nc:N * nc + N]
    tot = ca.sum1(ca.sqrt(I ** 2 + 1e-08))
    I = I / tot
    a0 = ca.exp(x[-1])
    s2 = a0 ** 2
    e = M.expr([c / a0 for c in co], [I[i] for i in range(N)],
               current_density=1000000.0 / (math.pi * 1.0))
    en = e['E'] * a0
    b = 0.02 * ca.logsumexp(e['Bn'] / 0.02 / ca.mmax(e['Bn'])) * ca.mmax(e['Bn']) / a0
    l = e['am'] * a0
    lam = (E0 * b ** 2 / (en * B0 ** 2)) ** (1 / 3)
    It = B0 * lam / b
    am = l * lam * It
    J = It * 1000000.0 / (math.pi * s2 * lam ** 2)
    pen = 20 * ca.fmax(ca.log(J / J0), 0) ** 2 + 5 * ca.sumsqr(ca.fmax(e['cur'] - 0.9, 0))
    if N > 1:
        pen += 20 * ca.sumsqr(ca.fmax(-e['dist'] * a0 * lam / 1.0 + 0, 0))
    rmax = ca.vertcat(*[ca.sqrt(ca.sum2(c ** 2)) for c in e['r']]) * a0 * lam
    pen += 2 * ca.sumsqr(ca.fmax(rmax - 3.0, 0)) / K
    if zero:
        pen += 50 * ca.sumsqr(e['mom']) * a0 ** 4 * lam ** 4 * It ** 2 / 30 ** 2
    f = ca.log(am) + pen
    mask = np.zeros(N * (nc + 1) + 1)
    mask[N * nc:] = 1
    return (ca.Function('f', [x], [f, ca.gradient(f, x), am, pen, J, lam, It, ca.mmin(e['dist']) * a0 * lam if N > 1 else ca.DM(1), ca.norm_2(e['mom'].T) * a0 ** 2 * lam ** 2 * It]), nc)

def circle_vars(N, v, m=3):
    """7 N + N + 1 circle variables -> free variables, with the chain matrix by finite structure (analytic Jacobian through CasADi)."""
    return ca.vertcat(*[ca.reshape(F.circ_sym(v[i * 7:(i + 1) * 7], m), -1, 1) for i in range(N)], v[7 * N:])

def job(a):
    N, zero, fam, name, cs, seed = a; rng = np.random.default_rng(seed); f, nc = build(N, 32, zero=zero); t0 = time.time()
    lag = math.log(.11); v0 = np.concatenate([np.concatenate([np.r_[c, n / np.linalg.norm(n), R] for c, n, R, I in cs]), [I for *_, I in cs], [lag]])
    if fam == "circle":
        v = ca.MX.sym("v", v0.size); X = circle_vars(N, v); g = ca.Function("g", [v], [X, ca.jacobian(X, v)])
        def fun(q): xx, Jc = g(q); o = f(xx); return float(o[0]), (np.array(Jc.T @ o[1])).ravel()
        x0 = v0
    else:
        x0 = np.concatenate([np.concatenate([F.circ(c, n, R).ravel(order="F") for c, n, R, I in cs]), [I for *_, I in cs], [lag]]); x0[:N * nc] += rng.normal(0, .04, N * nc) * np.tile(np.r_[1, 1, .5, .3, 1, .5, .3], 3 * N)
        def fun(q): o = f(q); return float(o[0]), np.array(o[1]).ravel()
    def safe(q):
        a, b = fun(q); return (a, b) if np.isfinite(a) and np.isfinite(b).all() else (1e3, np.zeros_like(q))
    x = x0
    for _ in range(3):
        r = minimize(safe, x, jac=True, method="L-BFGS-B", options=dict(maxiter=500, maxfun=900)); x = r.x
        if time.time() - t0 > 240: break
    X = np.array(g(x)[0]).ravel() if fam == "circle" else x; o = [float(q) for q in f(X)[2:]]; f2, _ = build(N, 64, zero=zero); o2 = [float(q) for q in f2(X)[2:]]
    return dict(N=N, zero=zero, fam=fam, start=name, am=o[0], pen=o[1], J=o[2], lam=o[3], I=o[4], dist=o[5], mom=o[6], am64=o2[0], x=X.tolist(), v=x.tolist() if fam == "circle" else None, sec=time.time() - t0)

def main():
    f, nc = build(2, 24)
    rng = np.random.default_rng(0)
    x = np.concatenate([F.circ(np.zeros(3), np.array([0, 0, 1.]), 1.3).ravel(order="F"), F.circ(np.array([0, 0, .6]), np.array([0, .1, 1.]), 1.1).ravel(order="F"), [1, .8], [math.log(.1)]])
    x += rng.normal(0, .01, x.size)
    v = rng.normal(size=x.size)
    h = 1e-6
    print("gradient check", float(f(x + h * v)[0] - f(x - h * v)[0]) / (2 * h) / float(np.array(f(x)[1]).ravel() @ v) - 1, flush=True)
    jobs = [(N, z, fam, nm, cs, 10 * k + 1) for z in (False, True) for N in (1, 2, 4, 6) if not (z and N == 1) for k, (nm, cs) in enumerate(F.starts(N, z, np.random.default_rng(N))) for fam in ("circle", "free")]
    R = []
    with Pool(3) as p:
        for r in p.imap_unordered(job, jobs, chunksize=1): R.append(r); json.dump(R, open_output("freeform2.json", "w"))
        J2 = []
        for z in (False, True):
            for N in (1, 2, 4, 6):
                w = [r for r in R if r["N"] == N and r["zero"] == z and r["fam"] == "circle" and r["pen"] < .02]
                if w: b = min(w, key=lambda r: r["am"]); q = b["v"]; cs = [(np.array(q[i * 7:i * 7 + 3]), np.array(q[i * 7 + 3:i * 7 + 6]), q[i * 7 + 6], q[7 * N + i]) for i in range(N)]; J2 += [(N, z, "free", "best circle", cs, s) for s in (3, 4, 5)]
        for r in p.imap_unordered(job, J2, chunksize=1): R.append(r)
    json.dump(R, open_output("freeform2.json", "w"))
    for z in (False, True):
        for N in (1, 2, 4, 6):
            for fam in ("circle", "free"):
                al = [r for r in R if r["N"] == N and r["zero"] == z and r["fam"] == fam]; w = [r for r in al if r["pen"] < .02]
                if w: b = min(w, key=lambda r: r["am"]); print("zero moment" if z else "no stray limit", N, fam, "MA.m %.2f (64 points %.2f)" % (b["am"], b["am64"]), b["start"], "J %.0f I %.2f pen %.4f" % (b["J"] / 1e6, b["I"], b["pen"]), len(w), "of", len(al))
    from smes.exploration import solfast as S
    best = min((math.pi * (1 + a) * r1 * NI / 1e6, a, b) for a in np.linspace(1.03, 3, 80) for b in np.geomspace(.08, 3, 80) for q in [[float(np.exp(s.ev(math.log(a), math.log(b)))) for s in S.SP]] for r1 in [(E0 * q[1] ** 2 / (q[0] * B0 ** 2)) ** (1 / 3)] for NI in [B0 * r1 / q[1]] if NI / ((a - 1) * 2 * b * r1 ** 2) <= J0)
    print("best rectangular-section solenoid, same E, B, J: %.2f MA.m, alpha %.2f beta %.2f" % best)

if __name__ == '__main__':
    main()
