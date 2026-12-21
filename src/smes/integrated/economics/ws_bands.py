"""Wide-band uncertainty runs: REBCO SMES vs supercapacitor, with every input in a band deliberately wider than judgement.

Why a surrogate. One full solenoid optimisation (differential evolution, as global_sensitivity.one) costs 40-110 s, so
thousands of samples are out of reach. Instead:
  1. Duty library: 5 trace families (measured central trace; lockstep square waves of 1, 3, 10, 30 s period)
     x rack capacitors on/off x 3 grid filters (fc 0.05 Hz; fc 0.2 Hz; fc 0.2 Hz with a 1 MW/s-per-20-MW ramp limit),
     built at 20 MW and scaled linearly to 20, 60 and 200 MW (90 cells).
  2. Design library: in each cell the solenoid is optimised in full at two price corners (central; cheap tape with a
     30x magnet factor, $600/kW converter and $200/MWh power).
  3. Each sample: both library designs are priced at the sample's inputs, the cheaper is polished locally
     (Nelder-Mead, 150 evaluations) and the result is evaluated on the 576-filament grid. The supercapacitor is sized
     exactly (it is cheap). A sample whose polished SMES design fails a constraint is counted as infeasible (a loss).
  4. Check: a random subset is optimised in full at the sample's inputs; the gap and the winner flips are reported.
The surrogate can only over-state SMES cost (a better design may exist), so it leans against SMES; the check measures by how much.
Shares are of samples drawn from chosen bands, not probabilities of the world.
  W.main(output_dir=...)   -> ws_bands.json, ws_bands.log, cached library and rows in output_dir
"""
import json, math, os, pickle, time, warnings
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution, minimize
from scipy.stats import qmc

from smes.integrated.economics import global_sensitivity as G
from smes.integrated.parameters import replace

warnings.filterwarnings("ignore")
A, AS, M, C = G.A, G.AS, G.M, G.C
BASE = G.DEFAULT_STUDY                       # REBCO 20 K, tape $18/m

# ------------------------------------------------------------------ bands: (low, central, high, scale)
WIDE = {
    "tape_usd_m": (3, 18, 40, "log"), "magnet_factor": (1, 1, 30, "log"), "sc_usd_kwh": (4000, 12000, 30000, "log"),
    "sc_k": (0.8, 1.5, 3.0, "log"), "pcs_usd_kw": (80, 250, 600, "log"), "disc": (0.02, 0.05, 0.12, "log"),
    "years": (10, 20, 40, "lin"), "elec_usd_kwh": (0.03, 0.10, 0.20, "log"),
    "grid_frac": (0.4, 0.7, 0.9, "lin"), "chop_loss": (0.001, 0.0033, 0.008, "log"), "dcdc_loss": (0.003, 0.01, 0.03, "log"),
    "inv_loss": (0.007, 0.015, 0.035, "log"), "contingency_bop": (1.1, 1.56, 2.2, "log"), "cryo_usd_w": (1000, 3000, 10000, "log"),
    "cryostat_usd_m2": (2000, 6000, 25000, "log"), "static_heat": (0.3, 1.0, 3.0, "log"), "lead_heat": (0.6, 1.0, 2.0, "log"),
    "nbti_usd_m_mm2": (0.5, 1.5, 5.0, "log"), "wind_fab": (0.1, 0.35, 2.0, "log"), "steel_usd_kg": (5, 15, 60, "log"),
    "sigma_z_MPa": (60, 120, 180, "lin"), "load_frac": (0.4, 0.7, 0.85, "lin"), "t_detect_s": (0.03, 0.1, 1.0, "log"),
    "land_usd_m2": (10, 50, 1000, "log"), "controls_usd": (1e5, 2.5e5, 2e6, "log"), "margin_energy": (1.1, 1.5, 2.5, "log"),
    "margin_power": (1.0, 1.12, 1.4, "lin"), "sc_life_cycles": (2e5, 1e6, 5e6, "log"), "sc_calendar_yr": (5, 10, 20, "lin"),
    "sc_esr": (0.5, 1.0, 2.0, "log"),
}
CONT = list(WIDE)
FAMILIES = ("measured", "lock1", "lock3", "lock10", "lock30")
FILTERS = {"fc0.05": (0.05, 10e6), "fc0.2": (0.2, 10e6), "fc0.2_ramp1": (0.2, 1e6)}
MWS = (20, 60, 200)
CATS = dict(family=FAMILIES, rack=(0, 1), filter=tuple(FILTERS), mw=MWS, wear=("cycle", "none"))
P_NO_WEAR = 0.15                              # share of samples with no cycle wear on the supercapacitor (calendar only)
CORNERS = {"central": {}, "magnet_heavy": dict(tape_usd_m=3, magnet_factor=30, pcs_usd_kw=600, elec_usd_kwh=0.2)}
NAME = [n for n, _, _ in G.V]


