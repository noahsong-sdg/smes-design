"""Should-cost factory model (LIMITS.md). Price of the magnet without contingency, step by step, for a series of modules.
Bands are sampled log-uniform; all ASSUMED except where LIMITS.md gives a source. k (labour hours) is calibrated on the LHC dipole
in each sample, then tested on the ITER TF winding pack, then used for option T and the cable at 10 ms (cell A)."""
import json, math, sys
VAR = "post" if "--post" in sys.argv else "pre"   # post: variant made after the run (LIMITS.md): k scales only the assembly term; winding is crew 2 x L / v
CREW = 2.
import numpy as np
rng = np.random.default_rng(7); n = 4000
lu = lambda lo, hi: np.exp(rng.uniform(math.log(lo), math.log(hi), n))
EUR16 = 1.3 * 1.37                       # EUR 2016 -> USD 2026 (ASSUMED, as LIMITS.md: EUR->USD 1.3; USD index 2016->2026 1.37)
JC5 = 5700e6 * (1 - 5 / 10.5)            # NbTi A/m2 at 5 T, 4.2 K: the same jc law as the design model
S = dict(psc=lu(.8, 3), cu_metal=lu(9, 13), cu_proc=lu(4, 15), wic=lu(1, 4), cicc=lu(100, 400), LR=rng.uniform(.85, .90, n), rate=lu(55, 110),
         steel=lu(15, 40), cryo=lu(3e3, 8e3), tool=lu(4e6, 15e6), nre=lu(3e6, 15e6), cold=lu(40e3, 150e3), margin=rng.uniform(.10, .20, n),
         lhc_target=lu(270e3, 500e3), other=lu(.7, 1.5))
ALPHA = 100.                             # h for each t^0.7 of module cold mass
v = lambda sec_mm2: np.clip(60 * (10 / sec_mm2) ** .5, 3, 400)                   # winding speed, m/h
avg_learn = lambda units, LR: (lambda b: units ** b / (1 + b))(np.log2(LR))       # mean of i^b over i = 1..units (continuous form)
EU_H = 32.20 * 1.16 * 1.25               # EUR 2016 for each hour: EU-19 rate, support staff, indirect (EuroCirCol)

# calibration on the LHC dipole: 4.7 km of cable, 30 mm2 with insulation, 27.5 t, 1,232 units on 3 lines
wind = lambda Lm, sec: CREW * Lm / v(sec)
lhc_base = 4700 / v(30) + ALPHA * 27.5 ** .7 if VAR == "pre" else ALPHA * 27.5 ** .7
tool_eur = S["tool"] / EUR16 * 3 / 1232
H_lhc = (S["lhc_target"] - tool_eur * 1.25) / EU_H                               # mean hours for each dipole
k = (H_lhc / avg_learn(1232 / 3, S["LR"]) - (0 if VAR == "pre" else wind(4700, 30))) / lhc_base
hrs = lambda Lm, sec, M: k * (Lm / v(sec) + ALPHA * M ** .7) if VAR == "pre" else wind(Lm, sec) + k * ALPHA * M ** .7

# test: ITER TF winding pack, 4.63 km, 1,500 mm2, 110 t, 10 units on 1 line; the contract has no conductor
H_wp = hrs(4630, 1500, 110) * avg_learn(10, S["LR"])
wp_eur16 = H_wp * EU_H + (S["tool"] * 1.25 + S["nre"]) / EUR16 / 10 + 20 * 4630 * 1.0
wp_eur16 *= 1 + S["margin"]
WP_ACT = 15.6e6 * 1.12                   # EUR 2010 -> 2016 (ASSUMED 1.12)
out = dict(calib=dict(k=np.percentile(k, [5, 50, 95]).tolist(), H_lhc=np.percentile(H_lhc, [5, 50, 95]).tolist()),
           iter_wp=dict(model_eur16=np.percentile(wp_eur16, [5, 50, 95]).tolist(), actual_eur16=WP_ACT, ratio=np.percentile(wp_eur16 / WP_ACT, [5, 50, 95]).tolist(),
                        hours=np.percentile(H_wp, [5, 50, 95]).tolist()))
print("k", out["calib"]); print("ITER WP model/actual", out["iter_wp"]["ratio"], "hours", out["iter_wp"]["hours"])

