"""B1: critical-current band from measured REBCO data -> margins for this SMES.

Data: Robinson Research Institute HTS wire database (figshare collection 2861821).
For each tape, "Minimum Ic" = Ic at the worst field angle (field roughly perpendicular
to the tape face). "Maximum Ic" = Ic at the best angle (field parallel to the face).
Units are Ic per cm of width.

Model (derivation in TAPE-PERFORMANCE-DERIVATION.md):
  Ic_perp(B, T) = Ic0(T) / (1 + B/B0(T))**alpha(T)          (Kim-type fit per tape, per T)
  B_eff = sqrt(B_perp**2 + (eps * B_par)**2)                (Blatter anisotropic scaling)
  Ic(B, theta, T) = Ic_perp(B_eff, T)
eps is fitted so that Ic_perp(eps * B) matches the measured maximum-angle Ic at 4-8 T.

Then for every point in the winding pack (3D magpylib field), it computes:
- tapes in parallel per turn needed for 2000 A at a 70 % load-line fraction
- the coil critical current along the load line (B scales with I)
- the temperature margin (T at which the coil reaches Ic)
- the total tape length and cost
"""
from smes.engineering.paths import case_root, PROJECT_ROOT

import glob
import io
import json
import math
import contextlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import brentq, curve_fit

HERE = case_root()
DATA = PROJECT_ROOT / "data" / "robinson"
OUT = HERE / "out"
TEMPS = [20, 25, 30, 35, 40, 45, 50]
W_TAPE_CM = 0.4            # 4 mm tape
T_TAPE_MM = 0.095          # 50 um substrate + 2x20 um Cu + buffers/HTS/Ag (typical 4 mm tape)
LOAD_FRAC = 0.70           # operate at <= 70 % of coil critical current
TAPE_USD_PER_M = (15, 24, 35)  # low / central / high, 4 mm tape (2025-26 market reports)


def kim(B, Ic0, B0, alpha):
    return Ic0 / (1 + B / B0) ** alpha


def load_tape(d):
    name = open(d / "Description.txt", errors="replace").read().split("\n")[1]
    name = name.split(":", 1)[1].split(" 2G")[0].split(" HTS")[0].strip()
    out = {"name": name, "fits": {}}
    mins = pd.read_excel(d / "Minimum Ic field dependences.xlsx", sheet_name=None)
    maxs = pd.read_excel(d / "Maximum Ic field dependences.xlsx", sheet_name=None)
    for T in TEMPS:
        key = f"{T}K"
        if key not in mins:
            continue
        s = mins[key]
        s = s[s["Field (T)"] >= 0.5]
        B, Ic = s["Field (T)"].to_numpy(), s["Ic/w (A/cm)"].to_numpy()
        p, _ = curve_fit(kim, B, Ic, p0=(Ic.max() * 2, 1.0, 0.8), maxfev=20000,
                         bounds=([0, 1e-3, 0.05], [1e6, 50, 3]))
        # anisotropy: find eps so that Ic_perp(eps*B) = Ic_max(B) for 4-8 T
        m = maxs.get(key)
        eps = None
        if m is not None:
            m = m[(m["Field (T)"] >= 4) & (m["Field (T)"] <= 8.01)]
            ratios = []
            for Bm, Im in zip(m["Field (T)"], m["Ic/w (A/cm)"]):
                if Im > kim(0, *p):
                    continue
                f = lambda x: kim(x, *p) - Im
                if f(0) > 0 > f(Bm):
                    ratios.append(brentq(f, 0, Bm) / Bm)
            eps = float(np.median(ratios)) if ratios else None
        out["fits"][T] = {"Ic0": p[0], "B0": p[1], "alpha": p[2], "eps": eps,
                          "Bmax_data": float(s["Field (T)"].max()),
                          "rms_err_pct": float(100 * np.sqrt(np.mean((kim(B, *p) / Ic - 1) ** 2)))}
        if T == 20:
            out["raw20"] = (B.tolist(), Ic.tolist())
            if maxs.get(key) is not None:
                mm = maxs[key]; mm = mm[mm["Field (T)"] >= 0.5]
                out["raw20max"] = (mm["Field (T)"].tolist(), mm["Ic/w (A/cm)"].tolist())
    return out


tapes = [load_tape(Path(d)) for d in sorted(glob.glob(str(DATA / "[0-9]*")))]

# ---------------------------------------------------------------- field map from the 3D model
with contextlib.redirect_stdout(io.StringIO()):
    import analysis as A  # builds the magpylib model of the current design (also refreshes out/ plots)

a, R, pr, pa = A.a, A.R, A.pr, A.pa
psi = np.linspace(0, 2 * math.pi, 72, endpoint=False)
dr = np.linspace(-pr / 2, pr / 2, 5)
dy = np.linspace(-pa / 2, pa / 2, 5)
PS, DR, DY = np.meshgrid(psi, dr, dy, indexing="ij")
rr = a + DR
pts = np.c_[(R + rr * np.cos(PS)).ravel(), DY.ravel(), (rr * np.sin(PS)).ravel()]
Bv = A.B(pts)
nrm = np.c_[np.cos(PS).ravel(), np.zeros(PS.size), np.sin(PS).ravel()]  # tape normal (pancake winding)
B_perp = np.abs(np.sum(Bv * nrm, axis=1))
B_par = np.linalg.norm(Bv - (np.sum(Bv * nrm, axis=1))[:, None] * nrm, axis=1)
B_mag = np.linalg.norm(Bv, axis=1)
I_op = A.I
turn_len_total = A.P["total_turns"] * 2 * math.pi * a  # m of conductor (one cable per turn)


