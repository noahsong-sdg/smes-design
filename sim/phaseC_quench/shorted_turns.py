"""Hypothesis for the low FiQuS inductance: the 360-degree terminal contact layer (1e-9 ohm.m) short-circuits the first and
the last turn on the copper terminal ring. A shorted superconducting turn shields the coil. Filament model, 6 coaxial turns,
free space. Written before the FiQuS run that tests it.   python shorted_turns.py"""
import math, numpy as np
from scipy.special import ellipk, ellipe
from air_domain import MU0, RI, TH, NT, H
def M(r, R, w=TH, n=6, m=8):
    A = np.array([(r + (i + .5) * w / n, (j + .5) * H / m) for i in range(n) for j in range(m)])
    B = np.array([(R + (i + .5) * w / n, (j + .5) * H / m) for i in range(n) for j in range(m)])
    g = 0.2235 * (w / n + H / m); r1, z1 = A.T[:, :, None]; r2, z2 = B.T[:, None, :]
    k2 = 4 * r1 * r2 / ((r1 + r2) ** 2 + (z1 - z2) ** 2); s = np.isclose(k2, 1.0, rtol=0, atol=1e-13); kk = np.where(s, .5, k2); k = np.sqrt(kk)
    m_ = MU0 * np.sqrt(r1 * r2) * ((2 / k - k) * ellipk(kk) - 2 / k * ellipe(kk))
    return np.where(s, MU0 * r1 * (math.log(8) + np.log(r1 / g) - 2), m_).mean()
P = np.array([[M(RI + i * TH, RI + j * TH) for j in range(NT)] for i in range(NT)])
def Leff(short):
    s = [i for i in range(NT) if i not in short]; a = P[np.ix_(s, s)].sum(); b = P[np.ix_(short, s)].sum(1)
    if not short: return P.sum(), []
    x = -np.linalg.solve(P[np.ix_(short, short)], b); return a + b @ x, x
for sh in ([], [0], [5], [0, 5]):
    L, x = Leff(sh); print("shorted turns", [i + 1 for i in sh], "L = %.2f uH" % (L * 1e6), "current in them / source", np.round(x, 2))

# PREDICTION, written before the FiQuS test (runs/st_1e-3, st_3e-3): when the terminal contact layer is resistive, the loop
# decays and FiQuS gives the inductance of the box, 46.8 uH in 5 % (slope of V against dI/dt after the resistive part).
# With 1e-9 ohm.m it stays near 5 uH. If it does not, this hypothesis is wrong.
