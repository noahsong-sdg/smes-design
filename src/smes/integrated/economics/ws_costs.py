"""Cost-input workstream: replace the unsourced cost numbers with bottom-up or cited ones and measure how each moves
the SMES - supercap gap (central duty, REBCO mf 1, supercap $12k/kWh k 1.5).

Method. The two central designs are evaluated once with the project model (the same calls as decomp.py). The 20-yr
cost of each is then rebuilt line by line in `ledger()`, which reproduces the model totals exactly at the old inputs.
Each revised input is applied to that ledger alone and then all together, with the designs held fixed. Holding the
designs fixed is first order: re-optimising can only lower each total further. Labels: SOURCED / JUDGEMENT / GUESS.
See studies/economics/workstreams/costs.md for the citations.

  PYTHONPATH=src python -c "from smes.integrated.economics import ws_costs as W; W.main(output_dir='/abs/dir')"
"""
import dataclasses
import json
import math
import warnings
from pathlib import Path

from smes.integrated import model as M
from smes.integrated.parameters import DEFAULTS

warnings.filterwarnings("ignore")

# ------------------------------------------------------------------ bottom-up converter price ($ per kVA of stage rating)
# Device prices: single-unit distributor listings for press-pack-free IGBT modules (JUDGEMENT from listing ranges, to verify):
#   3.3 kV / 1500 A single switch (FZ1500R33HE3 class) about $1,800 (1,200-2,800); diode module about 40 % of that.
DEV = dict(usd=(1200.0, 1800.0, 2800.0), V=3300.0, A=1500.0, diode_frac=0.4,
           v_derate=0.55,          # SOURCED practice: cosmic-ray FIT limits put 3.3 kV parts at about 1.8 kV DC
           i_derate=0.8)           # JUDGEMENT: peak current over nominal for second-scale pulses


def converter_usd_per_kva(kind, case=1):
    """kind 'chopper' (SMES asymmetric H-bridge: 2 switches + 2 diodes see V and I) or 'dcdc' (supercap half-bridge
    buck-boost to a DC link at 1.25 x V_high: 2 switches with co-pack diodes, plus a filter inductor). case 0/1/2 = low/central/high."""
    usd_kva_dev = DEV["usd"][case] / (DEV["V"] * DEV["A"] / 1e3)                    # $ per switch-kVA
    va_per_kva = 1 / (DEV["v_derate"] * DEV["i_derate"])
    semis = va_per_kva * usd_kva_dev * ((2 + 2 * DEV["diode_frac"]) if kind == "chopper" else 2 * 1.25)
    if kind == "chopper":
        semis *= 1.5               # JUDGEMENT: extra parallel strings to cut conduction drop (see CHOP_DROP below)
    f = (0.7, 1.0, 1.5)[case]
    parts = dict(semis=semis,
                 gate_drive_sensing=0.4 * semis,                      # JUDGEMENT: drivers + current/voltage sensing
                 dc_link_caps=3.0 * f,                                # JUDGEMENT: film capacitors
                 inductor=(0.0 if kind == "chopper" else 8.0 * f),    # SMES coil is its own inductor
                 cooling=(4.0 if kind == "chopper" else 2.0) * f,     # chopper conducts DC all the time
                 switchgear_busbar_cabinet=10.0 * f,                  # DC disconnects, busbar, enclosure
                 local_controls=3.0 * f)
    direct = sum(parts.values())
    price = direct * 1.3 * (1.4, 1.6, 1.9)[case]                     # JUDGEMENT: assembly/test 30 %, vendor margin x1.4-1.9
    return price, parts


# Grid inverter + MV transformer + switchgear, $/kW. JUDGEMENT anchored on PNNL 2022 (BESS PCS) and NREL PV benchmarks.
GRID_USD_KW = (80.0, 110.0, 175.0)
# SMES quench dump: resistor bank + DC vacuum breaker at about 3.6 kA, 7 kV, 63 MJ. Not in the model. JUDGEMENT.
DUMP_USD = (0.1e6, 0.25e6, 0.6e6)

