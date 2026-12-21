"""Global sensitivity of the cost difference, NbTi solenoid minus supercapacitor (20-year TCO, central and compliant duty, split basis).
Each sample changes all the constants together (Latin hypercube, log-uniform in [low, high]). The solenoid (and its current floor) and the
supercapacitor are optimised again for each sample. Drivers: standardised rank regression. The ranges are the engineering judgement in
SOURCES.md, not measured distributions. Thus, a share of the samples is not a probability.
  python global_sensitivity.py [n] -> global_sensitivity.json          N = 200 by default, 4 workers (SMES_WORKERS)
"""

from smes.paths import PROJECT_ROOT
import json, os, sys, time, warnings
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.optimize import differential_evolution
from scipy.stats import qmc, rankdata
HERE = PROJECT_ROOT / "studies/economics/evidence"
warnings.filterwarnings("ignore")
from smes.integrated.architectures import archs as A            # noqa: E402
from smes.integrated.architectures import common as C           # noqa: E402
from smes.integrated.parameters import DEFAULTS, from_sample, replace
AS, M, P = C.AS, C.M, C.P

# name: (low, central, high)
PAR = {
    "pcs_usd_kw": (150, 250, 400), "grid_frac": (0.5, 0.7, 0.85), "chop_loss": (0.0015, 0.0033, 0.005), "dcdc_loss": (0.005, 0.01, 0.02),
    "inv_loss": (0.01, 0.015, 0.025), "elec_usd_kwh": (0.05, 0.10, 0.15), "contingency_bop": (1.2, 1.56, 1.9), "cryo_usd_w": (1500, 3000, 6000),
    "cryostat_usd_m2": (3000, 6000, 15000), "static_heat": (0.5, 1.0, 2.0), "lead_heat": (0.8, 1.0, 1.5), "nbti_usd_m_mm2": (0.8, 1.5, 3.0),
    "wind_fab": (0.2, 0.35, 1.5), "steel_usd_kg": (8, 15, 40), "sigma_z_MPa": (80, 120, 150), "load_frac": (0.5, 0.70, 0.8),
    "t_detect_s": (0.05, 0.10, 0.5), "land_usd_m2": (20, 50, 500), "controls_usd": (1.5e5, 2.5e5, 1e6), "margin_energy": (1.2, 1.5, 2.0),
    "margin_power": (1.05, 1.12, 1.25), "sc_usd_kwh": (6000, 12000, 25000), "sc_k": (1.0, 1.5, 2.0), "sc_life_cycles": (5e5, 1e6, 2e6),
    "sc_calendar_yr": (7, 10, 15), "sc_esr": (0.7, 1.0, 1.4),
    "magnet_factor": (1.0, 1.0, 15.0),       # multiplier on winding, copper, structure and cryostat (tape is bought at SMES_TAPE and not scaled); the built-magnet median of ~20 is a total-cost ratio, so the same magnet needs an even larger factor here
}
NAMES = list(PAR); D0 = {}
BASE = dict(static=C.STATIC_W_M2, shield=C.SHIELD_W_M2, l20=M.LEAD_20, l60=M.LEAD_60, R=AS.SC["R"])
V = A.SOL_VARS


DEFAULT_STUDY = replace(DEFAULTS, tape_usd_m=18.0)


from smes.integrated.parameters import DEFAULTS
from functools import partial


def parameters(p, *, base=DEFAULT_STUDY):
    """Build one isolated evaluation context from a sensitivity sample."""
    return from_sample(p, base=base)


def base(tag):
    if tag not in D0:
        D0[tag] = AS.make_duty(rack=True, fc={"central": .2, "compliant": .05}[tag])
    return D0[tag]