def band(width=1.0):
    """Shrink every continuous band toward its central value (in log or linear units); width 1 = the wide band."""
    out = {}
    for k, (lo, c, hi, s) in WIDE.items():
        if s == "log":
            out[k] = (c * (lo / c) ** width, c * (hi / c) ** width, s)
        else:
            out[k] = (c + (lo - c) * width, c + (hi - c) * width, s)
    return out


def samples(n, width=1.0, seed=7):
    B = band(width); U = qmc.LatinHypercube(len(CONT) + len(CATS), seed=seed).random(n); rows = []
    for i in range(n):
        p = {}
        for j, k in enumerate(CONT):
            lo, hi, s = B[k]
            p[k] = float(math.exp(math.log(lo) + U[i, j] * (math.log(hi) - math.log(lo))) if s == "log" and lo > 0 else lo + U[i, j] * (hi - lo))
        for j, (k, opts) in enumerate(CATS.items()):
            u = U[i, len(CONT) + j]
            p[k] = ("none" if u < P_NO_WEAR else "cycle") if k == "wear" else opts[min(int(u * len(opts)), len(opts) - 1)]
        rows.append((i, p))
    return rows


def central():
    return {**{k: v[1] for k, v in WIDE.items()}, "family": "measured", "rack": 1, "filter": "fc0.2", "mw": 20, "wear": "cycle"}


def settings_of(p):
    q = {k: p[k] for k in G.PAR if k in p}
    s = G.parameters({**q, "tape_usd_m": p["tape_usd_m"]}, base=BASE)
    return replace(s, DISC=p["disc"], YEARS=int(round(p["years"])))


# ------------------------------------------------------------------ duties and cells
def trace(family):
    if family == "measured":
        return None
    per = float(family[4:]); ph = (AS.T % per) < per / 2
    return np.where(ph, 1.0, 0.35)


def duty(key):
    family, rack, filt = key
    fc, ramp = FILTERS[filt]
    d = AS.make_duty(0.0, bool(rack), fc, ramp, trace=trace(family))
    return key, {k: d[k] for k in ("E_range_MJ", "P_peak_MW", "thru_GWh_yr", "grid_pp5_MW", "rack_fc_hz")} | dict(
        _e=d["_e"][::50].copy(), _Ps=d["_Ps"][::50].copy(), _cyc=d["_cyc"])


def scaled(d, mw):
    f = mw / 20
    return dict(E_range_MJ=d["E_range_MJ"] * f, P_peak_MW=d["P_peak_MW"] * f, thru_GWh_yr=d["thru_GWh_yr"] * f,
                _cyc=np.c_[d["_cyc"][:, 0] * f, d["_cyc"][:, 1]], _e=np.repeat(d["_e"] * f, 50), _Ps=np.repeat(d["_Ps"] * f, 50))


def bounds(mw):
    g = max(1.0, mw / 20)
    return [(n, lo, hi * g if n in ("I_kA", "A_cu_mm2") else hi) for n, lo, hi in G.V]


