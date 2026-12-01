"""Duty map: the 20-year cost of NbTi SMES, supercapacitor, film capacitor, flywheel and battery for power, duration and cycles.

Duty: N equal full-power cycles in 20 years, discharge time t at power P, then recharge. Cells with N x 2t > 20 years do not exist.
All technologies use the cost rules of the project (contingency, BOP, 2 % O&M, converter split). Competitors have a central and a
low case; the low case is an advantage for the competitor. Prices with the mark ASSUMED have no source.
"""
import json, math, sys, time
from multiprocessing import Pool
import numpy as np
import solfast as S
from solfast import M, C
sys.path.insert(0, str(S.ROOT / "integrated/magnet_cost")); import fit   # noqa: E402
AS = C.AS; YR = 20; T20 = 20 * 3.156e7
PS = (1e6, 10e6, 100e6); TS = (.01, .03, .1, .3, 1, 3, 10, 30, 100); NS = (1e4, 1e5, 1e6, 1e7, 1e8, 1e9)
STRICT = dict(Rc=1e-3, stekly=1.0) if "strict" in sys.argv else None
SAME = "same" in sys.argv      # competitors: the same chopper hardware and loss rule as SMES, only while power flows
DCDC = M.CHOP_LOSS * 1.5 if SAME else M.DCDC_LOSS      # 1.5: mean current at 2:1 voltage swing
conv = lambda P, N, E, eff_ex: (2 * N / YR * E / 3.6e6) * (M.INV_LOSS + (DCDC if eff_ex == M.DCDC_LOSS else eff_ex)) * .1       # $/yr of converter loss


def total(capex0, repl, opex, P, rating):
    cap = C.MULT * (capex0 + M.pcs_usd(P, rating) + M.CONTROLS_USD)
    return cap + C.MULT * repl + YR * (opex + .02 * cap)


def supercap(P, t, N, low):
    """SkelMod constants of ai_smoothing.py. k = 1.5 cycle law, $12k/kWh (low: k = 2, $7k/kWh, 2 million full cycles)."""
    E, s, best = P * t, AS.SC, 1e99; usd, k, Nf = (7e3, 2.0, 2e6) if low else (12e3, 1.5, 1e6); duty = min(1, N * 2 * t / T20)
    for v in np.linspace(.8, 1, 5):
        Vt = v * s["V_R"]; Em = .375 * s["C"] * Vt ** 2
        for X in np.geomspace(1, 1000, 160):
            n = X * E / Em; hi2 = Vt ** 2 * .625 + E / n / s["C"]; lo2 = Vt ** 2 * .625 - E / n / s["C"]; Vl = math.sqrt(lo2)
            i = P / n / Vl
            if i > .5 * s["I_pk"] or i * s["R"] > .2 * Vl: continue
            q = s["R"] * (P / n / Vt / .79) ** 2 * duty; T = 25 + q * s["Rth"] / s["cool_gain"]
            if T > 65: continue
            arr = 2 ** ((T - 25) / 10); cal = (max(math.sqrt(Vt ** 2 * .625), .8 * s["V_R"]) / s["V_R"]) ** s["p_cal"] * arr / s["L_cal"]
            cyc = N / YR / (Nf * (1 / v) ** s["p_cyc"] * X ** k) * arr
            L = 1 / (cal + cyc); bank = n * .5 * s["C"] * s["V_R"] ** 2 / 3.6e6 * usd * 1.15; rep = max(0, math.ceil(YR / L - 1e-9) - 1)
            best = min(best, total(bank + q * n, rep * bank, q * n * 8.76 * .1 + conv(P, N, E, M.DCDC_LOSS), P, P * math.sqrt(hi2 / lo2)))
    return best


def film(P, t, N, low):
    """Film capacitor bank, 2:1 voltage (75 % usable). ASSUMED $0.15 per J rated (low $0.04). Life 100,000 h, one replacement (low: none)."""
    E = P * t; bank = E / .75 * (.04 if low else .15)
    return total(bank, 0 if low else bank, conv(P, N, E, M.DCDC_LOSS) + bank * .001, P, 2 * P)


