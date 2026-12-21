"""Capex / opex model for the toroidal SMES, swept over stored energy.

Every price is an ASSUMPTION with its basis noted; edit COSTS to test scenarios.
Uses sizing.size() so the geometry and the cost come from the same model.
Writes out/econ.json, out/econ_scaling.png, out/econ_breakdown.png.
"""
from smes.engineering.paths import case_root, PROJECT_ROOT

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from smes.engineering.sizing import CONDUCTORS, TARGET, size

OUT = case_root() / "out"
OUT.mkdir(exist_ok=True)

COSTS = {
    # Conductor price at the reference condition, then a "lift" to operating conditions
    "REBCO_20K": {
        "usd_per_kAm_ref": 73.0,     # 77 K self-field blended 2026 market price (market report); ARPA-E cites ~$300 boutique, fusion target $10-50
        "lift_to_op": 2.0,           # Ic(20 K, ~8-10 T) / Ic(77 K, s.f.) ~ 2 for perpendicular field (conservative)
        "cryo_usd_per_W": 3_000,     # single-stage GM cryocooler ~ $60k per ~20 W @ 20 K
        "cryo_W_per_W": 40,          # wall-plug watts per cold watt at 20 K
        "heat_load_W": 25,           # radiation through shield + supports + HTS current leads
    },
    "NbTi_4K": {
        "usd_per_kAm_ref": 1.0,      # NbTi at 4.2 K, 5 T, mature commodity
        "lift_to_op": 1.0,
        "cryo_usd_per_W": 35_000,    # 4 K cryocooler ~ $50k per 1.5 W, or a helium plant
        "cryo_W_per_W": 5_000,
        "heat_load_W": 4,            # needs a 4 K cold mass with conventional leads intercepted at higher temperatures
    },
    "Ic_margin": 0.7,                # operate at 70% of critical current
    "winding_fab_frac_of_conductor": 0.35,
    "winding_fab_floor_usd_per_coil": 40_000,
    "structure_mass_factor": 3.0,    # practical/virial-limit ratio for real structures
    "structure_usd_per_kg": 40.0,    # fabricated cryogenic stainless
    "cryostat_usd_per_m2": 6_000,    # vacuum vessel + 80 K shield + MLI per m^2 of outer surface
    "pcs_usd_per_kW": 250.0,         # IGBT chopper + grid inverter (similar to battery PCS)
    "V_max_kV": 2.0,                 # terminal voltage limit (insulation, dump) -> P = V * I
    "controls_quench_protection_usd": 250_000,
    "epc_contingency_frac": 0.30,
    "electricity_usd_per_kWh": 0.10,
}


def cost(E_MJ, conductor, overrides=None):
    t = {**TARGET, **CONDUCTORS[conductor], "conductor": conductor, "energy_MJ": E_MJ}
    p = size(t)
    c = {**COSTS[conductor], **(overrides or {})}
    C = COSTS
    kAm = p["ampere_turns_MA"] * 1e3 * 2 * math.pi * p["minor_radius_m"]  # kA*m at operating current
    usd_kAm = c["usd_per_kAm_ref"] / c["lift_to_op"] / C["Ic_margin"]
    conductor_usd = kAm * usd_kAm
    fab = max(C["winding_fab_frac_of_conductor"] * conductor_usd,
              C["winding_fab_floor_usd_per_coil"] * t["n_coils"])
    structure = p["virial_min_structure_kg"] * C["structure_mass_factor"] * C["structure_usd_per_kg"]
    r_c = p["cryostat_outer_radius_m"] - p["major_radius_m"]
    area = 4 * math.pi**2 * p["major_radius_m"] * r_c
    cryostat = area * C["cryostat_usd_per_m2"]
    cryo = c["heat_load_W"] * (1 + area / 20) * c["cryo_usd_per_W"]  # heat load grows with surface
    P_kW = C["V_max_kV"] * t["I_op_A"]
    pcs = P_kW * C["pcs_usd_per_kW"]
    items = {
        "conductor": conductor_usd, "winding_fab": fab, "structure": structure,
        "cryostat": cryostat, "cryocoolers": cryo, "power_conversion": pcs,
        "controls_protection": C["controls_quench_protection_usd"],
    }
    items["epc_contingency"] = C["epc_contingency_frac"] * sum(items.values())
    total = sum(items.values())
    cryo_kW = c["heat_load_W"] * (1 + area / 20) * c["cryo_W_per_W"] / 1e3
    return {
        "energy_MJ": E_MJ, "energy_kWh": E_MJ / 3.6, "power_MW": P_kW / 1e3,
        "discharge_s": E_MJ * 1e3 / P_kW, "kAm": kAm, "items": items, "capex_usd": total,
        "usd_per_kW": total / P_kW, "usd_per_kWh": total / (E_MJ / 3.6),
        "cryo_wallplug_kW": cryo_kW,
        "cryo_opex_usd_per_yr": cryo_kW * 8760 * COSTS["electricity_usd_per_kWh"],
        "standby_loss_pct_of_energy_per_hr": 100 * cryo_kW * 3600 / (E_MJ * 1e3),
    }


