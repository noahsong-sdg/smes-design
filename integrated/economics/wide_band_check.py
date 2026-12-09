"""Numerical checks of wide_band.py: (fine) all saved designs on 2304 filaments, without optimisation, where the sweep reports 576;
(conv) more optimiser work and another seed, 100 random rows. The acceptance rule is in WIDE-BAND.md.

python wide_band_check.py --rows /path/to/wide_band.jsonl --run-dir /absolute/new-check-edition
python wide_band_check.py --rows /path/to/wide_band.jsonl --summarize-only /path/to/wide_band_check.jsonl
"""
import argparse, hashlib, json, os, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from scipy.optimize import differential_evolution
import wide_band as W

HERE = Path(__file__).parent
HISTORICAL_CHECKS_SHA256 = "ff60b92b124258edb18a4958f9d81d940ac3ae51b7f7df701f80aa8de857996e"
BASE_OPT = W.optimise; BASE_DE = W.differential_evolution; BASE_EVAL = W.A.evaluate_solenoid


def de(f, b, **kw):
    return BASE_DE(f, b, **{**kw, "seed": 2, "maxiter": 200, "popsize": 10})


def job(a):
    mode, r = a; p = r["p"]
    if mode == "fine":
        names = [n for n, _, _ in W.bounds(p["mw"])]; todo = iter(("bu", "built"))
        def fixed(f, b, **kw):
            x = r[next(todo)]["x"]; return type("R", (), dict(x=np.array([x[n] for n in names])))
        W.differential_evolution = fixed
        W.optimise = lambda q, d, price, m: BASE_OPT(q, d, price, m, 4 * W.A.NF)              # no second optimisation when a design fails
        W.A.evaluate_solenoid = lambda x, d, c, s, nf=None: BASE_EVAL(x, d, c, s, nf=16 * W.A.NF)
    else:
        W.differential_evolution = de
    try:
        n = W.one((r["k"], p))
    finally:
        W.differential_evolution = BASE_DE; W.optimise = BASE_OPT; W.A.evaluate_solenoid = BASE_EVAL
    n["mode"] = mode
    return n


def declared_jobs(rows):
    byk = {row["k"]: row for row in rows}
    pick = np.random.default_rng(5).choice(sorted(byk), min(100, len(byk)), replace=False)
    return [("fine", row) for row in rows] + [("conv", byk[int(k)]) for k in pick]


def validate_checks(rows, base, jobs, edition=None):
    expected = {(mode, row["k"]): row for mode, row in jobs}; seen = set()
    for row in rows:
        key = (row["mode"], row["k"])
        if key not in expected or key in seen or row["p"] != expected[key]["p"]:
            raise ValueError("Check row does not identify its exact base sample")
        if row.get("code") != expected[key].get("code"):
            raise ValueError("Check producer differs from its base sweep")
        if edition is not None and row.get("edition") != edition:
            raise ValueError("Check row belongs to another base-result edition")
        seen.add(key)
    return seen


def report(base, checks):
    W.validate_rows(base, W.samples(len(base)))
    byk = {row["k"]: row for row in base}; jobs = declared_jobs(base)
    if validate_checks(checks, base, jobs) != {(mode, row["k"]) for mode, row in jobs}:
        raise ValueError("A complete check report requires every declared check")
    N = checks; o = {}
    win = dict(bottom_up=lambda r: r["bu"]["viol"] < .01 and r["bu"]["tco"] < r["sc"], built_p5=lambda r: r["built"]["viol"] < .01 and r["built_q5_tco"] < r["sc"],
               built_median=lambda r: r["built"]["viol"] < .01 and r["built"]["tco"] < r["sc"])
    for mode in ("fine", "conv"):
        S = [(byk[n["k"]], n) for n in N if n["mode"] == mode]; o[mode] = dict(n=len(S))
        for nm, w in win.items():
            o[mode][nm] = dict(old=float(np.mean([w(a) for a, _ in S])), new=float(np.mean([w(b) for _, b in S])), changed=float(np.mean([w(a) != w(b) for a, b in S])))
        for k in ("bu", "built"):
            q = [b[k]["tco"] / a[k]["tco"] for a, b in S]; o[mode][k] = dict(cost_ratio_p5_p50_p95=np.percentile(q, [5, 50, 95]).tolist(), infeasible=float(np.mean([b[k]["viol"] >= .01 for _, b in S])))
    return o


def main(rows_path, run_dir, *, checks_path=None):
    raw = Path(rows_path).read_bytes()
    base = [json.loads(line) for line in raw.decode().splitlines()]
    W.retained_rows(rows_path, len(base), raw=raw)
    W.validate_rows(base, W.samples(len(base)))
    jobs = declared_jobs(base)
    if checks_path is not None:
        # No worker, duty cache or optimisation is needed to report saved pairs.
        checked_raw = Path(checks_path).read_bytes()
        checks = [json.loads(line) for line in checked_raw.decode().splitlines()]
        manifest = Path(checks_path).parent / "wide_band_check-edition.json"
        if manifest.exists() or any("edition" in row for row in checks):
            spec = json.loads(manifest.read_text())
            if spec.get("schema") != "wide-band-check-edition-v1" or spec.get("base_rows_sha256") != hashlib.sha256(raw).hexdigest():
                raise ValueError("Retained checks bind a different exact base-results file")
            validate_checks(checks, base, jobs, hashlib.sha256(W.canonical(spec)).hexdigest())
        elif (hashlib.sha256(raw).hexdigest() != W.HISTORICAL_ROWS_SHA256 or
              hashlib.sha256(checked_raw).hexdigest() != HISTORICAL_CHECKS_SHA256):
            raise ValueError("Unbound historical reports require the exact retained base/check pair")
        result = report(base, checks)
        print(json.dumps(result, indent=1))
        return result
    if W.producer_identity() != W.PRODUCER:
        raise ValueError("Producer inputs changed after import; start a new process and edition")
    W.validate_rows(base, W.samples(len(base)), W.CODE)
    producer = hashlib.sha256(W.PRODUCER.encode() + Path(__file__).read_bytes()).hexdigest()
    spec = dict(schema="wide-band-check-edition-v1", producer_sha256=producer,
                base_rows_sha256=hashlib.sha256(raw).hexdigest())
    with W.edition_directory(run_dir, "wide_band_check", spec) as (directory, edition):
        f = directory / "wide_band_check.jsonl"
        checks = W.read_rows(f) if f.exists() else []
        seen = validate_checks(checks, base, jobs, edition)
        todo = [job for job in jobs if (job[0], job[1]["k"]) not in seen]
        if todo:
            nw = int(os.environ.get("SMES_WORKERS", 4))
            with Pool(nw) as pool:
                duties = W.build_duties(pool, directory)
            with Pool(nw, W.init, (duties,)) as pool, f.open("a") as stream:
                for count, row in enumerate(pool.imap_unordered(job, todo)):
                    row["edition"] = edition
                    stream.write(json.dumps(row, default=float) + "\n"); stream.flush()
                    if count % 50 == 0:
                        print(count, "/", len(todo), flush=True)
        result = report(base, W.read_rows(f))
        (directory / "wide_band_check.json").write_text(json.dumps(result, indent=1))
        print(json.dumps(result, indent=1))
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, required=True, help="exact base sweep JSONL")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run-dir", type=Path, help="fresh explicit writable check edition")
    mode.add_argument("--summarize-only", type=Path, metavar="CHECKS_JSONL", help="read retained pairs; print report without writes or computation")
    args = parser.parse_args()
    main(args.rows, args.run_dir, checks_path=args.summarize_only)