def one(job, *, settings=None, duty=None, return_evaluation=False, seed=1, popsize=8, polish=False):
    i, p, tag, maxiter = job
    settings = parameters(p, base=DEFAULT_STUDY if settings is None else settings)
    d = base(tag) if duty is None else duty
    E_u, Pw = settings.ME * d["E_range_MJ"], settings.MP * d["P_peak_MW"]
    app, _, _ = AS.smes_app(E_u, Pw, d["_e"], settings.TAU_COUPLING, settings.MP * d["thru_GWh_yr"] * 1e6, settings=settings)
    dd = dict(E_u=E_u * 1e6, P=Pw * 1e6, app=app); f_m = p["magnet_factor"]
    variables = [(name, lo, settings.V_MAX_V / 1e3 if name == "V_kV" else hi) for name, lo, hi in V]

    def ev(v):
        x = {n: q for (n, _, _), q in zip(variables, v)}; r = A.evaluate_solenoid(x, dd, p.get("cond") or settings.conductor, "steel", settings=settings)
        if r is not None:
            parts = ("winding", "copper", "structure", "cryostat") + (("conductor",) if settings.magnet_factor_scales_tape else ())
            for k in parts:          # purchased tape is priced by SMES_TAPE, not the magnet factor (SMES_MF_TAPE=1 restores the old definition)
                r["parts"][k] *= f_m
        return A.finish(r, settings=settings)

    def f(v):
        try:
            return C.penalised(ev(v))
        except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
            return 1e9
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in variables], seed=seed, maxiter=maxiter, popsize=popsize, tol=1e-6, polish=False)
    x = res.x
    if polish:              # local Nelder-Mead refinement from the DE optimum (robustness checks only)
        from scipy.optimize import minimize
        x = minimize(f, x, method="Nelder-Mead", options=dict(maxfev=2000, xatol=1e-4, fatol=1e-7)).x
    r = ev(x)
    if return_evaluation:
        return r
    sc = AS.supercap(d, p["sc_usd_kwh"], f"k{p['sc_k']}", settings=settings)
    return dict(i=i, tag=tag, p=p, smes=r["tco_musd"], viol=-min(0.0, min(r["constraints"].values())), s_min=r["s_min"], sc=sc["tco_musd"],
                magnet=settings.MULT * sum(r["cost_musd"][k] for k in ("conductor", "winding", "copper", "structure", "cryostat")))


def srrc(rows, key):
    X = np.array([[rankdata([r["p"][n] for r in rows])[j] for n in NAMES] for j in range(len(rows))]); y = rankdata([key(r) for r in rows])
    X = (X - X.mean(0)) / X.std(0); y = (y - y.mean()) / y.std()
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    return dict(sorted(zip(NAMES, b.tolist()), key=lambda t: -abs(t[1]))), float(1 - ((y - X @ b) ** 2).mean())


def main(n, *, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time(); out = {}
    U = qmc.LatinHypercube(len(NAMES), seed=1).random(n)
    lo = np.log([PAR[k][0] for k in NAMES]); hi = np.log([PAR[k][2] for k in NAMES]); S = np.exp(lo + U * (hi - lo))
    jobs = [(-1, {k: PAR[k][1] for k in NAMES}, t, 80) for t in ("central", "compliant")] + [(i, dict(zip(NAMES, S[i].tolist())), t, 80) for i in range(n) for t in ("central", "compliant")]
    with Pool(int(os.environ.get("SMES_WORKERS", 4))) as pool:
        R = pool.map(partial(one, settings=settings), jobs, chunksize=1)
    for t in ("central", "compliant"):
        cen = next(r for r in R if r["tag"] == t and r["i"] < 0); rows = [r for r in R if r["tag"] == t and r["i"] >= 0 and r["viol"] < 0.01]
        diff = np.array([r["smes"] - r["sc"] for r in rows]); lo_m = np.array([r["p"]["magnet_factor"] < 2 for r in rows])
        s, r2 = srrc(rows, lambda r: r["smes"] - r["sc"])
        out[t] = dict(n=len(rows), dropped=n - len(rows), central=dict(smes=cen["smes"], sc=cen["sc"], s_min=cen["s_min"]),
                      diff_p5_p50_p95=np.percentile(diff, [5, 50, 95]).tolist(), share_smes_lower=float((diff < 0).mean()),
                      share_smes_lower_magnet_factor_below_2=float((diff[lo_m] < 0).mean()), n_below_2=int(lo_m.sum()),
                      smes_p5_p50_p95=np.percentile([r["smes"] for r in rows], [5, 50, 95]).tolist(), sc_p5_p50_p95=np.percentile([r["sc"] for r in rows], [5, 50, 95]).tolist(),
                      rank_regression=s, r2=r2)
        print(t, {k: v for k, v in out[t].items() if k != "rank_regression"}, list(s.items())[:8])
    (output_dir / "global_sensitivity.json").write_text(json.dumps(dict(ranges=PAR, results=out, rows=R, secs=time.time() - t0), indent=1, default=float)); print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run global_sensitivity --output-dir /absolute/new-run")
