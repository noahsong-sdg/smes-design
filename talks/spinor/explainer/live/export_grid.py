"""Export the ws_costs ledger as a small live grid for the explainer (live/grid.json -> inlined into live/model.js).

What is computed: the SMES is the RE-OPTIMISED central design, the same call as ws_headline.py "reopt" at central
(ws_costs.reoptimised_smes(1, global_sensitivity.base('central'), 80)) but with the ws_voltage adders (insulation,
converter premium above 6 kV, HV feedthroughs) inside the optimiser objective and coil voltage free (live/headline_design.py;
the full model evaluation is captured so its cost parts can be scaled). That is the coil every physics scene draws. The
adders are also added to the SMES ledger at every node (insulation + feedthrough into "storage", converter premium into
"converters"), recomputed per discount rate and horizon; they do not move with the sliders. The supercap is the ws_costs.baseline bank (12k/kWh,
k 1.5, model life, central duty). Both designs are then HELD FIXED (no re-optimisation per slider point).
ws_costs.ledger with ws_costs.revised(1) (central sourced inputs) prices them. With the designs and
markups fixed, every 20-yr line item is exactly linear in magnet factor, tape $/m, supercap $/kWh, chopper $/kVA and
DC-DC $/kVA, so for each (discount rate, horizon) node we store each line item's value at the central inputs plus its
slope per unit of each input. The browser evaluates base + sum(slope * delta): exact for those five inputs. Discount
rate is interpolated linearly between 1-point nodes; horizon is an integer node (the model uses integer years).
Site power 100 MW has no cheap path (different optimiser runs); documented RESULTS.md points are copied instead.

  cd smes-design && PYTHONPATH=src:talks/spinor/explainer/live .venv/bin/python talks/spinor/explainer/live/export_grid.py
  (HEADLINE_CACHE=/abs/file.pkl reuses a headline_design run)
"""
import dataclasses, json, math, subprocess
from pathlib import Path

from smes.integrated import model as M
from smes.integrated.economics import ws_costs as C, global_sensitivity as G, crossover as X, ai_smoothing as AS, ws_voltage as WV
import headline_design as H

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]

# ------------------------------------------------------------ designs
# SMES: headline_design (ws_costs.reoptimised_smes at central with voltage adders in the objective), with the
# global_sensitivity.one evaluation o.
st0 = G.parameters(X.CEN, base=G.DEFAULT_STUDY)      # ledger settings, as ws_headline
d = G.base("central")
_cap = H.design()
SM_RE, o = _cap["sm"], _cap["o"]
ST_OPT = G.parameters(_cap["p"], base=G.DEFAULT_STUDY)   # settings the optimiser (and its adders) used
MF_OPT = C.revised(1)["mult"]["magnet"] / C.revised(1)["mult"]["converter"]   # optimiser-steering factor, divided out
assert abs(C.sm_entry(o, st0, d, magnet_scale=MF_OPT)["mag"] - SM_RE["mag"]) < 1e-6
# supercap: unchanged (ws_costs.baseline bank)
s = AS.supercap(d, 12000, "k1.5", settings=st0)
sc = C.sc_entry(s, SM_RE["P_W"], st0)
TAPE0 = float(G.parameters(_cap["p"], base=G.DEFAULT_STUDY).tape_usd_m)
SCALED = ("winding", "copper", "structure", "cryostat")
Q0 = C.revised(1)

