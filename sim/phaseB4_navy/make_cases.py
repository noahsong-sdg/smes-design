import json, sys
from pathlib import Path
from geom3 import load_geometry
from paths import arguments
args = arguments()
globals().update(load_geometry(args.run_dir / "design.json"))
json.dump({"R": R, "a": a, "pr": pr, "pa": pa, "ct": ct, "r_bo": r_bo, "rho_k": rho_k, "NB": NB}, open(args.output_dir / "geom.json", "w"))
t = open(Path(__file__).with_name("template.comm")).read()
for tag, mu, msh in [("mu025", 0.25, "b3.msh"), ("mu0", 0.0, "b3.msh")]:
    open(args.output_dir / f"{tag}.comm", "w").write(t.replace("@MU@", str(mu)).replace("@TAG@", tag))
    open(args.output_dir / f"{tag}.export", "w").write(f"P time_limit 30000\nP memory_limit 6000\nP ncpus 4\nP mpi_nbcpu 1\nF comm /work/{tag}.comm D 1\nF msh /work/{msh} D 19\nF mess /work/{tag}.mess R 6\n")
