"""Lever L07: honest competitor model (EDLC supercap, LTO and LFP power cells) vs SMES on cycle life, efficiency, response.

Every competitor is sized by a grid search over oversize X (installed usable energy / required) and, for the
supercap, top-voltage derating v = V_top/V_R. Each design point carries its own aging, efficiency, heat, thermal
management, replacement schedule, mass and cost, and the cheapest (or lightest) feasible point is kept.

Constants: SOURCES[...] gives a URL / paper; anything tagged ASSUMED is not sourced to a datasheet.
Accounting matches integrated/model.py: capex x (1+0.30)(1+0.20), undiscounted TCO = capex + replacements + years x opex,
fixed O&M 2 %/yr of capex, same PCS $/kW and kg/kW as the SMES (both need a 20 MW converter), PCS losses excluded
for both (SMES model omits them too).
  .venv/bin/python integrated/levers/L07_cyclelife/competitors.py   -> competitors.json + table on stdout
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.parameters import DEFAULTS
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = evidence_dir("L07_cyclelife")
from smes.integrated import model as M  # noqa: E402  read-only: APPS, PCS and space constants

YR = 3.156e7
MULT = (1 + M.CONTINGENCY) * (1 + M.BOP)

SOURCES = {
    "skel": "Skeleton SkelMod 51V/54V188F datasheet 02-DS-20260605 (skeletontech.com/hubfs/01-DS-2026-03-10-SKELMOD-51V188F-SM-1B.pdf)",
    "maxwell_k2": "Maxwell K2 2.7V BCAP3000 datasheet (maxwell.com/wp-content/uploads/2022/11/3003279-EN.3_DS_2.7V-3000F-Cell-BCAP3000-P270.pdf)",
    "maxwell_125": "Maxwell BMOD0063 P125 datasheet 1014696 (mouser.com/datasheet/2/257/125V_Module_datasheet-1889913.pdf)",
    "eaton_xlr": "Eaton XLR-48R6167-R product page (eaton.com/us/en-us/skuPage.XLR-48R6167-R.html)",
    "doe_sc": "DOE/OE-0039 Supercapacitors Technology Strategy Assessment, Jul 2023, Table 2 (energy.gov)",
    "toshiba_hp": "Toshiba 20Ah-HP SCiB press release 2022-01 (news.toshiba.com)",
    "toshiba_brochure": "Toshiba SCiB brochure Rev.100322 (10C charge, 85 % usable SOC)",
    "eepower_lto": "EEPower, 'LTO batteries for peak shaving' (Toshiba author): 20,000 cycles 5C/5C, 35 C, 0-100 % SOC; LTO ~3x LFP $/kWh",
    "a123": "Lithium Werks ANR26650M1B datasheet Aug 2022 SF00008 rev2 (lithiumwerks.com/wp-content/uploads/2022/08/26650-Power-Cell-080322.pdf)",
    "preger": "Preger et al., J. Electrochem. Soc. 167, 120532 (2020): LFP fade per Ah throughput weakly DOD-dependent",
    "irena": "IRENA 2025: utility battery storage system cost USD 192/kWh (2024)",
    "spacex": "SpaceX Capabilities & Services: Falcon Heavy USD 97M / 63.8 t LEO (~USD 1,500/kg)",
    "repo_sc_band": "COMPETITIVE-ANALYSIS.md re-sourced supercap band 7k/12k/25k $/kWh (Thunder Said, Eaton list prices)",
}

# ------------------------------------------------------------------ technologies (central values; bands in BANDS)
SC = dict(  # Skeleton SkelMod 51V188F module = reference EDLC building block
    C=188.0, V_R=51.0, R=3.4e-3, m=16.0, I_pk=3120.0,             # [skel] 1 s ESR, 1 s peak current, typical mass
    N_full=1e6, p_cyc=math.log(2) / math.log(51 / 48),           # [skel] 1 M cycles 51->25.5 V, 2 M at 48->24 V  => p ~ 11.4
    L_cal=10.0, p_cal=math.log(2500 / 1500) / math.log(51 / 48),  # [skel]/[maxwell_k2] 10 yr RT; 1500 h@51 V vs 2500 h@48 V => p ~ 8.4
    v_min=0.80,                                                  # ASSUMED: do not extrapolate the voltage law below 0.8 V_R
    k=1.5,                                                       # ASSUMED band 1-2 (depth exponent; aging.py, unsourced)
    Rth=0.41, cool_gain=3.0,                                     # [skel] 0.41 K/W natural; ASSUMED forced air 3x better
    usd_kwh=12000.0,                                             # [repo_sc_band] central; DOE 19,200 storage block [doe_sc]
    rack=1.15,                                                   # ASSUMED racks, busbars, cabling over module mass
    I_pulse_frac=0.5,                                            # ASSUMED: 2 s pulses limited to 50 % of the 1 s peak
)
LTO = dict(  # Toshiba SCiB 20Ah-HP
    V=2.3, Ah=20.0, m=0.545, R=0.63e-3,                          # [toshiba_hp]; R DERIVED: 1900 W @50 % SOC 10 s to 1.5 V (ASSUMED V_min)
    soc_win=0.85, C_pk=10.0,                                     # [toshiba_brochure] 85 % usable SOC, 10C charge
    N_full=20000.0, k=1.0, L_cal=20.0,                           # [eepower_lto] 20 k EFC; k=1 throughput law [preger]; L_cal ASSUMED
    Rth=2.0,                                                     # ASSUMED cell->coolant K/W, liquid-cooled prismatic
    hyst=0.01,                                                   # ASSUMED OCV hysteresis/coulombic loss per round trip
    usd_kwh=600.0, pack=1 / 0.75,                                # ASSUMED 3x LFP [eepower_lto]x[irena]; ASSUMED cell/pack mass 0.75 (Toshiba 24-cell module ~14-15 kg)
)
LFP = dict(  # A123 / Lithium Werks ANR26650M1B power cell
    V=3.3, Ah=2.6, m=0.076, R=8.5e-3,                            # [a123]; R DERIVED: >4000 W/kg 2 s pulse to 2.0 V
    soc_win=0.80, C_pk=8.0,                                      # ASSUMED 80 % window; [a123] 8C max pulse charge (10 s)
    N_full=4000.0, k=1.0, L_cal=15.0,                            # [a123] >4000 cyc 1C/1C 100 % DOD; k=1 [preger]; L_cal ASSUMED
    Rth=4.0, hyst=0.02,                                          # ASSUMED (26650 cylinder, liquid-cooled); LFP hysteresis ASSUMED
    usd_kwh=300.0, pack=1 / 0.70,                                # ASSUMED power-cell pack $/kWh; ASSUMED cell/pack 0.70
)
THERM = dict(kg_per_kW=5.0, usd_per_kW=1000.0, T_amb=25.0)      # ASSUMED chiller+loop per kW heat; coolant at 25 C
LAUNCH_USD_KG = 1500.0                                           # [spacex] Falcon Heavy list; band 200 (Starship target) - 6000
NAVY_MIN_LIFE_YR = 5.0                                           # ASSUMED: replace only at ~5-yr overhauls on a ship
X_GRID = np.geomspace(1.0, 1e4, 300)
V_GRID = np.linspace(0.80, 1.0, 21)


def _arr(T):
    return 2 ** ((min(T, 200.0) - THERM["T_amb"]) / 10.0)        # ASSUMED Arrhenius: life halves per +10 C (vendor rule)


def supercap(A, X, v, p=SC, *, therm=THERM):
    E_u, P, n = A["E_usable_MJ"] * 1e6, A["P_MW"] * 1e6, A["cycles_per_yr"]
    Vt = v * p["V_R"]
    E_mod = 0.75 * 0.5 * p["C"] * Vt**2                           # usable V_top -> V_top/2
    N_mod = X * E_u / E_mod
    D = 1.0 / X                                                   # depth relative to the rated V -> V/2 swing
    Vb = Vt * math.sqrt(1 - 0.75 * D)
    pm = P / N_mod
    # constant-power discharge: loss = p R C ln(Vt/Vb) each way; delivered = C (Vt^2 - Vb^2) / 2
    loss_frac = 4 * pm * p["R"] * math.log(Vt / Vb) / (Vt**2 - Vb**2)
    i_pk = pm / Vb
    q_mod = n / YR * loss_frac * E_u / N_mod                       # W per module, time-averaged
    T = therm["T_amb"] + q_mod * p["Rth"] / p["cool_gain"]
    L_cal = p["L_cal"] * (1 / v) ** p["p_cal"] / _arr(T)
    N_cyc = p["N_full"] * (1 / v) ** p["p_cyc"] * D ** -p["k"] / _arr(T)
    L = 1 / (1 / L_cal + n / N_cyc)
    ok = (i_pk <= p["I_pulse_frac"] * p["I_pk"]) and T <= 65.0
    m_bank = N_mod * p["m"] * p["rack"]
    usd_bank = N_mod * 0.5 * p["C"] * p["V_R"] ** 2 / 3.6e6 * p["usd_kwh"]   # priced on rated energy
    return dict(ok=ok, L=L, m_bank=m_bank, usd_bank=usd_bank, rte=1 - loss_frac, q_W=q_mod * N_mod, T=T,
                X=X, v=v, D=D, i_pk=i_pk, kJkg_pack=E_u / m_bank / 1e3)


def battery(A, X, p, *, therm=THERM):
    E_u, P, n = A["E_usable_MJ"] * 1e6, A["P_MW"] * 1e6, A["cycles_per_yr"]
    E_cell = p["V"] * p["Ah"] * 3600
    N = X * E_u / (E_cell * p["soc_win"])
    D = E_u / (N * E_cell)                                         # fraction of nameplate per cycle
    pc = P / N; i = pc / p["V"]
    loss_frac = 2 * i * p["R"] / p["V"] + p["hyst"]
    q_cell = n / YR * loss_frac * E_u / N
    T = therm["T_amb"] + q_cell * p["Rth"]
    N_cyc = p["N_full"] * D ** -p["k"] / _arr(T)
    L = 1 / (1 / (p["L_cal"] / _arr(T)) + n / N_cyc)
    ok = (i <= p["C_pk"] * p["Ah"]) and T <= 50.0
    m_bank = N * p["m"] * p["pack"]
    usd_bank = N * E_cell / 3.6e6 * p["usd_kwh"]
    return dict(ok=ok, L=L, m_bank=m_bank, usd_bank=usd_bank, rte=1 - loss_frac, q_W=q_cell * N, T=T,
                X=X, D=D, C_rate=i / p["Ah"], kJkg_pack=E_u / m_bank / 1e3)


def system(d, A, launch=LAUNCH_USD_KG, *, therm=THERM, settings=DEFAULTS):
    """Add thermal management, PCS, replacements, electricity -> lifetime mass and TCO (model.py conventions)."""
    Y, space = A["years"], A.get("space", False)
    n_rep = max(0, math.ceil(Y / d["L"] - 1e-9) - 1)
    q_kW = d["q_W"] / 1e3
    if space:   # lost energy must be generated (solar) and rejected (radiator): same constant as the SMES wall-plug
        m_th, usd_th = settings.SPACE_POWER_KG_PER_KW * q_kW, therm["usd_per_kW"] * q_kW
    else:
        m_th, usd_th = therm["kg_per_kW"] * q_kW, therm["usd_per_kW"] * q_kW
    m_pcs, usd_pcs = A["P_MW"] * 1e3 / settings.PCS_KW_PER_KG, settings.PCS_USD_PER_KW * A["P_MW"] * 1e3
    mass = d["m_bank"] + m_th + m_pcs
    capex = MULT * (d["usd_bank"] + usd_th + usd_pcs + settings.CONTROLS_USD)
    rep_usd = n_rep * MULT * d["usd_bank"]
    opex = q_kW * 8760 * A["elec_usd_kwh"] + 0.02 * capex
    m_life = mass + n_rep * d["m_bank"]
    tco = capex + rep_usd + Y * opex + (launch * m_life if space else 0.0)
    return dict(d, n_rep=n_rep, mass_t=mass / 1e3, m_life_t=m_life / 1e3, capex_musd=capex / 1e6,
                tco_musd=tco / 1e6, loss_kW=q_kW, kJkg_sys=A["E_usable_MJ"] * 1e3 / mass)


def best(tech, A, goal, launch=LAUNCH_USD_KG, sc=SC, lto=LTO, lfp=LFP, *, therm=THERM, settings=DEFAULTS, x_grid=X_GRID, v_grid=V_GRID):
    """goal: 'tco' | 'life_mass' | 'mass' (installed, life >= NAVY_MIN_LIFE_YR)."""
    cands = []
    for X in x_grid:
        if tech == "supercap":
            pts = [supercap(A, X, v, sc, therm=therm) for v in v_grid]
        else:
            pts = [battery(A, X, lto if tech == "LTO" else lfp, therm=therm)]
        for d in pts:
            if not d["ok"]:
                continue
            if goal == "mass" and d["L"] < min(NAVY_MIN_LIFE_YR, A["years"]):
                continue
            cands.append(system(d, A, launch, therm=therm, settings=settings))
    if not cands:
        return None
    key = {"tco": "tco_musd", "life_mass": "m_life_t", "mass": "mass_t"}[goal]
    return min(cands, key=lambda s: s[key])


GOALS = {"ai_smoothing": "tco", "navy_pulse": "mass", "orbital_dc": "life_mass"}


def smes_ref():
    j = json.loads((PROJECT_ROOT / "studies/magnet/evidence/optimize.json").read_text())
    out = {}
    for app, det in (("ai_smoothing", "cowound"), ("navy_pulse", "cowound"), ("orbital_dc", "plain")):
        r = M.evaluate(j[f"{app}/{det}"]["x"], app)
        tco = r["tco_musd"] + (LAUNCH_USD_KG * r["mass_t"] * 1e3 / 1e6 if M.APPS[app].get("space") else 0.0)
        out[app] = dict(mass_t=r["mass_t"], m_life_t=r["mass_t"], tco_musd=tco, capex_musd=r["capex_musd"],
                        kJkg_sys=M.APPS[app]["E_usable_MJ"] / r["mass_t"], wallplug_kW=r["wallplug_kW"])
    return out


def fmt(s):
    keys = ["X", "v", "D", "C_rate", "T", "rte", "L", "n_rep", "kJkg_pack", "kJkg_sys", "mass_t", "m_life_t", "loss_kW",
            "capex_musd", "tco_musd"]
    return "  ".join(f"{k}={s[k]:.3g}" for k in keys if k in s)


if __name__ == "__main__":
    # 1. nameplate pack-level energy density at X=1 (no oversize), usable window
    print("module/pack usable kJ/kg at nameplate (no oversize):")
    print(f"  Skeleton 51V188F: {0.75 * 0.5 * SC['C'] * SC['V_R']**2 / SC['m'] / 1e3:.1f} module, "
          f"{0.75 * 0.5 * SC['C'] * SC['V_R']**2 / SC['m'] / SC['rack'] / 1e3:.1f} racked")
    print(f"  Maxwell BMOD0063 125V: {0.75 * 140 * 3600 / 60.5 / 1e3:.1f} module;  Eaton XLR-48: {0.75 * 196042.7 / 14.197 / 1e3:.1f} module")
    for nm, p in (("LTO 20Ah-HP", LTO), ("LFP 26650", LFP)):
        e = p["V"] * p["Ah"] * 3600 * p["soc_win"]
        print(f"  {nm}: {e / p['m'] / 1e3:.0f} cell, {e / p['m'] / p['pack'] / 1e3:.0f} pack")
    ref = smes_ref()
    res = {"smes": ref, "competitors": {}}
    for app, goal in GOALS.items():
        A = M.APPS[app]
        print(f"\n== {app}  (goal {goal}; {A['E_usable_MJ']} MJ, {A['P_MW']} MW, {A['cycles_per_yr']:.0e}/yr, {A['years']} yr)")
        s = ref[app]
        print(f"  SMES      mass {s['mass_t']:.1f} t  kJ/kg {s['kJkg_sys']:.2f}  TCO {s['tco_musd']:.1f} M$")
        res["competitors"][app] = {}
        for tech in ("supercap", "LTO", "LFP"):
            b = best(tech, A, goal)
            res["competitors"][app][tech] = b
            print(f"  {tech:9s} " + (fmt(b) if b else "infeasible"))
    (output_path(Path(HERE / "competitors.json").name)).write_text(json.dumps(res, indent=1, default=float))
