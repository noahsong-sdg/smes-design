"""3D winding with a bobbin and eight feet, unilateral contact (no tension) at the bobbin. 45 degree sector of the AI design.

Parts: steel bobbin (inner radius, 20 mm), winding pack (homogeneous, orthotropic: hoop 72 GPa, transverse 20 GPa), magnetic body force,
cool-down contraction (pack hoop -2.0e-3, transverse -4.0e-3, steel -3.0e-3, ASSUMED), gravity. One foot holds the bobbin at z = -h.
Contact: node springs (penalty) between bobbin and pack, active set until no spring is in tension. Compared with the bonded state.
"""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from skfem import MeshHex, Basis, ElementHex1, ElementVector, BilinearForm, LinearForm
from smes.exploration import solfast as S
from scipy.interpolate import RegularGridInterpolator as RGI

def run(nr, nth, nz, cool=True, bonded=False, mag=True, feet=True):
    th = np.linspace(0, math.pi / 4, nth + 1); z = np.linspace(-h, h, nz + 1)
    mk = lambda a, b, n: MeshHex.init_tensor(np.linspace(a, b, n + 1), th, z)
    mb, mp = mk(r1 - tb, r1, 2), mk(r1, r2, nr)
    def cart(m): q = m.p; return MeshHex(np.array([q[0] * np.cos(q[1]), q[0] * np.sin(q[1]), q[2]]), m.t)
    cyl = [mb.p.copy(), mp.p.copy()]; ms = [cart(mb), cart(mp)]; Ks, Fs, Bs = [], [], []
    for k, m in enumerate(ms):
        B = Basis(m, ElementVector(ElementHex1()), intorder=2); Bs.append(B)
        Eh, Et, nu, G = (200e9, 200e9, .3, 77e9) if k == 0 else (72e9, 20e9, .25, 6e9); SM = np.zeros((6, 6))       # order: r, t, z, rt, tz, rz
        SM[:3, :3] = np.array([[1 / Et, -nu / Eh, -nu / Et], [-nu / Eh, 1 / Eh, -nu / Eh], [-nu / Et, -nu / Eh, 1 / Et]]); SM[3:, 3:] = np.eye(3) / G; D = np.linalg.inv(SM)
        al = np.array([-3e-3] * 3 + [0] * 3) if k == 0 else np.array([-4e-3, -2e-3, -4e-3, 0, 0, 0]); al = al * (1 if cool else 0); sT = D @ al
        def rot(w):
            t = np.arctan2(w.x[1], w.x[0]); o = np.zeros_like(t); i = np.ones_like(t); return np.array([[np.cos(t), np.sin(t), o], [-np.sin(t), np.cos(t), o], [o, o, i]])
        def ev(g, Q):
            l = np.einsum("ai...,ij...,bj...->ab...", Q, g, Q); return np.array([l[0, 0], l[1, 1], l[2, 2], l[0, 1] + l[1, 0], l[1, 2] + l[2, 1], l[0, 2] + l[2, 0]])
        @BilinearForm
        def a(u, v, w): Q = rot(w); return np.einsum("i...,ij,j...->...", ev(v.grad, Q), D, ev(u.grad, Q))
        @LinearForm
        def l(v, w):
            Q = rot(w); o = np.einsum("i...,i->...", ev(v.grad, Q), sT) - 9.81 * (7900 if k == 0 else 5000) * v.value[2]
            if k == 1 and mag:
                rho = np.hypot(w.x[0], w.x[1]); s = rho.shape; q_ = np.stack([rho.ravel(), w.x[2].ravel()], 1); Br, Bz = fBr(q_).reshape(s), fBz(q_).reshape(s)
                o = o + J * Bz * (v.value[0] * w.x[0] + v.value[1] * w.x[1]) / rho - J * Br * v.value[2]
            return o
        Ks.append(a.assemble(B).tocsr()); Fs.append(l.assemble(B)); ms[k] = (m, D, al, rot, ev)
    n0 = Bs[0].N; N = n0 + Bs[1].N; K = coo_matrix((np.r_[Ks[0].tocoo().data, Ks[1].tocoo().data], (np.r_[Ks[0].tocoo().row, Ks[1].tocoo().row + n0], np.r_[Ks[0].tocoo().col, Ks[1].tocoo().col + n0])), shape=(N, N)).tocsr(); F = np.r_[Fs[0], Fs[1]]
    nd = [Bs[0].nodal_dofs, Bs[1].nodal_dofs + n0]; pen = 1e13; R, C_, V = [], [], []
    def pairs(rows):       # add pen * (a . u)^2 for each constraint row
        i, j, v = [], [], []
        for dof, co in rows: i += list(np.repeat(dof, len(dof))); j += list(np.tile(dof, len(dof))); v += list(pen * np.outer(co, co).ravel())
        return coo_matrix((v, (i, j)), shape=(N, N)).tocsr()
    sym = []
    for k in (0, 1):
        for q in range(cyl[k].shape[1]):
            t = cyl[k][1, q]
            if t < 1e-9: sym.append(([nd[k][1, q]], [1.]))
            elif t > math.pi / 4 - 1e-9: sym.append(([nd[k][0, q], nd[k][1, q]], [-math.sin(math.pi / 4), math.cos(math.pi / 4)]))
    foot = [q for q in range(cyl[0].shape[1]) if abs(cyl[0][2, q] + h) < 1e-9 and (cyl[0][1, q] < math.pi / 4 / 6 + 1e-9 or not feet)]
    sym += [([nd[0][2, q]], [1.]) for q in foot]
    bn = [q for q in range(cyl[0].shape[1]) if abs(cyl[0][0, q] - r1) < 1e-9]; key = {(round(cyl[1][1, q], 9), round(cyl[1][2, q], 9)): q for q in range(cyl[1].shape[1]) if abs(cyl[1][0, q] - r1) < 1e-9}
    con = []; tie = []
    for q in bn:
        p = key[(round(cyl[0][1, q], 9), round(cyl[0][2, q], 9))]; t = cyl[0][1, q]
        con.append(([nd[1][0, p], nd[1][1, p], nd[0][0, q], nd[0][1, q]], [math.cos(t), math.sin(t), -math.cos(t), -math.sin(t)])); tie.append(p)
        if bonded: sym += [([nd[1][2, p], nd[0][2, q]], [1., -1.]), ([nd[1][0, p], nd[1][1, p], nd[0][0, q], nd[0][1, q]], [-math.sin(t), math.cos(t), math.sin(t), -math.cos(t)])]
    if not bonded:             # the pack rests on the bobbin flange: z contact at the lower end of the pack over the feet and flange (frictionless)
        sym += [([nd[1][2, q]], [1.]) for q in range(cyl[1].shape[1]) if abs(cyl[1][2, q] + h) < 1e-9 and cyl[1][0, q] < r1 + (r2 - r1) / nr * 1.01 and (cyl[1][1, q] < math.pi / 4 / 6 + 1e-9 or not feet)]
    K0 = K + pairs(sym); act = np.ones(len(con), bool); its = 0
    for its in range(40):
        u = spsolve((K0 + pairs([con[i] for i in np.where(act)[0]])).tocsc(), F); gap = np.array([np.dot(u[d], co) for d, co in con]); new = act if bonded else np.where(act, gap <= 0, gap < 0)
        if (new == act).all(): break
        act = new
    m, D, al, rot, ev = ms[1]; B = Bs[1]; w = type("W", (), dict(x=B.global_coordinates().value)); Q = rot(w); e = ev(B.interpolate(u[n0:]).grad, Q); sg = np.einsum("ij,j...->i...", D, e - al.reshape(6, *([1] * (e.ndim - 1)))) / 1e6
    # exclude one element layer at the axial ends and the foot in the p99 values
    f = lambda q: dict(max=float(q.max()), p99=float(np.percentile(q, 99)), min=float(q.min()))
    return dict(mesh=(nr, nth, nz), bonded=bonded, cool=cool, iterations=its, contact_fraction=float(act.mean()), radial=f(sg[0]), hoop=f(sg[1]), axial=f(sg[2]), shear_rz=float(np.percentile(abs(sg[5]), 99)))

