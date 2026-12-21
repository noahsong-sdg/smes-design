"""Free-form coils: minimise ampere-metres at a fixed energy, peak field and pack current density.

Filament model with a finite section (Hurwitz and Landreman form): delta = a^2 / sqrt(e) for a circular section of radius a, with the
logarithmic part of the self term removed before the sum and added as an exact value. Derivatives: CasADi. Optimizer: IPOPT.
Families: circles (position, direction, radius and current free) and Fourier curves (order 3, all free). Same constraints for both.
  python freeform.py test | run
"""

from smes.exploration.files import open_output
import json
import math
import sys
import time
import casadi as ca
import numpy as np
from smes.integrated.architectures import axisym as X
from scipy.special import ellipk, ellipe

MU0 = 4e-7 * math.pi

E0, B0, J0 = 100e6, 6.0, 60e6

class Model:

    def __init__(s, N, K, order=3):
        (s.N, s.K, s.m) = (N, K, order)
        p = 2 * math.pi * np.arange(K) / K
        s.dp = 2 * math.pi / K
        n = np.arange(1, order + 1)
        s.F = np.hstack([np.ones((K, 1)), np.cos(np.outer(p, n)), np.sin(np.outer(p, n))])
        s.F1 = np.hstack([np.zeros((K, 1)), -n * np.sin(np.outer(p, n)), n * np.cos(np.outer(p, n))])
        s.F2 = np.hstack([np.zeros((K, 1)), -n ** 2 * np.cos(np.outer(p, n)), -n ** 2 * np.sin(np.outer(p, n))])
        s.D2 = 2 - 2 * np.cos(p[:, None] - p[None, :])

    def expr(s, co, I, current_density=J0):
        """co: list of (2m+1) x 3 coefficient matrices (m). I: list of currents in MA."""
        K = s.K
        one = np.ones((1, K))
        r = [s.F @ c for c in co]
        r1 = [s.F1 @ c for c in co]
        r2 = [s.F2 @ c for c in co]
        sp = [ca.sqrt(ca.sum2(q ** 2)) for q in r1]
        L = [ca.sum1(q) * s.dp for q in sp]
        a2 = [ca.sqrt(i * i + 1e-06) * 1000000.0 / current_density / math.pi for i in I]
        dl = [q / math.sqrt(math.e) for q in a2]
        E = 0
        B = [ca.MX.zeros(K, 3) for _ in co]
        dist = []
        for i in range(s.N):
            for j in range(s.N):
                d = [ca.mtimes(r[i][:, k], one) - ca.mtimes(one.T, r[j][:, k].T) for k in range(3)]
                d2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2
                t = [ca.mtimes(one.T, r1[j][:, k].T) for k in range(3)]
                g = [t[1] * d[2] - t[2] * d[1], t[2] * d[0] - t[0] * d[2], t[0] * d[1] - t[1] * d[0]]
                if i != j:
                    w = 1 / ca.sqrt(d2 + 0.5 * (dl[i] + dl[j]))
                    if i < j:
                        E += I[i] * I[j] * ca.sum1(ca.sum2(r1[i] @ r1[j].T * w)) * s.dp ** 2
                        dist.append(-0.05 * ca.logsumexp(ca.reshape(-ca.sqrt(d2 + 1e-06) / 0.05, -1, 1)) - ca.sqrt(a2[i]) - ca.sqrt(a2[j]))
                    w3 = 1 / (d2 + dl[j]) ** 1.5
                    for k in range(3):
                        B[i][:, k] += I[j] * ca.sum2(g[k] * w3) * s.dp
                else:
                    v2 = sp[i] ** 2
                    den = ca.mtimes(v2, one) * s.D2 + dl[i]
                    lg = ca.log(64 * v2 / dl[i])
                    E += 0.5 * I[i] ** 2 * (ca.sum1(ca.sum2(r1[i] @ r1[i].T / ca.sqrt(d2 + dl[i]) - ca.mtimes(v2, one) / ca.sqrt(den))) * s.dp ** 2 + ca.sum1(sp[i] * lg) * s.dp)
                    w3 = 1 / (d2 + dl[i]) ** 1.5
                    cr = ca.cross(r1[i], r2[i], 2)
                    for k in range(3):
                        B[i][:, k] += I[i] * (ca.sum2(g[k] * w3 - 0.5 * ca.mtimes(cr[:, k], one) * s.D2 / den ** 1.5) * s.dp + 0.5 * cr[:, k] / sp[i] ** 3 * (lg - 2))
        E = E * 100000.0
        Bn = [ca.sqrt(ca.sum2(b ** 2) + 1e-08) * 0.1 + 0.2 * ca.sqrt(i * i + 1e-06) / ca.sqrt(a) for (b, i, a) in zip(B, I, a2)]
        cur = [ca.sqrt(ca.sum2(ca.cross(r1[i], r2[i], 2) ** 2) + 1e-09) / sp[i] ** 3 * ca.sqrt(a2[i]) for i in range(s.N)]
        mom = sum((I[i] * 0.5 * ca.sum1(ca.cross(r[i], r1[i], 2)) * s.dp for i in range(s.N)))
        am = sum((ca.sqrt(I[i] ** 2 + 1e-08) * L[i] for i in range(s.N)))
        return dict(E=E, Bc=[ca.sqrt(ca.sum2(b ** 2)) * 0.1 for b in B], Bn=ca.vertcat(*Bn), am=am, cur=ca.vertcat(*cur), dist=ca.vertcat(*dist) if dist else None, mom=mom, r=r)

