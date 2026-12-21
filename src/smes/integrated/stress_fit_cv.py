"""Stress-fit validation with the Code_Aster anchors (B2-B6).
Leave-one-out: fit on three, predict the fourth. Also full 4-anchor least squares and residuals, for several forms.
  python integrated/stress_fit_cv.py -> integrated/stress_fit_cv.json
"""


def main(argv=None):
    import itertools, json, math, sys
    from pathlib import Path
    from smes.paths import writable_file
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        output = writable_file(args.output)
    except ValueError as error:
        parser.error(str(error))
    import numpy as np
    from smes.integrated import model as M

    AN = dict(M.ANCHORS)
    AN.setdefault("B5", dict(a=0.441684, pr=0.086341, pa=0.145954, k=1.567022 / 0.441684, n=24, NI=3792 * 9661.13 / 24, t=0.059087, sigma=74.3))
    AN.setdefault("B6", dict(a=0.410864, pr=0.122844, pa=0.171982, k=1.633160 / 0.410864, n=18, NI=3204 * 12557.92 / 18, t=0.041086, sigma=132.6))
    rows = {}
    for name, an in AN.items():
        r = M.field_ratios(an["n"], an["k"], an["pr"] / an["a"], an["pa"] / an["a"])
        Bpk = r[0] * M.MU0 * an["n"] * an["NI"] / (2 * math.pi * (an["k"] * an["a"] - an["a"]))
        rows[name] = dict(p=Bpk**2 / (2 * M.MU0) / 1e6, at=an["a"] / an["t"], pa=an["pa"] / an["a"], pr=an["pr"] / an["a"], k=an["k"], sigma=an["sigma"], Bpk=Bpk)
    FORMS = {"C p (a/t)^b": ["at"], "C p (a/t)^b (pa/a)^g": ["at", "pa"], "C p (a/t)^b (pr/a)^g": ["at", "pr"],
             "C p (a/t)^b ((pa+pr)/a)^g": ["at", "pp"], "C p (a/t)^b (pr/pa)^g": ["at", "rr"], "C p (a/t)^b k^g": ["at", "k"],
             "C p (a/t)^b n^g": ["at", "n"], "C p (a/t)^b (pa/a)^g (pr/a)^d": ["at", "pa", "pr"], "C p (a/t)^b (pa/a)^g k^d": ["at", "pa", "k"]}
    for name, r in rows.items(): r["pp"] = r["pa"] + r["pr"]; r["rr"] = r["pr"] / r["pa"]; r["n"] = AN[name]["n"]
    X = lambda names, terms: np.array([[1.0] + [math.log(rows[n][t]) for t in terms] for n in names])
    y = lambda names: np.array([math.log(rows[n]["sigma"] / rows[n]["p"]) for n in names])
    out = {"anchors": rows, "forms": {}}
    for fname, terms in FORMS.items():
        names = list(rows); coef = np.linalg.lstsq(X(names, terms), y(names), rcond=None)[0]
        fit_err = {n: float(math.exp((X([n], terms) @ coef)[0] - y([n])[0]) - 1) for n in names}
        loo = {}
        for n in names:
            tr = [m for m in names if m != n]
            if len(tr) < len(terms) + 1: continue
            c = np.linalg.lstsq(X(tr, terms), y(tr), rcond=None)[0]
            loo[n] = float(math.exp((X([n], terms) @ c)[0] - y([n])[0]) - 1)
        out["forms"][fname] = dict(coef=[math.exp(coef[0])] + list(map(float, coef[1:])), fit_err=fit_err, loo_err=loo,
                                   rms_fit=float(np.sqrt(np.mean(np.square(list(fit_err.values()))))),
                                   rms_loo=float(np.sqrt(np.mean(np.square(list(loo.values()))))))
        print(f"{fname:28s} coef {np.round(out['forms'][fname]['coef'],3)}  fit {[round(100*v) for v in fit_err.values()]} %  LOO {[round(100*v) for v in loo.values()]} %  LOO-rms {100*out['forms'][fname]['rms_loo']:.0f} %")
    for n, r in rows.items(): print(n, {k: round(v, 3) for k, v in r.items()})
    output.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
