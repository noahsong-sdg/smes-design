"""3D field, force and stress analysis for the modular toroidal SMES in params.json.

Field:  magpylib (exact analytic Biot-Savart for current loops). Each coil's
        winding pack is a grid of filament loops, which is accurate for an
        air-core magnet with no iron.
Forces: Lorentz line force f = N*I * (t x B) on each coil, evaluated at the
        winding-pack centroid (the pack-averaged field).
Stress: 2D plane-stress finite elements (scikit-fem, P2 triangles) on one
        coil+case ring in its own plane, under that Lorentz load. Bucking
        cylinder and shear panels act as supports. The bucking cylinder's
        hoop stress is calculated by hand.

Writes out/analysis.json plus PNG plots.
"""
from smes.engineering.paths import case_root, PROJECT_ROOT

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import magpylib as magpy
import numpy as np
from skfem import Basis, ElementTriP2, ElementVector, LinearForm, MeshTri, condense, solve
from skfem.models.elasticity import lame_parameters, linear_elasticity

HERE = case_root()
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
P = json.loads((HERE / "params.json").read_text())

a, R = P["minor_radius_m"], P["major_radius_m"]
n = P["inputs"]["n_coils"]
I = P["inputs"]["I_op_A"]
Nc = P["turns_per_coil"]
pr, pa = P["winding_pack_radial_m"], P["winding_pack_axial_m"]
case_t = max(0.02, 0.15 * pr)
MU0 = 4e-7 * math.pi

# ---------------------------------------------------------------- field model
NF = 4  # filament grid per pack (NF x NF); even so the centroid sits between filaments
offs_r = (np.arange(NF) + 0.5) / NF * pr - pr / 2
offs_a = (np.arange(NF) + 0.5) / NF * pa - pa / 2
I_fil = Nc * I / NF**2

coll = magpy.Collection()
for k in range(n):
    th = 360.0 * k / n
    for dr in offs_r:
        for da in offs_a:
            loop = magpy.current.Circle(current=I_fil, diameter=2 * (a + dr))
            loop.rotate_from_angax(-90, "x")          # axis z -> +y (toroidal direction at theta=0)
            loop.move((R, da, 0))
            loop.rotate_from_angax(th, "z", anchor=0)
            coll.add(loop)


def B(points):
    return np.atleast_2d(magpy.getB(coll, np.atleast_2d(points)))


# Peak field and ripple on the torus midplane (z = 0), inner leg
phi_c = math.pi / n  # half-way between two coils
r_in_leg = R - a + pr / 2 + 0.005
B_at_coil = np.linalg.norm(B([r_in_leg, 0, 0]))
B_between = np.linalg.norm(B([r_in_leg * math.cos(phi_c), r_in_leg * math.sin(phi_c), 0]))
B_ideal = MU0 * n * Nc * I / (2 * math.pi * (R - a))
B_center = np.linalg.norm(B([R, 0, 0]))

# Peak field on the conductor: scan the inner face of coil 0's pack
angs = np.linspace(0, 2 * math.pi, 181)
face = np.c_[R + (a - pr / 2 - 1e-3) * np.cos(angs), np.zeros_like(angs), (a - pr / 2 - 1e-3) * np.sin(angs)]
B_face = np.linalg.norm(B(face), axis=1)
B_peak_conductor = float(B_face.max())

# Stray field: distance to the 0.5 mT (5 gauss) line along the midplane and the axis
d = np.linspace(R + a + 0.5, 30, 600)
B_rad = np.linalg.norm(B(np.c_[d, np.zeros_like(d), np.zeros_like(d)]), axis=1)
z = np.linspace(0.5, 30, 600)
B_ax = np.linalg.norm(B(np.c_[np.zeros_like(z), np.zeros_like(z), z]), axis=1)


def first_below(xs, bs, lim=5e-4):
    idx = np.where(bs < lim)[0]
    return float(xs[idx[0]]) if len(idx) else None


stray_5G_radial = first_below(d, B_rad)
stray_5G_axial = first_below(z, B_ax)