def tape_ic(fit, scale):
    """Ic per tape (A) at every map point, with all fields scaled by `scale` (load line)."""
    eps = fit["eps"] if fit["eps"] is not None else 0.25
    Beff = np.sqrt((B_perp * scale) ** 2 + (eps * B_par * scale) ** 2)
    return kim(Beff, fit["Ic0"], fit["B0"], fit["alpha"]) * W_TAPE_CM


rows = []
for t in tapes:
    f20 = t["fits"].get(20)
    if f20 is None:
        continue
    worst = tape_ic(f20, 1.0).min()                      # A per tape at the worst point, I = I_op
    n_tapes = math.ceil(I_op / (LOAD_FRAC * worst))      # tapes in parallel per turn
    # coil critical current on the load line: n * Ic_tape(B(I)) = I
    g = lambda s: n_tapes * tape_ic(f20, s).min() - s * I_op
    s_c = brentq(g, 1e-3, 20)
    # temperature margin: highest T (fitted temperatures, interpolated) where I_op is still below Ic
    margins = {T: n_tapes * tape_ic(fit, 1.0).min() / I_op for T, fit in t["fits"].items()}
    Ts = sorted(margins)
    T_cs = None
    for T1, T2 in zip(Ts, Ts[1:]):
        if margins[T1] >= 1 > margins[T2]:
            T_cs = T1 + (T2 - T1) * (margins[T1] - 1) / (margins[T1] - margins[T2])
    if T_cs is None and margins[Ts[-1]] >= 1:
        T_cs = f">{Ts[-1]}"
    km = n_tapes * turn_len_total / 1e3
    Je = I_op / (n_tapes * W_TAPE_CM * 10 * T_TAPE_MM)    # A/mm2 over bare tapes
    rows.append({
        "tape": t["name"], "Ic20_selffield_perp_A_per_cm": round(kim(0, f20["Ic0"], f20["B0"], f20["alpha"])),
        "Ic20_8T_perp_A_per_cm": round(kim(8, f20["Ic0"], f20["B0"], f20["alpha"])),
        "eps_anisotropy": None if f20["eps"] is None else round(f20["eps"], 3),
        "fit_rms_err_pct": round(f20["rms_err_pct"], 1),
        "worst_point_Ic_per_tape_A": round(float(worst), 1),
        "tapes_per_turn": n_tapes, "load_line_fraction": round(1 / s_c, 3),
        "coil_Ic_A": round(s_c * I_op), "T_current_sharing_K": T_cs if isinstance(T_cs, str) else round(T_cs, 1),
        "tape_km_4mm": round(km, 1), "Je_bare_A_per_mm2": round(Je),
        "tape_cost_musd": [round(km * 1e3 * p / 1e6, 2) for p in TAPE_USD_PER_M],
    })

rows.sort(key=lambda r: r["tape_km_4mm"])
res = {
    "field_map": {"B_max_T": float(B_mag.max()), "B_perp_max_T": float(B_perp.max()),
                  "B_par_max_T": float(B_par.max())},
    "assumptions": {"tape_width_mm": 4, "tape_thickness_mm": T_TAPE_MM, "load_fraction": LOAD_FRAC,
                    "tape_usd_per_m_low_mid_high": TAPE_USD_PER_M, "winding": "pancake, tape normal = coil-local radial"},
    "tapes": rows,
    "fits": {t["name"]: t["fits"] for t in tapes},
}
(OUT / "tape_band.json").write_text(json.dumps(res, indent=2, default=float))

# plots: data + fits at 20 K, and the margin band
fig, ax = plt.subplots(figsize=(7.5, 4.6))
Bp = np.linspace(0, 10, 200)
for i, t in enumerate(tapes):
    c = f"C{i}"
    if "raw20" in t:
        ax.plot(*t["raw20"], ".", color=c, ms=3)
        f = t["fits"][20]
        ax.plot(Bp, kim(Bp, f["Ic0"], f["B0"], f["alpha"]), "-", color=c, lw=1, label=t["name"][:28])
ax.axvline(B_perp.max(), color="k", ls=":", lw=0.8); ax.text(B_perp.max(), ax.get_ylim()[1] * 0.9, " max B⊥ in coil", fontsize=8)
ax.set_xlabel("B (T), worst angle"); ax.set_ylabel("Ic / width (A/cm) at 20 K")
ax.set_title("Measured REBCO tapes at 20 K (dots) and Kim fits (lines)")
ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(OUT / "tape_band_20K.png", dpi=140); plt.close(fig)

fig, ax = plt.subplots(figsize=(7.5, 3.8))
names = [r["tape"][:26] for r in rows]
ax.barh(names, [r["tape_km_4mm"] for r in rows], color="#4a7bb7")
for i, r in enumerate(rows):
    ax.text(r["tape_km_4mm"], i, f"  {r['tapes_per_turn']} tapes/turn, ${r['tape_cost_musd'][1]}M", va="center", fontsize=8)
ax.set_xlabel("km of 4 mm tape needed (70 % load line)"); ax.set_title("Tape needed for the 10 MJ SMES, by supplier")
fig.tight_layout(); fig.savefig(OUT / "tape_band_km.png", dpi=140); plt.close(fig)

print(json.dumps(res["field_map"], indent=1))
print(pd.DataFrame(rows).drop(columns=["tape_cost_musd"]).to_string(index=False))
print("tape cost $M (low/mid/high):", {r["tape"][:20]: r["tape_cost_musd"] for r in rows})
