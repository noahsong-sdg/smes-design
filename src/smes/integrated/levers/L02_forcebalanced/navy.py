"""navy_pulse system mass for TF-shell / FBC / VLC at matched stored energy and conductor peak field.

Reads fbc_results.json (from fbc.py). Re-scales the baseline (integrated/model.py, navy_pulse/cowound) parts:
  structure  : Q * rho * E / sigma            (sigma = 500 MPa static, or the 88 MPa weld-fatigue peak that binds baseline)
               and, independently, baseline_struct * Q_x / Q_TF  (same calibration as the Code_Aster-fitted baseline)
  winding    : baseline_wind * Am_x / Am_TF   (ampere-metres of conductor at matched B_peak; same Ic assumed, ASSUMED)
  cryostat   : baseline_cryostat * area_x / area_TF
  cryo, PCS  : unchanged (ASSUMED: AC loss and static load are second order here)
"""
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
from pathlib import Path

HERE = evidence_dir("L02_forcebalanced")
def main():
    global A_nav, D, E, E_use, RHO, b, c, k, lab, ms, name, other, out, parts, q_base, res, rows, rule, sig, tf, v
    D = json.load(open(HERE / "fbc_results.json"))
    b = D["baseline"]; E = b["E_MJ"] * 1e6; parts = b["parts_kg"]; RHO = 7900.0
    E_use = 10e6
    A_nav = 4.0
    rows = {c["name"]: c for c in D["cases"] if c["A"] == A_nav}
    tf = rows["TF"]
    q_base = parts["struct"] * b["sigma_weld_MPa"] * 1e6 / (RHO * E)
    print(f"baseline: {b['mass_kg']:.0f} kg, struct {parts['struct']:.0f} kg -> implied Q at weld sigma "
          f"{b['sigma_weld_MPa']:.0f} MPa = {q_base:.2f};  usable {E_use/b['mass_kg']/1e3:.2f} kJ/kg")
    res = {"baseline": dict(mass_kg=b["mass_kg"], kJkg=E_use / b["mass_kg"] / 1e3, Q_implied=q_base)}
    for name in ("TF", "FBC", "VLC"):
        c = rows[name]
        other = (parts["wind"] * c["navy_Am"] / tf["navy_Am"] + parts["cryostat"] * c["navy_area"] / tf["navy_area"]
                 + parts["cryo"] + parts["pcs"])
        out = {}
        for rule in ("Q_tresca", "Q_flat"):
            for lab, sig in (("static500", 500e6), ("weld", b["sigma_weld_MPa"] * 1e6)):
                ms = c[rule] * RHO * E / sig
                out[f"{rule}_{lab}"] = dict(struct=ms, total=ms + other, kJkg=E_use / (ms + other) / 1e3,
                                            struct_kJkg=E / ms / 1e3)
            ms = parts["struct"] * c[rule] / tf[rule]
            out[f"{rule}_ratio"] = dict(struct=ms, total=ms + other, kJkg=E_use / (ms + other) / 1e3, struct_kJkg=E / ms / 1e3)
        out.update(other=other, Am_ratio=c["navy_Am"] / tf["navy_Am"], area_ratio=c["navy_area"] / tf["navy_area"],
                   a=c["navy_a"], R=c["navy_R"], dipole=c["navy_dipole"],
                   B_axis_10m_mT=1e3 * 4e-7 * math.pi * c["navy_dipole"] / (2 * math.pi * 10**3))
        res[name] = out
        print(f"\n{name}: N={c['N']} a={c['navy_a']:.3f} m R={c['navy_R']:.2f} m  conductor x{out['Am_ratio']:.2f}  "
              f"area x{out['area_ratio']:.2f}  non-struct {other:.0f} kg  dipole {c['navy_dipole']:.2e} A m^2 "
              f"(B on axis at 10 m {out['B_axis_10m_mT']:.2f} mT)")
        for k, v in out.items():
            if isinstance(v, dict):
                print(f"   {k:18s} struct {v['struct']:6.0f} kg ({v['struct_kJkg']:5.1f} kJ/kg struct)  total {v['total']:6.0f} kg"
                      f"  usable {v['kJkg']:.2f} kJ/kg")
    json.dump(res, open(output_path(Path(HERE / "navy_results.json").name), "w"), indent=1)


if __name__ == "__main__":
    main()
