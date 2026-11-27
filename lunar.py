"""Lunar case: SMES vs batteries, supercaps, flywheels and regenerative fuel cells, scored by
DELIVERED MASS (the dominant cost on the Moon), for a polar ISRU microgrid.

What changes on the Moon (south-polar permanently shadowed regions, PSRs):
- Ambient ~40 K and hard vacuum. The SMES needs no vacuum vessel and no (or a tiny) cryocooler:
  operate the REBCO at 40-50 K behind a sun shade and MLI, radiating to the cold sky.
- Every other technology must be HEATED in a PSR (Li-ion needs > ~0 C, supercaps > -40 C,
  fuel-cell water must not freeze). Heater power has to come from the power plant, whose mass is
  charged at FSP_KG_PER_KWE (NASA Fission Surface Power, 40 kWe class, ~6 t).
- Replacements are delivered too, so cycle life converts directly into mass.
Score = system mass + heater-power plant mass + replacements over MISSION_YR, x delivery price.

Writes out/lunar.json and out/lunar_map.png.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import sizing

OUT = Path(__file__).with_name("out")
band = json.loads((OUT / "tape_band.json").read_text())
FFJ = band["fits"][next(k for k in band["fits"] if k.startswith("Faraday"))]
BPERP_FRAC = band["field_map"]["B_perp_max_T"] / band["field_map"]["B_max_T"]

MISSION_YR, CYCLES_PER_DAY = 10, 20          # ISRU load levelling: excavator/furnace pulses
FSP_KG_PER_KWE = 150                          # fission surface power, ~6 t per 40 kWe
USD_PER_KG_DELIVERED = 1.0e6                  # CLPS-class landed cost, ~$1-1.5M/kg
PCS_KG_PER_KW = 0.5                           # power electronics, same for all (SiC, space-rated)

# Non-SMES technologies: specific energy (Wh/kg, system), specific power (W/kg), cycle life,
# heater W per kg in a PSR (insulated enclosure held warm), structural/thermal overhead fraction
TECH = {
    "Li-ion (space grade)":   dict(wh_kg=150, w_kg=450, dod=0.8, cycles=5_000, heater_w_kg=1.0, overhead=0.3),
    "Supercapacitor":         dict(wh_kg=5, w_kg=5_000, dod=0.75, cycles=1_000_000, heater_w_kg=0.5, overhead=0.2),
    "Flywheel (composite)":   dict(wh_kg=25, w_kg=2_000, dod=0.75, cycles=1_000_000, heater_w_kg=0.3, overhead=0.3),
    "Regen. fuel cell":       dict(wh_kg=600, w_kg=50, dod=1.0, cycles=10_000, heater_w_kg=2.0, overhead=0.5),
}

T_OP, B_PEAK = 45.0, 3.0                      # REBCO at 45 K in a PSR, modest field
SIGMA, RHO_STRUCT, STRUCT_FACTOR = 500e6, 1600, 2.0   # carbon-composite structure (virial bound x2)
TAPE_KG_PER_M = 0.004 * 95e-6 * 8_500          # 4 mm tape, ~3.2 g/m
MLI_KG_PER_M2, CRYO_KG = 1.5, 30.0             # MLI + sun shade; one small cryocooler for margin


def kim(B, f):
    return f["Ic0"] / (1 + B / f["B0"]) ** f["alpha"]


def smes_mass(E_J, P_W):
    t = {**sizing.TARGET, "energy_MJ": E_J / 0.75 / 1e6, "B_peak_T": B_PEAK, "I_op_A": max(2e3, 2 * P_W / 2e3)}
    p = sizing.size(t)
    fit = FFJ["45"] if T_OP == 45 else FFJ[str(int(T_OP))]
    ic_tape = kim(BPERP_FRAC * B_PEAK, fit) * 0.4 * 0.85     # A per 4 mm tape, 15 % length derating
    kAm = p["ampere_turns_MA"] * 1e6 * 2 * math.pi * p["minor_radius_m"]
    tape_m = kAm / (0.7 * ic_tape)
    conductor = tape_m * TAPE_KG_PER_M * 2.0                  # x2 for copper stabilizer + insulation
    structure = STRUCT_FACTOR * RHO_STRUCT * (E_J / 0.75) / SIGMA
    area = 4 * math.pi**2 * p["major_radius_m"] * (p["minor_radius_m"] + 0.1)
    return conductor + structure + area * MLI_KG_PER_M2 + CRYO_KG + PCS_KG_PER_KW * P_W / 1e3, tape_m / 1e3


def other_mass(name, E_J, P_W):
    t = TECH[name]
    m = max(E_J / 3600 / (t["wh_kg"] * t["dod"]), P_W / t["w_kg"]) * (1 + t["overhead"])
    cycles = CYCLES_PER_DAY * 365 * MISSION_YR
    units = math.ceil(cycles / t["cycles"])
    heater_plant = m * t["heater_w_kg"] / 1e3 * FSP_KG_PER_KWE
    return units * m + heater_plant + PCS_KG_PER_KW * P_W / 1e3


P_grid = [10e3, 30e3, 100e3, 300e3, 1e6]   # W
t_grid = [1, 10, 60, 600, 3600, 6 * 3600]  # s
names = list(TECH) + ["SMES (REBCO 45 K, PSR)"]
table = []
for P in P_grid:
    for ts in t_grid:
        E = P * ts
        row = {"P_kW": P / 1e3, "t_s": ts}
        for n in TECH:
            row[n] = other_mass(n, E, P)
        row[names[-1]], row["smes_tape_km"] = smes_mass(E, P)
        row["winner"] = min(names, key=lambda n: row[n])
        table.append(row)
(OUT / "lunar.json").write_text(json.dumps({"assumptions": {"TECH": TECH, "T_op_K": T_OP, "B_peak_T": B_PEAK,
    "sigma_MPa": SIGMA / 1e6, "mission_yr": MISSION_YR, "cycles_per_day": CYCLES_PER_DAY,
    "fsp_kg_per_kWe": FSP_KG_PER_KWE, "usd_per_kg": USD_PER_KG_DELIVERED}, "table": table}, indent=2))

colors = {n: c for n, c in zip(names, ["#4a7bb7", "#e1a23b", "#6aa84f", "#8e7cc3", "#c0392b"])}
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
ax = axes[0]
for r in table:
    ax.scatter(r["t_s"], r["P_kW"], s=900, marker="s", color=colors[r["winner"]])
    ratio = min(r[n] for n in TECH) / r[names[-1]]
    ax.text(r["t_s"], r["P_kW"], f"{ratio:.1f}x" if r["winner"] == names[-1] else "", ha="center", va="center", fontsize=7, color="w")
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("discharge duration (s)"); ax.set_ylabel("power (kW)")
ax.set_title("Lightest delivered system (label: SMES mass advantage)")
for n, c in colors.items():
    ax.scatter([], [], color=c, marker="s", label=n)
ax.legend(fontsize=7, loc="lower left")
ax = axes[1]
P = 100e3
for n in names:
    ax.loglog(t_grid, [next(r[n] for r in table if r["P_kW"] == 100 and r["t_s"] == ts) for ts in t_grid], "o-",
              color=colors[n], label=n)
ax.set_xlabel("discharge duration (s)"); ax.set_ylabel("delivered mass over 10 yr (kg)")
ax.set_title("100 kW buffer: mass incl. replacements + heater power"); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(OUT / "lunar_map.png", dpi=140); plt.close(fig)

print(f"{'kW':>6}{'s':>7} " + " ".join(f"{n[:14]:>14}" for n in names) + "  winner")
for r in table:
    print(f"{r['P_kW']:6.0f}{r['t_s']:7.0f} " + " ".join(f"{r[n]:14,.0f}" for n in names) + f"  {r['winner']}")
