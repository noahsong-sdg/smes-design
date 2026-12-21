"""Prediction interval for the installed cost of one solenoid magnet from 34 built magnets (data.csv).
Two fits of ln C = a + b ln E: least squares (published method) and Theil-Sen (robust). Intervals: Student-t for one new
magnet, and leave-one-out errors (no distribution assumption).   python fit.py -> fit.json
"""
import json, math
from pathlib import Path
import numpy as np
from scipy import stats
from smes.paths import PROJECT_ROOT
HERE = PROJECT_ROOT / "studies/magnet/inputs"
D = np.genfromtxt(HERE / "data.csv", delimiter=",", comments="#", skip_header=0)[1:]
CPI = 1.56                         # 2007 -> 2026 USD, US CPI-U 207 -> approximately 323. ASSUMED
E, C = D.T; x, y = np.log(E), np.log(C); n = len(x)


def fit(m, yy=None):
    return np.polyfit(x[m], (y if yy is None else yy)[m], 1)


def predict(E0, lev=0.9):
    """(low, median, high) in million 2026 USD for one new magnet of E0 MJ."""
    b, a = np.polyfit(x, y, 1); r = y - a - b * x; s = math.sqrt((r**2).sum() / (n - 2)); x0 = math.log(E0)
    se = s * math.sqrt(1 + 1 / n + (x0 - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum()); t = stats.t.ppf(.5 + lev / 2, n - 2)
    return [CPI * math.exp(a + b * x0 + k * t * se) for k in (-1, 0, 1)]


def main():
    b, a = np.polyfit(x, y, 1); r = y - a - b * x; s = math.sqrt((r**2).sum() / (n - 2))
    loo = np.array([y[i] - np.polyval(fit(np.arange(n) != i), x[i]) for i in range(n)])
    ts = stats.theilslopes(y, x); core = (E >= 10) & (E <= 130)
    out = dict(n=n, ols=dict(C0=math.exp(a), p=b, sd_ln=s, r=float(np.corrcoef(x, y)[0, 1])), published_eq3=dict(C0=0.95, p=0.67),
               published_eq1_all=dict(C0=0.92, p=0.60), theil_sen=dict(C0=math.exp(ts[1]), p=ts[0]),
               loo_ratio_p5_p50_p95=np.exp(np.percentile(loo, [5, 50, 95])).tolist(),
               cover90_loo=float(np.mean([abs(l) < 1.69 * s for l in loo])), CPI=CPI, predict_M2026={})
    for E0 in (20, 40, 94, 100, 144):
        out["predict_M2026"][E0] = dict(p90=predict(E0), p50=predict(E0, .5), robust_median=CPI * math.exp(np.polyval((ts[0], ts[1]), math.log(E0))))
    out["sample_10_130MJ"] = dict(n=int(core.sum()), cost_per_E067_p10_p50_p90=(CPI * np.percentile(C[core] / E[core] ** 0.67, [10, 50, 90])).tolist(),
                                  below_1_5M_2026=int((C[core] * CPI < 1.5).sum()))
    (output / "fit.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    import argparse
    from smes.paths import writable_directory
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    output = writable_directory(parser.parse_args().output_dir)
    output.mkdir(parents=True, exist_ok=True)
    main()