def circ(center, normal, R, m=3):
    n = normal / np.linalg.norm(normal); u = np.cross(n, [.3, .5, .8]); u /= np.linalg.norm(u); v = np.cross(n, u)
    c = np.zeros((2 * m + 1, 3)); c[0], c[1], c[m + 1] = center, R * u, R * v; return c

def circ_sym(q, m=3):
    """7 numbers: centre (3), normal (3), radius -> coefficients (symbolic)."""
    n = q[3:6] / ca.sqrt(ca.sumsqr(q[3:6])); e = ca.DM([.3, .5, .8]); u = ca.cross(n, e); u = u / ca.sqrt(ca.sumsqr(u)); v = ca.cross(n, u)
    rows = [q[0:3].T, (q[6] * u).T] + [ca.MX.zeros(1, 3)] * (m - 1) + [(q[6] * v).T] + [ca.MX.zeros(1, 3)] * (m - 1)
    return ca.vertcat(*rows)

def solve(N, K, fam, start, zero_moment, iters=400, m=3):
    M = Model(N, K, m); nv = 7 if fam == "circle" else 3 * (2 * m + 1); x = ca.MX.sym("x", N * (nv + 1)); co, I = [], []
    for i in range(N):
        b = x[i * (nv + 1):(i + 1) * (nv + 1)]; I.append(b[nv]); co.append(circ_sym(b[:7], m) if fam == "circle" else ca.reshape(b[:nv], 2 * m + 1, 3))
    e = M.expr(co, I); g = [e["E"] / E0 - 1, e["Bn"] / B0 - 1, e["cur"] - .9]; lb = [0] + [-1e9] * (2 * N * K); ub = [0] + [0] * (2 * N * K)
    if N > 1: g.append(e["dist"]); nd = N * (N - 1) // 2; lb += [0] * nd; ub += [1e9] * nd
    if zero_moment: g.append(e["mom"].T / 10); lb += [0] * 3; ub += [0] * 3
    if fam == "circle":
        for i in range(N): g.append(ca.sumsqr(x[i * 8 + 3:i * 8 + 6]) - 1); lb.append(0); ub.append(0)
    s = ca.nlpsol("s", "ipopt", dict(x=x, f=e["am"] / 50, g=ca.vertcat(*g)), dict(ipopt=dict(hessian_approximation="limited-memory", max_iter=iters, print_level=0, tol=1e-5, acceptable_tol=1e-4, limited_memory_max_history=25, max_wall_time=400.), print_time=0))
    sol = s(x0=start, lbg=lb, ubg=ub); gv = np.array(sol["g"]).ravel(); viol = float(max((np.array(lb) - gv).max(), (gv - np.array(ub)).max()))
    return np.array(sol["x"]).ravel(), float(sol["f"]) * 50, viol

