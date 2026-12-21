"""Bigger-budget DE at fixed high B_nom, seeded from the best 12 T sweep point, to confirm the sweep's infeasibility."""
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import sys
from multiprocessing import Pool
from pathlib import Path

from smes.integrated.levers.L04_highfield import highfield as H

HERE = evidence_dir("L04_highfield")
SEED = json.loads((HERE / "results_sweep.json").read_text())["runs"]["kim|fit|12.05|8|fixB12"]["x"]


def go(task):
    return H.run(task, seed_design=SEED, maxiter=150, popsize=15)


if __name__ == "__main__":
    tasks = [("kim", "fit", 14.05, 8.0, 14.0), ("kim", "fit", 16.05, 8.0, 16.0),
             ("mirai", "membrane", 10.05, 8.0, 10.0), ("mirai", "membrane", 12.05, 8.0, 12.0)]
    with Pool(4) as p:
        res = dict(p.map(go, tasks))
    for k, v in res.items():
        bad = {a: round(b, 3) for a, b in v["constraints"].items() if b < 0}
        print(f"{k:30s} feas {v['feasible']} Bpk {v['B_peak_T']:.2f} m {v['mass_t']:.2f} t V {v['volume_m3']:.2f} "
              f"{v['kJ_L_usable']:.2f} kJ/L {v['kJ_kg_usable']:.2f} kJ/kg viol {bad}", flush=True)
    (output_path(Path(HERE / "results_confirm.json").name)).write_text(json.dumps(res, indent=1, default=float))
