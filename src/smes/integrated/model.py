"""Integrated SMES design model: one function, every discipline computed from the same geometry.

    evaluate(x, app) -> dict of geometry, field, conductor, losses, thermal, structure, protection, cost, mass,
                        and constraint margins (>= 0 means satisfied).

Chain (each step uses only quantities computed upstream, no hand-copied constants):
  stored energy + B_nom + R/a  -> a, R, N, L                    (ideal toroid; sizing.py equations)
  pack cross-section <-> tapes per turn <-> B_perp              (fixed-point: field surrogate + Kim Ic fit)
  B_perp swing + duty          -> hysteresis + coupling AC loss (Brandt-Indenbom strip, striated tape)
  heat loads                   -> cryocooler size, wall-plug power, capex   (thermal_network.py scaling)
  magnetic pressure, case t    -> case stress p99, weld fatigue range        (fit to the Code_Aster anchors B2-B6)
  L, sections, V, detection    -> MIITs -> hot-spot T                       (adiabatic Cu, NIST properties)
  everything                   -> capex, opex, TCO, mass, volume

Calibration anchors are listed in ANCHORS and re-checked by check.py. Insulated (not metal-insulated) winding only:
FiQuS V13 ruled metal insulation out for cycling duty.
"""
from functools import lru_cache
import math
from typing import Callable
from smes.paths import PROJECT_ROOT
from pathlib import Path

from smes.integrated.parameters import DEFAULTS

import numpy as np
from scipy.interpolate import RegularGridInterpolator

if __package__:
    from .copper import cp_cu as _cp_cu
else:  # Direct-script callers import model from integrated/.
    from smes.integrated.copper import cp_cu as _cp_cu

HERE = Path(__file__).parent
MU0 = 4e-7 * math.pi

# ---------------------------------------------------------------- conductor (FFJ YBCO, Robinson DB, 20 K)
KIM = dict(Ic0=12205.834, B0=0.40773, alpha=0.54900)   # Ic/width (A/cm) at the worst field angle, out/tape_band.json
W_TAPE, T_TAPE = 4e-3, 0.095e-3                        # m
CU_PER_TAPE = 4.0 * 0.040e-6                           # m^2 (2 x 20 um)
IC_DERATE = 0.88                                       # winding strain, Ic scatter, joints (FIDELITY-AUDIT round 1)
FILL = 0.80                                            # turn insulation + voids (insulated winding)
TAPE_USD_PER_M = 24.0
STRIATION_PREMIUM = 0.15
WIND_FAB = 0.35
TAU_COUPLING = 3e-3

# ---------------------------------------------------------------- cryogenics (power_design.py / thermal_network.py)
LEAD_20, LEAD_60 = 0.6, 42.0                           # W per kA per lead
CRYO_USD_PER_W_25 = 3000.0
REDUNDANCY, CRYO_MAINT = 1.25, 0.05

# ---------------------------------------------------------------- structure
RHO_SS = 7900.0
SIGMA_ALLOW = 500.0                                    # MPa, 316LN at 20 K (~2/3 of yield), static p99
FAT_WELD = 90.0                                        # IIW detail class (full-pen butt weld, ground)
WELD_SF_MIN = 1.0                                      # required weld fatigue SF (bracketed in economics/sensitivity.py)
# Code_Aster anchors: case von Mises p99 at I0 (Lorentz + cool-down), 20 mm case, excluding singular nose corner
ANCHORS = {"B2": dict(a=0.2828, pr=0.0449, pa=0.0898, k=3.0, n=18, NI=504 * 2000, t=0.02, sigma=180.0),
           "B3": dict(a=0.9503, pr=0.020, pa=0.400, k=3.0, n=18, NI=1141 * 20000 / 18, t=0.02, sigma=175.0),
           # B4: navy_pulse optimum (sim/phaseB4_navy), p99 case von Mises at I0 excluding the nose corner
           "B4": dict(a=0.22827, pr=0.022569, pa=0.153185, k=0.90655 / 0.22827, n=17, NI=5797 * 4655.7 / 17, t=0.031647, sigma=139.5),
           # B5: orbital_dc optimum, n rounded to 24 (sim/phaseB5_orbital); same post-processing as B4
           "B5": dict(a=0.441684, pr=0.086341, pa=0.145954, k=1.567022 / 0.441684, n=24, NI=3792 * 9661.13 / 24, t=0.059087, sigma=74.3),
           # B6: deep-pack (pr/a 0.30) variant of the orbital optimum, a/t 10 (sim/phaseB6_deeppack)
           "B6": dict(a=0.410864, pr=0.122844, pa=0.171982, k=1.633160 / 0.410864, n=18, NI=3204 * 12557.92 / 18, t=0.041086, sigma=132.6)}
