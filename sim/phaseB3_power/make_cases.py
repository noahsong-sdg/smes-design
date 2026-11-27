import json, sys
from geom3 import *
json.dump({"R": R, "a": a, "pr": pr, "pa": pa, "ct": ct, "r_bo": r_bo, "rho_k": rho_k, "NB": NB}, open("geom.json", "w"))
t = open("template.comm").read()
for tag, mu, msh in [("mu025", 0.25, "b3.msh"), ("mu0", 0.0, "b3.msh")]:
    open(f"{tag}.comm", "w").write(t.replace("@MU@", str(mu)).replace("@TAG@", tag))
    open(f"{tag}.export", "w").write(f"P time_limit 30000\nP memory_limit 6000\nP ncpus 4\nP mpi_nbcpu 1\nF comm /work/{tag}.comm D 1\nF msh /work/{msh} D 19\nF mess /work/{tag}.mess R 6\n")