def flywheel(P, t, N, low):
    """ASSUMED $150/kW machine + $12k/MJ rotor (low $80/kW + $4k/MJ), 75 % usable. Above 1e6 cycles the rotor stress decreases:
    energy derate (N/1e6)^0.1 (metal rotor, slope about 10). Standing loss 0.5 % of power. Bearings replaced one time (10 % of cost)."""
    E = P * t; pk, pe = (80, 4e3) if low else (150, 12e3); der = max(1, (N / 1e6) ** .1)
    c = P / 1e3 * pk + E / 1e6 / .75 * der * pe
    return total(c, .1 * c, .005 * P / 1e3 * 8760 * .1 + conv(P, N, E, .03), P, 2 * P)


def battery(P, t, N, low):
    """LTO class ASSUMED $700/kWh, 10C, 20,000 full cycles, k = 1.0 (low $350/kWh, 20C, 30,000, k = 1.25). Also LFP 1C $200/kWh, 6,000."""
    E, best = P * t, 1e99
    for usd, cr, n0, k, Lc in (((350, 20, 3e4, 1.25, 20), (120, 2, 1e4, 1.25, 15)) if low else ((700, 10, 2e4, 1.0, 15), (200, 1, 6e3, 1.0, 15))):
        for kwh in np.geomspace(max(P / 1e3 / cr, E / 3.6e6 / .9), max(P / 1e3 / cr, E / 3.6e6 / .9) * 1e4, 160):
            L = 1 / (N / YR / (n0 * (E / 3.6e6 / kwh / .9) ** -k) + 1 / Lc); bank = kwh * usd
            best = min(best, total(bank, max(0, math.ceil(YR / L - 1e-9) - 1) * bank, conv(P, N, E, .025), P, 1.3 * P))
    return best


OTH = dict(supercap=supercap, film=film, flywheel=flywheel, battery=battery)
b_, a_ = np.polyfit(fit.x, fit.y, 1); sd = float(np.std(fit.y - a_ - b_ * fit.x, ddof=2))
built = {None: None, "q5": -1.69 * sd, "median": 0.0}


def cell(c):
    P, t, N = c; E = P * t; f = min(.5 / t, 1e3); r = dict(P=P, t=t, N=N)
    for k, fn in OTH.items(): r[k] = [fn(P, t, N, False) / 1e6, fn(P, t, N, True) / 1e6]
    for nm, sh in built.items():
        um = None if nm is None else (lambda E_MJ: fit.CPI * np.exp(a_ + b_ * np.log(E_MJ) + sh) * 1e6 / C.MULT)
        o = [S.opt(E, P, N / YR, f, seed=s, usd_mult=um, strict=STRICT) for s in (0, 1)]; o = [q for q in o if q["ok"]]
        r["smes_" + (nm or "bottom_up")] = dict(min(o, key=lambda q: q["tco"])) if o else None
    return r


if __name__ == "__main__":
    t0 = time.time(); cells = [(P, t, N) for P in PS for t in TS for N in NS if N * 2 * t <= T20]
    with Pool(2) as p: R = p.map(cell, cells, chunksize=1)
    def wins(key, j):
        w = [r for r in R if r[key] and r[key]["tco"] / 1e6 < min(r[k][j] for k in OTH)]
        return w
    out = dict(cells=len(R), infeasible={}, share={}, rows=R, sec=time.time() - t0)
    for key in ("smes_bottom_up", "smes_q5", "smes_median"):
        out["infeasible"][key] = sum(r[key] is None for r in R)
        for j, nm in enumerate(("central", "low")):
            w = wins(key, j); out["share"][key + "/" + nm] = len(w) / len(R)
            print(key, nm, len(w), "of", len(R), [(r["P"] / 1e6, r["t"], "%.0e" % r["N"], round(r[key]["tco"] / 1e6, 2), round(min(r[k][j] for k in OTH), 2)) for r in w][:40])
    import collections
    for j in (0, 1): print("lowest competitor", collections.Counter(min(OTH, key=lambda k: r[k][j]) for r in R))
    json.dump(out, open("duty_map" + ("_same" if SAME else "") + ("_strict" if STRICT else "") + ".json", "w"), indent=1, default=float); print("infeasible", out["infeasible"], out["sec"])
