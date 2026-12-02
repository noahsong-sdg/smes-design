"""Should-cost factory model (LIMITS.md). Price of the magnet without contingency, step by step, for a series of modules.
Bands are sampled log-uniform; all ASSUMED except where LIMITS.md gives a source. k (labour hours) is calibrated on the LHC dipole
in each sample, then tested on the ITER TF winding pack, then used for option T and the cable at 10 ms (cell A).
  (no option)  as written before the run: 4,000 samples, fixed model choices -> should_cost.json
  --post       variant made after the run: k scales only the assembly term; winding is crew x L / v -> should_cost_post.json
  --wide       scenario scan: 1,000,000 samples, model choices also sampled, corners, ITER filter -> should_cost_wide.json"""
import json, math, sys
import numpy as np
WIDE = "--wide" in sys.argv; VAR = "post" if "--post" in sys.argv else "pre"
EUR16 = 1.3 * 1.37                       # EUR 2016 -> USD 2026 (ASSUMED, as LIMITS.md: EUR->USD 1.3; USD index 2016->2026 1.37)
JC5 = 5700e6 * (1 - 5 / 10.5)            # NbTi A/m2 at 5 T, 4.2 K: the same jc law as the design model
EU_H = 32.20 * 1.16 * 1.25               # EUR 2016 for each hour: EU-19 rate, support staff, indirect (EuroCirCol)
WP_ACT = 15.6e6 * 1.12                   # ITER TF winding pack, EUR 2010 -> 2016 (ASSUMED 1.12)
BE = {"option T": (8.0e6, 22.5e6), "cable 10 ms": (8.95e6, 23.47e6)}            # break-even, low and central competitor (ref_class.json)
# name: (low, high, "log" or "lin"); the order is the order of the random draws (keep it: the default run must not change)
BANDS = dict(psc=(.8, 3, "log"), cu_metal=(9, 13, "log"), cu_proc=(4, 15, "log"), wic=(1, 4, "log"), cicc=(100, 400, "log"), LR=(.85, .90, "lin"), rate=(55, 110, "log"),
             steel=(15, 40, "log"), cryo=(3e3, 8e3, "log"), tool=(4e6, 15e6, "log"), nre=(3e6, 15e6, "log"), cold=(40e3, 150e3, "log"), margin=(.10, .20, "lin"),
             lhc_target=(270e3, 500e3, "log"), other=(.7, 1.5, "log"))
FIXED = dict(alpha=100., crew=2., people=6., shifts=2., years=2., tshare=1., post=float(VAR == "post"))   # model choices as written
WIDE_BANDS = dict(alpha=(30, 300, "log"), crew=(1, 3, "lin"), LR=(.80, .95, "lin"), people=(4, 12, "log"), shifts=(1, 3, "lin"), years=(2, 5, "lin"), tshare=(.05, 1, "log"), post=(0, 1, "coin"))

v = lambda sec_mm2: np.clip(60 * (10 / sec_mm2) ** .5, 3, 400)                   # winding speed, m/h
avg_learn = lambda units, LR: (lambda b: units ** b / (1 + b))(np.log2(LR))       # mean of i^b over i = 1..units (continuous form)
T = json.load(open("lim_design.json"))["T"]["A T central 800"]; Cc = json.load(open("lim_cicc.json"))["A ntau 10 ms central 800"]


def geometry(d, kind):
    x = d["x"]; m = 39                                                            # modules: option T value; ASSUMED the same for the cable toroid
    L = d["km"] * 1e3; cu = d["parts"][1] / 12; st = x["fs"] * (x["alpha"] - 1) * 2 * x["beta"] * x["r1"] ** 2 * d["L"] * 7900; acr = d["parts"][3] / 12e3
    nbti = d["Ac"] * d["Nt"] * d["L"] * 6000 if kind == "cic" else d["Vc"] * 6000
    if kind == "T": sec = ((x["Acu_mm2"] + d["Ac"] * 1e6) ** .5 + .3) ** 2; kAm = x["I_A"] / 1e3 * L; other = d["parts"][4] + d["parts"][5]
    else: sec = ((d["Ast"] / .67 * (1 + x["hc"])) ** .5 * 1e3 + 6) ** 2; kAm = x["I_kA"] * L; other = d["parts"][4]
    return dict(kind=kind, m=m, L=L, cu=cu, st=st, acr=acr, Ac=d["Ac"], sec=sec, kAm=kAm, other=other, M=(cu + st + nbti) / 1e3 / m, model=d["mag"])