# ------------------------------------------------------------------ technology-specific contingency x balance of plant
# Replaces one flat 1.30 x 1.20 = 1.56. AACE 18R-97 class 4 contingency bands; FOAK magnet gets the top of the band.
MULTS = {
    "converter":  (1.10 * 1.10, 1.10 * 1.15, 1.20 * 1.25),   # mature product; transformer already in GRID_USD_KW
    "magnet":     (1.30 * 1.20, 1.40 * 1.25, 1.60 * 1.35),   # first of a kind: foundation for forces, vacuum, fence
    "cryo":       (1.05 * 1.10, 1.10 * 1.15, 1.20 * 1.20),   # catalogue cryocoolers
    "sc_bank":    (1.05 * 1.15, 1.10 * 1.25, 1.20 * 1.35),   # HVAC, containers, NFPA 855 fire suppression, spacing
    "controls":   (1.56, 1.56, 1.56),
}
ELEC = (0.06, 0.08, 0.12)            # SOURCED: EIA industrial average 2024 about 8 c/kWh; data-center tariffs 6-12 c
PCS_LIFE = (12.0, 20.0, 25.0)        # JUDGEMENT: BESS PCS designed for 20 yr with mid-life fan/capacitor refurbishment
PCS_REFURB = 0.10                    # JUDGEMENT: refurbishment at year 10, fraction of converter capex
CHOP_DROP = (1.8, 2.6, 3.5)          # JUDGEMENT from IGBT output curves: 3.5 V at full current, about 2.6 V with 1.5x devices
CRYO_CAPEX = (0.10e6, 0.14e6, 0.25e6)   # JUDGEMENT: two 20 K GM coolers (~25 W each) with compressors, N+1
CRYO_SERVICE_YR = (10e3, 16e3, 30e3)    # JUDGEMENT: cold-head + adsorber service, about $8k per unit per year
SC_USD_KWH = (8000.0, 12000.0, 20000.0)  # SOURCED range: 48 V modules list at about $19-26k/kWh singly; volume ~half


def baseline():
    """Central designs from the project model (as decomp.py)."""
    from smes.integrated.economics import global_sensitivity as G, crossover as X, ai_smoothing as AS
    o = G.one((0, {**X.CEN, "magnet_factor": 1.0}, "central", 80), return_evaluation=True)
    st = G.parameters(X.CEN, base=G.DEFAULT_STUDY)
    d = G.base("central")
    s = AS.supercap(d, 12000, "k1.5", settings=st)
    sm = sm_entry(o, st, d)
    P = sm["P_W"]
    return sm, sc_entry(s, P, st), st


def sm_entry(o, st, d, magnet_scale=1.0):
    """Ledger inputs for an SMES design (global_sensitivity.one(..., return_evaluation=True)). magnet_scale divides out
    a magnet factor that was used only to steer the optimiser, so the ledger applies its own markups once."""
    thru = st.MP * d["thru_GWh_yr"] * 1e6
    P, smin, V = o["P_W"], o["s_min"], o["V_V"]
    I_rms = P / (smin * V) * math.sqrt(0.5 * (1 + smin * smin))
    parts = dict(o["parts"])
    for k in ("winding", "copper", "structure", "cryostat"):
        if k in parts:
            parts[k] /= magnet_scale
    return dict(P_W=P, s_min=smin, V_V=V, I_rms=I_rms, n_drop=2 * math.ceil(V / st.DEV_V_DC), thru_kWh=thru,
                mag=sum(parts.values()), cryo=o["cryo_capex"], Q_cold_W=o.get("Q_cold_W", 25.0),
                ctrl=o["cost_musd"]["controls"] * 1e6,
                wallplug_W=o["wallplug_W"], model_tco=o["tco_musd"], model_conv_kW=o["conv_loss_kW"])


