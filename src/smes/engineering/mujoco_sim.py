"""MuJoCo rigid-body dynamics of the SMES cold mass on its supports: Lorentz load cycling,
an earthquake, and a single-coil quench, all in one 20 s run.

Model (MJCF built below):
  world -> cold mass (bucking cylinder + shear panels + cases' share; 3 translations + 3 rotations on
           springs = the 12 angled G10 bipod struts) -> 18 coil bodies (radial + vertical slide joints on
           springs = the inner-leg wedges and shear keys; stiffness from the Code_Aster displacement).
Loads (applied as xfrc each step):
  - centering force F0 (I/I0)^2 inward on every coil (F0 from analysis.py; 0.478 MN per coil)
  - AI-smoothing current swings: I/I0 between 0.7 and 1.0 at 0.5 Hz from t = 4 s
  - earthquake 6-16 s: Kanai-Tajimi filtered noise, PGA 0.3 g horizontal + 0.2 g vertical, applied as
    -m a_g on every body (relative coordinates, exact for this linear system)
  - t = 12 s: coil 0's section dumps (tau = 0.28 s, the B3 18-section case) while the rest keep current:
    the forces between the coils change, but their sum on the cold mass stays zero
Writes out/mujoco.json (peaks, frequencies) and out/mujoco_track.json (24 fps poses for Blender),
out/mujoco_response.png.
"""
from smes.engineering.paths import case_root, PROJECT_ROOT

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

HERE = case_root()
OUT = HERE / "out"
P = json.loads((HERE / "params.json").read_text())
AN = json.loads((OUT / "analysis.json").read_text())
R, a, n = P["major_radius_m"], P["minor_radius_m"], P["inputs"]["n_coils"]
F0 = AN["centering_force_per_coil_MN"] * 1e6

M_COIL = 200.0        # kg per module: winding pack ~58 kg + stainless case ~140 kg (CAD volumes)
M_COLD = 900.0        # kg: bucking cylinder + shear panels + 3x virial structure share
K_RADIAL = F0 / 0.5e-3  # N/m: Code_Aster wedge/key compression ~0.5 mm under F0 (of 3.4 mm total)
K_Z = 0.5 * K_RADIAL
K_LAT, K_VERT = 3.0e7, 2.0e8   # N/m: 12 G10 struts (E 25 GPa, d 80 mm, L ~0.6 m), bipod geometry
K_ROT = 3.0e7         # N m/rad rocking
ZETA = 0.02
DT, T_END = 2e-4, 20.0


def damping(k, m):
    return 2 * ZETA * math.sqrt(k * m)


coils = []
for i in range(n):
    th = 2 * math.pi * i / n
    c, s = math.cos(th), math.sin(th)
    coils.append(f"""
      <body name="coil{i}" pos="{R*c:.4f} {R*s:.4f} 0">
        <joint name="cr{i}" type="slide" axis="{c:.5f} {s:.5f} 0" stiffness="{K_RADIAL:.4g}" damping="{damping(K_RADIAL, M_COIL):.4g}"/>
        <joint name="cz{i}" type="slide" axis="0 0 1" stiffness="{K_Z:.4g}" damping="{damping(K_Z, M_COIL):.4g}"/>
        <geom type="cylinder" size="{a:.3f} 0.05" euler="90 0 {math.degrees(th):.3f}" mass="{M_COIL}" contype="0" conaffinity="0"/>
      </body>""")
xml = f"""
<mujoco model="smes">
  <option timestep="{DT}" gravity="0 0 -9.81" integrator="implicitfast"/>
  <worldbody>
    <body name="cold" pos="0 0 0">
      <joint name="tx" type="slide" axis="1 0 0" stiffness="{K_LAT}" damping="{damping(K_LAT, M_COLD + n*M_COIL):.4g}"/>
      <joint name="ty" type="slide" axis="0 1 0" stiffness="{K_LAT}" damping="{damping(K_LAT, M_COLD + n*M_COIL):.4g}"/>
      <joint name="tz" type="slide" axis="0 0 1" stiffness="{K_VERT}" damping="{damping(K_VERT, M_COLD + n*M_COIL):.4g}"/>
      <joint name="rx" type="hinge" axis="1 0 0" stiffness="{K_ROT}" damping="{damping(K_ROT, 2000):.4g}"/>
      <joint name="ry" type="hinge" axis="0 1 0" stiffness="{K_ROT}" damping="{damping(K_ROT, 2000):.4g}"/>
      <geom type="cylinder" size="{R-a:.3f} 0.3" mass="{M_COLD}" contype="0" conaffinity="0"/>
      {''.join(coils)}
    </body>
  </worldbody>
</mujoco>"""
m = mujoco.MjModel.from_xml_string(xml)
d = mujoco.MjData(m)
# static gravity sag: start from equilibrium by settling
mujoco.mj_forward(m, d)