X0 = dict(mf=1.0, tape=TAPE0, sc_kwh=Q0["sc_kwh"], chop=Q0["chop"], dcdc=Q0["dcdc"])
RANGES = dict(  # [lo, hi] slider range; doc = documented low/central/high
    mf=dict(lo=0.0, hi=15.0, doc=[0.0, 1.0, 15.0], unit="x", src="0 = tape only, no build cost (RESULTS.md headline); 1 = bottom-up; 15 = global_sensitivity.PAR high"),
    tape=dict(lo=2.0, hi=30.0, doc=[12.0, 18.0, 30.0], unit="$/m", src="REBCO-PRICE.md today 12/18/30; 2030 volume 6/10/16"),
    sc_kwh=dict(lo=6000.0, hi=25000.0, doc=list(C.SC_USD_KWH), unit="$/kWh", src="ws_costs.SC_USD_KWH; PAR sc_usd_kwh 6k-25k"),
    chop=dict(lo=25.0, hi=110.0, doc=[C.converter_usd_per_kva("chopper", c)[0] for c in range(3)], unit="$/kVA", src="ws_costs.converter_usd_per_kva('chopper')"),
    dcdc=dict(lo=25.0, hi=120.0, doc=[C.converter_usd_per_kva("dcdc", c)[0] for c in range(3)], unit="$/kVA", src="ws_costs.converter_usd_per_kva('dcdc')"),
    disc=dict(lo=0.0, hi=0.10, doc=[0.03, 0.05, 0.08], unit="", src="parameters.DISC 0.05 (doc low/high are explainer judgement)"),
    years=dict(lo=10, hi=40, doc=[15, 20, 30], unit="yr", src="parameters.YEARS 20; horizon.py runs 40"),
)


def sm_for(x, st):
    oo = dict(o); parts = dict(o["parts"])
    parts["conductor"] *= x["tape"] / TAPE0           # conductor cost is tape_m * $/m * fixed premiums: linear in $/m
    for kk in SCALED:
        parts[kk] *= x["mf"]
    oo["parts"] = parts
    return C.sm_entry(oo, st, d, magnet_scale=MF_OPT)


def items(x, st):
    """Same arithmetic as ws_costs.ledger, split into line items ($M). Totals are asserted against ledger()."""
    sm = sm_for(x, st); q = dict(Q0, chop=x["chop"], dcdc=x["dcdc"], sc_kwh=x["sc_kwh"]); m = q["mult"]
    ann = M.annuity(settings=st); rep = lambda L: M.pv_replacements(L, settings=st); salv = lambda L: M.salvage(L, settings=st)
    refurb = q["refurb"] * (1 + st.DISC) ** -10
    n_cool = max(2, math.ceil(sm.get("Q_cold_W", 25.0) / 25.0) + 1)
    cryo = q["cryo"] * (n_cool / 2.0); mag = sm["mag"] + q["dump"]
    pcs_s = q["grid"] * sm["P_W"] / 1e3 + q["chop"] * sm["P_W"] / sm["s_min"] / 1e3
    capex_s = m["magnet"] * mag + m["converter"] * pcs_s + m["controls"] * sm["ctrl"] + m["cryo"] * cryo
    n_drop = 2 * math.ceil(sm["V_V"] / q.get("dev_v_dc", M.DEV_V_DC))
    conv_W = n_drop * q["drop"] * sm["I_rms"] + (q["inv"] + q["dcdc_loss"]) * 2 * sm["thru_kWh"] / 8.76
    opex_s = (sm["wallplug_W"] + conv_W) * 8.76 * q["elec"] + 0.02 * (capex_s - m["cryo"] * cryo) + q["cryo_svc"] * (n_cool / 2.0)
    S = dict(storage=m["magnet"] * mag, converters=m["converter"] * pcs_s, controls=m["controls"] * sm["ctrl"] + m["cryo"] * cryo,
             opex=ann * opex_s, replace=m["converter"] * pcs_s * (rep(q["life"]) + refurb),
             salvage=-(m["magnet"] * mag + m["cryo"] * cryo) * salv(M.MAGNET_LIFE) - m["converter"] * pcs_s * salv(q["life"]))
    bank = sc["bank"] * q["sc_kwh"] / 12000.0
    pcs_c = q["grid"] * sc["P_W"] / 1e3 + q["dcdc"] * sc["store_kVA"]
    capex_c = m["sc_bank"] * (bank + sc["th"]) + m["converter"] * pcs_c + m["controls"] * sc["ctrl"]
    opex_c = sc["heat_kW"] * 8760 * q["elec"] + sc["loss_kWh"] * q["elec"] + 0.02 * capex_c
    Cc = dict(storage=m["sc_bank"] * (bank + sc["th"]), converters=m["converter"] * pcs_c, controls=m["controls"] * sc["ctrl"],
              opex=ann * opex_c, replace=m["sc_bank"] * bank * rep(sc["life"]) + m["converter"] * pcs_c * (rep(q["life"]) + refurb),
              salvage=-m["sc_bank"] * bank * salv(sc["life"]) - m["converter"] * pcs_c * salv(q["life"]))
    S = {k: float(v) / 1e6 for k, v in S.items()}; Cc = {k: float(v) / 1e6 for k, v in Cc.items()}
    ref = dict(C.ledger(sm, sc, q, settings=st))
    assert abs(sum(S.values()) - ref["smes"]) < 1e-9 and abs(sum(Cc.values()) - ref["sc"]) < 1e-9, "item split != ledger"
    ad = WV.adders(o, dataclasses.replace(ST_OPT, DISC=st.DISC, YEARS=st.YEARS),
                   mag_mult=Q0["mult"]["magnet"], conv_mult=Q0["mult"]["converter"],
                   pcs_life=Q0["life"], refurb=Q0["refurb"], include_om=True)      # voltage adders, $M PV
    S["storage"] += float(ad["insulation"] + ad["feedthrough"]); S["converters"] += float(ad["converter"])
    ref["smes"] += float(ad["total"]); ref["gap"] += float(ad["total"])
    return S, Cc, ref


