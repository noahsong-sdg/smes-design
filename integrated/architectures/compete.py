"""Run the architecture competition: same optimiser budget per architecture, both duties, then convergence and
price brackets on the winners. Writes compete.json; RESULTS.md is written by hand from it."""
import json
import math
import sys
import time
from multiprocessing import Pool

import numpy as np
from scipy.optimize import differential_evolution

import archs as A
import common as C
from common import AS, M, P

DUTIES = {"central": 0.2, "compliant": 0.05}
SEEDS = (1, 2)
DE = dict(maxiter=150, popsize=15, tol=1e-7, polish=False)
_D = {}
P0 = dict(P)


def duty(tag):
    if tag not in _D:
        _D[tag] = C.duty(DUTIES[tag])
    return _D[tag]


def _vars(kind):
    return A.SOL_VARS + (A.SHIELD_VARS if kind in ("C", "D") else []) if kind in ("B", "C", "D") else A.IRON_VARS


def _eval(kind, x, d, cond, struct, n_units, nf=A.NF):
    if kind in ("B", "C", "D"):
        dd = d if n_units == 1 else {**d, "E_u": d["E_u"] / n_units, "P": d["P"] / n_units, "share": 1 / n_units}
        r = A.evaluate_solenoid(x, dd, cond, struct, shielded=kind != "B", nf=nf)
        return A.finish(r, n_units)
    return A.finish(A.evaluate_irongap(x, d, cond))


def run(job):
    kind, tag, cond, struct, n_units, seed, prices, basis = job
    M.PCS_BASIS = basis
    prices = dict(prices); form = prices.pop("_empirical", None)          # "E" | "BV": optimise on the empirical magnet cost
    P.clear(); P.update(P0); P.update(prices)
    d = duty(tag); V = _vars(kind)

    def f(v):
        x = {nm: val for (nm, _, _), val in zip(V, v)}
        try:
            r = _eval(kind, x, d, cond, struct, n_units)
            if form and r is not None:
                r = {**r, "tco_musd": empirical(dict(kind=kind, n_units=n_units, cost_musd=r["cost_musd"], tco_musd=r["tco_musd"],
                                                     info=dict(E_MJ=r["E_MJ"], B_peak_T=r["B_peak_T"], dims_m=r["dims_m"])))["tco_green_" + form]}
            return C.penalised(r)
        except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
            return 1e9
    t = time.time()
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in V], seed=seed, **DE)
    x = {nm: float(val) for (nm, _, _), val in zip(V, res.x)}
    r = _eval(kind, x, d, cond, struct, n_units)
    fine = _eval(kind, x, d, cond, struct, n_units, 4 * A.NF) if kind in ("B", "C", "D") else r
    return dict(kind=kind, duty=tag, cond=cond, struct=struct, n_units=n_units, seed=seed, prices=prices, empirical_form=form, basis=basis, s_min=r["s_min"],
                tco_musd=r["tco_musd"], feasible=r["feasible"], tco_fine_musd=fine["tco_musd"], feasible_fine=fine["feasible"],
                x=x, cost_musd={k: float(v) for k, v in r["cost_musd"].items()}, capex_musd=r["capex_musd"],
                wallplug_kW=r["wallplug_kW"], constraints={k: float(v) for k, v in r["constraints"].items()},
                info={k: (v if not isinstance(v, (np.floating, np.integer)) else float(v)) for k, v in r.items()
                      if k in ("B_peak_T", "NI_MA", "turns", "cond_km_equiv", "struct_t", "ac_loss_W", "Q_cold_W",
                               "fence_m", "T_hot_K", "tau_dump_s", "A_cryo_m2", "dims_m", "iron_t", "gap_m",
                               "pole_m", "core_loss_kW", "E_MJ")},
                secs=time.time() - t)