# Model-form margin on the fitted case stress. Every blind prediction so far came in low (B4 x1.58, B5 x1.14, B6 x1.19:
# the optimiser seeks out where the fit is optimistic), and the worst leave-one-out miss of the adopted form is 17 %.
STRESS_MARGIN = float(__import__("os").environ.get("SMES_STRESS_MARGIN", "1.15"))

# ---------------------------------------------------------------- protection (b3_protection.py)
RRR, T_HOT_MAX = 50, 150.0
T_DETECT = {"cowound": 0.10, "plain": 0.47, "rebco": float(__import__("os").environ.get("SMES_TDET_REBCO", "0.5"))}
# s; plain: voltage taps, FiQuS defect run V14 (473 ms). rebco: ASSUMED; slow normal-zone spread (cm/s) needs ~0.2-2 s to see a 100 mV signal

# ---------------------------------------------------------------- costs
STRUCT_USD_PER_KG, CRYOSTAT_USD_PER_M2 = 40.0, 6000.0
PCS_USD_PER_KW, CONTROLS_USD, SECTION_USD = 250.0, 250_000.0, 20_000.0
# Converter split, see economics/CONVERTER.md: grid inverter on P, storage-side stage on its V x I rating.
PCS_GRID_FRAC, PCS_BASIS = 0.7, "split"                # "split" | "whole" | "dcbus"
CHOP_LOSS, DCDC_LOSS, INV_LOSS = 2 * 3.0 / 1800.0, 0.010, 0.015     # ASSUMED: chopper (of rating, continuous), DC-DC and inverter (of energy, each pass)


# ---------------------------------------------------------------- finance (audit 2026-12: discounting, horizon, replacements)
import os as _os
DISC = float(_os.environ.get("SMES_DISC", "0.05"))     # real discount rate (data-center real WACC ~4-6 %; 3/7/10 % run as sensitivity)
YEARS = int(_os.environ.get("SMES_YEARS", "20"))        # evaluation horizon, yr
PCS_LIFE = 15.0                                         # ASSUMED converter life, both technologies
DEV_V_DC, DEV_DROP = 3600.0, 3.5                        # ASSUMED 6.5 kV-class IGBT + freewheel diode at ~4 kA, 125 C (audit 2: 3.3-3.8 V)


def annuity(Y=None, *, settings=DEFAULTS):
    Y = settings.YEARS if Y is None else Y
    return float(Y) if settings.DISC == 0 else (1 - (1 + settings.DISC) ** -Y) / settings.DISC


MAGNET_LIFE = 40.0                                      # ASSUMED design life of magnet, structure and cryostat
SALVAGE = __import__("os").environ.get("SMES_SALVAGE", "1") == "1"


def salvage(life_yr, Y=None, *, settings=DEFAULTS):
    """PV factor of the straight-line value left in the last install at the horizon (0 when SMES_SALVAGE=0)."""
    Y = settings.YEARS if Y is None else Y
    if not settings.SALVAGE:
        return 0.0
    age = Y % life_yr
    left = 1 - age / life_yr if age > 1e-9 else (0.0 if Y > 0 else 1.0)
    return left * (1 + settings.DISC) ** -Y


def pv_replacements(life_yr, Y=None, *, settings=DEFAULTS):
    """Present value factor of replacing an item every life_yr within the horizon."""
    Y = settings.YEARS if Y is None else Y
    t, f = life_yr, 0.0
    while t < Y - 1e-9:
        f += (1 + settings.DISC) ** -t; t += life_yr
    return f


def pcs_usd(P_W, rating_VA, *, settings=DEFAULTS):
    if settings.PCS_BASIS == "whole":
        return settings.PCS_USD_PER_KW * rating_VA / 1e3
    grid = 0.0 if settings.PCS_BASIS == "dcbus" else settings.PCS_GRID_FRAC * settings.PCS_USD_PER_KW * P_W / 1e3
    return grid + settings.storage_stage_factor * (1 - settings.PCS_GRID_FRAC) * settings.PCS_USD_PER_KW * rating_VA / 1e3