# Midplane field map
g = np.linspace(-(R + a + 0.6), R + a + 0.6, 161)
X, Y = np.meshgrid(g, g)
Bmap = np.linalg.norm(B(np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)]), axis=1).reshape(X.shape)
fig, ax = plt.subplots(figsize=(6.5, 5.5))
cs = ax.pcolormesh(X, Y, Bmap, shading="auto", cmap="magma", vmax=B_peak_conductor)
fig.colorbar(cs, label="|B| (T)")
ax.set_aspect("equal"); ax.set_title("|B| on torus midplane (z = 0)")
ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
fig.tight_layout(); fig.savefig(OUT / "field_midplane.png", dpi=140); plt.close(fig)

# ---------------------------------------------------------------- Lorentz loads on coil 0
M = 144
psi = np.linspace(0, 2 * math.pi, M, endpoint=False)  # angle around coil 0, psi=pi is inner leg
cen = np.c_[R + a * np.cos(psi), np.zeros(M), a * np.sin(psi)]
# Loop current direction for coil 0: the loop was rotated so its axis is +y;
# its tangent is d/dpsi of the position with the matching handedness.
tang = np.c_[-np.sin(psi), np.zeros(M), np.cos(psi)]
probe = B(cen + np.array([0, 1e-6, 0]))  # nudge off the zero-thickness filament plane
# This tangent drives -y field inside the loop; flip it if the actual field there is +y
if B([R, 0, 0])[0, 1] > 0:
    tang = -tang
f_line = Nc * I * np.cross(tang, probe)          # N/m along the coil centerline
dl = 2 * math.pi * a / M
F_net = f_line.sum(axis=0) * dl                  # net force on one coil (N)
centering_force_MN = float(-F_net[0] / 1e6)      # inward (toward machine axis) is positive
f_u, f_v = f_line[:, 0], f_line[:, 2]            # in-plane components (u = radial in torus, v = z)

# Bucking cylinder (hand calculation): ring under n inward point loads, approximated as uniform pressure
r_b = R - a - pr / 2 - case_t
t_b = 2 * case_t
h_b = 2 * (a + pr) * 0.9
sigma_bucking_MPa = n * centering_force_MN * 1e6 / (2 * math.pi * t_b * h_b) / 1e6

# ---------------------------------------------------------------- plane-stress FE of one coil ring
r0, r1 = a - pr / 2 - case_t, a + pr / 2 + case_t
t_out = pa + 2 * case_t
nr, nt = 10, 180
rr = np.linspace(r0, r1, nr + 1)
tt = np.linspace(0, 2 * math.pi, nt, endpoint=False)
pts = np.array([[r * math.cos(t), r * math.sin(t)] for t in tt for r in rr]).T
tri = []
for j in range(nt):
    jn = (j + 1) % nt
    for i in range(nr):
        p0, p1 = j * (nr + 1) + i, j * (nr + 1) + i + 1
        q0, q1 = jn * (nr + 1) + i, jn * (nr + 1) + i + 1
        tri += [[p0, p1, q1], [p0, q1, q0]]
mesh = MeshTri(pts, np.array(tri).T)

E_mod, nu = 120e9, 0.3  # smeared winding pack + steel case (homogenized)
lam, mu = lame_parameters(E_mod, nu)
lam_ps = 2 * lam * mu / (lam + 2 * mu)  # plane-stress correction
basis = Basis(mesh, ElementVector(ElementTriP2()))
K = linear_elasticity(lam_ps, mu).assemble(basis)


@LinearForm
def body(v, w):
    x, y = w.x
    rad = np.sqrt(x**2 + y**2)
    ang = np.mod(np.arctan2(y, x), 2 * math.pi)
    in_pack = (rad > a - pr / 2) & (rad < a + pr / 2)
    fu = np.interp(ang, psi, f_u, period=2 * math.pi)
    fv = np.interp(ang, psi, f_v, period=2 * math.pi)
    scale = in_pack / (pr * t_out)  # N/m -> N/m^3, spread over the full ring thickness
    return scale * (fu * v.value[0] + fv * v.value[1])


f = body.assemble(basis)

# Supports: inner leg bears on the bucking cylinder (u fixed on outer boundary facets, |psi - pi| < 25 deg);
# vertical rigid-body mode removed by fixing v on outer boundary facets at the horizontal midplane (y ~ 0).
def _outer_bear(x):
    rad = np.hypot(x[0], x[1])
    ang = np.mod(np.arctan2(x[1], x[0]), 2 * math.pi)
    return np.isclose(rad, r1, atol=2e-3) & (np.abs(ang - math.pi) < math.radians(25))