if __name__ == "__main__":
    energies = [1, 3, 10, 30, 100, 300, 1000]
    res = {k: [cost(E, k) for E in energies] for k in CONDUCTORS}
    # REBCO price sensitivity at 10 MJ
    sens = {f"${v}/kAm": cost(10, "REBCO_20K", {"usd_per_kAm_ref": v})["capex_usd"]
            for v in (20, 50, 73, 150, 300)}
    (OUT / "econ.json").write_text(json.dumps({"assumptions": COSTS, "sweep": res,
                                               "rebco_price_sensitivity_10MJ": sens}, indent=2))

    fig, ax = plt.subplots(figsize=(7, 4.2))
    for k, rows in res.items():
        ax.loglog(energies, [r["usd_per_kWh"] / 1e3 for r in rows], "o-", label=k)
    ax.axhline(0.25, color="gray", ls="--", lw=0.8); ax.text(1.1, 0.28, "Li-ion system ~$250/kWh", color="gray")
    ax.set_xlabel("stored energy (MJ)"); ax.set_ylabel("capex ($k per kWh stored)")
    ax.set_title("SMES capex per unit energy vs size"); ax.legend(); fig.tight_layout()
    fig.savefig(OUT / "econ_scaling.png", dpi=140); plt.close(fig)

    base = cost(10, "REBCO_20K")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    names, vals = zip(*sorted(base["items"].items(), key=lambda kv: kv[1]))
    ax.barh(names, [v / 1e6 for v in vals], color="#4a7bb7")
    ax.set_xlabel("$M"); ax.set_title(f"10 MJ REBCO SMES capex: ${base['capex_usd']/1e6:.2f}M")
    fig.tight_layout(); fig.savefig(OUT / "econ_breakdown.png", dpi=140); plt.close(fig)

    print(f"{'cond':10s}{'MJ':>6s}{'MW':>5s}{'sec':>7s}{'capex $M':>10s}{'$/kW':>8s}{'$/kWh':>11s}{'cryo kW':>9s}{'loss %/h':>9s}")
    for k, rows in res.items():
        for r in rows:
            print(f"{k:10s}{r['energy_MJ']:6g}{r['power_MW']:5.0f}{r['discharge_s']:7.1f}{r['capex_usd']/1e6:10.2f}"
                  f"{r['usd_per_kW']:8.0f}{r['usd_per_kWh']:11,.0f}{r['cryo_wallplug_kW']:9.1f}{r['standby_loss_pct_of_energy_per_hr']:9.1f}")
    print("REBCO price sensitivity @10 MJ:", {k: f"${v/1e6:.2f}M" for k, v in sens.items()})
    print("10 MJ breakdown:", {k: f"${v/1e3:.0f}k" for k, v in base["items"].items()})