def smes_conv_loss_W(P_W, s, thru_kWh_yr=0.0, V_V=None, *, settings=DEFAULTS):
    """Mean chopper conduction loss (magnet current always flows) plus the inverter loss on the throughput.
    With the chopper voltage V_V: two conducting device strings of ceil(V/DEV_V_DC) devices at DEV_DROP each, on the rms magnet current."""
    inv = 0.0 if settings.PCS_BASIS == "dcbus" else settings.INV_LOSS * 2 * thru_kWh_yr / 8.76
    inv += settings.DCDC_LOSS * 2 * thru_kWh_yr / 8.76 if V_V is not None else 0.0   # chopper switching per pass, as the supercap DC-DC (audit 2)
    if V_V is None:
        return settings.CHOP_LOSS * P_W / s * math.sqrt(0.5 * (1 + s * s)) + inv
    I_rms = P_W / (s * V_V) * math.sqrt(0.5 * (1 + s * s))
    return 2 * math.ceil(V_V / settings.DEV_V_DC) * settings.DEV_DROP * I_rms + inv


def at_s(app, s):
    """Duty of `app` for the lowest current fraction s. Apps from ai_smoothing carry a table over s."""
    if "s_table" not in app:
        return {**app, "s_min": s}
    S, lm, ln = app["s_table"]
    neq = math.exp(float(np.interp(s, S, ln)))
    out = {**app, "s_min": s, "cycles_per_yr": neq, "duty_mult": math.exp(float(np.interp(s, S, lm))) * 5e6 / neq}
    if "s_table_didt" in app:
        Sd, ld = app["s_table_didt"]
        out["dI_rel_dt_rms"] = math.exp(float(np.interp(s, Sd, ld)))
    return out

CONTINGENCY, BOP = 0.30, 0.20
# ---------------------------------------------------------------- mass / volume (ship case)
CRYOSTAT_KG_PER_M2 = 80.0                              # 10 mm SS vessel + shield + MLI
CRYO_KG_PER_W20 = 6.0                                  # GM cold heads + compressors per W at 20 K (vendor sheets ~120 kg/20 W)
SPACE_STATIC = 0.25                                    # ASSUMED: sunshield + V-groove (JWST-like) cuts 20/60 K static load 4x
SPACE_CRYOSTAT_KG_PER_M2 = 15.0                        # ASSUMED: MLI + thin shield, no vacuum vessel
SPACE_CRYO_KG_PER_W20 = 25.0                           # ASSUMED: flight 20 K cryocooler + its radiator
SPACE_POWER_KG_PER_KW = 15.0                           # ASSUMED: solar array + waste-heat radiator per kW of wall-plug
PCS_KW_PER_KG = 5.0                                    # SiC MVDC converter, naval power-dense target band 2-10

APPS = {
    "ai_smoothing": dict(E_usable_MJ=40, P_MW=20, s_min=0.5, cycles_per_yr=5e6, f_hz=0.5, years=20,
                         duty_mult=0.012 * 5e6 / 5e6, elec_usd_kwh=0.10, objective="tco"),
    "navy_pulse": dict(E_usable_MJ=10, P_MW=4, s_min=0.5, cycles_per_yr=2e5, f_hz=1.0, years=25,
                       duty_mult=1.0, elec_usd_kwh=0.30, objective="mass"),
    # orbital AI data centre: same 40 MJ / 20 MW training-load smoothing as ai_smoothing, but mass-priced (launch) and in shade.
    # space=True: sunshielded (static radiative heat x SPACE_STATIC), no vacuum vessel, flight cryocoolers, and wall-plug
    # power charged as solar-array + radiator mass. ASSUMED constants below, not sourced to flight hardware.
    "orbital_dc": dict(E_usable_MJ=40, P_MW=20, s_min=0.5, cycles_per_yr=5e6, f_hz=0.5, years=10,
                       duty_mult=0.012, elec_usd_kwh=0.0, objective="mass", space=True),
    "energy_10MJ": dict(E_usable_MJ=7.5, P_MW=2, s_min=0.5, cycles_per_yr=1e4, f_hz=0.1, years=20,
                        duty_mult=1.0, elec_usd_kwh=0.10, objective="tco"),
}

