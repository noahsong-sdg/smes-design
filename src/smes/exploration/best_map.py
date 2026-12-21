"""All duty-map cells again with the repaired model (best_repair.py): base and the heat-flux limit that recovers in the bath (0.8 kW/m2)."""

from smes.exploration.files import open_input, open_output
import json
from smes.exploration import best_repair as R
from smes.exploration import duty_map as D

def main():
    rows = json.load(open_input("duty_map_same_strict.json"))["rows"]
    out = []
    for r in rows:
        if r["P"] < 1e8: continue
        P, t, N = r["P"], r["t"], r["N"]; e = dict(P=P, t=t, N=N, low=min(r[k][1] for k in D.OTH), central=min(r[k][0] for k in D.OTH), old=r["smes_bottom_up"]["tco"] / 1e6 if r["smes_bottom_up"] else None)
        for nm, kw in (("base", {}), ("flux0.8", dict(q_rec=800.))):
            w = min((q for q in (R.opt(P * t, P, N / 20, min(.5 / t, 1e3), seed=k, gens=500, **kw) for k in (0, 1)) if q["ok"]), key=lambda q: q["tco"], default=None); e[nm] = w and w["tco"] / 1e6; e[nm + "_km"] = w and w["km"]
        out.append(e)
    json.dump(out, open_output("best_map.json", "w"), indent=1)
    ok = [e for e in out if e["base"]]
    print(len(out), len(ok))
    for k in ("old", "base", "flux0.8"): print(k, "below central", sum(bool(e[k]) and e[k] < e["central"] for e in out), "below low", sum(bool(e[k]) and e[k] < e["low"] for e in out))
    for e in out:
        if (e["base"] and e["base"] < e["central"]) or (e["old"] and e["old"] < e["central"]): print({k: round(v, 2) if isinstance(v, float) else v for k, v in e.items()})

if __name__ == '__main__':
    main()