# ---------------------------------------------------------------- ground motion (Kanai-Tajimi)
rng = np.random.default_rng(5)
t = np.arange(0, T_END, DT)
def kt(pga, fg=2.5, zg=0.6):
    w = rng.normal(size=t.size)
    wg = 2 * math.pi * fg
    x = v = 0.0; out = np.empty_like(w)
    for k in range(t.size):  # ground filter: x'' + 2 z wg x' + wg^2 x = w ; a = -(2 z wg x' + wg^2 x)
        acc = w[k] / math.sqrt(DT) - 2 * zg * wg * v - wg**2 * x
        v += acc * DT; x += v * DT
        out[k] = -(2 * zg * wg * v + wg**2 * x)
    env = np.clip((t - 6) / 1.5, 0, 1) * np.clip((16 - t) / 2.0, 0, 1)
    out *= env
    return out * pga * 9.81 / np.abs(out).max()
ag = np.c_[kt(0.3), kt(0.3) * 0.7, kt(0.2)]

def current(tt):
    if tt < 4:
        return tt / 4
    if tt >= 12:
        # Converter trips off at quench detection (t = 12 s); free decay is given by coil_scales(tt)
        return 0.85 + 0.15 * math.cos(2 * math.pi * 0.5 * (12.0 - 4.0))
    return 0.85 + 0.15 * math.cos(2 * math.pi * 0.5 * (tt - 4))
# per-coil currents after detection at 12 s from the coupled circuit (quench_circuit.py); the design case is the
# worst credible fault (coil-0 dump switch failed low). Set SMES_QUENCH_SCENARIO=nominal for the normal dump.
import os
QC = json.loads((OUT / "quench_circuit_currents.json").read_text())[os.environ.get("SMES_QUENCH_SCENARIO", "R0_failed_low_0.1x")]
QC_T, QC_S = np.array(QC["t"]), np.array(QC["scale"])


def coil_scales(tt):
    if tt < 12:
        return np.ones(n)
    k = min(int(np.searchsorted(QC_T, tt - 12)), len(QC_T) - 1)
    return QC_S[k]


def quench_scale(tt):
    return float(coil_scales(tt)[0])

FK = np.array(json.loads((OUT / "quench_force_matrix.json").read_text()))
coil_ids = [m.body(f"coil{i}").id for i in range(n)]
cold_id = m.body("cold").id
masses = m.body_mass.copy()
dirs = np.array([[math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0] for i in range(n)])
rec = {"t": [], "coil_dr_mm": [], "coil_dz_mm": [], "cold_xyz_mm": [], "cold_rot_mrad": [], "I": [], "leg_force_kN": []}
fps_every = int(round(1 / 24 / DT))
for k, tt in enumerate(t):
    s = current(tt)
    d.xfrc_applied[:] = 0
    # Coil forces from the Biot-Savart matrix of quench_circuit.py: they include the forces between the coils, and their sum is zero.
    cs = s * coil_scales(tt); Fc = np.einsum("i,j,ijk->ik", cs, cs, FK)
    for i, bid in enumerate(coil_ids):
        d.xfrc_applied[bid, :3] = Fc[i]
    for bid in range(1, m.nbody):
        d.xfrc_applied[bid, :3] += -masses[bid] * ag[k]
    mujoco.mj_step(m, d)
    if k % fps_every == 0:
        q = d.qpos
        rec["t"].append(float(tt)); rec["I"].append(s)
        rec["cold_xyz_mm"].append([float(q[0]) * 1e3, float(q[1]) * 1e3, float(q[2]) * 1e3])
        rec["cold_rot_mrad"].append([float(q[3]) * 1e3, float(q[4]) * 1e3])
        rec["coil_dr_mm"].append([float(q[5 + 2 * i]) * 1e3 for i in range(n)])
        rec["coil_dz_mm"].append([float(q[6 + 2 * i]) * 1e3 for i in range(n)])
        rec["leg_force_kN"].append(float(math.hypot(K_LAT * q[0], K_LAT * q[1]) / 1e3))

