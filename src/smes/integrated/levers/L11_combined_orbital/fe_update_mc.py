"""Monte Carlo for the fe_update designs on the SAME 400 draws as results.json (mc_rows hold each draw's space constants and
supercap lifetime mass), each design re-evaluated under its own case rules.  -> fe_update_mc.json"""
from dataclasses import replace
from smes.integrated.parameters import DEFAULTS
from smes.integrated.levers.paths import evidence_dir, output_path
import json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = evidence_dir("L11_combined_orbital")
ROWS = json.loads((HERE / "results.json").read_text())["mc_rows"]
DES = json.loads((HERE / "fe_update.json").read_text())


def job(name):
    c = DES[name]["case"]
    from smes.integrated.levers.L11_combined_orbital import combined as K; from smes.integrated.levers.L11_combined_orbital import fe_update as FU
    settings = replace(DEFAULTS, STRESS_MARGIN=c.get("margin", 1.15), IC_DERATE=DEFAULTS.IC_DERATE*c.get("ic", 1.0))
    kf = c.get("kf", K.WF.KF)
    joint = None
    if "slip" in c:
        joint = FU.slip_joint(K.WF, K.M, c["slip"])
    x = DES[name]["x"]; ratio = []
    for row in ROWS:
        settings = replace(settings, **{cst: row[cst] for cst in K.CONST})
        ratio.append(row["sc_t"] / K.smes_mass("ring_rt", x, settings=settings, kf=kf, joint=joint)[0])
    ratio = np.array(ratio)
    return name, {"p10": float(np.percentile(ratio, 10)), "p50": float(np.median(ratio)),
                  "p90": float(np.percentile(ratio, 90))}


if __name__ == "__main__":
    with Pool(4, maxtasksperchild=1) as p:
        res = dict(p.map(job, [k for k in DES if DES[k].get("mass_t")]))
    for k, v in res.items():
        print(f"{k:48s} ratio p10/50/90 {v['p10']:.2f} / {v['p50']:.2f} / {v['p90']:.2f}")
    (output_path(Path(HERE / "fe_update_mc.json").name)).write_text(json.dumps(res, indent=1))