G = {"option T": geometry(T, "T"), "cable 10 ms": geometry(Cc, "cic")}


def run(S):
    """S: dict of arrays for every key of BANDS and FIXED. Returns calibration, ITER test and the price of each design."""
    post = S["post"] > .5
    wind = lambda Lm, sec: S["crew"] * Lm / v(sec)
    # calibration on the LHC dipole: 4.7 km of cable, 30 mm2 with insulation, 27.5 t, 1,232 units on 3 lines
    tool_eur = S["tool"] / EUR16 * 3 / 1232
    H_lhc = (S["lhc_target"] - tool_eur * 1.25) / EU_H                           # mean hours for each dipole
    asm = S["alpha"] * 27.5 ** .7
    k = np.where(post, (H_lhc / avg_learn(1232 / 3, S["LR"]) - wind(4700, 30)) / asm, H_lhc / avg_learn(1232 / 3, S["LR"]) / (4700 / v(30) + asm))
    hrs = lambda Lm, sec, M: np.where(post, wind(Lm, sec) + k * S["alpha"] * M ** .7, k * (Lm / v(sec) + S["alpha"] * M ** .7))
    # test: ITER TF winding pack, 4.63 km, 1,500 mm2, 110 t, 10 units on 1 line; the contract has no conductor
    H_wp = hrs(4630, 1500, 110) * avg_learn(10, S["LR"])
    wp = (H_wp * EU_H + (S["tool"] * 1.25 + S["nre"]) / EUR16 / 10 + 20 * 4630 * 1.0) * (1 + S["margin"])
    out = dict(k=k, H_lhc=H_lhc, H_wp=H_wp, wp_ratio=wp / WP_ACT)
    for nm, g in G.items():
        p = {}
        p["superconductor"] = S["psc"] * g["Ac"] * JC5 / 1e3 * g["L"]             # $ for each kA m at 5 T, 4.2 K x critical kA m at 5 T
        p["copper"] = g["cu"] * (S["cu_metal"] + S["cu_proc"])
        p["cable or jacket work"] = g["L"] * (S["wic"] if g["kind"] == "T" else S["cicc"])
        m = g["m"]; h1 = hrs(g["L"] / m, g["sec"], g["M"])
        lines = np.minimum(m, np.maximum(1, np.ceil(h1 * avg_learn(m, S["LR"]) * m / (S["years"] * S["shifts"] * 2000 * S["people"]))))
        H = h1 * avg_learn(m / lines, S["LR"]) * m
        p["labour"] = H * S["rate"]
        p["structure"] = g["st"] * S["steel"]; p["cryostat"] = g["acr"] * S["cryo"]; p["other materials"] = g["other"] * S["other"]
        p["tooling and factory"] = lines * S["tool"] * S["tshare"]; p["engineering and prototype"] = S["nre"]; p["cold test"] = m * S["cold"]
        tot = sum(p.values()) * (1 + S["margin"]); p["margin and G&A"] = tot - sum(p.values())
        out[nm] = dict(total=tot, parts=p, lines=lines, H=H)
    return out


def sample(n, rng, wide):
    S = {}
    draw = lambda lo, hi, kind: (np.exp(rng.uniform(math.log(lo), math.log(hi), n)) if kind == "log" else rng.uniform(lo, hi, n) if kind == "lin" else (rng.uniform(0, 1, n) < .5).astype(float))
    for key, b in BANDS.items(): S[key] = draw(*b)
    for key, val in FIXED.items(): S[key] = np.full(n, val)
    if wide:
        for key, b in WIDE_BANDS.items(): S[key] = draw(*b)
    return S


