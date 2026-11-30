"""Monte Carlo for the fe_update designs on the SAME 400 draws as results.json (mc_rows hold each draw's space constants and
supercap lifetime mass), each design re-evaluated under its own case rules.  -> fe_update_mc.json"""
import json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
ROWS = json.loads((HERE / "results.json").read_text())["mc_rows"]
DES = json.loads((HERE / "fe_update.json").read_text())


def job(name):
    c = DES[name]["case"]
    os.environ["SMES_STRESS_MARGIN"] = str(c.get("margin", 1.15))
    sys.path.insert(0, str(HERE))
    import combined as K, fe_update as FU
    K.M.IC_DERATE *= c.get("ic", 1.0)
    kf = c.get("kf", K.WF.KF); orig = K.WF.base_sf
    K.WF.base_sf = lambda s_, s, N, cryo, kf_=kf: orig(s_, s, N, cryo, kf=kf_)
    if "slip" in c:
        K.WF.joint_mass = FU.slip_joint(K.WF, K.M, c["slip"])
    x = DES[name]["x"]; ratio = []
    for row in ROWS:
        for cst in K.CONST: setattr(K.M, cst, row[cst])
        ratio.append(row["sc_t"] / K.smes_mass("ring_rt", x)[0])
    ratio = np.array(ratio)
    return name, {"P_win": float((ratio > 1).mean()), "p10": float(np.percentile(ratio, 10)), "p50": float(np.median(ratio)),
                  "p90": float(np.percentile(ratio, 90))}


if __name__ == "__main__":
    with Pool(4, maxtasksperchild=1) as p:
        res = dict(p.map(job, [k for k in DES if DES[k].get("mass_t")]))
    for k, v in res.items():
        print(f"{k:48s} P(win) {v['P_win']:.0%}  ratio p10/50/90 {v['p10']:.2f} / {v['p50']:.2f} / {v['p90']:.2f}")
    (HERE / "fe_update_mc.json").write_text(json.dumps(res, indent=1))