def toroid(job):
    kind, tag, tape, struct_mult, seed, basis = job
    M.STRUCT_USD_PER_KG = 40.0 * struct_mult
    d = duty(tag)["d"]
    r = AS.smes_opt((AS.smes_in(d), M.TAU_COUPLING, tape, seed, 1.0, basis))
    return dict(kind=kind, duty=tag, cond="REBCO20", struct="welded case", n_units=1, seed=seed, basis=basis, s_min=r["s_min"],
                tco_musd=r["tco_musd"], feasible=r["feasible"], tco_fine_musd=r["tco_musd"], feasible_fine=r["feasible"],
                x=r["x"], cost_musd=r["cost_musd"], capex_musd=r["capex_musd"], wallplug_kW=r["wallplug_kW"],
                info=dict(E_MJ=r["E_MJ"], B_peak_T=r["B_peak_T"], cond_km_equiv=r["tape_km"], struct_t=r["struct_t"],
                          ac_loss_W=r["ac_loss_W"]))


def best(rows, **kw):
    kw = {"basis": "split", **kw}
    ok = [r for r in rows if all(r[k] == v for k, v in kw.items()) and r["feasible"] and r.get("feasible_fine", True)]
    return min(ok, key=lambda r: r["tco_musd"]) if ok else None


def main():
    t0 = time.time()
    conds = ["REBCO20", "MgB2_20", "MgB2_10", "NbTi_4K"]
    jobs = []
    for tag in DUTIES:
        for kind in ("B", "C"):
            for cond in conds:
                for struct in ("steel", "cfrp"):
                    jobs += [(kind, tag, cond, struct, 1, s, {}, "split") for s in SEEDS]
            jobs.append((kind, tag, "REBCO65", "steel", 1, 1, {}, "split"))
        for cond in ("NbTi_4K", "MgB2_20", "REBCO20", "copper"):
            jobs.append(("E", tag, cond, "-", 1, 1, {}, "split"))
        # other converter bases, for the lowest-cost family only
        jobs += [("B", tag, "NbTi_4K", st, 1, s, {}, b) for st in ("steel", "cfrp") for s in SEEDS for b in ("whole", "dcbus")]
    tjobs = [(k, tag, 24.0 * cm, sm, 1, b) for tag in DUTIES for b in ("split", "whole", "dcbus") for k, cm, sm in (("A", 1.0, 1.0), ("F", A.FBC_COND, A.FBC_STRUCT)) if k == "A" or b == "split"]
    with Pool(8) as pool:
        rows = pool.map(run, jobs, chunksize=1)
        print(f"families B C E done {time.time() - t0:.0f} s", flush=True)
        rows += pool.map(toroid, tjobs, chunksize=1)
        print(f"toroids done {time.time() - t0:.0f} s", flush=True)
        # D: modules of the best shielded (cond, struct) per duty
        djobs = []
        for tag in DUTIES:
            b = best(rows, kind="C", duty=tag)
            djobs += [("D", tag, b["cond"], b["struct"], n, s, {}, "split") for n in (2, 4, 8) for s in SEEDS]
        rows += pool.map(run, djobs, chunksize=1)
        print(f"modules done {time.time() - t0:.0f} s", flush=True)
        # price / modelling brackets, re-optimised, for the best design of families B and C on each duty
        brk = {"REBCO20": [("tape_usd_m", 12.0), ("tape_usd_m", 48.0)],
               "MgB2_20": [("mgb2_usd_m_mm2", 1.5), ("mgb2_usd_m_mm2", 6.0)],
               "MgB2_10": [("mgb2_usd_m_mm2", 1.5), ("mgb2_usd_m_mm2", 6.0)],
               "NbTi_4K": [("nbti_usd_m_mm2", 0.8), ("nbti_usd_m_mm2", 3.0)]}
        bjobs = []
        for tag in DUTIES:
            for kind in ("B", "C"):
                b = best(rows, kind=kind, duty=tag)
                common_br = [("land_usd_m2", 500.0), ("steel_strip_usd_kg", 40.0), ("cfrp_usd_kg", 80.0)]
                for k, v in brk[b["cond"]] + common_br:
                    bjobs.append((kind, tag, b["cond"], b["struct"], 1, 1, {k: v}, "split"))
        brows = pool.map(run, bjobs, chunksize=1)
        print(f"brackets done {time.time() - t0:.0f} s", flush=True)
        erows = pool.map(run, [("B", tag, "NbTi_4K", st, 1, s, {"_empirical": fm}, "split") for tag in DUTIES for st in ("steel", "cfrp")
                               for s in SEEDS for fm in ("E", "BV")], chunksize=1)
        for r in erows:
            r["empirical"] = empirical(r)
    out = dict(duties={t: dict(fc=DUTIES[t], E_u_MJ=duty(t)["E_u"] / 1e6, P_MW=duty(t)["P"] / 1e6,
                               grid_pp5_MW=duty(t)["grid_pp5_MW"]) for t in DUTIES},
               prices=dict(A.P if hasattr(A, "P") else P), selftest=__import__("axisym").selftest(),
               rows=rows, brackets=brows, empirical_optimised=erows, secs=time.time() - t0)
    (C.HERE / "compete.json").write_text(json.dumps(out, indent=1, default=float))
    for tag in DUTIES:
        print(f"== {tag}")
        for r in sorted([r for r in rows if r["duty"] == tag], key=lambda r: (r["kind"], r["tco_musd"])):
            print(f"{r['kind']} {r['cond']:8s} {r['struct']:11s} n{r['n_units']} s{r['seed']} TCO {r['tco_musd']:8.2f} "
                  f"fine {r['tco_fine_musd']:8.2f} feas {r['feasible']}/{r['feasible_fine']} B {r['info'].get('B_peak_T', 0):.2f}")
    for r in brows:
        print("bracket", r["duty"], r["kind"], r["cond"], r["prices"], f"{r['tco_musd']:.2f}", r["feasible"])
    print(f"done {time.time() - t0:.0f} s")