def _outer_mid(x):
    rad = np.hypot(x[0], x[1])
    return np.isclose(rad, r1, atol=2e-3) & (np.abs(x[1]) < 0.015)


bear_facets = mesh.facets_satisfying(_outer_bear)
mid_facets = mesh.facets_satisfying(_outer_mid)
dofs = basis.get_dofs(bear_facets).nodal["u^1"]
dofs = np.concatenate([dofs, basis.get_dofs(mid_facets).nodal["u^2"]])
u = solve(*condense(K, f, D=dofs))

ui = basis.interpolate(u)
grad = ui.grad  # (2, 2, nel, nqp)
exx, eyy = grad[0, 0], grad[1, 1]
exy = 0.5 * (grad[0, 1] + grad[1, 0])
sxx = lam_ps * (exx + eyy) + 2 * mu * exx
syy = lam_ps * (exx + eyy) + 2 * mu * eyy
sxy = 2 * mu * exy
vm = np.sqrt(sxx**2 - sxx * syy + syy**2 + 3 * sxy**2)
qx, qy = basis.mapping.F(basis.quadrature[0])
qang = np.arctan2(qy, qx)
s_hoop = sxx * np.sin(qang)**2 + syy * np.cos(qang)**2 - 2 * sxy * np.sin(qang) * np.cos(qang)
umag = np.hypot(u[basis.nodal_dofs[0]], u[basis.nodal_dofs[1]])

fig, ax = plt.subplots(figsize=(6, 5.5))
tc = ax.tripcolor(mesh.p[0], mesh.p[1], mesh.t.T, facecolors=vm.mean(axis=1) / 1e6, cmap="viridis")
fig.colorbar(tc, label="von Mises (MPa)")
ax.set_aspect("equal"); ax.set_title("Coil ring stress (left = inner leg)")
ax.set_xlabel("u (m)"); ax.set_ylabel("z (m)")
fig.tight_layout(); fig.savefig(OUT / "coil_stress.png", dpi=140); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
ax.semilogy(d, B_rad * 1e4, label="midplane (radial)")
ax.semilogy(z, B_ax * 1e4, label="axis (vertical)")
ax.axhline(5, color="k", ls="--", lw=0.8); ax.text(d[-1], 5.5, "5 G", ha="right")
ax.set_xlabel("distance from machine center (m)"); ax.set_ylabel("|B| (gauss)")
ax.set_title("Stray field"); ax.legend(); fig.tight_layout()
fig.savefig(OUT / "stray_field.png", dpi=140); plt.close(fig)

res = {
    "B_ideal_toroid_T": B_ideal,
    "B_inner_leg_at_coil_T": float(B_at_coil),
    "B_inner_leg_between_coils_T": float(B_between),
    "ripple_inner_leg_pct": float(100 * (B_at_coil - B_between) / B_at_coil),
    "B_peak_on_conductor_T": B_peak_conductor,
    "B_peak_over_design": B_peak_conductor / P["inputs"]["B_peak_T"],
    "B_bore_center_T": float(B_center),
    "stray_5G_radius_midplane_m": stray_5G_radial,
    "stray_5G_height_axis_m": stray_5G_axial,
    "centering_force_per_coil_MN": centering_force_MN,
    "peak_line_load_kN_per_m": float(np.linalg.norm(f_line, axis=1).max() / 1e3),
    "coil_ring_von_mises_max_MPa": float(vm.max() / 1e6),
    "coil_ring_von_mises_p99_MPa": float(np.percentile(vm, 99) / 1e6),
    "coil_ring_hoop_max_MPa": float(s_hoop.max() / 1e6),
    "coil_ring_max_displacement_mm": float(umag.max() * 1e3),
    "bucking_cylinder_hoop_compression_MPa": sigma_bucking_MPa,
    "allowables_MPa": {"REBCO_tape_tensile_hoop": 500, "316LN_at_cryo": 600, "NbTi_cable_pack": 150},
}
(OUT / "analysis.json").write_text(json.dumps(res, indent=2))
for k, v in res.items():
    print(f"{k:40s} {v:.4g}" if isinstance(v, float) else f"{k:40s} {v}")