DEP = dict(smes=["mf", "tape", "chop"], sc=["sc_kwh", "dcdc"])
DISCS = [round(0.01 * i, 2) for i in range(11)]
YEARS = list(range(10, 41))
r = lambda v: float(f"{v:.6g}")
nodes, maxlin = [], 0.0
for Y in YEARS:
    row = []
    for disc in DISCS:
        st = dataclasses.replace(st0, DISC=disc, YEARS=Y)
        S0, C0, _ = items(X0, st)
        node = {}
        for side, base in (("smes", S0), ("sc", C0)):
            slopes = {}
            for kx in DEP[side]:
                hi = dict(X0, **{kx: RANGES[kx]["hi"]}); dx = hi[kx] - X0[kx]
                Sh, Ch, _ = items(hi, st); vals = Sh if side == "smes" else Ch
                slopes[kx] = {it: (vals[it] - base[it]) / dx for it in base}
            node[side] = {it: [r(base[it])] + [r(slopes[kx][it]) for kx in DEP[side]] for it in base}
        # linearity / cross-term check at an all-corner point against ledger()
        xc = {kx: RANGES[kx]["lo"] for kx in X0}
        _, _, ref = items(xc, st)
        pred = lambda side: sum(v[0] + sum(v[i + 1] * (xc[kx] - X0[kx]) for i, kx in enumerate(DEP[side])) for v in node[side].values())
        maxlin = max(maxlin, abs(pred("smes") - ref["smes"]), abs(pred("sc") - ref["sc"]))
        row.append(node)
    nodes.append(row)