def dd_of(cell, p, s):
    """SMES duty for one sample: the cell's loss table, with this sample's margins."""
    ds = cell["ds"]; E_u, Pw = s.ME * ds["E_range_MJ"], s.MP * ds["P_peak_MW"]
    app = {**cell["app"], "E_usable_MJ": E_u, "P_MW": Pw, "thru_kWh_yr": s.MP * ds["thru_GWh_yr"] * 1e6}
    return dict(E_u=E_u * 1e6, P=Pw * 1e6, app=app)


def smes_eval(x, dd, s, mf, nf=A.NF):
    r = A.evaluate_solenoid(dict(zip(NAME, x)), dd, s.conductor, "steel", nf=nf, settings=s)
    if r is None:
        return None
    for k in ("winding", "copper", "structure", "cryostat"):
        r["parts"][k] *= mf
    return A.finish(r, settings=s)


def objective(x, dd, s, mf, nf=A.NF):
    try:
        return C.penalised(smes_eval(x, dd, s, mf, nf))
    except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
        return 1e9


def full_opt(p, cell, maxiter=None):
    maxiter = maxiter or int(os.environ.get("SMES_BANDS_MAXITER", 80))
    s = settings_of(p); dd = dd_of(cell, p, s); V = bounds(p["mw"])
    res = differential_evolution(objective, [(lo, hi) for _, lo, hi in V], args=(dd, s, p["magnet_factor"]), seed=1,
                                 maxiter=maxiter, popsize=8, tol=1e-6, polish=False)
    return res.x


def cell_job(job):
    (key, mw), corner = job
    cell = CELLS[(key, mw)]; p = {**central(), **CORNERS[corner], "mw": mw}
    return (key, mw, corner), full_opt(p, cell)


# ------------------------------------------------------------------ one sample
def price(job, polish=150):
    i, p = job
    cell = CELLS[((p["family"], p["rack"], p["filter"]), p["mw"])]
    s = settings_of(p); dd = dd_of(cell, p, s); mf = p["magnet_factor"]; V = bounds(p["mw"])
    lib = [x for (k, mw, _), x in LIB.items() if k == (p["family"], p["rack"], p["filter"]) and mw == p["mw"]]
    x0 = min(lib, key=lambda x: objective(x, dd, s, mf))
    if polish:
        lo, hi = np.array([v[1] for v in V]), np.array([v[2] for v in V])
        r = minimize(lambda x: objective(np.clip(x, lo, hi), dd, s, mf), x0, method="Nelder-Mead",
                     options=dict(maxfev=polish, xatol=1e-4, fatol=1e-5))
        x0 = np.clip(r.x, lo, hi) if r.fun <= objective(x0, dd, s, mf) else x0
    out = dict(i=i, p=p)
    try:
        r = smes_eval(x0, dd, s, mf, 4 * A.NF)
        out.update(smes=r["tco_musd"], viol=-min(0.0, min(r["constraints"].values())))
    except Exception:
        out.update(smes=float("nan"), viol=1.0)
    hyp = "Vonly" if p["wear"] == "none" else f"k{p['sc_k']}"
    out["sc"] = AS.supercap(cell["ds"], p["sc_usd_kwh"], hyp, settings=s)["tco_musd"]
    out["compliant"] = bool(cell["grid_pp5_MW"] * p["mw"] / 20 <= AS.GRID_PP_LIMIT_MW)
    return out


def check(job):
    i, p = job
    cell = CELLS[((p["family"], p["rack"], p["filter"]), p["mw"])]
    s = settings_of(p); dd = dd_of(cell, p, s)
    try:
        r = smes_eval(full_opt(p, cell), dd, s, p["magnet_factor"], 4 * A.NF)
        return dict(i=i, smes_full=r["tco_musd"], viol_full=-min(0.0, min(r["constraints"].values())))
    except Exception:
        return dict(i=i, smes_full=float("nan"), viol_full=1.0)


def init(cells, lib):
    global CELLS, LIB
    CELLS, LIB = cells, lib


# ------------------------------------------------------------------ analysis
def features(rows):
    X = {k: np.array([r["p"][k] for r in rows], float) for k in CONT}
    for k, opts in CATS.items():
        X[k] = np.array([list(opts).index(r["p"][k]) for r in rows], float)
    return X


