"""Extend field_surrogate.npz to deeper packs (pr/a 0.3, 0.4) without recomputing the existing grid.
Same method as field_surrogate.py: magpylib, Richardson from 18 and 36 filaments per side.
  python -m smes.integrated.field_surrogate_extend --input /selected/field_surrogate.npz --output-dir /absolute/new/table
"""
import itertools
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from smes.integrated import field_surrogate as FS

HERE = Path(__file__).parent
NEW_PR = (0.3, 0.4)


def one(args):
    n, k, pr, pa = args
    lo, hi = np.array(FS.ratios(n, k, pr, pa, NF=18)), np.array(FS.ratios(n, k, pr, pa, NF=36))
    return args, 2 * hi - lo


def main(argv=None):
    import argparse
    from smes.paths import writable_directory
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--input', type=Path, required=True)
    args = parser.parse_args(argv)
    output = writable_directory(args.output_dir)
    if output.exists():
        parser.error('Select a fresh field-table output directory')
    source = args.input.resolve(strict=True)
    if not source.is_file():
        parser.error('Selected field table must be a regular file')
    S = dict(np.load(source))
    if S["PR"].max() >= max(NEW_PR):
        raise SystemExit("already extended")
    output.mkdir(parents=True, exist_ok=False)
    jobs = list(itertools.product(S["NS"].tolist(), S["KS"].tolist(), NEW_PR, S["PA"].tolist()))
    with Pool(5) as p:
        res = dict(p.imap_unordered(one, jobs))
    PR = tuple(S["PR"].tolist()) + NEW_PR
    R = np.zeros((len(S["NS"]), len(S["KS"]), len(PR), len(S["PA"]), 3)); R[:, :, :len(S["PR"])] = S["R"]
    for (n, k, pr, pa), v in res.items():
        R[S["NS"].tolist().index(n), S["KS"].tolist().index(k), PR.index(pr), S["PA"].tolist().index(pa)] = v
    np.savez(output / "field_surrogate.npz", NS=S["NS"], KS=S["KS"], PR=np.array(PR), PA=S["PA"], R=R)
    print("done", len(res), "points; PR", PR)


if __name__ == "__main__":
    main()
