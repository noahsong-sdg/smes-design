"""Break-even magnet cost (magnet + cryostat, installed) of each lowest-cost NbTi design against the supercapacitor, compared with the
interval of 34 built magnets.  python apply.py -> apply.json     Break-even: bottom-up cost + TCO difference / (1 + 20 years x 2 % O&M)."""


def main(inputs, output_dir, settings):
    import json, math, sys
    from pathlib import Path
    import numpy as np
    from smes.integrated.magnet_cost import fit
    from scipy import stats
    I = inputs
    C = json.loads((I / "architectures/evidence/compete.json").read_text()); A = json.loads((I / "economics/evidence/ai_smoothing.json").read_text())
    S = json.loads((I / "economics/evidence/sensitivity.json").read_text())
    sc = {("central", b): {k: v["tco_musd"] for k, v in A["bases"][b]["supercap"].items()} for b in A["bases"]}
    sc[("central", "split")] = {k: v["tco_musd"] for k, v in next(d for d in A["duties"] if d["floor"] == 0 and d["rack"])["supercap"].items()}
    from dataclasses import replace
    from smes.integrated.economics import ai_smoothing as AS; from smes.integrated import model as M
    dk = AS.make_duty(rack=True, fc=0.05, settings=settings)
    for b in ("split", "whole", "dcbus"):
        sc[("compliant", b)] = {"k1.5@12000": AS.supercap(dk, 12000.0, "k1.5", settings=replace(settings, PCS_BASIS=b))["tco_musd"]}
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
    (output_dir / "apply.json").write_text(json.dumps(out, indent=1))
    for o in out: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items()})


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    from smes.paths import writable_directory
    from smes.integrated.parameters import from_environment
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    output = writable_directory(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    main(args.inputs.resolve(strict=True), output, from_environment())