def first_order(x, y, bins=20, categorical=False):
    """Variance share of E[y | x] (given-data estimate, binned); small positive bias ~ bins / n."""
    if categorical:
        idx = x.astype(int)
    else:
        e = np.quantile(x, np.linspace(0, 1, bins + 1)); idx = np.clip(np.searchsorted(e, x, side="right") - 1, 0, bins - 1)
    m = np.array([y[idx == b].mean() if np.any(idx == b) else y.mean() for b in range(idx.max() + 1)])
    w = np.array([np.mean(idx == b) for b in range(idx.max() + 1)])
    return float((w * (m - y.mean()) ** 2).sum() / y.var())


def evppi(x, diff, bins=10, categorical=False):
    if categorical:
        idx = x.astype(int)
    else:
        e = np.quantile(x, np.linspace(0, 1, bins + 1)); idx = np.clip(np.searchsorted(e, x, side="right") - 1, 0, bins - 1)
    base = min(diff.mean(), 0.0)
    best = sum(min(diff[idx == b].mean(), 0.0) * np.mean(idx == b) for b in np.unique(idx))
    return float(base - best)


def tree(X, y, depth=3, min_leaf=40, path=()):
    """Shallow classification tree (Gini) on win = 1; thresholds on quantiles. Returns readable leaves."""
    n = len(y); node = dict(n=int(n), p_win=float(y.mean()), rule=" and ".join(path) or "all")
    if depth == 0 or n < 2 * min_leaf or y.mean() in (0.0, 1.0):
        return [node]
    g0 = 1 - y.mean() ** 2 - (1 - y.mean()) ** 2; best = None
    for k, x in X.items():
        cats = k in CATS
        cuts = np.unique(x)[:-1] + 0.5 if cats else np.unique(np.quantile(x, np.linspace(0.05, 0.95, 19)))
        for c in cuts:
            L = x <= c; nl = L.sum()
            if nl < min_leaf or n - nl < min_leaf:
                continue
            gl = 1 - y[L].mean() ** 2 - (1 - y[L].mean()) ** 2; gr = 1 - y[~L].mean() ** 2 - (1 - y[~L].mean()) ** 2
            gain = g0 - (nl * gl + (n - nl) * gr) / n
            if best is None or gain > best[0]:
                best = (gain, k, c, L)
    if best is None or best[0] < 1e-4:
        return [node]
    _, k, c, L = best
    def lab(side):
        if k in CATS:
            opts = [str(o) for j, o in enumerate(CATS[k]) if (j <= c) == side]
            return f"{k} in {{{', '.join(opts)}}}"
        return f"{k} {'<=' if side else '>'} {c:.3g}"
    sub = lambda m: {kk: v[m] for kk, v in X.items()}
    return tree(sub(L), y[L], depth - 1, min_leaf, path + (lab(True),)) + tree(sub(~L), y[~L], depth - 1, min_leaf, path + (lab(False),))


