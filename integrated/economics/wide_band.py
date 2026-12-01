"""Wide-band sweep: for which answers to the open questions (integrated/requests) does an NbTi solenoid cost less than a supercapacitor?
Each sample changes ALL the unknown answers together (Latin hypercube): workload trace, grid rule, facility size, converter basis and price,
supercapacitor price and life, AC loss, fatigue cycles, cryogenic, structure and cost constants. Both technologies are sized again.
The solenoid is optimised two times for each sample: with the bottom-up magnet cost, and with the median cost of the 34 built magnets at its
stored energy (magnet_cost/fit.py; that cost is one magnet and cryostat, installed, no further contingency).
A share of the samples is not a probability: the ranges are judgement.
  python wide_band.py [n]      duties -> wide_band_duties.pkl (cache, not in git), rows -> wide_band.jsonl (restarts), summary -> wide_band.json
"""
import hashlib, json, math, os, pickle, sys, time, warnings
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.optimize import differential_evolution
from scipy.stats import qmc, t as student
HERE = Path(__file__).parent
warnings.filterwarnings("ignore")
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "magnet_cost"))
import global_sensitivity as G      # noqa: E402
import sensitivity as S             # noqa: E402
import fit                          # noqa: E402
A, C, AS, M = G.A, G.C, G.AS, G.M
I_ = HERE.parent
SRC = [HERE / "wide_band.py", HERE / "global_sensitivity.py", HERE / "sensitivity.py", HERE / "ai_smoothing.py", I_ / "model.py", I_ / "architectures/archs.py",
       I_ / "architectures/common.py", I_ / "architectures/axisym.py", I_ / "magnet_cost/fit.py", I_ / "magnet_cost/data.csv"]
CODE = hashlib.sha256(b"".join(f.read_bytes() for f in SRC)).hexdigest()[:12]      # the cache and each row carry it: no mixture of code versions


LIMITS = dict(r1=(0.1, 20.0), alpha=(1.01, 10.0), beta=(0.02, 8.0), n_sect=(1, 200), V_kV=(0.5, 10.0), s_min=(0.15, 0.98))
MARGIN = 0.05          # each constraint must have this margin on the 144-filament grid; the reported values are from 576 filaments


def bounds(mw):
    """Solenoid variables, with wider limits than archs.py (WIDE-BAND.md). Conductor current and added copper scale with the power above 20 MW."""
    g = max(1.0, mw / 20)
    return [(n, *(LIMITS.get(n, (lo, hi)))) if n not in ("I_kA", "A_cu_mm2") else (n, *((0.2, 120.0 * g) if n == "I_kA" else (lo, hi * g))) for n, lo, hi in A.SOL_VARS]



SCALES = (5, 20, 50, 100, 200)                      # facility MW (the trace scales linearly; the 10 MW rule does not)
RULES = {"none": None, "edge0.05": ("grid_pp5_MW", 0), "edge0.1": ("grid_pp5_edge01_MW", 0), "unfiltered": ("grid_pp5_unfiltered_MW", 0),
         "trip_edge0.05": ("grid_pp5_MW", 1), "trip_unfiltered": ("grid_pp5_unfiltered_MW", 1)}
FC = (0.003, 0.005, 0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.5)
RAMP = (0.1e6, 0.3e6, 1e6, 2e6, 5e6, 10e6, 20e6)    # for the 20 MW trace
BASES = ("split", "whole", "dcbus")
N_TRACE = 12                                        # central trace + 11 of the ensemble of sensitivity.py
# as global_sensitivity.py, but with a wide band for the numbers that a quote or a data set would give
PAR = {**{k: (lo, hi) for k, (lo, _, hi) in G.PAR.items() if k != "magnet_factor"},
       "pcs_usd_kw": (100, 600), "grid_frac": (0.4, 0.9), "sc_usd_kwh": (3000, 40000), "sc_life_cycles": (3e5, 3e6), "sc_calendar_yr": (6, 20),
       "ac_loss": (0.1, 10.0), "fatigue_cycles": (1.0, 100.0), "nbti_usd_m_mm2": (0.5, 5.0), "static_heat": (0.3, 3.0), "cryo_usd_w": (1000, 10000)}