# ---------------------------------------------------------------- field surrogate
_S = np.load(PROJECT_ROOT / "studies/magnet/evidence/field_surrogate.npz") if (PROJECT_ROOT / "studies/magnet/evidence/field_surrogate.npz").exists() else None
_I = None
if _S is not None:
    _I = [RegularGridInterpolator((_S["NS"].astype(float), _S["KS"], np.log(_S["PR"]), np.log(_S["PA"])),
                                  _S["R"][..., j], bounds_error=False, fill_value=None) for j in range(3)]
    PR_RANGE, PA_RANGE = (_S["PR"].min(), _S["PR"].max()), (_S["PA"].min(), _S["PA"].max())


def field_ratios(n, k, pr_a, pa_a):
    """(B_peak, B_perp_max, B_perp_mean) / B_ideal_inner_leg, from the magpylib surrogate."""
    q = np.array([[n, k, math.log(pr_a), math.log(pa_a)]])
    return tuple(float(f(q)[0]) for f in _I)


def kim(B):
    return KIM["Ic0"] / (1 + B / KIM["B0"]) ** KIM["alpha"]


def ic_tape(Bperp):
    return IC_DERATE * kim(Bperp) * W_TAPE * 100


def brandt_q(Ic, w, Bm):
    Jcd = Ic / w; Bd = MU0 * Jcd / math.pi; x = Bm / Bd
    g = 2 * math.log(math.cosh(x)) - x * math.tanh(x) if x < 300 else x - 2 * math.log(2)
    return (w / 2) ** 2 * 4 * Jcd * Bd * g


def cryo_wpw(Q, T):
    return (300 - T) / T / min(0.35, 0.045 * max(Q, 1.0) ** 0.22)


def cryo_usd(Q, *, settings=DEFAULTS):
    return settings.CRYO_USD_PER_W_25 * 25 * (max(Q, 1.0) / 25) ** 0.7


# adiabatic copper: Z(T) = int gamma cp / rho dT
def _rho_cu(T, B_T=0.0):
    P1, P2, P3, P4, P5, P6 = 1.171e-17, 4.49, 3.841e10, 1.14, 50.0, 6.428
    r0 = 1.553e-8 / RRR + P1 * T**P2 / (1 + P1 * P3 * T ** (P2 - P4) * np.exp(-(P5 / T) ** P6))
    if B_T <= 0.0:
        return r0
    # NIST/Fickett Kohler magnetoresistance correlation for OFHC copper (Simon, Drexler & Reed 1992)
    # Splice at x = 1.0 (strictly increasing region) with quadratic low-field asymptote.
    x = B_T * (1.553e-8 / r0)
    u = np.log10(np.maximum(x, 1.0))
    log_dr = -2.662 + 0.3168 * u + 0.6229 * u**2 - 0.1839 * u**3 + 0.01827 * u**4
    dr_1 = 10.0 ** (-2.662)
    dr = np.where(x >= 1.0, 10.0 ** log_dr, dr_1 * x**2)
    return r0 * (1.0 + dr)


_Tg = np.linspace(20.0, 400, 3000)
_Zg = np.concatenate([[0], np.cumsum(8960 * _cp_cu(_Tg[1:]) / _rho_cu(_Tg[1:]) * np.diff(_Tg))])
_Tg_full = np.linspace(4.0, 400.0, 3200)


@lru_cache(maxsize=256)
def _zg_at_field(b_key):
    return np.concatenate([[0], np.cumsum(8960 * _cp_cu(_Tg_full[1:]) / _rho_cu(_Tg_full[1:], b_key) * np.diff(_Tg_full))])


def t_hot(miits, A_cu, B_T=0.0, T0=20.0):
    zg = _zg_at_field(round(max(float(B_T), 0.0), 2))
    z0 = float(np.interp(T0, _Tg_full, zg))
    z = z0 + miits / A_cu**2
    if z <= zg[-1]:
        return float(np.interp(z, zg, _Tg_full))
    # Linear extrapolation above 400 K so infeasible designs retain a smooth downhill gradient.
    slope = (_Tg_full[-1] - _Tg_full[-2]) / max(zg[-1] - zg[-2], 1e-30)
    return float(_Tg_full[-1] + (z - zg[-1]) * slope)