def analyse(rows):
    ok = [r for r in rows if np.isfinite(r["smes"])]
    smes = np.array([r["smes"] if r["viol"] < 0.01 else np.inf for r in ok]); sc = np.array([r["sc"] for r in ok])
    win = smes < sc; diff = np.where(np.isfinite(smes), smes - sc, np.nan)
    feas = np.isfinite(diff); X = features(ok)
    by = {k: {str(o): dict(n=int((X[k] == j).sum()), p_smes=float(win[X[k] == j].mean()) if (X[k] == j).any() else None)
              for j, o in enumerate(opts)} for k, opts in CATS.items()}
    terc = {}
    for k in CONT:
        e = np.quantile(X[k], [0, 1 / 3, 2 / 3, 1]); idx = np.clip(np.searchsorted(e, X[k], side="right") - 1, 0, 2)
        terc[k] = [float(win[idx == b].mean()) for b in range(3)]
    ly = np.log(np.where(feas, smes, np.nan) / sc)[feas]; Xf = {k: v[feas] for k, v in X.items()}; wf = win.astype(float)
    S_ratio = {k: first_order(Xf[k], ly, categorical=k in CATS) for k in X}
    S_win = {k: first_order(X[k], wf, categorical=k in CATS) for k in X}
    df = diff[feas]
    choose_sc = df.mean() > 0
    evpi = float(np.mean(np.maximum(0, -df)) if choose_sc else np.mean(np.maximum(0, df)))
    ev = {k: evppi(Xf[k], df, categorical=k in CATS) for k in X}
    half = np.arange(feas.sum()) % 2 == 0
    ev_half = {k: (evppi(Xf[k][half], df[half], 5, k in CATS), evppi(Xf[k][~half], df[~half], 5, k in CATS)) for k in X}
    srt = lambda d: dict(sorted(d.items(), key=lambda t: -(t[1] if not isinstance(t[1], tuple) else t[1][0])))
    rel = df / sc[feas]
    return dict(n=len(rows), n_finite=len(ok), infeasible=int((~feas).sum()), p_smes=float(win.mean()),
                p_smes_compliant=float(win[np.array([r["compliant"] for r in ok])].mean()),
                diff_musd_p5_p50_p95=np.percentile(df, [5, 50, 95]).tolist(), rel_p5_p50_p95=np.percentile(rel, [5, 50, 95]).tolist(),
                by_category=by, by_tercile=dict(sorted(terc.items(), key=lambda t: -(max(t[1]) - min(t[1])))),
                first_order_log_ratio=srt(S_ratio), first_order_sum_log_ratio=float(sum(S_ratio.values())), first_order_win=srt(S_win),
                default="supercap" if choose_sc else "smes", mean_diff_musd=float(df.mean()), evpi_musd=evpi, evppi_musd=srt(ev),
                evppi_split_halves=ev_half, tree=tree(X, wf), _win=win)


# ------------------------------------------------------------------ driver
POOL_TIMEOUT = float(os.environ.get("SMES_BANDS_TIMEOUT_S", 6 * 3600))


def run_pool(fn, jobs, cells, lib, nw):
    """Fails loudly (TimeoutError) instead of hanging if a worker dies. On macOS workers are spawned: they re-import
    this module, so settings must come from environment variables, never from patching module globals in the caller,
    and the caller must sit under `if __name__ == "__main__"`."""
    with Pool(nw, init, (cells, lib)) as pool:
        return pool.map_async(fn, jobs, chunksize=1).get(timeout=POOL_TIMEOUT)


