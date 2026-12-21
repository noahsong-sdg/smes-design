from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    import json, sys
    from geom3 import load_geometry
    geometry = load_geometry(run_dir / "design.json")
    NB, R, a, ct, pa, pr, r_bo, rho_k = (geometry[k] for k in ('NB', 'R', 'a', 'ct', 'pa', 'pr', 'r_bo', 'rho_k'))
    json.dump({"R": R, "a": a, "pr": pr, "pa": pa, "ct": ct, "r_bo": r_bo, "rho_k": rho_k, "NB": NB}, open("geom.json", "w"))
    t = open(Path(__file__).with_name("template.comm")).read()
    for tag, tend, msh, tl in [("mu0", 2, "b7.msh", 80000)]:
        open(f"{tag}.comm", "w").write(t.replace("@TAG@", tag).replace("@TEND@", str(tend)))
        open(f"{tag}.export", "w").write(f"P time_limit {tl}\nP memory_limit 5000\nP ncpus 6\nP mpi_nbcpu 1\nF comm /work/{tag}.comm D 1\nF msh /work/{msh} D 19\nF mess /work/{tag}.mess R 6\n")


if __name__ == "__main__":
    main()