S0, C0, ref0 = items(X0, dataclasses.replace(st0, DISC=0.05, YEARS=20))
_, _, refC = items(X0, st0)
try:
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    dirty = bool(subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain", "src"], text=True).strip())
except Exception:
    commit, dirty = "unknown", None
out = dict(
    x0=X0, ranges=RANGES, dep=DEP, items=list(S0), discs=DISCS, years=YEARS, nodes=nodes,
    central=dict(smes=r(ref0["smes"]), sc=r(ref0["sc"]), gap=r(ref0["gap"]), smes_items={k: r(v) for k, v in S0.items()}, sc_items={k: r(v) for k, v in C0.items()}),
    documented=dict(
        headline_with_wear=dict(smes=13.56, sc=11.01, gap=2.55, gap_p5_95=[1.60, 3.55], p_smes_cheaper=0.0, src="end-to-end 3.3 kV IGBT-optimised headline (5.29 kV, 57.6 MJ, 11.6 T, 9.8 t FAT-90 steel, 139.4 K hot spot, 4 sections, 41.5 W cold load with 3x25 W N+1 cryocoolers, pack_void, radial_delam, anisotropic Cu eddy loss, ws_voltage adders with ledger markups + O&M), 120 wear samples"),
        previous_headline=dict(smes=12.63, sc=11.0, gap=1.63, gap_p5_95=[0.70, 2.62], src="pre-audit headline (before pack_void, magnetoresistance, Cu eddy loss, 3.3 kV IGBT, and N+1 cryo fixes)"),
        old_inputs=dict(smes=18.84, sc=17.03, gap=1.81, src="RESULTS.md headline, ws_costs.OLD reproduces the model"),
        mvdc_isolated_multiple=dict(**{"0.25": 1.23, "0.5": 0.36, "1": -1.37, "2": -4.82}, src="preliminary rebased ws_dc MVDC sweep (pre-3.3kV-inner-opt, requires unified rerun)"),
        site_100MW_nbti=dict(gap=-11.1, src="separate grid-connected 0.1 Hz materials-cost study (ws_time.json, mf=1; nbti-100mw.md 10th-unit savings $1.2-3.6M)")),
    provenance=dict(
        commit=commit, src_dirty=dirty, script="talks/spinor/explainer/live/export_grid.py",
        functions=["ws_costs.ledger", "ws_costs.revised(1)", "ws_costs.sm_entry", "ws_costs.sc_entry", "global_sensitivity.one",
                   "global_sensitivity.parameters", "ai_smoothing.supercap(d, 12000, 'k1.5')", "model.annuity/pv_replacements/salvage"],
        held_fixed="SMES design (headline_design: ws_costs.reoptimised_smes central with voltage adders: s_min %.3f, %.2f kV, %.1f MJ, %.1f km tape) and supercap bank (12k/kWh, k 1.5, model life %.2f yr); "
                   "markups, grid $/kW, dump, cryo, electricity, converter life all at ws_costs.revised(1) central. No re-optimisation per point." % (o["s_min"], o["V_V"] / 1e3, o["E_MJ"], o["cond_km_equiv"], sc["life"]),
        exact="Line items are exactly linear in mf, tape, sc_kwh, chop, dcdc at fixed design (max corner error %.2e $M vs ledger())." % maxlin,
        interpolated="discount rate: linear between 0.01 nodes; horizon: integer nodes 10-40 (no interpolation).",
        not_modelled="supercap wear model (ws_wear): the documented rebased headline with wear (3.3 kV-optimised SMES, 3x25 W N+1 cryo, voltage adders) is 13.56 / 11.01 / +2.55; this grid uses model bank life."),
)
(HERE / "grid.json").write_text(json.dumps(out, separators=(",", ":")))
print(f"reopt SMES: s_min {o['s_min']:.4f} V {o['V_V']/1e3:.2f} kV E {o['E_MJ']:.1f} MJ B {o['B_peak_T']:.2f} T I {o['NI_MA']*1e6/o['turns']:.0f} A tape {o['cond_km_equiv']:.1f} km")
print(f"central (revised(1), fixed designs): SMES {ref0['smes']:.3f}  SC {ref0['sc']:.3f}  gap {ref0['gap']:+.3f}  "
      f"[ledger default settings: {refC['smes']:.3f}/{refC['sc']:.3f}]  linearity err {maxlin:.2e}  size {(HERE/'grid.json').stat().st_size/1e3:.0f} KB")

# inline into model.js (first line holds the data; the rest is hand-written logic)
mj = HERE / "model.js"
rest = mj.read_text().split("\n", 1)[1] if mj.exists() and mj.read_text().startswith("window.LIVE_GRID=") else ""
mj.write_text("window.LIVE_GRID=" + json.dumps(out, separators=(",", ":")) + ";\n" + rest)