def starts(N, zero, rng):
    out = []; R = 1.3
    z = np.linspace(-.5, .5, N) * .45 * N
    sg = np.ones(N)
    out.append(("stack", [(np.array([0, 0, z[i]]), np.array([0, 0, 1.]), R, 9. / N) for i in range(N)]))
    if N >= 3:
        Rt = .62 * N / 2.6; th = 2 * math.pi * np.arange(N) / N
        out.append(("toroid", [(np.array([Rt * math.cos(t), Rt * math.sin(t), 0]), np.array([-math.sin(t), math.cos(t), 0.]), .75, 12. / N) for t in th]))
    if N >= 2:
        Rs = [.9 if i % 2 == 0 else 1.6 for i in range(N)]
        out.append(("nested", [(np.array([0, 0, (i - (N - 1) / 2) * .3]), np.array([0, 0, 1.]), Rs[i], (9. if i % 2 == 0 else (-3. if zero else 6.)) * 2 / N) for i in range(N)]))
        n2 = math.ceil(N / 2)
        out.append(("cluster", [(np.array([1.1 * (i % 2) * 2 - 1.1, (i // 2 - (n2 - 1) / 2) * 2.2, 0]), np.array([0, 0, 1. if (i % 2 + i // 2) % 2 == 0 else -1.]), .9, 14. / N) for i in range(N)]))
    for k in range(2):
        out.append((f"random{k}", [(rng.normal(0, 1, 3) * np.array([1.5, 1.5, 1.5]), rng.normal(0, 1, 3), rng.uniform(.6, 1.4), 10. / N * rng.choice([-1, 1])) for _ in range(N)]))
    return out

def pack(fam, coils, rng=None, m=3):
    v = []
    for c, n, R, I in coils:
        if fam == "circle": v += list(c) + list(n / np.linalg.norm(n)) + [R, I]
        else:
            q = circ(c, n, R, m)
            if rng is not None: q = q + rng.normal(0, .06, q.shape)
            v += list(q.ravel(order="F")) + [I]
    return np.array(v)

def ev(N, K, fam, x, m=3):
    nv = 7 if fam == "circle" else 3 * (2 * m + 1); M = Model(N, K, m); co, I = [], []
    for i in range(N):
        b = ca.DM(x[i * (nv + 1):(i + 1) * (nv + 1)]); I.append(b[nv]); co.append(circ_sym(b[:7], m) if fam == "circle" else ca.reshape(b[:nv], 2 * m + 1, 3))
    e = M.expr([ca.MX(c) for c in co], [ca.MX(i) for i in I])
    f = ca.Function("f", [], [e["E"], ca.mmax(e["Bn"]), e["am"], ca.mmin(e["dist"]) if N > 1 else 0, ca.norm_2(e["mom"].T)]); return [float(q) for q in f()["o0"].full().ravel()] + [float(f()[k]) for k in ("o1", "o2", "o3", "o4")]

def test():
    res = {}
    (R, I, a) = (1.3, 2.0, math.sqrt(2000000.0 / current_density / math.pi))
    e = ev(1, 48, 'circle', pack('circle', [(np.zeros(3), np.array([0, 0.6, 0.8]), R, I)]))
    Lx = MU0 * R * (math.log(8 * R / a) - 1.75)
    res['self inductance of a ring'] = e[0] / (0.5 * Lx * (I * 1000000.0) ** 2) - 1
    c1 = [(np.zeros(3), np.array([0, 0.6, 0.8]), 1.3, 2.0), (np.array([0, 0.6, 0.8]) * 0.9, np.array([0, 0.6, 0.8]), 1.0, 1.5)]
    e2 = ev(2, 48, 'circle', pack('circle', c1))
    q = [ev(1, 48, 'circle', pack('circle', [c]))[0] for c in c1]
    d = [math.sqrt(i * 1000000.0 / current_density / math.pi) ** 2 / math.sqrt(math.e) for i in (2, 1.5)]
    k2 = lambda A, B, z2: 4 * A * B / ((A + B) ** 2 + z2)
    m = k2(1.3, 1.0, 0.81)
    k = math.sqrt(m)
    Mx = MU0 * math.sqrt(1.3) * ((2 / k - k) * ellipk(m) - 2 / k * ellipe(m))
    res['mutual inductance of two coaxial rings'] = (e2[0] - sum(q)) / (Mx * 2000000.0 * 1500000.0) - 1
    M_ = Model(1, 48)
    ex = M_.expr([ca.MX(circ(np.zeros(3), np.array([0, 0, 1.0]), R))], [ca.MX(2.0)])
    bc = float(ca.Function('f', [], [ex['Bc'][0][0]])()['o0'])
    res['section-average self field of a ring'] = bc / (MU0 * 2000000.0 / (4 * math.pi * R) * (math.log(8 * R / a) - 0.75)) - 1
    rng = np.random.default_rng(1)
    N = 2
    x = ca.MX.sym('x', N * 22)
    co = [ca.reshape(x[i * 22:i * 22 + 21], 7, 3) for i in range(N)]
    e = Model(N, 24).expr(co, [x[21], x[43]])
    x0 = pack('free', c1, rng)
    for nm in ('E', 'am'):
        f = ca.Function('f', [x], [e[nm]])
        g = np.array(ca.Function('g', [x], [ca.gradient(e[nm], x)])(x0)).ravel()
        v = rng.normal(size=x0.size)
        h = 1e-05
        res[f'gradient {nm}'] = float((float(f(x0 + h * v)) - float(f(x0 - h * v))) / (2 * h) / (g @ v) - 1)
    f = ca.Function('f', [x], [ca.sumsqr(e['Bn'])])
    g = np.array(ca.Function('g', [x], [ca.gradient(ca.sumsqr(e['Bn']), x)])(x0)).ravel()
    res['gradient B'] = float((float(f(x0 + h * v)) - float(f(x0 - h * v))) / (2 * h) / (g @ v) - 1)
    return res

def job(a):
    N, zero, fam, name, x0, K, prev = a
    try: x, f, v = solve(N, K, fam, x0, zero, 400)
    except Exception as ex: return dict(N=N, zero=zero, fam=fam, start=name, err=str(ex)[:100])
    e = ev(N, K, fam, x); ef = ev(N, 2 * K, fam, x)
    return dict(N=N, zero=zero, fam=fam, start=name, am=f, viol=v, x=x.tolist(), coarse=e, fine=ef)

def main():
    if sys.argv[1] == "test": print(json.dumps(test(), indent=1)); sys.exit()
    from multiprocessing import Pool
    rng = np.random.default_rng(5)
    jobs = []
    t0 = time.time()
    for zero in (False, True):
        for N in (1, 2, 4, 6):
            if zero and N < 2: continue
            for nm, cs in starts(N, zero, rng):
                if zero and nm == "stack": continue
                jobs.append((N, zero, "circle", nm, pack("circle", cs), 32, None)); jobs.append((N, zero, "free", nm, pack("free", cs, rng), 32, None))
    with Pool(2) as p: R = p.map(job, jobs, chunksize=1)
    json.dump(dict(rows=R, test=test(), sec=time.time() - t0), open_output("freeform.json", "w"))
    B = []
    J2 = []
    for zero in (False, True):
        for N in (1, 2, 4, 6):
            w = [r for r in R if r["N"] == N and r["zero"] == zero and r.get("viol", 1) < 3e-3 and r["fam"] == "circle"]
            if not w: continue
            b = min(w, key=lambda r: r["am"]); cs = [(np.array(b["x"][i * 8:i * 8 + 3]), np.array(b["x"][i * 8 + 3:i * 8 + 6]), b["x"][i * 8 + 6], b["x"][i * 8 + 7]) for i in range(N)]
            J2 += [(N, zero, "free", "best circle", pack("free", cs, rng if k else None), 32, None) for k in (0, 1)]
    with Pool(2) as p: R += p.map(job, J2, chunksize=1)
    for zero in (False, True):
        for N in (1, 2, 4, 6):
            for fam in ("circle", "free"):
                w = [r for r in R if r["N"] == N and r["zero"] == zero and r["fam"] == fam and r.get("viol", 1) < 3e-3]
                if w:
                    b = min(w, key=lambda r: r["am"]); print("zero moment" if zero else "no stray limit", N, fam, b["start"], "MA.m %.2f" % b["am"], "E fine/coarse %.4f B fine %.3f" % (b["fine"][0] / b["coarse"][0], b["fine"][1]), len(w), "ok")
                else: print(zero, N, fam, "no feasible result", len([r for r in R if r["N"] == N and r["zero"] == zero and r["fam"] == fam]))
    json.dump(dict(rows=R, test=test(), sec=time.time() - t0), open_output("freeform.json", "w"))

if __name__ == '__main__':
    main()