Mt = M_COLD + n * M_COIL
freqs = {"cold_mass_lateral_Hz": math.sqrt(K_LAT / Mt) / (2 * math.pi), "cold_mass_vertical_Hz": math.sqrt(K_VERT / Mt) / (2 * math.pi),
         "coil_radial_Hz": math.sqrt(K_RADIAL / M_COIL) / (2 * math.pi)}
dr = np.array(rec["coil_dr_mm"]); xyz = np.array(rec["cold_xyz_mm"]); tt = np.array(rec["t"])
lat = np.hypot(xyz[:, 0], xyz[:, 1])
peaks = {
    "coil_radial_static_mm": float(np.median(dr[(tt > 4) & (tt < 6)].min(axis=1))),
    "coil_radial_peak_mm": float(np.abs(dr).max()),
    "cold_mass_lateral_peak_mm_quake": float(lat[(tt > 6) & (tt < 12)].max()),
    "cold_mass_lateral_peak_mm_quench": float(lat[tt > 12].max()),
    "strut_set_lateral_force_peak_kN": float(K_LAT * lat.max() * 1e-6),  # lat is in mm
    "quench_scenario": os.environ.get("SMES_QUENCH_SCENARIO", "R0_failed_low_0.1x"),
    # one G10 strut, d 80 mm, L 0.6 m: Euler buckling pi^2 E I / L^2 (pinned), E = 25 GPa
    "strut_buckling_kN_each": math.pi**2 * 25e9 * (math.pi * 0.04**4 / 4) / 0.6**2 / 1e3,
    "strut_compressive_kN_each": 400e6 * math.pi * 0.04**2 / 1e3,
}
(OUT / "mujoco.json").write_text(json.dumps({"inputs": {"F0_MN": F0 / 1e6, "K_radial": K_RADIAL, "K_lat": K_LAT, "K_vert": K_VERT,
                                                         "M_coil": M_COIL, "M_cold": M_COLD}, "freqs": freqs, "peaks": peaks}, indent=2))
(OUT / "mujoco_track.json").write_text(json.dumps(rec))

fig, ax = plt.subplots(3, 1, figsize=(8, 7), sharex=True)
ax[0].plot(tt, rec["I"], label="I / I0"); ax[0].plot(tt, [quench_scale(x) for x in tt], label="coil 0 current (fault dump at 12 s, quench_circuit.py)")
ax[0].legend(fontsize=8); ax[0].set_ylabel("current")
ax[1].plot(tt, dr[:, 0], label="coil 0"); ax[1].plot(tt, dr[:, 9], label="coil 9 (opposite)"); ax[1].set_ylabel("coil radial (mm)"); ax[1].legend(fontsize=8)
ax[2].plot(tt, xyz[:, 0], label="x"); ax[2].plot(tt, xyz[:, 1], label="y"); ax[2].plot(tt, xyz[:, 2], label="z")
ax[2].axvspan(6, 16, color="orange", alpha=0.1); ax[2].text(6.2, ax[2].get_ylim()[1] * 0.8, "0.3 g earthquake", fontsize=8)
ax[2].set_ylabel("cold mass (mm)"); ax[2].set_xlabel("time (s)"); ax[2].legend(fontsize=8)
fig.suptitle("MuJoCo: SMES cold mass under load cycling, earthquake and single-coil quench")
fig.tight_layout(); fig.savefig(OUT / "mujoco_response.png", dpi=140); plt.close(fig)
print(json.dumps({"freqs": freqs, "peaks": peaks}, indent=1))
