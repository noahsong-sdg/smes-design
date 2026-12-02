"""Reference class of industrial magnets (LIMITS.md): ratio to the built-magnet fit, refit, reverse test. Rates and indices ASSUMED as in LIMITS.md."""
import csv, json, math, sys
sys.argv.append("same")
import numpy as np
import duty_map as D
FX = dict(kCHF=.74e-3, MEUR=1.3, MUSD=1.); IDX = {2000: 1.88, 2003: 1.75, 2012: 1.40, 2015: 1.36}
med = lambda E: D.fit.CPI * math.exp(D.a_ + D.b_ * math.log(E))                    # million 2026 $
rows = [r for r in csv.reader(l for l in open("industrial.csv") if not l.startswith("#"))]; out = dict(points=[])
for r in rows:
    n, u, e0, e1, c0, c1, cur, yr = r[:8]; f = FX[cur] * IDX[int(yr)]; E = math.sqrt(float(e0) * float(e1)); lo, hi = float(c0) * f, float(c1) * f; c = math.sqrt(lo * hi)
    rat = [lo / med(float(e1)), c / med(E), hi / med(float(e0))]; out["points"].append(dict(name=n, units=int(u), E=E, cost=c, band=[lo, hi], ratio=rat, usd_per_kJ=c / E * 1e3)); print(n, "E %.0f MJ cost %.2f M$ (%.2f-%.2f), built-fit median %.2f, ratio %.3f (%.3f-%.3f)" % (E, c, lo, hi, med(E), *rat[1:2], rat[0], rat[2]))
lr = np.log([p["ratio"][1] for p in out["points"] if "whole" not in p["name"]]); band = np.mean([math.log(p["ratio"][2] / p["ratio"][0]) / 2 / 1.645 for p in out["points"]]); sd = math.sqrt(lr.var(ddof=1) + band ** 2)
out["level"] = dict(ln_ratio=float(np.median(lr)), ratio=float(math.exp(np.median(lr))), sd_ln=sd, n=len(lr), mean_ratio=float(math.exp(lr.mean())), no_pf_ratio=float(math.exp(np.mean(lr[:2]))), with_dsmes=float(math.exp(np.mean(np.log([p["ratio"][1] for p in out["points"]]))))); print("level (median, D-SMES out as upper bound):", out["level"])
# reverse test: largest magnet cost for the low and the central competitor price; dTCO/dmag = MULT (1 + 20 x 0.02)
k = D.C.MULT * 1.4; T = json.load(open("lim_design.json"))["T"]["A T central 800"]; Cc = json.load(open("lim_cicc.json"))["A ntau 10 ms central 800"]; out["reverse"] = {}
itr = (350 / 88e3 / 68 + 15.6 / 4.63e3 / 68 + 10 / 4.63e3 / 68) * 1e6 * 1.3 * 1.4                     # $ for each kA m: conductor + winding + insertion, ITER TF (Nb3Sn, 11.8 T)
for nm, d, kam in (("option T", T, T["x"]["I_A"] / 1e3 * T["km"] * 1e3), ("cable 10 ms", Cc, Cc["x"]["I_kA"] * Cc["km"] * 1e3)):
    o = out["reverse"][nm] = dict(model=d["mag"] / 1e6, E=d["E"] / 1e6, kAm=kam, built_median=med(d["E"] / 1e6), industrial=med(d["E"] / 1e6) * out["level"]["ratio"])
    for tgt, v in (("low", 132.9), ("central", 164.6)): be = d["mag"] / 1e6 + (v - d["tco"] / 1e6) / k; o[tgt] = dict(break_even=be, usd_per_kAm=be * 1e6 / kam, usd_per_kJ=be / (d["E"] / 1e6) * 1e3, iter_over_be=itr / (be * 1e6 / kam), industrial_over_be=o["industrial"] / be)
    print(nm, json.dumps(o, default=float))
out["iter_usd_per_kAm"] = itr; print("ITER TF $/kA m 2026:", itr); json.dump(out, open("ref_class.json", "w"), indent=1)