def reoptimised_smes(case, d, maxiter=80, *, q=None, extra=None, base=None, cond=None, seed=1, popsize=8, polish=False):
    """Re-optimise the SMES design with the revised relative prices of a cost case (or an explicit input set q). The
    optimiser sees the chopper and grid $/kW, electricity price, converter markup, IGBT voltage/drop ratings, and the
    magnet markup as a magnet factor (magnet / converter markup). extra: more global_sensitivity parameters (e.g. inv_loss);
    base: settings to start from (e.g. a lower V_MAX_V). The design it picks is then priced in the ledger as usual."""
    from smes.integrated.economics import global_sensitivity as G, crossover as X
    q = revised(case) if q is None else q; grid, chop = q["grid"], q["chop"]
    mf = q["mult"]["magnet"] / q["mult"]["converter"]
    p = {**X.CEN, "magnet_factor": mf, "pcs_usd_kw": grid + chop, "grid_frac": grid / (grid + chop),
         "elec_usd_kwh": q["elec"], "contingency_bop": q["mult"]["converter"], **(extra or {})}
    if cond:
        p["cond"] = cond
    base = G.DEFAULT_STUDY if base is None else base
    base = dataclasses.replace(base, DEV_V_DC=q.get("dev_v_dc", M.DEV_V_DC), DEV_DROP=q.get("drop", M.DEV_DROP))
    st = G.parameters(p, base=base)
    o = G.one((0, p, "central", maxiter), settings=base, return_evaluation=True, duty=d, seed=seed, popsize=popsize, polish=polish)
    return sm_entry(o, st, d, magnet_scale=mf)


def sc_entry(s, P, st):
    """Ledger inputs for a supercap design (a dict from ai_smoothing.supercap or ws_wear.supercap_mech)."""
    grid = st.PCS_GRID_FRAC * st.PCS_USD_PER_KW * P / 1e3
    store_kva = (s["pcs_usd"] - grid) / ((1 - st.PCS_GRID_FRAC) * st.PCS_USD_PER_KW)
    return dict(P_W=P, store_kVA=store_kva, bank=s["bank_usd"], th=s["thermal_usd"], heat_kW=s["thermal_usd"] / 1000.0,
                loss_kWh=s["loss_kWh"], life=s["life_yr"], ctrl=st.CONTROLS_USD, model_tco=s.get("tco_musd"), kWh=s.get("kWh_rated"))


OLD = dict(grid=175.0, chop=75.0, dcdc=75.0, dump=0.0, mult=dict.fromkeys(MULTS, 1.56), elec=0.10, life=15.0, refurb=0.0,
           drop=3.5, dev_v_dc=M.DEV_V_DC, cryo=None, cryo_svc=None, sc_kwh=12000.0, inv=0.015, dcdc_loss=0.010)


