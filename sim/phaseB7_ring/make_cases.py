import json, sys
from geom3 import *
json.dump({"R": R, "a": a, "pr": pr, "pa": pa, "ct": ct, "r_bo": r_bo, "rho_k": rho_k, "NB": NB}, open("geom.json", "w"))
t = open("template.comm").read()
for tag, tend, msh, tl in [("mu0", 2, "b7.msh", 80000)]:
    open(f"{tag}.comm", "w").write(t.replace("@TAG@", tag).replace("@TEND@", str(tend)))
    open(f"{tag}.export", "w").write(f"P time_limit {tl}\nP memory_limit 5000\nP ncpus 6\nP mpi_nbcpu 1\nF comm /work/{tag}.comm D 1\nF msh /work/{msh} D 19\nF mess /work/{tag}.mess R 6\n")