NAMES = list(PAR)
b_, a_ = np.polyfit(fit.x, fit.y, 1); s_ = math.sqrt(((fit.y - a_ - b_ * fit.x) ** 2).sum() / (fit.n - 2))


def built(E_MJ, q=0.5):
    """Cost quantile q of one new magnet, million 2026 USD (Student-t prediction)."""
    x0 = math.log(E_MJ); se = s_ * math.sqrt(1 + 1 / fit.n + (x0 - fit.x.mean()) ** 2 / ((fit.x - fit.x.mean()) ** 2).sum())
    return fit.CPI * math.exp(a_ + b_ * x0 + student.ppf(q, fit.n - 2) * se)


# ------------------------------------------------------------------ duties
def trace(i, trip):
    P = AS.P0.copy() if i == 0 else S.workload(S.ensemble()[i - 1], 100 + i - 1)
    if trip:
        P = P.copy(); P[(AS.T >= 600) & (AS.T < 720)] = 0.0
    return P


def metrics(job):
    i, trip, fc, ramp = job
    d = AS.make_duty(0.0, True, fc, ramp, trace=trace(i, trip))
    return job, {k: d[k] for k in ("E_range_MJ", "P_peak_MW", "grid_pp5_MW", "grid_pp5_edge01_MW", "grid_pp5_unfiltered_MW")}


def full(job):
    i, trip, fc, ramp = job
    d = AS.make_duty(0.0, True, fc, ramp, trace=trace(i, trip))
    app, _, _ = AS.smes_app(AS.ME * d["E_range_MJ"], AS.MP * d["P_peak_MW"], d["_e"], M.TAU_COUPLING, d["thru_GWh_yr"] * 1e6)
    return job, dict(E_range_MJ=d["E_range_MJ"], P_peak_MW=d["P_peak_MW"], thru_GWh_yr=d["thru_GWh_yr"], app=app,
                     _e=d["_e"][::50].copy(), _Ps=d["_Ps"][::50].copy(), _cyc=d["_cyc"])


def build_duties(pool):
    f = HERE / "wide_band_duties.pkl"
    if f.exists():
        code, pick, D = pickle.loads(f.read_bytes())
        if code == CODE:
            return pick, D
    jobs = [(i, tr, fc, r) for i in range(N_TRACE) for tr in (0, 1) for fc in FC for r in RAMP]
    m = dict(pool.map(metrics, jobs, chunksize=4)); pick = {}
    for i in range(N_TRACE):
        for rule, spec in RULES.items():
            for mw in SCALES:
                if spec is None:
                    pick[(i, rule, mw)] = (i, 0, 0.2, 10e6); continue
                key, trip = spec
                ok = [(v["E_range_MJ"] * (1 + v["P_peak_MW"] / 1e3), j) for j, v in m.items() if j[0] == i and j[1] == trip and v[key] * mw / 20 <= AS.GRID_PP_LIMIT_MW]
                pick[(i, rule, mw)] = min(ok)[1] if ok else None          # lowest energy; peak power breaks a tie
    need = sorted({j for j in pick.values() if j}); D = dict(pool.map(full, need, chunksize=2))
    f.write_bytes(pickle.dumps((CODE, pick, D)))
    return pick, D


# ------------------------------------------------------------------ one sample
def setup(p):
    G.apply({**p, "magnet_factor": 1.0}); M.PCS_BASIS = p["basis"]
    A.V_MAX_V = LIMITS["V_kV"][1] * 1e3


