"""3D winding of designs A and B: sub-packs between the cooling channels, G10 bobbin, 8 feet, gravity, cool-down, unilateral contact.

45 degree sector, hex elements. Each body touches the next body only in compression and slides without friction. The feet hold each body
vertically on 1/6 of each sector. Pack = mixture of copper, CFRP and epoxy (ASSUMED values at 4 K below).
Copper and CFRP have the same hoop strain. Load cases: cold at zero current, full current I0, and low current s I0.
The bobbin is G10: a closed steel bobbin has an eddy-current loss (best_loss.py).
"""

from smes.exploration.files import open_output
import json
import math
import sys
import numpy as np
from scipy.interpolate import RegularGridInterpolator as RGI
from scipy.sparse import coo_matrix, block_diag
from scipy.sparse.linalg import splu
from skfem import MeshHex, Basis, ElementHex1, ElementVector, BilinearForm, LinearForm
from smes.exploration import best

ECU, ECF, EEP, ACU, ACF, AEP = 130e9, 140e9, 15e9, -3.26e-3, -.1e-3, -6e-3

def pack(d):
    fc, fs = d["fcu"], d["fs"]; fe = 1 - fc - fs; Eh = fc * ECU + fs * ECF + fe * EEP; Et = 1 / (fc / ECU + fs / 9e9 + fe / 8e9)
    return dict(Eh=Eh, Et=Et, nu=.25, G=Et / 2.5, ah=(fc * ECU * ACU + fs * ECF * ACF + fe * EEP * AEP) / Eh, at=fc * ACU + (fs + fe) * AEP)