def ledger(sm, sc, q, settings=DEFAULTS):
    """20-yr PV cost ($M) of SMES and supercap from line items; q = input set (OLD reproduces the model)."""
    ann = M.annuity(settings=settings); m = q["mult"]
    rep = lambda L: M.pv_replacements(L, settings=settings)
    salv = lambda L: M.salvage(L, settings=settings)
    refurb = q["refurb"] * (1 + settings.DISC) ** -10
    # SMES — scale N+1 25 W GM cryocooler count when Q_cold_W > 25 W (2 coolers = 25 W firm; 3 = 50 W firm, etc.)
    n_cool = max(2, math.ceil(sm.get("Q_cold_W", 25.0) / 25.0) + 1)
    cryo = sm["cryo"] if q["cryo"] is None else q["cryo"] * (n_cool / 2.0)
    pcs_s = q["grid"] * sm["P_W"] / 1e3 + q["chop"] * sm["P_W"] / sm["s_min"] / 1e3
    mag = sm["mag"] + q["dump"]
    capex_s = m["magnet"] * mag + m["converter"] * pcs_s + m["controls"] * sm["ctrl"] + m["cryo"] * cryo
    dev_v_dc = q.get("dev_v_dc", M.DEV_V_DC)
    n_drop = 2 * math.ceil(sm["V_V"] / dev_v_dc)
    conv_W = n_drop * q["drop"] * sm["I_rms"] + (q["inv"] + q["dcdc_loss"]) * 2 * sm["thru_kWh"] / 8.76
    svc = M.CRYO_MAINT * cryo if q["cryo_svc"] is None else q["cryo_svc"] * (n_cool / 2.0)
    opex_s = (sm["wallplug_W"] + conv_W) * 8.76 * q["elec"] + 0.02 * (capex_s - m["cryo"] * cryo) + svc
    tco_s = (capex_s + ann * opex_s + m["converter"] * pcs_s * (rep(q["life"]) + refurb)
             - (m["magnet"] * mag + m["cryo"] * cryo) * salv(M.MAGNET_LIFE) - m["converter"] * pcs_s * salv(q["life"]))
    # supercap (th is facility thermal hardware, not replaced on cell life -> salvage on bank only)
    bank = sc["bank"] * q["sc_kwh"] / 12000.0
    pcs_c = q["grid"] * sc["P_W"] / 1e3 + q["dcdc"] * sc["store_kVA"]
    capex_c = m["sc_bank"] * (bank + sc["th"]) + m["converter"] * pcs_c + m["controls"] * sc["ctrl"]
    opex_c = sc["heat_kW"] * 8760 * q["elec"] + sc["loss_kWh"] * q["elec"] + 0.02 * capex_c
    tco_c = (capex_c + m["sc_bank"] * bank * rep(sc["life"]) + m["converter"] * pcs_c * (rep(q["life"]) + refurb) + ann * opex_c
             - m["sc_bank"] * bank * salv(sc["life"]) - m["converter"] * pcs_c * salv(q["life"]))
    return dict(smes=tco_s / 1e6, sc=tco_c / 1e6, gap=(tco_s - tco_c) / 1e6, conv_kW=conv_W / 1e3,
                pcs_smes=pcs_s / 1e6, pcs_sc=pcs_c / 1e6, n_drop=n_drop)


def revised(case=1):
    c = case
    return dict(grid=GRID_USD_KW[c], chop=converter_usd_per_kva("chopper", c)[0], dcdc=converter_usd_per_kva("dcdc", c)[0],
                dump=DUMP_USD[c], mult={k: v[c] for k, v in MULTS.items()}, elec=ELEC[c], life=PCS_LIFE[c],
                refurb=PCS_REFURB, drop=CHOP_DROP[c], dev_v_dc=DEV["V"] * DEV["v_derate"],
                cryo=CRYO_CAPEX[c], cryo_svc=CRYO_SERVICE_YR[c], sc_kwh=SC_USD_KWH[c],
                inv=OLD["inv"], dcdc_loss=OLD["dcdc_loss"])


# one-at-a-time groups: which keys of the input set each change touches
GROUPS = {
    "grid inverter $/kW": ["grid"],
    "SMES chopper $/kVA (bottom-up)": ["chop"],
    "supercap DC-DC $/kVA (bottom-up)": ["dcdc"],
    "SMES quench dump + DC breaker (missing item)": ["dump"],
    "technology-specific contingency x BOP": ["mult"],
    "electricity price": ["elec"],
    "converter life 20 yr + refurb": ["life", "refurb"],
    "chopper conduction drop": ["drop"],
    "cryocooler capex + service": ["cryo", "cryo_svc"],
    "supercap $/kWh": ["sc_kwh"],
}