def optimise(p, dd, price, maxiter, grid=A.NF):
    V = bounds(p["mw"])
    def ev(v, nf=A.NF):
        r = A.evaluate_solenoid({n: q for (n, _, _), q in zip(V, v)}, dd, "NbTi_4K", "steel", nf=nf)
        if r is None:
            return None
        if price == "built":
            for k in ("conductor", "copper", "structure", "cryostat"):
                r["parts"][k] = 0.0
            r["parts"]["conductor"] = built(r["E_MJ"]) * 1e6 / C.MULT
        return A.finish(r)

    def f(v):
        try:
            r = ev(v, grid)
            if r is not None:
                r["constraints"] = {k: q - MARGIN for k, q in r["constraints"].items()}
            return C.penalised(r)
        except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
            return 1e9
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in V], seed=1, maxiter=maxiter, popsize=10, tol=1e-6, polish=False)
    r = ev(res.x, 4 * A.NF)
    if grid == A.NF and (r is None or min(r["constraints"].values()) < -.01):       # the coarse grid passed a design that the fine grid rejects
        return optimise(p, dd, price, maxiter, 4 * A.NF)
    m = C.MULT * sum(r["cost_musd"][k] for k in ("conductor", "copper", "structure", "cryostat"))
    edge = [n for (n, lo, hi), v in zip(V, res.x) if v > hi - .01 * (hi - lo) or v < lo + .001 * (hi - lo)]
    return dict(tco=r["tco_musd"], E_MJ=r["E_MJ"], B=r["B_peak_T"], s_min=r["s_min"], magnet=m, viol=-min(0.0, min(r["constraints"].values())), at_bound=edge,
                x={n: float(q) for (n, _, _), q in zip(V, res.x)}, T_hot=r["T_hot_K"], fence_m=r["fence_m"][1])


def one(job, maxiter=120):
    k, p = job; pick, D = DUTY; j = pick[(p["trace"], p["rule"], p["mw"])]
    out = dict(k=k, p=p, code=CODE)
    if j is None:
        return {**out, "no_controller": True}
    t0 = time.time(); setup(p); d = D[j]; sc_ = p["mw"] / 20
    ds = dict(E_range_MJ=d["E_range_MJ"] * sc_, P_peak_MW=d["P_peak_MW"] * sc_, thru_GWh_yr=d["thru_GWh_yr"] * sc_, _cyc=np.c_[d["_cyc"][:, 0] * sc_, d["_cyc"][:, 1]],
              _e=np.repeat(d["_e"] * sc_, 50), _Ps=np.repeat(d["_Ps"] * sc_, 50))     # supercap() takes every 50th sample again
    E_u, Pw = AS.ME * ds["E_range_MJ"], AS.MP * ds["P_peak_MW"]
    app = {**d["app"], "E_usable_MJ": E_u, "P_MW": Pw, "thru_kWh_yr": AS.MP * ds["thru_GWh_yr"] * 1e6}
    tab = app["s_table"]; app["s_table"] = (tab[0], tab[1] + math.log(p["ac_loss"]), tab[2] + math.log(p["fatigue_cycles"]))
    S_b, l_b = app["s_table_bean"]; app["s_table_bean"] = (S_b, l_b + math.log(p["ac_loss"]))          # the NbTi loss uses this table
    dd = dict(E_u=E_u * 1e6, P=Pw * 1e6, app=app)
    sc = AS.supercap(ds, p["sc_usd_kwh"], f"k{p['sc_k']}")
    bu, bt = optimise(p, dd, "bottom_up", maxiter), optimise(p, dd, "built", maxiter)
    q5 = bt["tco"] + 1.4 * (built(bt["E_MJ"], .05) - built(bt["E_MJ"]))                    # same design, cost at the 5 % quantile
    be = max(((o["magnet"] + (sc["tco_musd"] - o["tco"]) / 1.4, o["E_MJ"]) for o in (bu, bt)), key=lambda t: t[0] / built(t[1]))
    x_be = math.log(be[1]); se_be = s_ * math.sqrt(1 + 1 / fit.n + (x_be - fit.x.mean()) ** 2 / ((fit.x - fit.x.mean()) ** 2).sum())
    pos = float(student.cdf((math.log(be[0] / built(be[1]))) / se_be, fit.n - 2)) if be[0] > 0 else 0.0
    return {**out, "E_u": E_u, "P": Pw, "sc": sc["tco_musd"], "bu": bu, "built": bt, "built_q5_tco": q5, "break_even": be, "break_even_position": pos, "sec": time.time() - t0}


def samples(n):
    U = qmc.LatinHypercube(len(NAMES) + 4, seed=11).random(n); out = []
    lo, hi = (np.log([PAR[k][j] for k in NAMES]) for j in (0, 1)); X = np.exp(lo + U[:, :len(NAMES)] * (hi - lo))
    for i in range(n):
        c = U[i, len(NAMES):]; pk = lambda o, u: o[min(int(u * len(o)), len(o) - 1)]
        out.append((i, {**dict(zip(NAMES, X[i].tolist())), "mw": pk(SCALES, c[0]), "rule": pk(list(RULES), c[1]), "basis": pk(BASES, c[2]), "trace": pk(range(N_TRACE), c[3])}))
    return out