q = lambda a: np.percentile(a, [5, 50, 95]).tolist()
if not WIDE:
    rng = np.random.default_rng(7); n = 4000; S = sample(n, rng, False); R = run(S)
    out = dict(calib=dict(k=q(R["k"]), H_lhc=q(R["H_lhc"])), iter_wp=dict(actual_eur16=WP_ACT, ratio=q(R["wp_ratio"]), hours=q(R["H_wp"])))
    print("k", out["calib"]); print("ITER WP model/actual", out["iter_wp"]["ratio"], "hours", out["iter_wp"]["hours"])
    ok = (R["wp_ratio"] > 1 / 3) & (R["wp_ratio"] < 3)
    for nm, g in G.items():
        r = R[nm]; t = r["total"]; be = BE[nm]
        o = out[nm] = dict(total=q(t), usd_per_kAm=q(t / g["kAm"]), model_mag=g["model"], p_below_low=float((t < be[0]).mean()), p_below_central=float((t < be[1]).mean()),
                           lines=q(r["lines"]), hours=q(r["H"]), sec_mm2=float(g["sec"]), module_t=float(g["M"]), parts_median={k_: float(np.median(v_)) for k_, v_ in r["parts"].items()},
                           ln_mean=float(np.log(t).mean()), ln_sd=float(np.log(t).std()),
                           drivers=sorted(((k_, float(np.corrcoef(np.log(S[k_]), np.log(t))[0, 1])) for k_ in BANDS), key=lambda q_: -abs(q_[1]))[:6],
                           valid_share=float(ok.mean()), total_valid=q(t[ok]) if ok.any() else None)
        print(nm, json.dumps(o, default=float))
    json.dump(out, open("should_cost.json" if VAR == "pre" else "should_cost_post.json", "w"), indent=1, default=float)
    sys.exit()

# --- scenario scan
rng = np.random.default_rng(11); n = 1_000_000; out = {}
parts = []
for c in range(10):                                                              # 10 chunks of 100,000 to keep memory small
    s = sample(n // 10, rng, True); r = run(s); parts.append((s, r))
S = {k_: np.concatenate([s[k_] for s, _ in parts]) for k_ in parts[0][0]}
wp = np.concatenate([r["wp_ratio"] for _, r in parts]); ok = (wp > 1 / 3) & (wp < 3)
out["iter_filter"] = dict(share_pass=float(ok.mean()), wp_ratio=q(wp))
print("ITER filter pass share", ok.mean(), "wp ratio", q(wp))
ALLB = {**BANDS, **WIDE_BANDS}


def corner(nm, keys):
    """each key at the end that gives the lower price of design nm (one-at-a-time test from the middle), the others as written."""
    mid = {k_: (math.sqrt(b[0] * b[1]) if b[2] == "log" else (b[0] + b[1]) / 2) for k_, b in BANDS.items()} | dict(FIXED)
    if "post" in keys: mid["post"] = 0.
    S0 = {k_: np.array([v_]) for k_, v_ in mid.items()}; pick = {}
    for k_ in keys:
        lo, hi = ALLB[k_][:2]; a = run(S0 | {k_: np.array([float(lo)])})[nm]["total"][0]; b = run(S0 | {k_: np.array([float(hi)])})[nm]["total"][0]; pick[k_] = float(lo if a <= b else hi)
    r = run(S0 | {k_: np.array([v_]) for k_, v_ in pick.items()})
    return dict(total=float(r[nm]["total"][0]), wp_ratio=float(r["wp_ratio"][0]), pick=pick, parts={k_: float(v_[0]) for k_, v_ in r[nm]["parts"].items()}, lines=float(r[nm]["lines"][0]))


for nm, g in G.items():
    t = np.concatenate([r[nm]["total"] for _, r in parts]); be = BE[nm]; win = t < be[1]
    o = out[nm] = dict(all=dict(total=q(t), min=float(t.min()), p_below_low=float((t < be[0]).mean()), p_below_central=float(win.mean())),
                       iter_pass=dict(total=q(t[ok]), min=float(t[ok].min()), p_below_low=float((t[ok] < be[0]).mean()), p_below_central=float((t[ok] < be[1]).mean()), n=int(ok.sum())),
                       corner_written=corner(nm, list(BANDS)), corner_wide=corner(nm, list(ALLB)))
    if win.any():
        o["winners"] = {k_: dict(median=float(np.median(S[k_][win])), all_median=float(np.median(S[k_]))) for k_ in ALLB}
        o["winners_tshare_below_0.3"] = float((S["tshare"][win] < .3).mean()); o["winners_post"] = float(S["post"][win].mean()); o["winners_iter_ratio"] = q(wp[win])
    for lab, sel in (("tshare<0.15", S["tshare"] < .15), ("tshare>0.5", S["tshare"] > .5)): o["p_below_central_" + lab] = float(win[sel].mean())
    print(nm, json.dumps({k_: v_ for k_, v_ in o.items() if k_ != "winners"}, default=float)); print("  winners:", json.dumps(o.get("winners"), default=float))
json.dump(out, open("should_cost_wide.json", "w"), indent=1, default=float)
