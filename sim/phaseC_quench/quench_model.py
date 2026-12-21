"""Shared unchanged adiabatic copper model and CSV reader for Phase C analysis."""
import numpy as np
from scipy.integrate import cumulative_trapezoid
from pathlib import Path
import sys

# Phase C analysis is also launched directly from this directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from smes.integrated.copper import cp_cu
CASES = {"a_ins_3p2": ("insulated, Cu 3.2 mm²/turn", 3.2e-6), "b_ins_1p0": ("insulated, tapes-only Cu ~1 mm²", 0.96e-6),
         "c_NI_3p2": ("metal-insulated (1e-3 Ω·m SS), Cu 3.2 mm²", 3.2e-6)}
T_HEAT = 5.5; T_CS = 30.8
# B3 adiabatic model (shared NIST Cu heat capacity, RRR 50).
def rho_cu(T, rrr=50):
    P1, P2, P3, P4, P5, P6 = 1.171e-17, 4.49, 3.841e10, 1.14, 50.0, 6.428
    return 1.553e-8 / rrr + P1 * T**P2 / (1 + P1 * P3 * T ** (P2 - P4) * np.exp(-(P5 / T) ** P6))
Tg = np.linspace(20, 1500, 20000); Zg = np.concatenate([[0], cumulative_trapezoid(8960 * cp_cu(np.minimum(Tg,300)) / rho_cu(np.minimum(Tg,300)), Tg)])
def T_adiab(miits, A): return float(np.interp(miits / A**2, Zg, Tg, right=np.inf))
def rd(p):
    try: a = np.genfromtxt(p, delimiter=",")
    except Exception: return None
    return a[:, :2] if a.ndim == 2 else None
