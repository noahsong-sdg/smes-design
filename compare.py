"""20-year cost of ownership: SMES vs supercapacitors, flywheels and batteries,
for applications where fast, high-power storage is the requirement.

Two-part capex (the PNNL/DOE convention): capex = c_kW * P + c_kWh * E_installed, where
- E_installed = max(E_needed / usable_DoD, P / C_rate_max). High-power batteries must be oversized.
- replacements = cycles over 20 yr / cycle life, floored at calendar-life replacements.
- opex = round-trip losses + standby (self-discharge or cryogenics) electricity + O&M.
SMES uses econ.py for the coil (REBCO, 20 K), so its capex follows the sizing model.

Technology prices are central assumptions taken from public sources (see COMPETITORS.md),
each with a stated low/high band. Edit TECH to test a scenario.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import econ

OUT = Path(__file__).with_name("out")
YEARS, USD_PER_KWH_ELEC = 20, 0.10

TECH = {
    # c_kW: power conversion + balance of plant; c_kWh: storage medium
    "Li-ion LFP": dict(c_kW=200, c_kWh=250, C_rate=4, dod=0.9, cycles=6_000, cal_years=15,
                       eff=0.90, standby_frac_per_h=0.0001, om_frac=0.02, response_ms=100),
    "Li-ion LTO (high power)": dict(c_kW=200, c_kWh=700, C_rate=10, dod=0.9, cycles=20_000, cal_years=20,
                                    eff=0.92, standby_frac_per_h=0.0001, om_frac=0.02, response_ms=50),
    "Supercapacitor": dict(c_kW=150, c_kWh=10_000, C_rate=3600 / 5, dod=0.75, cycles=1_000_000, cal_years=15,
                           eff=0.95, standby_frac_per_h=0.01, om_frac=0.01, response_ms=2),
    "Flywheel (steel, high speed)": dict(c_kW=300, c_kWh=6_000, C_rate=3600 / 10, dod=0.75, cycles=2_000_000, cal_years=20,
                                         eff=0.90, standby_frac_per_h=0.03, om_frac=0.03, response_ms=10),
}

APPS = {
    # power MW, duration s, cycles per year, required response ms
    "Fab voltage-sag ride-through": dict(P_MW=5, t_s=1.0, cycles_yr=30, resp_ms=4,
        note="SEMI F47 sags up to 1 s; ~$0.5-2M lost per event (EPRI)"),
    "AI training load smoothing": dict(P_MW=20, t_s=2.0, cycles_yr=5_000_000, resp_ms=20,
        note="0.1-20 Hz GPU power swings; continuous cycling"),
    "Pulsed power (fusion/accelerator)": dict(P_MW=100, t_s=1.0, cycles_yr=200_000, resp_ms=10,
        note="MW-scale pulses every few s to minutes; today flywheel M-G sets / grid"),
    "Grid fast frequency response": dict(P_MW=20, t_s=10.0, cycles_yr=2_000, resp_ms=200,
        note="sub-second response, 10 s+ duration; batteries dominate"),
}


def smes_capex(P_kW, E_kWh):
    """Coil + cryo + structure from econ.py, scaled by energy. PCS priced on P."""
    E_MJ = E_kWh * 3.6
    c = econ.cost(max(E_MJ, 0.5), "REBCO_20K")
    coil = c["capex_usd"] - (1 + econ.COSTS["epc_contingency_frac"]) * c["items"]["power_conversion"]
    pcs = (1 + econ.COSTS["epc_contingency_frac"]) * econ.COSTS["pcs_usd_per_kW"] * P_kW
    return coil + pcs, c["cryo_wallplug_kW"]


def tco(app, name):
    P = app["P_MW"] * 1e3
    E = P * app["t_s"] / 3600  # kWh needed
    cycles = app["cycles_yr"] * YEARS
    throughput = E * app["cycles_yr"]  # kWh/yr
    if name == "SMES (REBCO 20 K)":
        E_inst = E / 0.75  # current down to 50 % -> 75 % of energy usable
        capex, cryo_kW = smes_capex(P, E_inst)
        repl = 0
        loss = throughput * (1 - 0.95) + cryo_kW * 8760
        om = 0.02 * capex
        resp_ok = True
    else:
        t = TECH[name]
        E_inst = max(E / t["dod"], P / t["C_rate"])
        capex = t["c_kW"] * P + t["c_kWh"] * E_inst
        life_years = min(t["cal_years"], t["cycles"] / max(app["cycles_yr"], 1e-9))
        repl = max(0, math.ceil(YEARS / life_years) - 1)
        loss = throughput * (1 - t["eff"]) + t["standby_frac_per_h"] * E_inst * 8760
        om = t["om_frac"] * capex
        resp_ok = t["response_ms"] <= app["resp_ms"]
    storage_share = capex - (P * (TECH.get(name, {}).get("c_kW", 0)))
    total = capex + repl * storage_share + YEARS * (loss * USD_PER_KWH_ELEC + om)
    return {"capex_musd": capex / 1e6, "replacements": repl, "E_installed_kWh": E_inst,
            "opex_musd_per_yr": (loss * USD_PER_KWH_ELEC + om) / 1e6,
            "tco20_musd": total / 1e6, "response_ok": resp_ok}


names = list(TECH) + ["SMES (REBCO 20 K)"]
res = {a: {n: tco(app, n) for n in names} for a, app in APPS.items()}
(OUT / "compare.json").write_text(json.dumps({"apps": APPS, "tech": TECH, "results": res}, indent=2))

fig, axes = plt.subplots(1, len(APPS), figsize=(15, 4.4))
for ax, (a, rows) in zip(axes, res.items()):
    vals = [rows[n]["tco20_musd"] for n in names]
    cols = ["#b0b0b0" if not rows[n]["response_ok"] else ("#c0392b" if "SMES" in n else "#4a7bb7") for n in names]
    ax.barh([n.replace(" (", "\n(") for n in names], vals, color=cols)
    ax.set_xscale("log"); ax.set_title(a, fontsize=10); ax.set_xlabel("20-yr cost of ownership ($M, log)")
    for i, v in enumerate(vals):
        ax.text(v, i, f" {v:.1f}", va="center", fontsize=8)
    if ax is not axes[0]:
        ax.set_yticklabels([])
fig.suptitle("SMES vs alternatives by application (grey = too slow for the application)")
fig.tight_layout(); fig.savefig(OUT / "compare_tco.png", dpi=140); plt.close(fig)

for a, rows in res.items():
    print(f"\n== {a}  ({APPS[a]['P_MW']} MW, {APPS[a]['t_s']} s, {APPS[a]['cycles_yr']:,} cycles/yr)")
    for n in sorted(rows, key=lambda n: rows[n]["tco20_musd"]):
        r = rows[n]
        print(f"  {n:30s} capex ${r['capex_musd']:7.2f}M  repl {r['replacements']:2d}  opex ${r['opex_musd_per_yr']:6.3f}M/yr"
              f"  TCO ${r['tco20_musd']:8.2f}M  E_inst {r['E_installed_kWh']:8.1f} kWh {'' if r['response_ok'] else ' (too slow)'}")