def share(R, win):
    return dict(n=len(R), share=float(np.mean([win(r) for r in R])) if R else None)


def summary(R, n):
    W = {"bottom_up": lambda r: r["bu"]["viol"] < .01 and r["bu"]["tco"] < r["sc"], "built_p5": lambda r: r["built"]["viol"] < .01 and r["built_q5_tco"] < r["sc"],
         "built_median": lambda r: r["built"]["viol"] < .01 and r["built"]["tco"] < r["sc"]}
    ok = [r for r in R if "sc" in r]; qs = np.exp(np.linspace(*np.log(PAR["sc_usd_kwh"]), 5)); out = dict(n=n, done=len(R), no_controller=len(R) - len(ok), sc_price_bins=qs.tolist())
    out["bound_hits"] = sum(bool(r["bu"]["at_bound"] or r["built"]["at_bound"]) for r in ok); out["infeasible_bu"] = sum(r["bu"]["viol"] >= .01 for r in ok)
    out["infeasible_built"] = sum(r["built"]["viol"] >= .01 for r in ok); out["break_even_position_p10_p50_p90"] = np.percentile([r["break_even_position"] for r in ok], [10, 50, 90]).tolist()
    for nm, w in W.items():
        o = out[nm] = dict(all=share(ok, w))
        for key in ("mw", "rule", "basis"):
            o[key] = {str(v): share([r for r in ok if r["p"][key] == v], w) for v in sorted({r["p"][key] for r in ok}, key=str)}
        o["mw_x_sc_price"] = {f"{mw}|{i}": share([r for r in ok if r["p"]["mw"] == mw and qs[i] <= r["p"]["sc_usd_kwh"] <= qs[i + 1]], w) for mw in SCALES for i in range(4)}
        names = NAMES + ["mw"]; X = np.array([[np.argsort(np.argsort([r["p"][k] for r in ok]))[i] for k in names] for i in range(len(ok))], float) if nm == "bottom_up" else X
    y = np.argsort(np.argsort([math.log(r["bu"]["tco"] / r["sc"]) for r in ok])).astype(float); Z = (X - X.mean(0)) / X.std(0); b = np.linalg.lstsq(Z, (y - y.mean()) / y.std(), rcond=None)[0]
    out["drivers_bottom_up"] = dict(sorted(zip(names, b.tolist()), key=lambda t: -abs(t[1])))
    return out


def init(d):
    global DUTY
    DUTY = d


def main(n):
    f = HERE / "wide_band.jsonl"
    if f.exists() and {json.loads(l).get("code") for l in f.read_text().splitlines()} - {CODE}:
        sys.exit("wide_band.jsonl has rows from other code: delete it first")
    done = {json.loads(l)["k"] for l in f.read_text().splitlines()} if f.exists() else set(); t0 = time.time()
    nw = int(os.environ.get("SMES_WORKERS", 4))
    with Pool(nw) as pool:
        duties = build_duties(pool)
    print("duties", len(duties[1]), "%.0f s" % (time.time() - t0), flush=True)
    todo = [s for s in samples(n) if s[0] not in done]
    with Pool(nw, init, (duties,)) as pool, open(f, "a") as h:
        for c, r in enumerate(pool.imap_unordered(one, todo)):
            h.write(json.dumps(r, default=float) + "\n"); h.flush()
            if c % 25 == 0: print(c + 1, "/", len(todo), "%.0f s" % (time.time() - t0), flush=True)
    R = [json.loads(l) for l in f.read_text().splitlines()]; R = sorted((r for r in R if r["k"] < n), key=lambda r: r["k"])
    o = summary(R, n); (HERE / "wide_band.json").write_text(json.dumps(dict(ranges=PAR, scales=SCALES, rules=list(RULES), n_traces=N_TRACE, summary=o), indent=1, default=float)); print(json.dumps(o, indent=1, default=float)[:4000])


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 600)