# ------------------------------------------------------------------ empirical magnet-cost check
# E form: least-squares fit to 34 built solenoids read from Green & Strauss (2007), Fig. 2 (integrated/magnet_cost/fit.json, 2007 $).
# BV form: thin-solenoid equation of Green & St. Lorant, LBL-35002 (1993 $), G = B (T) x bore volume (m3).
GS = json.loads((C.HERE.parent / "magnet_cost" / "fit.json").read_text())
CPI_1993_2026 = 2.2                 # ASSUMED US CPI ratio
MAGNET_PARTS = ("conductor", "tape", "copper", "structure", "cryostat", "iron")


def empirical(r):
    """TCO with the bottom-up magnet + cryostat replaced by each empirical scaling (no markup on the empirical cost)."""
    E = r["info"].get("E_MJ") or 0.0
    bottom = C.MULT * sum(r["cost_musd"].get(k, 0.0) for k in MAGNET_PARTS)
    if r["kind"] in ("B", "C", "D") and r["info"].get("dims_m"):
        r1, r2, z1, z2 = r["info"]["dims_m"][0]
        BV = r["info"]["B_peak_T"] * math.pi * r1 * r1 * (z2 - z1)
    else:
        BV = None
    life = 1 + C.YEARS * 0.02                                   # capex plus 2 %/yr O&M on it
    out = dict(bottom_up_musd=bottom)
    n = r.get("n_units", 1)
    if E:
        cE = GS["CPI"] * GS["ols"]["C0"] * E ** GS["ols"]["p"] * n
        out.update(green_E_musd=cE, tco_green_E=r["tco_musd"] + life * max(0.0, cE - bottom))
    if BV:
        cBV = CPI_1993_2026 * 0.376 * BV ** 0.655 * n
        out.update(green_BV_musd=cBV, tco_green_BV=r["tco_musd"] + life * max(0.0, cBV - bottom))
    return out


def check():
    path = C.HERE / "compete.json"; d = json.loads(path.read_text())
    for r in d["rows"]:
        if r["kind"] in ("A", "F"):
            r["info"].setdefault("E_MJ", duty(r["duty"])["E_u"] / (1 - r["s_min"] ** 2) / 1e6)
        r["empirical"] = empirical(r)
    path.write_text(json.dumps(d, indent=1, default=float))
    for tag in DUTIES:
        for kind in "ABCDEF":
            b = best(d["rows"], kind=kind, duty=tag)
            if b:
                e = b["empirical"]
                print(f"{tag:9s} {kind} {b['cond']:8s} {b['struct']:11s} n{b['n_units']} TCO {b['tco_musd']:6.2f} | magnet bottom-up "
                      f"{e['bottom_up_musd']:5.2f}  Green-E {e.get('green_E_musd', float('nan')):5.2f} -> {e.get('tco_green_E', float('nan')):6.2f}"
                      f"  Green-BV {e.get('green_BV_musd', float('nan')):5.2f} -> {e.get('tco_green_BV', float('nan')):6.2f}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
