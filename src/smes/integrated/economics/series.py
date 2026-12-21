"""Series production: how many identical magnets must be built before the learning curve brings magnet cost to break-even?

First-unit cost = built-magnet fit (magnet_cost/fit.json, Green & Strauss 2007, x CPI) at the central REBCO design's stored
energy, as the median or the 5 % quantile. Bought tape does not learn; everything else (winding, copper, structure, cryostat)
starts at fit - tape and follows a Wright curve, unit N = first x N^log2(pr), down to its bottom-up floor (magnet factor 1).
Targets are break-even magnet factors (tape not scaled) from the current logs. All $ include contingency x BOP (MULT).
  python series.py -> series.json
"""

from smes.paths import PROJECT_ROOT
import json, math, sys, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
HERE = PROJECT_ROOT / "studies/economics/evidence"
from smes.integrated.economics import global_sensitivity as G; from smes.integrated.economics import crossover as X; from smes.integrated.architectures import archs as A; from smes.integrated.economics import ai_smoothing as AS   # noqa: E402

F = json.loads((PROJECT_ROOT / "studies/magnet/evidence/fit.json").read_text())
Z05 = -1.645
PR = [0.80, 0.85, 0.90]
TARGET = {                                  # break-even magnet factor, from horizon_*.log and favorable_*.log
    "central $18k k1 (20 yr)": 2.35,
    "no rack caps $18k k1 (40 yr)": 2.67,
    "3 s lockstep k1.5 $12k (20 yr)": 1.63,
    "1 s lockstep k1.5 $12k (20 yr)": 2.74,
    "1 s lockstep k1.5 $12k (40 yr)": 3.19,
}

from smes.integrated.parameters import DEFAULTS
from functools import partial


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    o = G.one((0, {**X.CEN, "magnet_factor": 1.0}, "central", 80), return_evaluation=True, settings=settings)
    c = o["cost_musd"]
    E_MJ = float(o["E_MJ"])
    settings = G.parameters(X.CEN, base=settings)
    TAPE = settings.MULT * c["conductor"]
    REST = settings.MULT * sum(c[k] for k in ("winding", "copper", "structure", "cryostat"))

    med = F["ols"]["C0"] * E_MJ ** F["ols"]["p"] * F["CPI"]
    q05 = med * math.exp(Z05 * F["ols"]["sd_ln"])
    FIRST = {"median": med, "p05": q05}


    def units_needed(first, target_mf, pr):
        learn0 = first - TAPE
        if learn0 <= target_mf * REST:
            return 1
        if target_mf < 1:
            return None                          # below the bottom-up floor: never
        return math.ceil((target_mf * REST / learn0) ** (1 / math.log2(pr)))


    out = dict(E_MJ=E_MJ, tape_musd=TAPE, rest_musd=REST, first_unit_musd=FIRST,
               first_unit_total_ratio={k: v / (TAPE + REST) for k, v in FIRST.items()},
               first_unit_mf={k: (v - TAPE) / REST for k, v in FIRST.items()}, targets=TARGET, table={})
    print(f"E {E_MJ:.0f} MJ; bottom-up magnet ${TAPE + REST:.2f}M (tape {TAPE:.2f}, rest {REST:.2f})")
    for k, v in FIRST.items():
        print(f"first unit {k}: ${v:.1f}M = {v / (TAPE + REST):.1f}x total bottom-up = mf {(v - TAPE) / REST:.1f}")
    for s, f1 in FIRST.items():
        for t, ft in TARGET.items():
            row = {f"pr{pr}": units_needed(f1, ft, pr) for pr in PR}
            out["table"][f"{s}|{t}"] = row
            print(f"{s:7s} -> {t:32s} (mf {ft:4.2f}, magnet ${TAPE + ft * REST:4.1f}M)", row)
    (output_dir / "series.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    raise SystemExit("Use smes study run series --output-dir /absolute/new-run")