def main(output_dir, n=3000, widths=(0.25, 0.5, 0.75), n_width=800, n_check=40):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True); t0 = time.time()
    nw = int(os.environ.get("SMES_WORKERS", 8)); log = open(out / "ws_bands.log", "a")
    say = lambda *a: (print(*a, flush=True), print(*a, file=log, flush=True))
    f = out / "library.pkl"
    if f.exists():
        cells, lib = pickle.loads(f.read_bytes())
    else:
        keys = [(fa, r, fi) for fa in FAMILIES for r in (0, 1) for fi in FILTERS]
        with Pool(nw) as pool:
            D = dict(pool.map_async(duty, keys).get(timeout=POOL_TIMEOUT))
        cells = {}
        for k in keys:
            for mw in MWS:
                ds = scaled(D[k], mw); s = BASE
                app, _, _ = AS.smes_app(s.ME * ds["E_range_MJ"], s.MP * ds["P_peak_MW"], ds["_e"], s.TAU_COUPLING, s.MP * ds["thru_GWh_yr"] * 1e6, settings=s)
                cells[(k, mw)] = dict(ds=ds, app=app, grid_pp5_MW=D[k]["grid_pp5_MW"], E_MJ=ds["E_range_MJ"], P_MW=ds["P_peak_MW"])
        say("duties and loss tables", len(cells), "%.0f s" % (time.time() - t0))
        jobs = [(c, corner) for c in cells for corner in CORNERS]
        lib = dict(run_pool(cell_job, jobs, cells, {}, nw))
        f.write_bytes(pickle.dumps((cells, lib)))
        say("design library", len(lib), "%.0f s" % (time.time() - t0))
    res = {}
    for w, m in [(1.0, n)] + [(w, n_width) for w in widths]:
        g = out / f"rows_w{w}.pkl"
        if g.exists():
            rows = pickle.loads(g.read_bytes())
        else:
            rows = run_pool(price, samples(m, w, seed=7 + int(100 * w)), cells, lib, nw); g.write_bytes(pickle.dumps(rows))
        res[w] = analyse(rows); say(f"width {w}: n {m}, P(SMES cheaper) {res[w]['p_smes']:.3f}, EVPI {res[w]['evpi_musd']:.3f} $M", "%.0f s" % (time.time() - t0))
        if w == 1.0:
            rows1 = rows
    g = out / "check.pkl"
    if g.exists():
        chk = pickle.loads(g.read_bytes())
    else:
        pick = np.random.default_rng(3).choice(len(rows1), n_check, replace=False)
        chk = run_pool(check, [(int(i), rows1[int(i)]["p"]) for i in pick], cells, lib, nw); g.write_bytes(pickle.dumps(chk))
    by_i = {r["i"]: r for r in rows1}; gap, flips, both = [], 0, 0
    for c in chk:
        r = by_i[c["i"]]
        if r["viol"] < 0.01 and c["viol_full"] < 0.01:
            both += 1; gap.append(r["smes"] / c["smes_full"] - 1)
        s_sur = r["smes"] if r["viol"] < 0.01 else np.inf; s_full = c["smes_full"] if c["viol_full"] < 0.01 else np.inf
        flips += (s_sur < r["sc"]) != (s_full < r["sc"])
    surrogate = dict(n=len(chk), both_feasible=both, gap_p50_p90_max=np.percentile(gap, [50, 90, 100]).tolist() if gap else None,
                     share_surrogate_lower=float(np.mean(np.array(gap) < -1e-4)) if gap else None, winner_flips=int(flips),
                     infeasible_surrogate=int(sum(by_i[c["i"]]["viol"] >= 0.01 for c in chk)), infeasible_full=int(sum(c["viol_full"] >= 0.01 for c in chk)))
    say("surrogate check", surrogate)
    result = dict(bands=WIDE, categories={k: list(map(str, v)) for k, v in CATS.items()}, p_no_wear=P_NO_WEAR, corners=CORNERS,
                  cells={f"{k[0]}|rack{k[1]}|{k[2]}|{mw}MW": dict(E_MJ=c["E_MJ"], P_MW=c["P_MW"], grid_pp5_MW_at_20MW=c["grid_pp5_MW"])
                         for (k, mw), c in cells.items()},
                  surrogate_check=surrogate, results={str(w): {k: v for k, v in r.items() if not k.startswith("_")} for w, r in res.items()},
                  secs=time.time() - t0)
    (out / "ws_bands.json").write_text(json.dumps(result, indent=1, default=float))
    say(json.dumps({w: dict(p=r["p_smes"], evpi=r["evpi_musd"]) for w, r in result["results"].items()}))
    for leaf in res[1.0]["tree"]:
        say(f"  P(SMES)={leaf['p_win']:.2f} n={leaf['n']}: {leaf['rule']}")
    return result


if __name__ == "__main__":
    import sys
    # quick check: SMES_BANDS_QUICK=1 python -m smes.integrated.economics.ws_bands /abs/out
    q = os.environ.get("SMES_BANDS_QUICK") == "1"
    # full run size: SMES_BANDS_N (main draw) and SMES_BANDS_N_WIDTH (each narrower band); pricing costs ~60 CPU-s a sample
    full = dict(n=int(os.environ.get("SMES_BANDS_N", 3000)), n_width=int(os.environ.get("SMES_BANDS_N_WIDTH", 800)))
    main(sys.argv[1], **(dict(n=40, widths=(0.5,), n_width=20, n_check=2) if q else full))