def main():
    global J, fBr, fBz, h, r1, r2, tb
    x = json.load(open_input("transient_design.json"))
    r1, r2 = x["r1"], x["r1"] * x["alpha"]
    h = x["r1"] * x["beta"]
    tb = .02
    c = S.X.coil(r1, r2, -h, h, 1.0, 576)
    E0 = S.C.duty(.2)["E_u"] / (1 - x["s_min"] ** 2)
    NI = math.sqrt(E0 / S.X.energy([c]))
    J = NI / c["area"]
    for k in ("w",): c[k] = c[k] * NI
    pr, pz, Br_, Bz_ = S.X.winding_field([c], c)
    sh = (c["nr"] + 1, c["nz"] + 1)
    gr, gz = pr.reshape(sh)[:, 0], pz.reshape(sh)[0]
    fBr, fBz = (RGI((gr, gz), q.reshape(sh), bounds_error=False, fill_value=None) for q in (Br_, Bz_))
    out = [run(*q, cool=False, bonded=False, feet=False) for q in ((4, 2, 12), (6, 6, 24), (8, 6, 48))]
    for o in out: print("no feet, no cool-down", o)
    print("thin-ring hoop J Bz r, mean: %.1f MPa" % (J * float(np.mean(Bz_ * pr)) / 1e6))
    for ms_ in ((4, 6, 16), (6, 12, 32)):
        for b in (False, True): out.append(run(*ms_, cool=True, bonded=b)); print(out[-1], flush=True)
        out.append(run(*ms_, cool=False, bonded=False)); print(out[-1], flush=True)
    json.dump(out, open_output("contact3d.json", "w"), indent=1)

if __name__ == '__main__':
    main()
