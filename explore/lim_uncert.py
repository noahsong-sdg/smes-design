"""L6 (LIMITS.md): 4,000 paired samples, 100 MW 3 s 1e8 cycles (A) and 1 s (B). Shared: converter price, contingency and BOP, energy price, maintenance. All bands ASSUMED
except the built-magnet fit. SMES designs are fixed: option T (0.8 kW/m2) and cable-in-conduit (10 ms). Competitors: the lowest of supercapacitor (price 6 to 16 k$/kWh, cycle
exponent 1.5 to 2, 0.5 to 2 million full cycles), film capacitor ($0.03 to 0.20/J), flywheel and battery (between low and central)."""
import json, math, sys
sys.argv.append("same")
import numpy as np
import best, best_repair as R, lim_cicc as K, duty_map as D
C, M = R.C, R.M; src = open("duty_map.py").read(); a, b = src.index("def supercap"), src.index("def film"); exec(src[a:b].replace("P, t, N, low):", "P, t, N, usd, k, Nf):").replace("usd, k, Nf = (7e3, 2.0, 2e6) if low else (12e3, 1.5, 1e6); ", "").replace("np.geomspace(1, 1000, 160)", "np.geomspace(2, 60, 60)").replace("def supercap", "def sc_").replace("total(", "D.total("), {**D.__dict__, "D": D}, G := {}); sc_ = G["sc_"]
def smes(d, P, t, N, z, kind, built):
    x = np.array([[v] for v in d["x"].values()]); s = d["x"]["s"]; m = round(d["x"].get("m", d["x"].get("n_w", 1))); p = np.array(d["parts"]); usdm = p[0] * z["wire"] + p[1] * z["cu"] + p[2] * z["st"] + p[3] * z["cryo"] + p[4] + p[5] * (z["wind"] if kind == "cic" else z["g10"]) + (p[6] * z["wind"] if len(p) > 6 else 0)
    if built: usdm = max(usdm, 0) * 0 + D.fit.CPI * math.exp(D.a_ + D.b_ * math.log(d["E"] / 1e6) + D.sd * z["zb"]) * 1e6 / C.MULT
    pcs0 = .7 * 250e-3 * P + .3 * 250e-3 * P / s; other = d["capex"] / C.MULT - sum(p) - pcs0 - M.CONTROLS_USD - M.SECTION_USD * m          # land, cryogenics, protection
    cap = z["mult"] * (usdm + pcs0 * z["pcs"] + M.CONTROLS_USD + M.SECTION_USD * m * z["pcs"] + other * z["aux"]); conv = (d.get("conv") or M.CHOP_LOSS * P / s * math.sqrt(.5 * (1 + s * s)) + M.INV_LOSS * 2 * P * t * N / 20 / 3.6e6 / 8.76 + 0) * z["closs"]
    c0 = d.get("conv") or M.CHOP_LOSS * P / s * math.sqrt(.5 * (1 + s * s)) + M.INV_LOSS * 2 * P * t * N / 20 / 3.6e6 / 8.76; rest = (d["tco"] - d["capex"]) / 20 - .02 * d["capex"] - (d["wp"] + c0) * .876      # cryogenic maintenance, and the valve loss of the cable design
    return cap + 20 * ((d["wp"] * z["ac"] + conv) * 8.76 * z["e"] + z["om"] * cap + rest * z["aux"])
def comp(P, t, N, z):
    v = D.supercap.__globals__; old = M.PCS if hasattr(M, "PCS") else None; tot = D.total
    def T(c0, rep, op, P, rt): cap = z["mult"] * (c0 + M.pcs_usd(P, rt) * z["pcs"] + M.CONTROLS_USD); return cap + z["mult"] * rep + 20 * (op * z["e"] / .1 * 1. + z["om"] * cap)
    D.total = T; cv, D.conv = D.conv, (lambda *a: cv(*a) * z["closs"])
    f = lambda fn: (lambda l, c: math.exp(math.log(l) * (1 - z["u"]) + math.log(c) * z["u"]))(fn(P, t, N, True), fn(P, t, N, False))
    r = dict(supercap=sc_(P, t, N, z["scp"], z["sck"], z["scn"]), film=f(D.film), flywheel=f(D.flywheel), battery=f(D.battery)); D.total, D.conv = tot, cv; return r
rng = np.random.default_rng(1); n = 4000; ln = lambda lo, hi: np.exp(rng.uniform(math.log(lo), math.log(hi), n))
Z = dict(pcs=ln(.5, 1.6), mult=rng.uniform(1.3, 1.9, n), e=ln(.05, .15), om=rng.uniform(.01, .03, n), closs=ln(.6, 1.5), wire=ln(.6, 2), cu=ln(.8, 1.4), st=ln(.7, 2), cryo=ln(.5, 2.5), g10=ln(.5, 2), wind=ln(.25, 3.5), aux=ln(.6, 2.), ac=ln(.7, 2.), zb=rng.standard_normal(n), scp=ln(6e3, 16e3), sck=rng.uniform(1.5, 2, n), scn=ln(.5e6, 2e6), u=rng.uniform(0, 1, n)); out = {}
for nm, (P, t, N) in best.CELLS.items():
    dT = json.load(open("lim_design.json"))["T"][f"{nm} T central 800"]; dC = json.load(open("lim_cicc.json"))[f"{nm} ntau 10 ms central 800"]; res = []
    for i in range(n):
        z = {k: float(v[i]) for k, v in Z.items()}; c = comp(P, t, N, z); res.append([smes(dT, P, t, N, z, "T", False), smes(dT, P, t, N, z, "T", True), smes(dC, P, t, N, z, "cic", False), smes(dC, P, t, N, z, "cic", True), *c.values()])
    A = np.array(res) / 1e6; low = A[:, 4:].min(1); o = out[nm] = {}
    one = {k: 1. for k in Z} | dict(mult=C.MULT, e=.1, om=.02, zb=0.); print(nm, "check at central:", smes(dT, P, t, N, one, "T", False) / 1e6, dT["tco"] / 1e6, smes(dC, P, t, N, one, "cic", False) / 1e6, dC["tco"] / 1e6, sc_(P, t, N, 12e3, 1.5, 1e6) / 1e6, D.supercap(P, t, N, False) / 1e6)
    for j, k in enumerate(("T", "T built", "cic 10 ms", "cic 10 ms built")):
        win = A[:, j] < low; o[k] = dict(p=float(win.mean()), halves=[float(win[:n // 2].mean()), float(win[n // 2:].mean())], per={q: float((A[:, j] < A[:, 4 + i]).mean()) for i, q in enumerate(("supercap", "film", "flywheel", "battery"))}, quant=list(np.percentile(A[:, j], (5, 50, 95)))); print(nm, k, o[k])
    o["lowest"] = {q: float((A[:, 4:].argmin(1) == i).mean()) for i, q in enumerate(("supercap", "film", "flywheel", "battery"))}; o["low_quant"] = list(np.percentile(low, (5, 50, 95)))
    from scipy.stats import spearmanr
    o["drivers"] = sorted(((k, float(spearmanr(v, A[:, 0] - low)[0])) for k, v in Z.items()), key=lambda q: -abs(q[1]))[:7]; print(o["lowest"], o["low_quant"], o["drivers"], flush=True)
json.dump(out, open("lim_uncert.json", "w"), indent=1, default=float)
