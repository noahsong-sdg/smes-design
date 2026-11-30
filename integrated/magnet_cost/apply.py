"""Break-even magnet cost (magnet + cryostat, installed) of each lowest-cost NbTi design against the supercapacitor, compared with the
interval of 34 built magnets.  python apply.py -> apply.json     Break-even: bottom-up cost + TCO difference / (1 + 20 years x 2 % O&M)."""
import json, math, sys
from pathlib import Path
import numpy as np
import fit
from scipy import stats
I = fit.HERE.parent
C = json.loads((I / "architectures/compete.json").read_text()); A = json.loads((I / "economics/ai_smoothing.json").read_text())
S = json.loads((I / "economics/sensitivity.json").read_text())
sc = {("central", b): {k: v["tco_musd"] for k, v in A["bases"][b]["supercap"].items()} for b in A["bases"]}
sc[("central", "split")] = {k: v["tco_musd"] for k, v in next(d for d in A["duties"] if d["floor"] == 0 and d["rack"])["supercap"].items()}
sys.path.insert(0, str(I / "economics")); sys.path.insert(0, str(I))
import ai_smoothing as AS, model as M
dk = AS.make_duty(rack=True, fc=0.05)
for b in ("split", "whole", "dcbus"):
    M.PCS_BASIS = b; sc[("compliant", b)] = {"k1.5@12000": AS.supercap(dk, 12000.0, "k1.5")["tco_musd"]}
M.PCS_BASIS = "split"
co = next(c for c in S["controller"] if c["fc_hz"] == 0.05 and round(c["ramp_MW_s"]) == 10)
assert abs(sc[("compliant", "split")]["k1.5@12000"] - co["supercap_k1_5"]) < 1e-6         # same duty as the sensitivity run
n, lx, ly = fit.n, fit.x, fit.y; out = []
b, a = np.polyfit(lx, ly, 1); s = math.sqrt(((ly - a - b * lx) ** 2).sum() / (n - 2))
for (tag, basis), d in sc.items():
    for cond in ("NbTi_4K", "REBCO20"):
        rows = [r for r in C["rows"] if r["kind"] == "B" and r["cond"] == cond and r["duty"] == tag and r["basis"] == basis and r["feasible"] and r["feasible_fine"]]
        if not rows: continue
        r = min(rows, key=lambda r: r["tco_musd"]); E = r["info"]["E_MJ"]; bu = r["empirical"]["bottom_up_musd"]
        be = bu + (d["k1.5@12000"] - r["tco_musd"]) / 1.4; lo, md, hi = fit.predict(E)
        x0 = math.log(E); se = s * math.sqrt(1 + 1 / n + (x0 - lx.mean()) ** 2 / ((lx - lx.mean()) ** 2).sum())
        out.append(dict(duty=tag, basis=basis, cond=cond, struct=r["struct"], E_MJ=E, s_min=r["s_min"], tco=r["tco_musd"], supercap=d["k1.5@12000"], bottom_up=bu, break_even=be,
                        built_p5=lo, built_median=md, built_p95=hi, median_over_break_even=md / be if be > 0 else None,
                        position_in_built=float(stats.t.cdf((math.log(be / fit.CPI) - a - b * x0) / se, n - 2)) if be > 0 else 0.0))
(fit.HERE / "apply.json").write_text(json.dumps(out, indent=1))
for o in out: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items()})
