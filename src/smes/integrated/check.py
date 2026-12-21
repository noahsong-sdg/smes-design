"""Cross-check the integrated model against the existing point designs and simulation anchors."""


def main(argv=None):
    import json
    import math
    from dataclasses import asdict, replace
    from pathlib import Path
    import argparse
    from smes.paths import PROJECT_ROOT, writable_file

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        output = writable_file(args.output)
    except ValueError as error:
        parser.error(str(error))

    from smes.integrated import model as M
    from smes.integrated.parameters import DEFAULTS
    settings = replace(DEFAULTS, STRESS_MARGIN=1.0)

    def evaluate(*args):
        return M.evaluate(*args, settings=settings)

    rows = []


    def cmp(name, got, ref, tol, src):
        err = (got - ref) / ref
        rows.append({"check": name, "model": round(got, 4), "reference": ref, "err_pct": round(100 * err, 1),
                     "tol_pct": 100 * tol, "pass": math.isfinite(got) and abs(err) <= tol, "source": src})


    # power design (power_design.py / B3): 20 kA, 18 coils, R/a 3, flat 20 x 400 mm pack, 40 filaments
    # B3 pack 20 x 400 mm at J 158 A/mm^2 -> 125 mm^2 per turn: tapes + 3.2 mm^2 Cu, the rest co-wound filler
    pw = evaluate(dict(I_kA=20, B_nom_T=2.4, k=3, n=18, aspect=20, t_case_mm=20, n_fil=40, A_cu_mm2=0.0, A_fill_mm2=90.0), "ai_smoothing")
    cmp("power: pack area (mm2)", pw["pack_mm"][0] * pw["pack_mm"][1], 8000, 0.10, "B3 flat pack")
    cmp("energy: J_eng (A/mm2)", evaluate(dict(I_kA=2, B_nom_T=6.4028, k=3, n=18, aspect=2.0, A_fill_mm2=5.0), {**M.APPS["energy_10MJ"], "E_usable_MJ": 7.5})["J_eng_A_mm2"], 250, 0.10, "sizing.py")
    cmp("power: a (m)", pw["a_m"], 0.9503, 0.02, "power_design.py")
    cmp("power: turns", pw["N"], 1141, 0.02, "power_design.py")
    cmp("power: L (H)", pw["L_H"], 0.2667, 0.03, "power_design.py")
    cmp("power: B_peak (T)", pw["B_peak_T"], 3.25, 0.05, "Code_Aster B3 / magpylib peak_check")
    cmp("power: B_perp (T)", pw["B_perp_T"], 2.81, 0.06, "Code_Aster B3")
    cmp("power: tapes per turn", pw["tapes_per_turn"], 21, 0.10, "V16 (Ic at 2.81 T)")
    cmp("power: case sigma p99 (MPa)", pw["case_sigma_MPa"], 175, 0.10, "Code_Aster B3 (anchor)")
    cmp("power: structure (t)", pw["struct_t"], 31.2, 0.15, "V17")
    cmp("power: weld SF at 1e8", pw["weld_sf"], 0.33, 0.25, "Code_Aster B3 FAT90 p99")
    # thermal_network static 20 K terms (rad+struts+leads+joints) = 73.1 W; its 388 W AC term is the sine-duty Brandt at B_peak,
    # while the model uses B_perp and the measured-trace duty (x0.012), so only the static part is comparable
    cmp("power: Q20 static (W)", pw["Q20_W"] - pw["ac_loss_W"], 73.1, 0.15, "thermal_network.py mode, static terms")
    cmp("power: TCO ($M)", pw["tco_musd"], 32.9, 0.15, "power_design.py after V16/V17")
    # energy design (sizing.py / params.json / B2): 10 MJ total, 2 kA, 8 T target
    # B2 pack at J_eng 250 A/mm^2 -> 8 mm^2 per turn
    en = evaluate(dict(I_kA=2, B_nom_T=6.4028, k=3, n=18, aspect=2.0, t_case_mm=20, n_fil=1, A_fill_mm2=5.0),
                    {**M.APPS["energy_10MJ"], "E_usable_MJ": 7.5})
    cmp("energy: L (H)", en["L_H"], 5.0, 0.03, "sizing.py")
    # calibration.json (1.249 x B_nom = 8.0 T) used 4 filaments/side and under-resolves the pack edge; a direct
    # NF 18/36 Richardson run at this geometry gives 1.338 x B_nom = 8.57 T. The energy design really peaks ~8.6 T.
    cmp("energy: B_peak (T)", en["B_peak_T"], 8.567, 0.05, "direct magpylib NF18/36 Richardson (supersedes calibration.json)")
    # Published catalog snapshots preserve the design vector used by each FE run.
    HERE = Path(__file__).parent
    nv = evaluate(json.loads((PROJECT_ROOT / "data" / "catalog" / "phaseB4_navy" / "x.json").read_text()), "navy_pulse")
    cmp("navy B4: case sigma p99 (MPa)", nv["case_sigma_MPa"], 139.5, 0.10, "Code_Aster B4 (anchor)")
    ob_x = {**json.loads((PROJECT_ROOT / "data" / "catalog" / "phaseB5_orbital" / "x.json").read_text()), "n": 24}
    ob = evaluate(ob_x, "orbital_dc")
    cmp("orbital B5: case sigma p99 (MPa)", ob["case_sigma_MPa"], 74.3, 0.10, "Code_Aster B5 (anchor)")
    b6 = json.loads((PROJECT_ROOT / "data" / "catalog" / "phaseB6_deeppack" / "design.json").read_text())["x"]
    cmp("deep-pack B6: case sigma p99 (MPa)", evaluate(b6, "orbital_dc")["case_sigma_MPa"], 132.6, 0.10, "Code_Aster B6 (anchor)")
    cmp("energy: case sigma p99 (MPa)", en["case_sigma_MPa"], 180, 0.15, "Code_Aster B2 (anchor)")

    out = {"stress_fit": {"form": "C p (a/t)^beta (pr/pa)^gamma", "C": M.STRESS_C, "beta": M.STRESS_BETA, "gamma": M.STRESS_GAMMA, "design_margin": DEFAULTS.STRESS_MARGIN, "applied_margin": settings.STRESS_MARGIN}, "settings": asdict(settings), "checks": rows,
           "power_point": {k: v for k, v in pw.items() if k != "x"}, "energy_point": {k: v for k, v in en.items() if k != "x"}}
    output.write_text(json.dumps(out, indent=1, default=float))
    for r in rows:
        print(f"{'PASS' if r['pass'] else 'FAIL'}  {r['check']:32s} model {r['model']:>10}  ref {r['reference']:>8}  {r['err_pct']:+6.1f} %")
    print("stress fit C=%.3g beta=%.3f gamma=%.3f" % (M.STRESS_C, M.STRESS_BETA, M.STRESS_GAMMA))

    return 0 if all(row["pass"] for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
