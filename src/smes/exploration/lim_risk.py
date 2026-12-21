"""L5 and change 6 (LIMITS.md). L5: rate of case 4 (one winding has no dump while the others dump) for option T, design A.

Each winding: a transistor valve and a thyristor branch; each has `lev` levels and can lose `red` of them. Device rate 100 FIT (ASSUMED), hidden failures,
test each half year; trip link 2 of 3, 1e-2 failures/yr for each channel, hidden, the same test. Demand: 2 dumps each year. Common cause: beta of the rate fails all redundant parts.
"""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
import numpy as np

def Q(q, n, k): return sum(math.comb(n, j) * q ** j * (1 - q) ** (n - j) for j in range(k + 1, n + 1))

def closed(scale=1., beta=0., nq=2001):
    """Hidden time u is uniform in the test interval and the same for all parts (conditional on u, independent)."""
    us = (np.arange(nq) + .5) / nq * T; v = []
    for u in us:
        qd, qt = 1 - math.exp(-lam * scale * (1 - beta) * u), 1 - math.exp(-1e-2 * scale * (1 - beta) * u); cc = 1 - math.exp(-(2 * lam * lev + 1e-2) * scale * beta * u)
        pw = 1 - (1 - Q(qd, lev, red)) ** 2 * (1 - Q(qt, 3, 1)) * (1 - cc); v.append(1 - (1 - pw) ** m)
    return float(np.mean(v)), us

def mc(n, scale, beta, seed):
    r = np.random.default_rng(seed); hit = 0
    for _ in range(n // 20000):
        u = r.random((20000, 1)) * T; qd, qt = 1 - np.exp(-lam * scale * (1 - beta) * u), 1 - np.exp(-1e-2 * scale * (1 - beta) * u); cc = 1 - np.exp(-(2 * lam * lev + 1e-2) * scale * beta * u)
        bad = (r.binomial(lev, np.broadcast_to(qd, (20000, 2 * m))) > red).reshape(20000, 2, m).any(1) | (r.binomial(3, np.broadcast_to(qt, (20000, m))) > 1) | (r.random((20000, m)) < cc); hit += bad.any(1).sum()
    return hit / n

from smes.exploration import duty_map as D
from smes.exploration import lim_converter as LC
from smes.exploration import best

def main():
    global T, lam, lev, m, red
    w = json.load(open_input("lim_design.json"))["T"]["A T central 800"]
    m = round(w["x"]["m"])
    lev, red, T, dem = 8, 2, .5, 2.
    lam = 100e-9 * 8.76
    out = dict(windings=m)
    sc = 10.
    c, v = closed(sc, .02)[0], mc(1_000_000, sc, .02, 1)
    out["check"] = dict(scale=sc, closed=c, mc=v, dev=v / c - 1)
    print("check at rate x10", out["check"])
    for b in (0, .02, .1): out[f"rate_per_year beta {b}"] = dem * closed(1., b)[0]; print("beta", b, "case 4 each year", out[f"rate_per_year beta {b}"])
    us = dict(trip2of3=0., devices=0.)
    nq = 2001
    uu = (np.arange(nq) + .5) / nq * T
    out["trip_part_beta0"] = dem * float(np.mean([1 - (1 - Q(1 - math.exp(-1e-2 * u), 3, 1)) ** m for u in uu]))
    print("trip link part, beta 0", out["trip_part_beta0"])
    save = T
    T = 1 / 12
    out["monthly test, beta 0.02"] = dem * closed(1., .02)[0]
    print("monthly test, beta .02", out["monthly test, beta 0.02"])
    T = save
    out["reserve"] = {}
    for n, (P, t, N) in best.CELLS.items():
        E = P * t; d = json.load(open_input("lim_design.json"))["T"][f"{n} T central 800"]; s = d["x"]["s"]; Es = d["E"]; i = .5 * s; re = Es * (s * s - i * i); r = LC.swing(t, N, False); Eb = E / (1 - 1 / r ** 2); rc = Eb / r ** 2 * .75
        out["reserve"][n] = dict(smes_stored_MJ=Es / 1e6, smes_reserve_MJ=re / 1e6, smes_s_at_full_then_falling=re / P, sc_bank_MJ=Eb / 1e6, sc_reserve_MJ=rc / 1e6, ratio=rc / re); print(n, out["reserve"][n])
    json.dump(out, open_output("lim_risk.json", "w"), indent=1)

if __name__ == '__main__':
    main()
