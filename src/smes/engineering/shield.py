"""Can the SMES toroid double as an active radiation shield? Trace protons through its real field.

Uses the magpylib filament model from analysis.py (the 10 MJ, 18-coil, 2 kA design at full current,
plus a 50 %-current case: an SMES that is discharged shields less). Protons start on a 3 m sphere,
isotropic directions, each aimed at a random point of the 'protected volume' (the central hole of
the torus: cylinder r < 0.35 m, |z| < 0.25 m). A relativistic Boris pusher integrates the orbit.
Transmission = fraction that enters the protected volume; with the field off it is 1 by construction.

Reference spectra: solar particle events (SPE) are dominated by protons below ~200 MeV;
galactic cosmic rays (GCR) peak near ~0.5-1 GeV/nucleon.
Writes out/shield.json and out/shield.png.
"""
from smes.engineering.paths import case_root, PROJECT_ROOT

import contextlib
import io
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

with contextlib.redirect_stdout(io.StringIO()):
    from smes.engineering import analysis as A
OUT = case_root() / "out"
C, MP, QE = 2.998e8, 0.938272, 1.602e-19   # m/s, GeV, C
rng = np.random.default_rng(3)
R_PROT, Z_PROT = 0.35, 0.25
N_P = 300


def run(KE_GeV, field_scale):
    gamma = 1 + KE_GeV / MP
    beta = np.sqrt(1 - 1 / gamma**2)
    m = MP * 1.783e-27 * 1e0  # GeV/c^2 -> kg (1 GeV/c^2 = 1.783e-27 kg)
    d = rng.normal(size=(N_P, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    tgt = np.c_[rng.uniform(-1, 1, N_P) * R_PROT / np.sqrt(2), rng.uniform(-1, 1, N_P) * R_PROT / np.sqrt(2),
                rng.uniform(-1, 1, N_P) * Z_PROT]
    x = tgt - 3.0 * d
    u = d * gamma * beta * C               # u = gamma v
    ds = 0.01
    dt = ds / (beta * C)
    alive = np.ones(N_P, bool); hit = np.zeros(N_P, bool)
    qmdt2 = QE / (m * gamma) * dt / 2
    for _ in range(int(9.0 / ds)):
        idx = np.where(alive)[0]
        if idx.size == 0:
            break
        B = A.B(x[idx]) * field_scale
        t = qmdt2 * B
        s = 2 * t / (1 + np.sum(t * t, axis=1))[:, None]
        up = u[idx] + np.cross(u[idx], t)
        u[idx] = u[idx] + np.cross(up, s)
        x[idx] += u[idx] / gamma * dt
        r = np.hypot(x[idx, 0], x[idx, 1])
        inside = (r < R_PROT) & (np.abs(x[idx, 2]) < Z_PROT)
        hit[idx[inside]] = True
        gone = inside | (np.linalg.norm(x[idx], axis=1) > 4.2)
        alive[idx[gone]] = False
    # incidence class: near-equatorial (crosses the windings) vs polar (through the open hole)
    polar = np.abs(d[:, 2]) > np.cos(np.radians(45))
    return {"KE_MeV": KE_GeV * 1e3, "field": field_scale, "transmission": float(hit.mean()),
            "transmission_equatorial": float(hit[~polar].mean()), "transmission_polar": float(hit[polar].mean())}


rows = [run(E, s) for s in (1.0, 0.5) for E in (0.05, 0.1, 0.2, 0.5, 1.0, 2.0)]
BL = float(np.trapezoid(np.linalg.norm(A.B(np.c_[np.linspace(A.R - A.a - 0.3, A.R + A.a + 0.3, 400),
                                                  np.zeros(400), np.zeros(400)]), axis=1),
                        np.linspace(A.R - A.a - 0.3, A.R + A.a + 0.3, 400)))
p_cut = 0.3 * BL / 2  # GeV/c, rough: gyro-diameter ~ field-crossing length
KE_cut = (np.sqrt(p_cut**2 + MP**2) - MP) * 1e3
res = {"design": {"R_m": A.R, "a_m": A.a, "I_A": A.I}, "BL_Tm_radial": BL, "analytic_cutoff_MeV": KE_cut,
       "protected_volume": {"r_m": R_PROT, "half_height_m": Z_PROT}, "rows": rows}
(OUT / "shield.json").write_text(json.dumps(res, indent=2))

fig, ax = plt.subplots(figsize=(7, 4))
for s, ls in ((1.0, "-"), (0.5, "--")):
    rr = [r for r in rows if r["field"] == s]
    E = [r["KE_MeV"] for r in rr]
    ax.semilogx(E, [r["transmission"] for r in rr], "k" + ls, marker="o", label=f"all directions, {int(s*100)} % current")
    ax.semilogx(E, [r["transmission_equatorial"] for r in rr], "C0" + ls, marker="s", label=f"equatorial (through windings), {int(s*100)} %")
    ax.semilogx(E, [r["transmission_polar"] for r in rr], "C3" + ls, marker="^", label=f"polar (open hole), {int(s*100)} %")
ax.axvspan(10, 200, color="orange", alpha=0.12); ax.text(15, 0.05, "SPE protons", fontsize=8)
ax.axvspan(300, 3000, color="purple", alpha=0.08); ax.text(500, 0.05, "GCR peak", fontsize=8)
ax.set_xlabel("proton kinetic energy (MeV)"); ax.set_ylabel("fraction reaching protected volume")
ax.set_title("10 MJ SMES toroid as an active shield (field off = 1.0)"); ax.set_ylim(0, 1.05); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(OUT / "shield.png", dpi=140); plt.close(fig)
print(f"radial BL = {BL:.2f} T m, analytic cutoff ~{KE_cut:.0f} MeV")
for r in rows:
    print(r)
