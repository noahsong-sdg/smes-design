"""Axisymmetric FE of a solenoid winding from integrated/architectures/compete.json (scikit-fem, quadratic quads).

Body force J x B from the filament engine (axisym.py), at the design current. The winding is an orthotropic smear:
hoop = rule of mixtures of reinforcement, conductor and insulation; radial and axial = series (Reuss) of the same.
Quantities compared with the optimiser (archs.py):
  hoop stress in the reinforcement   model: s_allow at max |Bz r|      FE: E_reinf * eps_theta
  axial stress                       model: mean over the midplane     FE: smeared, minimum over the pack
  radial tension                     not in the model
  stress range per cycle             (1 - s_min^2) x the value at I0
The winding is free at all surfaces, with a symmetry plane at z = 0. Cool-down is not included.

python fe.py          verification (thick cylinder, mesh convergence), then every feasible best B design
Predictions (written before the first design run) are in README.md.
"""
import json, math, sys
from pathlib import Path
import numpy as np
from skfem import Basis, ElementQuad2, ElementVector, MeshQuad, BilinearForm, LinearForm, condense, solve
from skfem.helpers import grad

HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "integrated" / "architectures"))
from smes.integrated.architectures import axisym as X

E_MOD = dict(steel=200e9, cfrp=150e9)             # along the fibre for CFRP. ASSUMED
E_TRANS = dict(steel=200e9, cfrp=8e9)             # across the fibre. ASSUMED
E_COND, E_INS = 110e9, 10e9                       # Cu/NbTi composite; epoxy-glass. ASSUMED
NU = 0.3


def stiff(Er, Et, Ez, G, nu=NU):
    """3x3 (r, theta, z) compliance inverse; nu is the Poisson ratio hoop->r, hoop->z and r->z (scaled for symmetry)."""
    S = np.array([[1 / Er, -nu / Et, -nu / max(Er, Ez)], [-nu / Et, 1 / Et, -nu / Et], [-nu / max(Er, Ez), -nu / Et, 1 / Ez]])
    return np.linalg.inv(S), G


def solve_coil(box, D, G, force, nr, nz, half=True):
    r1, r2, z1, z2 = box
    m = MeshQuad.init_tensor(np.linspace(r1, r2, nr + 1), np.linspace(0 if half else z1, z2, nz + 1))
    b = Basis(m, ElementVector(ElementQuad2()), intorder=5)

    def eps(u, w):
        g = grad(u); return (g[0, 0], u[0] / w.x[0], g[1, 1], g[0, 1] + g[1, 0])

    @BilinearForm
    def a(u, v, w):
        e, f = eps(u, w), eps(v, w)
        return (sum(D[i, j] * e[j] * f[i] for i in range(3) for j in range(3)) + G * e[3] * f[3]) * w.x[0]

    r, z = b.global_coordinates().value; Fr, Fz = force(r.ravel(), z.ravel())
    Fr, Fz = Fr.reshape(r.shape), Fz.reshape(r.shape)

    @LinearForm
    def l(v, w):
        return (w.fr * v[0] + w.fz * v[1]) * w.x[0]
    fix = b.get_dofs(lambda x: np.isclose(x[1], 0)).all("u^2") if half else np.array([], int)
    u = solve(*condense(a.assemble(b), l.assemble(b, fr=Fr, fz=Fz), D=fix))
    e = np.array(eps(b.interpolate(u), type("W", (), dict(x=b.global_coordinates().value))))
    s = np.einsum("ij,jkl->ikl", D, e[:3])
    return dict(r=r, z=z, eps=e, sig=s, tau=G * e[3], Fr=Fr, Fz=Fz, dx=b.dx)


def verify():
    """Rotating-disk form: body force f = c*r in a long thick cylinder, plane strain between z-fixed faces. Analytic check."""
    Em, nu = 100e9, 0.3; D, G = stiff(Em, Em, Em, Em / 2.6, nu); c = 1e7; a_, b_ = 1.0, 1.5
    f = lambda r, z: (c * r, 0 * r)
    # plane stress is recovered with a thin free ring; the analytic thin rotating ring solution (rho w^2 -> c)
    out = []
    for n in (4, 8, 16):
        q = solve_coil((a_, b_, -0.001, 0.001), D, G, f, n, 1)
        rr = q["r"]; th = c * (3 + nu) / 8 * (a_**2 + b_**2 + a_**2 * b_**2 / rr**2 - (1 + 3 * nu) / (3 + nu) * rr**2)
        out.append(float(np.abs(q["sig"][1] / th - 1).max()))
    return out


