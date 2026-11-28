"""Bigger-budget DE at fixed high B_nom, seeded from the best 12 T sweep point, to confirm the sweep's infeasibility."""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import highfield as H

HERE = Path(__file__).parent
SEED = json.loads((HERE / "results_sweep.json").read_text())["runs"]["kim|fit|12.05|8|fixB12"]["x"]


def go(task):
    H.X0 = SEED; H.MAXITER, H.POPSIZE = 150, 15
    return H.run(task)


if __name__ == "__main__":
    tasks = [("kim", "fit", 14.05, 8.0, 14.0), ("kim", "fit", 16.05, 8.0, 16.0),
             ("mirai", "membrane", 10.05, 8.0, 10.0), ("mirai", "membrane", 12.05, 8.0, 12.0)]
    with Pool(4) as p:
        res = dict(p.map(go, tasks))
    for k, v in res.items():
        bad = {a: round(b, 3) for a, b in v["constraints"].items() if b < 0}
        print(f"{k:30s} feas {v['feasible']} Bpk {v['B_peak_T']:.2f} m {v['mass_t']:.2f} t V {v['volume_m3']:.2f} "
              f"{v['kJ_L_usable']:.2f} kJ/L {v['kJ_kg_usable']:.2f} kJ/kg viol {bad}", flush=True)
    (HERE / "results_confirm.json").write_text(json.dumps(res, indent=1, default=float))