def main(*, output_dir, settings=DEFAULTS):
    out_dir = Path(output_dir); out_dir.mkdir(parents=True, exist_ok=True)
    sm, sc, st = baseline()
    base = ledger(sm, sc, OLD, settings=st)
    print(f"model  SMES {sm['model_tco']:.2f}  SC {sc['model_tco']:.2f} | ledger SMES {base['smes']:.2f} SC {base['sc']:.2f} gap {base['gap']:+.2f}"
          f"  chopper conduction {sm['n_drop'] * 3.5 * sm['I_rms'] / 1e3:.0f} kW of {sm['model_conv_kW']:.0f} kW")
    assert abs(base["smes"] - sm["model_tco"]) < 0.02 and abs(base["sc"] - sc["model_tco"]) < 0.02, "ledger does not reproduce the model"
    conv = {k: {n: dict(zip(("usd_kva", "direct_parts"), converter_usd_per_kva(k, i))) for i, n in enumerate(("low", "central", "high"))}
            for k in ("chopper", "dcdc")}
    for k, v in conv.items():
        print(f"{k:8s} $/kVA low/central/high " + " / ".join(f"{v[n]['usd_kva']:.0f}" for n in ("low", "central", "high")))
    rows = {}
    for name, keys in GROUPS.items():
        r = {}
        for i, n in enumerate(("low", "central", "high")):
            q = dict(OLD); rv = revised(i)
            for k in keys:
                q[k] = rv[k]
            r[n] = ledger(sm, sc, q, settings=st)
        rows[name] = dict(dgap_central=r["central"]["gap"] - base["gap"], dgap_low_case=r["low"]["gap"] - base["gap"],
                          dgap_high_case=r["high"]["gap"] - base["gap"], central=r["central"])
        print(f"{name:46s} gap {r['central']['gap']:+6.2f} (moves {rows[name]['dgap_central']:+5.2f}; low-input case {rows[name]['dgap_low_case']:+5.2f}, high {rows[name]['dgap_high_case']:+5.2f})"
              f"  SMES {r['central']['smes']:.2f} SC {r['central']['sc']:.2f}")
    allc = {n: ledger(sm, sc, revised(i), settings=st) for i, n in enumerate(("low", "central", "high"))}
    for n, r in allc.items():
        print(f"ALL revised, {n:7s} inputs: SMES {r['smes']:.2f}  SC {r['sc']:.2f}  gap {r['gap']:+.2f}  (converters SMES {r['pcs_smes']:.2f} SC {r['pcs_sc']:.2f} $M raw)")
    # mixed corners: what makes SMES look best / worst under the revised ranges
    def corner(smes_good):
        q = revised(1)
        lo, hi = revised(0), revised(2)
        pick = lambda good_for_smes_if_low: lo if good_for_smes_if_low == smes_good else hi
        q.update(chop=pick(True)["chop"], dcdc=pick(False)["dcdc"], dump=pick(True)["dump"], drop=pick(True)["drop"],
                 cryo=pick(True)["cryo"], cryo_svc=pick(True)["cryo_svc"], sc_kwh=pick(False)["sc_kwh"],
                 mult={**q["mult"], "magnet": pick(True)["mult"]["magnet"], "sc_bank": pick(False)["mult"]["sc_bank"]},
                 elec=pick(True)["elec"])
        return ledger(sm, sc, q, settings=st)
    corners = dict(smes_best=corner(True), smes_worst=corner(False))
    print(f"corners: SMES-favourable gap {corners['smes_best']['gap']:+.2f}, SMES-unfavourable gap {corners['smes_worst']['gap']:+.2f}")
    # value of a quote: swing of the gap across each input's own range, all else at revised central
    swing = {}
    for name, keys in GROUPS.items():
        g = []
        for i in (0, 2):
            q = revised(1); rv = revised(i)
            for k in keys:
                q[k] = rv[k]
            g.append(ledger(sm, sc, q, settings=st)["gap"])
        swing[name] = abs(g[1] - g[0])
    for name, v in sorted(swing.items(), key=lambda t: -t[1]):
        print(f"  swing of gap across range: {name:46s} {v:5.2f} $M")
    (out_dir / "ws_costs.json").write_text(json.dumps(dict(baseline_designs=dict(smes=sm, sc=sc), base=base, converters=conv,
                                                           one_at_a_time=rows, all_revised=allc, corners=corners, swing=swing,
                                                           inputs=dict(central=revised(1), low=revised(0), high=revised(2))),
                                                      indent=1, default=float))


if __name__ == "__main__":
    raise SystemExit("Use main(output_dir=...)")
