"""Extend field_surrogate.npz to deeper packs (pr/a 0.3, 0.4) without recomputing the existing grid.
Same method as field_surrogate.py: magpylib, Richardson from 18 and 36 filaments per side.
  python integrated/field_surrogate_extend.py   (rewrites integrated/field_surrogate.npz; the old grid is kept as field_surrogate_pr02.npz)
"""
import itertools
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import field_surrogate as FS

HERE = Path(__file__).parent
NEW_PR = (0.3, 0.4)


def one(args):
    n, k, pr, pa = args
    lo, hi = np.array(FS.ratios(n, k, pr, pa, NF=18)), np.array(FS.ratios(n, k, pr, pa, NF=36))
    return args, 2 * hi - lo


if __name__ == "__main__":
    S = dict(np.load(HERE / "field_surrogate.npz"))
    if S["PR"].max() >= max(NEW_PR):
        raise SystemExit("already extended")
    np.savez(HERE / "field_surrogate_pr02.npz", **S)
    jobs = list(itertools.product(S["NS"].tolist(), S["KS"].tolist(), NEW_PR, S["PA"].tolist()))
    with Pool(5) as p:
        res = dict(p.imap_unordered(one, jobs))
    PR = tuple(S["PR"].tolist()) + NEW_PR
    R = np.zeros((len(S["NS"]), len(S["KS"]), len(PR), len(S["PA"]), 3)); R[:, :, :len(S["PR"])] = S["R"]
    for (n, k, pr, pa), v in res.items():
        R[S["NS"].tolist().index(n), S["KS"].tolist().index(k), PR.index(pr), S["PA"].tolist().index(pa)] = v
    np.savez(HERE / "field_surrogate.npz", NS=S["NS"], KS=S["KS"], PR=np.array(PR), PA=S["PA"], R=R)
    print("done", len(res), "points; PR", PR)
