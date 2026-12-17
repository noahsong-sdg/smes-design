"""Voltage sweep for scene x-voltage (5.6). Writes live/voltage_sweep.json; the scene embeds a copy of its rows.
  cd smes-design && PYTHONPATH=src .venv/bin/python talks/spinor/explainer/live/export_voltage.py   (~4 min, 7 workers)
Voltage sweep on the re-optimised central design (ws_costs case 1 basis). Coil voltage pinned to [0.97v, v]; dump cap = max(v,10) kV.
Ledger-priced with revised(1); ws_voltage adders added post hoc."""
import json, sys
from pathlib import Path
from dataclasses import replace
from multiprocessing import Pool
from smes.integrated.economics import ws_costs as C, global_sensitivity as G, ws_voltage as WV, crossover as X

def job(v):
    G.V = [(n, (0.97*v if n == "V_kV" else lo), hi) for n, lo, hi in G.V]
    base = replace(G.DEFAULT_STUDY, V_MAX_V=max(v, 10.0)*1e3)
    cap = {}; _one = G.one
    def one(*a, **k):
        o = _one(*a, **k); cap["o"] = o; cap["p"] = a[0][1]; return o
    G.one = one
    if v < 10: base = replace(base, V_MAX_V=v*1e3)   # G.one takes the V_kV upper bound from V_MAX_V
    d = G.base("central"); q = C.revised(1)
    sm = C.reoptimised_smes(1, d, 80, base=base)
    o = cap["o"]; st = G.parameters(cap["p"], base=base)
    ad = WV.adders(o, st)
    return dict(v=v, V_kV=sm["V_V"]/1e3, s=sm["s_min"], I_kA=sm["P_W"]/(sm["s_min"]*sm["V_V"])/1e3, E_MJ=o["E_MJ"], P_MW=sm["P_W"]/1e6,
                feasible=o["feasible"], worst=min(o["constraints"].items(), key=lambda t: t[1]), model_tco=o["tco_musd"],
                wallplug_kW=o["wallplug_W"]/1e3, adders=ad["total"], add_conv=ad["converter"], add_ins=ad["insulation"], add_feed=ad["feedthrough"],
                sm=sm)

if __name__ == "__main__":
    VS = [0.8, 1.0, 2.0, 5.0, 10.0, 20.0, 40.0]
    with Pool(7) as p: rows = p.map(job, VS)
    q = C.revised(1)
    # SMES side of the ledger only (the supercap entry is a zero stub), so only the SMES cost moves
    for r in rows:
        L = C.ledger(r["sm"], {"P_W": r["sm"]["P_W"], "store_kVA": 0, "bank": 0, "th": 0, "heat_kW": 0, "loss_kWh": 0, "life": 20, "ctrl": 0}, q)
        r["ledger_smes"] = L["smes"]; r["pcs_smes"] = L["pcs_smes"]; del r["sm"]
        print({k: (round(x, 4) if isinstance(x, float) else x) for k, x in r.items()})
    out = Path(__file__).resolve().parent / "voltage_sweep.json"
    json.dump(dict(basis="ws_costs.reoptimised_smes(1, central, 80), ledger revised(1), SMES side; adders from ws_voltage.adders", rows=rows), open(out, "w"), indent=1, default=float)