def solve(d, nrp, nth, nz, contact=True):
    r1, r2, h, J = d["r1"], d["r2"], d["h"], d["J"]; c = best.X.coil(r1, r2, -h, h, d["NI"], 1152); pr, pz, Br, Bz = best.X.winding_field([c], c); sh = (c["nr"] + 1, c["nz"] + 1)
    fB = [RGI((pr.reshape(sh)[:, 0], pz.reshape(sh)[0]), q.reshape(sh), bounds_error=False, fill_value=None) for q in (Br, Bz)]
    e = np.linspace(r1, r2, d["lay"] + 2); bodies = [(r1 - .03, r1, 2, dict(Eh=28e9, Et=14e9, nu=.2, G=6e9, ah=-2.4e-3, at=-7e-3), 0.)] + [(a, b, nrp, d.get("pack") or pack(d), 1.) for a, b in zip(e[:-1], e[1:])]
    th = np.linspace(0, math.pi / 4, nth + 1); z = np.linspace(-h, h, nz + 1); parts, off, N = [], [], 0
    rows, Ks, Ls = [], [], {"g": [], "cool": [], "mag": []}
    def rot(w): t = np.arctan2(w.x[1], w.x[0]); o = 0 * t; i = o + 1; return np.array([[np.cos(t), np.sin(t), o], [-np.sin(t), np.cos(t), o], [o, o, i]])
    def ev(g, Q): l = np.einsum("ai...,ij...,bj...->ab...", Q, g, Q); return np.array([l[0, 0], l[1, 1], l[2, 2], l[0, 1] + l[1, 0], l[1, 2] + l[2, 1], l[0, 2] + l[2, 0]])
    for a_, b_, n, m_, on in bodies:
        m = MeshHex.init_tensor(np.linspace(a_, b_, n + 1), th, z); cyl = m.p.copy(); m = MeshHex(np.array([cyl[0] * np.cos(cyl[1]), cyl[0] * np.sin(cyl[1]), cyl[2]]), m.t); B = Basis(m, ElementVector(ElementHex1()), intorder=2)
        SM = np.zeros((6, 6)); Eh, Et, nu = m_["Eh"], m_["Et"], m_["nu"]; SM[:3, :3] = [[1 / Et, -nu / Eh, -nu / Et], [-nu / Eh, 1 / Eh, -nu / Eh], [-nu / Et, -nu / Eh, 1 / Et]]; SM[3:, 3:] = np.eye(3) / m_["G"]; D = np.linalg.inv(SM); al = np.array([m_["at"], m_["ah"], m_["at"], 0, 0, 0]); sT = D @ al; rho = d.get("rho", d["fcu"] * 8960 + .5 * 1800) if on else 1900
        @BilinearForm
        def a(u, v, w): Q = rot(w); return np.einsum("i...,ij,j...->...", ev(v.grad, Q), D, ev(u.grad, Q))
        @LinearForm
        def lc(v, w): return np.einsum("i...,i->...", ev(v.grad, rot(w)), sT)
        @LinearForm
        def lg(v, w): return -9.81 * rho * v.value[2]
        @LinearForm
        def lm(v, w):
            r = np.hypot(w.x[0], w.x[1]); q = np.stack([r.ravel(), w.x[2].ravel()], 1); br, bz = (f(q).reshape(r.shape) for f in fB)
            return on * J * (bz * (v.value[0] * w.x[0] + v.value[1] * w.x[1]) / r - br * v.value[2])
        Ks.append(a.assemble(B)); Ls["g"].append(lg.assemble(B)); Ls["cool"].append(lc.assemble(B)); Ls["mag"].append(lm.assemble(B)); parts.append((m, B, cyl, D, al, N, m_, on)); N += B.N
    K = block_diag(Ks).tocsc(); L = {k: np.concatenate(v) for k, v in Ls.items()}; pen = 1e13
    def pairs(R):
        i, j, v = [], [], []
        for dof, co in R: i += list(np.repeat(dof, len(dof))); j += list(np.tile(dof, len(dof))); v += list(pen * np.outer(co, co).ravel())
        return coo_matrix((v, (i, j)), shape=(N, N)).tocsc()
    sym, con = [], []; c4 = math.sqrt(.5)
    for m, B, cyl, D, al, o, m_, on in parts:
        nd = B.nodal_dofs + o; t = cyl[1]
        sym += [([nd[1, q]], [1.]) for q in np.where(t < 1e-9)[0]] + [([nd[0, q], nd[1, q]], [-c4, c4]) for q in np.where(t > math.pi / 4 - 1e-9)[0]] + [([nd[2, q]], [1.]) for q in np.where((cyl[2] < -h + 1e-9) & (t < math.pi / 24 + 1e-9))[0]]
    for p, q in zip(parts[:-1], parts[1:]):
        ro = p[2][0].max(); ia = np.where(p[2][0] > ro - 1e-9)[0]; ib = np.where(q[2][0] < ro + 1e-9)[0]; key = lambda P, i: (round(P[2][1, i], 9), round(P[2][2, i], 9)); mp = {key(q, i): i for i in ib}; na, nb = p[1].nodal_dofs + p[5], q[1].nodal_dofs + q[5]
        for i in ia: t = p[2][1, i]; k = mp[key(p, i)]; con.append(([nb[0, k], nb[1, k], na[0, i], na[1, i]], [math.cos(t), math.sin(t), -math.cos(t), -math.sin(t)]))
    K0 = K + pairs(sym); res = {}
    for nm, sc in (("cold", 0.), ("low", d["s"] ** 2), ("full", 1.)):
        F = L["g"] + L["cool"] + sc * L["mag"]; act = np.ones(len(con), bool)
        for it in range(40):
            u = splu((K0 + pairs([con[i] for i in np.where(act)[0]])).tocsc(), permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True), diag_pivot_thresh=0.).solve(F); gap = np.array([np.dot(u[a_], b_) for a_, b_ in con]); new = gap <= 0
            if (new == act).all() or not contact: break
            act = new
        S = []
        for m, B, cyl, D, al, o, m_, on in parts:
            if not on: continue
            w = type("W", (), dict(x=B.global_coordinates().value)); e_ = ev(B.interpolate(u[o:o + B.N]).grad, rot(w)); S.append((np.einsum("ij,j...->i...", D, e_ - al.reshape(6, 1, 1)).reshape(6, -1) / 1e6, e_[1].ravel()))
        sg = np.concatenate([q[0] for q in S], 1); et = np.concatenate([q[1] for q in S]); res[nm] = (sg, et); res[nm + "_i"] = (it + 1, float(act.mean()))
    f = lambda q: [round(float(v), 4) for v in (np.percentile(q, 99), q.max(), np.percentile(q, 1))]; cu = lambda n: ECU * (res[n][1] - ACU) / 1e6; (Es_, As_) = d.get("struct", (ECF, ACF)); cf = lambda n: Es_ * (res[n][1] - As_) / 1e6; fu, lo, co = res["full"], res["low"], res["cold"]
    out = dict(name=d["name"], mesh=(nrp, nth, nz), dof=int(N), contact_iterations=[res[k + "_i"][0] for k in ("cold", "low", "full")], contact_fraction=[res[k + "_i"][1] for k in ("cold", "low", "full")], strain_mag=f((fu[1] - co[1]) * 100), hoop_cu_full=f(cu("full")), hoop_cu_cold=f(cu("cold")), hoop_cu_range=f(cu("full") - cu("low")), hoop_cf_full=f(cf("full")), hoop_cf_range=f(cf("full") - cf("low")), hoop_pack_mag=f(fu[0][1] - co[0][1]))
    for nm, r in (("cold", co), ("full", fu)): out.update({f"radial_{nm}": f(r[0][0]), f"axial_{nm}": f(r[0][2]), f"shear_rz_{nm}": f(abs(r[0][5]))})
    return out

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "duty_map_same_strict.json"
    out = []
    for n in "AB":
        d = best.design(n, src); print(n, "thin ring hoop, full:", d["J"] * d["B"] * d["r1"] / 1e6, pack(d))
        for ms in ((1, 6, 12), (2, 6, 24), (2, 12, 48), (3, 12, 64)): out.append(solve(d, *ms)); print(out[-1], flush=True); json.dump(out, open_output("best_structure.json", "w"), indent=1)

if __name__ == '__main__':
    main()
