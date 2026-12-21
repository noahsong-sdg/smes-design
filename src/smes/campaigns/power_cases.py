"""Code_Aster cases using the selected geometry and shared B3–B6 template."""
import json


def generate_cases(args, geometry, template):
    R = geometry["R"]
    a = geometry["a"]
    pr = geometry["pr"]
    pa = geometry["pa"]
    ct = geometry["ct"]
    r_bo = geometry["r_bo"]
    rho_k = geometry["rho_k"]
    NB = geometry["NB"]
    (args.output_dir / "geom.json").write_text(json.dumps({"R": R, "a": a, "pr": pr, "pa": pa, "ct": ct, "r_bo": r_bo, "rho_k": rho_k, "NB": NB}))
    t = template.read_text()
    for tag, mu, msh in [("mu025", 0.25, "b3.msh"), ("mu0", 0.0, "b3.msh")]:
        (args.output_dir / f"{tag}.comm").write_text(t.replace("@MU@", str(mu)).replace("@TAG@", tag))
        (args.output_dir / f"{tag}.export").write_text(f"P time_limit 30000\nP memory_limit 6000\nP ncpus 4\nP mpi_nbcpu 1\nF comm /work/{tag}.comm D 1\nF msh /work/{msh} D 19\nF mess /work/{tag}.mess R 6\n")