def run(row, struct_frac=None, n=16, nf=576):
    from smes.integrated.architectures import archs as A, common as C
    x = row["x"]; info = row["info"]; s = row.get("s_min", 0.5)
    coils = A._geometry(x, False, nf); NI = info["NI_MA"] * 1e6
    for c in coils: c["w"] = c["w"] * NI; c["NI"] *= NI
    c = coils[0]; box = c["box"]; J = NI / c["area"]
    cd = C.CONDUCTORS[row["cond"]]; st = A.STRUCT[row["struct"]]
    Beff, _, hoop, _ = A._peaks([c], cd)[0]
    app = C.M.at_s(C.duty({"central": 0.2, "compliant": 0.05}[row["duty"]])["app"], s)
    s_allow = min(st["static"], st["frange"](app["cycles_per_yr"] * C.YEARS) / (1 - s * s))
    f_s = J * hoop / s_allow; f_c = J * 1.0 / (A.LOAD_FRAC * cd["je"](Beff)) + abs(NI) / (x["I_kA"] * 1e3) * x["A_cu_mm2"] * 1e-6 / c["area"]
    f_i = max(1 - f_s - f_c, 0.02); fr = np.array([f_s, f_c, f_i]) / (f_s + f_c + f_i)
    Et = fr @ [E_MOD[row["struct"]], E_COND, E_INS]; Ex = 1 / (fr @ [1 / E_TRANS[row["struct"]], 1 / E_COND, 1 / E_INS])
    D, G = stiff(Ex, Et, Ex, Ex / 2.6)
    # filament-grid field is noisy near a filament: evaluate at the cell corners and interpolate
    from scipy.interpolate import RegularGridInterpolator as RGI
    pr, pz, Br, Bz = X.winding_field(coils, c)
    sh = (c["nr"] + 1, c["nz"] + 1); gr, gz = np.linspace(box[0], box[1], sh[0]), np.linspace(box[2], box[3], sh[1])
    ib, iz = RGI((gr, gz), Br.reshape(sh)), RGI((gr, gz), Bz.reshape(sh))
    force = lambda r, z: (J * iz(np.c_[r, z]), -J * ib(np.c_[r, z]))
    nz = max(4, int(round(n * (box[3]) / (box[1] - box[0])))); q = solve_coil(box, D, G, force, n, min(nz, 200))
    strip = E_MOD[row["struct"]] * q["eps"][1]; mid = q["z"] < box[3] * 0.1
    Fz = float((q["Fz"] * 2 * math.pi * q["r"] * q["dx"]).sum())     # net on the upper half
    s_ax = abs(Fz) / (math.pi * (box[1]**2 - box[0]**2)) / max(1 - f_s, .1)
    return dict(duty=row["duty"], cond=row["cond"], struct=row["struct"], s_min=s, r1=box[0], r2=box[1], h=2 * box[3], f_s=f_s, f_cond=f_c, E_hoop_GPa=Et / 1e9, E_trans_GPa=Ex / 1e9,
                hoop_model_MPa=s_allow / 1e6, hoop_fe_max_MPa=strip.max() / 1e6, hoop_fe_min_MPa=strip.min() / 1e6,
                axial_model_MPa=s_ax / 1e6, axial_fe_min_MPa=-q["sig"][2].min() / 1e6, radial_tension_MPa=q["sig"][0].max() / 1e6, radial_comp_MPa=-q["sig"][0].min() / 1e6,
                shear_max_MPa=np.abs(q["tau"]).max() / 1e6, strain_pct=100 * q["eps"][1].max(), n=n)


if __name__ == "__main__":
    v = verify(); print("verification, max relative error of the hoop stress, n = 4, 8, 16:", v)
    if "--diagnostic" in sys.argv:
        print("DIAGNOSTIC ONLY: no admitted analytic acceptance tolerance")
        sys.exit()
    if "--verify" in sys.argv:
        import argparse
        parser = argparse.ArgumentParser(description="Analytic hoop-stress acceptance (relative error fraction)")
        parser.add_argument("--verify", action="store_true")
        parser.add_argument("--verify-tolerance", type=float, required=True)
        options = parser.parse_args()
        if not math.isfinite(options.verify_tolerance) or options.verify_tolerance < 0:
            parser.error("--verify-tolerance must be a finite nonnegative relative error fraction")
        sys.exit(0 if all(math.isfinite(e) and e <= options.verify_tolerance for e in v) else 1)
    import compete
    rows = json.loads((ROOT / "studies/architectures/evidence/compete.json").read_text())["rows"]; out = []
    for tag in ("central", "compliant"):
        for cond in ("NbTi_4K", "REBCO20", "MgB2_10"):
            for st in ("steel", "cfrp"):
                c = [r for r in rows if r["kind"] == "B" and r["duty"] == tag and r["cond"] == cond and r["struct"] == st and r["feasible"] and not r.get("empirical_form") and r.get("basis", "split") == "split"]
                if not c: continue
                r = min(c, key=lambda r: r["tco_musd"]); res = [run(r, n=n) for n in (8, 16, 32)]
                a = res[-1]; a["convergence"] = {k: [q[k] for q in res] for k in ("hoop_fe_max_MPa", "axial_fe_min_MPa", "radial_tension_MPa")}
                a["field_576_vs_2304"] = {k: a[k] / run(r, n=16, nf=2304)[k] - 1 for k in ("hoop_fe_max_MPa", "axial_fe_min_MPa")}
                out.append(a); print({k: (round(q, 3) if isinstance(q, float) else q) for k, q in a.items() if k not in ("convergence",)}, flush=True)
    (HERE / "results.json").write_text(json.dumps(dict(verification=v, designs=out), indent=1, default=float))