T = json.load(open("lim_design.json"))["T"]["A T central 800"]; Cc = json.load(open("lim_cicc.json"))["A ntau 10 ms central 800"]
def design(d, kind):
    x = d["x"]; m = 39                                                            # modules: option T value; ASSUMED the same for the cable toroid
    L = d["km"] * 1e3; cu = d["parts"][1] / 12; st = x["fs"] * (x["alpha"] - 1) * 2 * x["beta"] * x["r1"] ** 2 * d["L"] * 7900; acr = d["parts"][3] / 12e3
    nbti = d["Ac"] * d["Nt"] * d["L"] * 6000 if kind == "cic" else d["Vc"] * 6000
    Ac_tot = d["Ac"] if kind == "T" else d["Ac"] * 1                              # NbTi section of each turn
    if kind == "T": sec = ((x["Acu_mm2"] + d["Ac"] * 1e6) ** .5 + .3) ** 2; kAm = x["I_A"] / 1e3 * L; other = d["parts"][4] + d["parts"][5]
    else: sec = ((d["Ast"] / .67 * (1 + x["hc"])) ** .5 * 1e3 + 6) ** 2; kAm = x["I_kA"] * L; other = d["parts"][4]
    M = (cu + st + nbti) / 1e3 / m
    p = {}
    p["superconductor"] = S["psc"] * Ac_tot * JC5 / 1e3 * L                       # $ for each kA m at 5 T, 4.2 K x critical kA m at 5 T
    p["copper"] = cu * (S["cu_metal"] + S["cu_proc"])
    p["cable or jacket work"] = L * (S["wic"] if kind == "T" else S["cicc"])
    H = hrs(L / m, sec, M) * avg_learn(m, S["LR"]) * m        # all modules, one line before the capacity check
    lines = np.maximum(1, np.ceil(H / (2 * 4000 * 6)))
    H = hrs(L / m, sec, M) * avg_learn(m / lines, S["LR"]) * m
    p["labour"] = H * S["rate"]
    p["structure"] = st * S["steel"]; p["cryostat"] = acr * S["cryo"]; p["other materials"] = other * S["other"]
    p["tooling and factory"] = lines * S["tool"]; p["engineering and prototype"] = S["nre"]; p["cold test"] = m * S["cold"]
    tot = sum(p.values()) * (1 + S["margin"]); p["margin and G&A"] = tot - sum(p.values())
    return dict(total=tot, parts=p, kAm=kAm, sec=sec, M=M, lines=lines, H=H, model=d["mag"])

for nm, d, kind, be in (("option T", T, "T", (8.0e6, 22.5e6)), ("cable 10 ms", Cc, "cic", (8.95e6, 23.47e6))):
    r = design(d, kind); t = r["total"]
    o = out[nm] = dict(total=np.percentile(t, [5, 50, 95]).tolist(), usd_per_kAm=np.percentile(t / r["kAm"], [5, 50, 95]).tolist(), model_mag=r["model"],
                       p_below_low=float((t < be[0]).mean()), p_below_central=float((t < be[1]).mean()), lines=np.percentile(r["lines"], [5, 50, 95]).tolist(),
                       hours=np.percentile(r["H"], [5, 50, 95]).tolist(), sec_mm2=float(r["sec"]), module_t=float(r["M"]),
                       parts_median={k_: float(np.median(v_)) for k_, v_ in r["parts"].items()},
                       ln_mean=float(np.log(t).mean()), ln_sd=float(np.log(t).std()),
                       drivers=sorted(((k_, float(np.corrcoef(np.log(v_), np.log(t))[0, 1])) for k_, v_ in S.items()), key=lambda q: -abs(q[1]))[:6])
    # the same, but only for the wp-validated samples (model in 0.33-3 of ITER)
    ok = (wp_eur16 / WP_ACT > 1 / 3) & (wp_eur16 / WP_ACT < 3); o["valid_share"] = float(ok.mean()); o["total_valid"] = np.percentile(t[ok], [5, 50, 95]).tolist() if ok.any() else None
    print(nm, json.dumps({k_: v_ for k_, v_ in o.items()}, default=float))
json.dump(out, open("should_cost.json" if VAR == "pre" else "should_cost_post.json", "w"), indent=1, default=float)
