"""Supercapacitor (EDLC) aging: calendar + cycle damage -> years to end of life (20 % capacitance loss).

Calendar aging (electrolyte decomposition at the electrodes) dominates EDLC life. It is accelerated
by voltage and temperature (Arrhenius). The standard rules of thumb, used by Maxwell/UCAP, Eaton
and Skeleton for life projection, are:
    life doubles for every ~10 C decrease in temperature
    life doubles for every ~0.1-0.2 V decrease in cell voltage
Reference point: about 10 years at 25 C and rated 2.7 V (vendor projection; the 65 C / 1,500 h
DC-life test extrapolates to that with these factors).

Cycle aging: rated ~1 M cycles at full depth (V -> V/2, i.e. 75 % of energy). Fade per cycle falls
steeply with depth. We use a power law N(D) = N_full * D**-k with k in [1, 2] (Wöhler-type
fatigue form; shallow-cycling EDLC data are sparse, so k is the key uncertain input).
Linear damage summation (Palmgren-Miner):
    1/L = 1/L_cal(T, V) + cycles_per_year / N(D)
"""
import math


def calendar_life_yr(T_C=25.0, V_cell=2.7, L_ref=10.0, T_ref=25.0, V_ref=2.7, dT_double=10.0, dV_double=0.15):
    return L_ref * 2 ** ((T_ref - T_C) / dT_double) * 2 ** ((V_ref - V_cell) / dV_double)


def cycle_life(depth, N_full=1e6, k=1.5):
    return N_full * max(depth, 1e-3) ** -k


def life_yr(cycles_per_yr, depth, T_C=25.0, V_cell=2.7, k=1.5, N_full=1e6, **kw):
    dmg = 1 / calendar_life_yr(T_C, V_cell, **kw) + cycles_per_yr / cycle_life(depth, N_full, k)
    return 1 / dmg


def equivalent_full_cycles(cycles_per_yr, depth, **kw):
    """Cycle life to plug into compare.tco(), which counts every event as one cycle."""
    return cycles_per_yr * life_yr(cycles_per_yr, depth, **kw)


if __name__ == "__main__":
    print("calendar life (yr) at 2.7 V: 25 C %.1f, 35 C %.1f, 45 C %.1f" % tuple(calendar_life_yr(T) for T in (25, 35, 45)))
    print("calendar life (yr) at 35 C, 2.4 V: %.1f" % calendar_life_yr(35, 2.4))
    for D in (1.0, 0.5, 0.25, 0.1):
        print(f"AI duty 5 M cycles/yr, depth {D:4.2f}: life {life_yr(5e6, D, T_C=35, V_cell=2.5):6.2f} yr (k=1.5),"
              f" {life_yr(5e6, D, T_C=35, V_cell=2.5, k=1):6.2f} yr (k=1), {life_yr(5e6, D, T_C=35, V_cell=2.5, k=2):6.2f} yr (k=2)")
