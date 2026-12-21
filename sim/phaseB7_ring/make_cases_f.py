from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    """B7f friction cases. geom.json carries the bolt preload (clamp per bolt after cold loss)."""
    import json
    from geom3 import load_geometry
    geometry = load_geometry(run_dir / "design.json")
    D, DB, NB, R, a, ct, pa, pr, r_bo, rho_k = (geometry[k] for k in ('D', 'DB', 'NB', 'R', 'a', 'ct', 'pa', 'pr', 'r_bo', 'rho_k'))
    D = json.load(open("design.json")); FP = D["friction_prediction"]["clamp_per_bolt_kN"] * 1e3
    json.dump({"R": R, "a": a, "pr": pr, "pa": pa, "ct": ct, "r_bo": r_bo, "rho_k": rho_k, "NB": NB, "DB": DB, "FP": FP}, open("geom.json", "w"))
    t = open(Path(__file__).with_name("template_f.comm")).read()
    import sys
    TIE = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    for tag, msh, tl, ms, ml, tie in [("f_smoke", "b7f_c.msh", 30000, 0.3, 0.3, TIE), ("f_mu03", "b7f.msh", 150000, 0.3, 0.3, TIE),
                                      ("f_leg", "b7f.msh", 150000, 0.0, 0.3, 1)]:   # fallback: seam tied as in B7 (frictionless), friction on the wedged leg only
        open(f"{tag}.comm", "w").write(t.replace("@TAG@", tag).replace("@TEND@", "7").replace("@MU_SEAM@", str(ms)).replace("@MU_LEG@", str(ml)).replace("@TIE_SEAM@", str(tie)))
        open(f"{tag}.export", "w").write(f"P time_limit {tl}\nP memory_limit 5000\nP ncpus 6\nP mpi_nbcpu 1\nF comm /work/{tag}.comm D 1\nF msh /work/{msh} D 19\nF mess /work/{tag}.mess R 6\n")


if __name__ == "__main__":
    main()