# stress fit from the Code_Aster anchors (computed once)
def _stress_fit():
    p = []
    for an in ANCHORS.values():
        r = field_ratios(an["n"], an["k"], an["pr"] / an["a"], an["pa"] / an["a"])
        R = an["k"] * an["a"]
        Bpk = r[0] * MU0 * an["n"] * an["NI"] / (2 * math.pi * (R - an["a"]))
        p.append((Bpk**2 / (2 * MU0) / 1e6, an["a"] / an["t"], an["pr"] / an["pa"], an["sigma"]))
    # sigma = C p (a/t)^beta (pr/pa)^gamma, least squares over five Code_Aster anchors (B2-B6). stress_fit_cv.py: of nine
    # forms tried, this has the best leave-one-out (rms 9 %, worst -17 % on B3). The (pr/a) form adopted after B5
    # under-predicted the blind B6 run by 16 %; the (pa/a) form before it missed B4 by 58 %.
    X = np.array([[1.0, math.log(x), math.log(w)] for _, x, w, _ in p]); y = np.array([math.log(s / pp) for pp, _, _, s in p])
    lc, beta, gamma = np.linalg.lstsq(X, y, rcond=None)[0]
    return math.exp(lc), float(beta), float(gamma)


STRESS_C, STRESS_BETA, STRESS_GAMMA = _stress_fit() if _I else (None, None, None)


def iiw_allow(N, fat=FAT_WELD):
    if N <= 1e7:
        return fat * (2e6 / N) ** (1 / 3)
    return fat * (2e6 / 1e7) ** (1 / 3) * (1e7 / N) ** (1 / 22)


DEFAULT = dict(I_kA=20.0, B_nom_T=2.5, k=3.0, n=18, aspect=20.0, A_cu_mm2=0.0, A_fill_mm2=0.0, t_case_mm=20.0, n_sect=18,
               V_kV=2.0, n_fil=40, detect="cowound", load_frac=0.70)


def evaluate(x, app="ai_smoothing", *, settings=DEFAULTS,
             critical_current: Callable[[float], float] | None = None,
             hotspot_temperature: Callable[[float, float], float] | None = None,
             cryo_efficiency: Callable[[float, float], float] | None = None):
    # Constitutive variants used by the high-field, cooling and cost studies.
    current_law = kim if critical_current is None else critical_current
    hotspot_law = t_hot if hotspot_temperature is None else hotspot_temperature
    cooling_law = cryo_wpw if cryo_efficiency is None else cryo_efficiency
    def current_per_tape(field):
        return settings.IC_DERATE * current_law(field) * W_TAPE * 100
    x = {**DEFAULT, **x}; A = APPS[app] if isinstance(app, str) else app
    if "s_min" in x:
        A = at_s(A, x["s_min"])
    I = x["I_kA"] * 1e3; n = int(round(x["n"])); k = x["k"]; Bn = x["B_nom_T"]; s = A["s_min"]
    E_inst = A["E_usable_MJ"] * 1e6 / (1 - s**2)
    # ---- geometry (ideal toroid at the nominal inner-leg field)
    g = k - math.sqrt(k * k - 1)
    a = (E_inst / (0.5 * MU0 * g * (2 * math.pi * (k - 1) * Bn / MU0) ** 2)) ** (1 / 3)
    R = k * a
    N = math.ceil(2 * math.pi * (R - a) * Bn / MU0 / I)
    Nc = math.ceil(N / n); N = Nc * n
    L = MU0 * N**2 * (R - math.sqrt(R * R - a * a)); E = 0.5 * L * I**2
    B_id = MU0 * N * I / (2 * math.pi * (R - a))
    # ---- pack <-> tapes <-> B_perp fixed point
    tapes = max(1, math.ceil(I / (x["load_frac"] * current_per_tape(0.63 * Bn * 1.3))))
    for _ in range(8):
        turn_area = (tapes * W_TAPE * T_TAPE + (x["A_cu_mm2"] + x["A_fill_mm2"]) * 1e-6) / FILL
        pr = math.sqrt(Nc * turn_area / x["aspect"]); pa = x["aspect"] * pr
        rB, rP, rM = field_ratios(n, k, pr / a, pa / a)
        Bpk, Bperp, Bperp_mean = rB * B_id, rP * B_id, rM * B_id
        t_new = max(1, math.ceil(I / (x["load_frac"] * current_per_tape(Bperp))))
        if t_new == tapes:
            break
        tapes = t_new
    J_eng = I / turn_area / 1e6
    tape_m = tapes * N * 2 * math.pi * a
    # ---- AC loss (field swing from I0 to s*I0 and back), insulated striated tape
    Bm = 0.5 * (1 - s) * Bperp_mean
    nf = max(1, int(round(x["n_fil"])))
    q_h = nf * brandt_q(current_per_tape(Bperp) / nf, W_TAPE / nf, Bm)
    wt = 2 * math.pi * A["f_hz"] * (settings.TAU_COUPLING if nf > 1 else 0.0)
    q_c = (Bm**2 / MU0) * 2 * math.pi * 2 * wt / (1 + wt**2) * (W_TAPE * T_TAPE)
    ac_W = (q_h + q_c) * tape_m * A["cycles_per_yr"] / 3.156e7 * A["duty_mult"]
    # ---- cryostat + thermal (thermal_network.py, scaled by cryostat area)
    t = x["t_case_mm"] / 1e3
    r_c = a + pr / 2 + t + 0.15
    A_cryo = 4 * math.pi**2 * R * r_c
    area = A_cryo / (4 * math.pi**2 * 2.85 * (0.95 * 1.25 + 0.15))
    sp = settings.SPACE_STATIC if A.get("space") else 1.0
    Q20 = sp * 14.5 * area + 34.6 * (I / 20e3) ** 2 + 2 * settings.LEAD_20 * I / 1e3 + ac_W
    Q60 = 2 * settings.LEAD_60 * I / 1e3 + sp * 265.0 * area
    wallplug = Q20 * cooling_law(Q20, 20) + Q60 * cooling_law(Q60, 60)
    cryo_capex = REDUNDANCY * (cryo_usd(Q20, settings=settings) + 0.25 * cryo_usd(Q60, settings=settings))
    # ---- structure (Code_Aster-calibrated case stress, IIW weld fatigue)
    p_mag = Bpk**2 / (2 * MU0) / 1e6
    sigma = settings.STRESS_MARGIN * STRESS_C * p_mag * (a / t) ** STRESS_BETA * (pr / pa) ** STRESS_GAMMA
    d_sigma = sigma * (1 - s**2)
    N_life = A["cycles_per_yr"] * A["years"]
    weld_sf = iiw_allow(N_life) / d_sigma
    case_xs = (pr + 2 * t) * (pa + 2 * t) - pr * pa
    m_struct = 2 * case_xs * 2 * math.pi * a * n * RHO_SS          # x2: nose / bucking cylinder / shear panels
    m_wind = Nc * n * 2 * math.pi * a * turn_area * FILL * 8500
    chord = 2 * (R - a) * math.sin(math.pi / n)
    # ---- protection (energy extraction, insulated)
    ns = max(1, int(round(x["n_sect"]))); V = x["V_kV"] * 1e3
    tau = L / (ns * V / I)
    miits = I**2 * ((settings.t_det_rebco if x["detect"] == "rebco" else settings.t_det_cowound if x["detect"] == "cowound" else T_DETECT[x["detect"]]) + tau / 2)
    A_cu = tapes * CU_PER_TAPE + x["A_cu_mm2"] * 1e-6
    T_hot = hotspot_law(miits, A_cu) if hotspot_temperature is not None else t_hot(miits, A_cu, B_T=Bpk, T0=20.0)
    # ---- power
    P_avail = V * s * I                                            # converter at the bottom of the swing
    # ---- cost
    tape_usd = tape_m * settings.TAPE_USD_PER_M * (1 + STRIATION_PREMIUM * (nf > 1)) * (1 + settings.WIND_FAB)
    struct_usd = m_struct * settings.STRUCT_USD_PER_KG
    cryostat_usd = A_cryo * settings.CRYOSTAT_USD_PER_M2
    pcs = pcs_usd(A["P_MW"] * 1e6, A["P_MW"] * 1e6 / s, settings=settings)
    ctrl_usd = settings.CONTROLS_USD + SECTION_USD * ns
    capex = (1 + settings.CONTINGENCY) * (1 + settings.BOP) * (tape_usd + struct_usd + cryostat_usd + pcs + ctrl_usd + cryo_capex)
    conv_W = smes_conv_loss_W(A["P_MW"] * 1e6, s, A.get("thru_kWh_yr", 0.0), settings=settings) if A["elec_usd_kwh"] else 0.0
    mult = (1 + settings.CONTINGENCY) * (1 + settings.BOP)
    opex = (wallplug + conv_W) * 8760 / 1e3 * A["elec_usd_kwh"] + 0.02 * (capex - mult * cryo_capex) + CRYO_MAINT * cryo_capex
    tco = capex + annuity(A["years"], settings=settings) * opex + mult * pcs * pv_replacements(PCS_LIFE, A["years"], settings=settings)
    # ---- mass / volume
    space = A.get("space", False)
    m_cryostat = A_cryo * (settings.SPACE_CRYOSTAT_KG_PER_M2 if space else CRYOSTAT_KG_PER_M2)
    m_cryo = (settings.SPACE_CRYO_KG_PER_W20 if space else CRYO_KG_PER_W20) * (Q20 + Q60 / 8)
    m_pcs = A["P_MW"] * 1e3 / settings.PCS_KW_PER_KG
    m_power = settings.SPACE_POWER_KG_PER_KW * wallplug / 1e3 if space else 0.0
    mass = m_struct + m_wind + m_cryostat + m_cryo + m_pcs + m_power
    volume = math.pi * (R + r_c) ** 2 * 2 * r_c
    # ---- constraints (>= 0 satisfied), normalised
    pr_a, pa_a = pr / a, pa / a
    con = {"power": P_avail / (A["P_MW"] * 1e6) - 1,
           "fits_inner_leg": 1 - (pa + 2 * t) / (0.9 * chord),
           "hot_spot": 1 - T_hot / T_HOT_MAX,
           "case_static": 1 - sigma / SIGMA_ALLOW,
           "weld_fatigue": weld_sf / settings.WELD_SF_MIN - 1,
           # stay inside the Code_Aster anchor envelope of the stress fit (B4 a/t 7.2 .. B3 47.5; pa/a 0.32 .. 0.67)
           "stress_fit_pa": min(pa_a / 0.30 - 1, 1 - pa_a / 0.70),
           "stress_fit_at": min((a / t) / 6.5 - 1, 1 - (a / t) / 50.0),
           "stress_fit_pr": min(pr_a / 0.02 - 1, 1 - pr_a / 0.30),        # anchors span pr/a 0.021-0.299
           "stress_fit_shape": min((pr / pa) / 0.05 - 1, 1 - (pr / pa) / 0.72),  # anchors span pr/pa 0.050-0.714
           "stress_fit_n": min(n / 17 - 1, 1 - n / 24),                     # anchors span 17-24 coils
           "surrogate_pr": min(pr_a / PR_RANGE[0] - 1, 1 - pr_a / PR_RANGE[1]),
           "surrogate_pa": min(pa_a / PA_RANGE[0] - 1, 1 - pa_a / PA_RANGE[1]),
           "dump_voltage": 1 - (I * (V / I)) / 5e3}
    return {"x": x, "app": app, "a_m": a, "R_m": R, "N": N, "turns_per_coil": Nc, "L_H": L, "E_MJ": E / 1e6,
            "pack_mm": (pr * 1e3, pa * 1e3), "J_eng_A_mm2": J_eng, "B_id_T": B_id, "B_peak_T": Bpk,
            "B_perp_T": Bperp, "tapes_per_turn": tapes, "tapes_converged": t_new == tapes, "tape_km": tape_m / 1e3, "ac_loss_W": ac_W,
            "Q20_W": Q20, "Q60_W": Q60, "wallplug_kW": wallplug / 1e3, "conv_loss_kW": conv_W / 1e3, "s_min": s, "case_sigma_MPa": sigma,
            "case_dsigma_MPa": d_sigma, "weld_sf": weld_sf, "struct_t": m_struct / 1e3, "T_hot_K": T_hot,
            "tau_dump_s": tau, "P_avail_MW": P_avail / 1e6,
            "cost_musd": {"tape": tape_usd / 1e6, "structure": struct_usd / 1e6, "cryostat": cryostat_usd / 1e6,
                          "pcs": pcs / 1e6, "controls": ctrl_usd / 1e6, "cryo": cryo_capex / 1e6},
            "capex_musd": capex / 1e6, "opex_musd_yr": opex / 1e6, "tco_musd": tco / 1e6,
            "mass_t": mass / 1e3, "volume_m3": volume, "constraints": con,
            "feasible": all(v >= 0 for v in con.values())}
