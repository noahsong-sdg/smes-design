"""Shared accounting for the architecture competition: duties, conductors, cryogenics, protection, cost roll-up.

Everything that is not geometry is taken from integrated/model.py so the baseline toroid and the challengers are
priced identically: converter $/kW, controls, contingency x BOP, cryostat $/m2, cryocooler $ and wall-plug, opex.
Constants marked ASSUMED are new here and are bracketed in compete.py.
"""

from smes.paths import PROJECT_ROOT
import math
import sys
from pathlib import Path

import numpy as np

HERE = PROJECT_ROOT / "studies/architectures/evidence"
from smes.integrated import model as M  # noqa: E402
from smes.integrated.economics import ai_smoothing as AS  # noqa: E402
from smes.integrated.parameters import DEFAULTS

MU0 = M.MU0
S_MIN = 0.5                 # reference current floor (Green-fit energy of the toroid); designs optimise their own s_min
YEARS = AS.YEARS
MULT = AS.MULT

# ------------------------------------------------------------------ prices (ASSUMED unless noted; bracketed)
P = dict(
    tape_usd_m=M.TAPE_USD_PER_M,      # REBCO 4 mm, model.py central
    mgb2_usd_m_mm2=3.0,               # ASSUMED MgB2 wire $ per m per mm2 of wire (~$10-15/kA.m at 20 K, 1-2 T)
    nbti_usd_m_mm2=1.5,               # ASSUMED NbTi wire $ per m per mm2 (~$1-2/kA.m at 4.2 K, 5 T; MRI commodity)
    cu_usd_kg=12.0,                   # ASSUMED copper stabiliser / warm conductor, drawn
    steel_strip_usd_kg=15.0,          # ASSUMED co-wound 316LN strip (no welds), vs $40/kg welded case
    cfrp_usd_kg=40.0,                 # ASSUMED UD carbon/epoxy hoop band
    iron_usd_kg=3.0,                  # ASSUMED laminated electrical-steel core, fabricated
    land_usd_m2=50.0,                 # ASSUMED fenced exclusion land at a data-centre campus
    learn_pr=0.85,                    # ASSUMED progress ratio for factory-built modules
)

# ------------------------------------------------------------------ conductors
# Each returns engineering current density of the conductor itself (A/m2 of wire or tape) at field B (T), the
# copper fraction of that cross-section, filament size for hysteresis (m), its operating temperature (K), and the
# $ per metre per m2 of conductor cross-section.


def _rebco(B, T):
    if T == 20:
        ic = M.IC_DERATE * M.kim(B) * M.W_TAPE * 100              # A per 4 mm tape, worst angle (calibrated)
    else:                                                          # 65 K: ASSUMED fit to SuperPower AP tape data
        ic = M.IC_DERATE * 300.0 / (1 + B / 0.35)                  # 300 A s.f., ~78 A @1 T, ~45 A @2 T
    return ic / (M.W_TAPE * M.T_TAPE)


CONDUCTORS = {
    # name: (Je(B), Cu fraction, filament size m, T K, $ per m per m2)
    "REBCO20": dict(je=lambda B: _rebco(B, 20), cu=M.CU_PER_TAPE / (M.W_TAPE * M.T_TAPE), df=None, T=20,
                    usd=lambda settings=DEFAULTS: settings.tape_usd_m / (M.W_TAPE * M.T_TAPE), aniso=3.0),
    "REBCO65": dict(je=lambda B: _rebco(B, 65), cu=M.CU_PER_TAPE / (M.W_TAPE * M.T_TAPE), df=None, T=65,
                    usd=lambda settings=DEFAULTS: settings.tape_usd_m / (M.W_TAPE * M.T_TAPE), aniso=3.0),
    # MgB2 multifilament wire, engineering Je ~ exp(-B/B1): 20 K 300 A/mm2 @1 T, 60 @3 T; 10 K 400 @2 T, 100 @4 T
    "MgB2_20": dict(je=lambda B: 670e6 * math.exp(-B / 1.24), cu=0.15, df=30e-6, T=20,
                    usd=lambda settings=DEFAULTS: settings.mgb2_usd_m_mm2 * 1e6, aniso=1.0),
    "MgB2_10": dict(je=lambda B: 1600e6 * math.exp(-B / 1.44), cu=0.15, df=30e-6, T=10,
                    usd=lambda settings=DEFAULTS: settings.mgb2_usd_m_mm2 * 1e6, aniso=1.0),
    # NbTi, Cu:SC 2 (SMES-grade stabilisation): Jc_nonCu 5700 (1 - B/10.5) A/mm2 at 4.2 K (0 above Bc2 = 10.5 T)
    "NbTi_4K": dict(je=lambda B: max(5700e6 * (1 - B / 10.5), 0.0) / 3.0, cu=2 / 3, df=10e-6, T=4.2,
                    usd=lambda settings=DEFAULTS: settings.nbti_usd_m_mm2 * 1e6, aniso=1.0),
}


def conductor_jc_for_loss(name, B):
    """Critical current density of the superconducting filaments (non-Cu) for the Bean hysteresis estimate."""
    c = CONDUCTORS[name]
    return c["je"](B) / max(1 - c["cu"], 0.05)


def ac_loss_per_m3_cycle(name, Bm_perp, Bm_abs, Ic_frac_B, n_fil=20, *, settings=DEFAULTS):
    """Hysteresis + coupling loss per m3 of conductor for one reference swing (I0 -> s I0 -> I0).

    REBCO: Brandt thin strip in the perpendicular amplitude (same as model.py, striated into n_fil filaments).
    Round-filament wires: Bean, Q/V = (8 / 3pi) Jc d B_m on the superconductor volume (full penetration), times
    the non-Cu fraction, scaling as x^2 (cubic in Bm) below Bp. Coupling in twisted wires at <1 Hz is neglected.
    """
    c = CONDUCTORS[name]
    if c["df"] is None:
        nf = max(1, int(round(n_fil)))
        ic = c["je"](Ic_frac_B) * M.W_TAPE * M.T_TAPE
        q_h = nf * M.brandt_q(ic / nf, M.W_TAPE / nf, Bm_perp)
        wt = 2 * math.pi * 0.5 * (settings.TAU_COUPLING if nf > 1 else 0.0)
        q_c = (Bm_perp**2 / MU0) * 2 * math.pi * 2 * wt / (1 + wt**2) * (M.W_TAPE * M.T_TAPE)
        return (q_h + q_c) / (M.W_TAPE * M.T_TAPE)
    jc = conductor_jc_for_loss(name, Ic_frac_B)
    bp = MU0 * jc * c["df"] / math.pi                                # penetration field of a round filament
    x = min(Bm_abs / max(bp, 1e-12), 1.0)
    return (8 / (3 * math.pi)) * jc * c["df"] * Bm_abs * (1 - c["cu"]) * (x * x if x < 1 else 1.0)


# ------------------------------------------------------------------ duties
def duty(fc, *, settings=DEFAULTS):
    """Storage duty from ai_smoothing (rack caps on, 10 MW/s ramp). Returns E_usable (J), P (W), app dict."""
    d = AS.make_duty(rack=True, fc=fc, settings=settings)
    E_u, Pw = settings.ME * d["E_range_MJ"], settings.MP * d["P_peak_MW"]
    app, mult, neq = AS.smes_app(E_u, Pw, d["_e"], settings.TAU_COUPLING, AS.smes_in(d, settings=settings)[3], settings=settings)
    return dict(fc=fc, E_u=E_u * 1e6, P=Pw * 1e6, app=app, d=d, ac_mult=mult, neq=neq,
                E_range_MJ=d["E_range_MJ"], P_peak_MW=d["P_peak_MW"], grid_pp5_MW=d["grid_pp5_MW"])


def ac_watts(q_per_m3_cycle, V_cond, app, round_wire=False, s_min=None):
    """Average AC loss (W). Round-wire conductors use the linear Bean rainflow table, not REBCO Bm^4 scaling.
    An app without the table is an error: a silent change of the scaling law would change the result."""
    if round_wire:
        S_tab, log_mb = app["s_table_bean"]
        return q_per_m3_cycle * V_cond * math.exp(float(np.interp(s_min, S_tab, log_mb))) * 5e6 / 3.156e7
    return q_per_m3_cycle * V_cond * app["cycles_per_yr"] / 3.156e7 * app["duty_mult"]


# ------------------------------------------------------------------ cryogenics
STATIC_W_M2 = 14.5 / (4 * math.pi**2 * 2.85 * (0.95 * 1.25 + 0.15))     # cold-mass W/m2 of cryostat (model.py)
SHIELD_W_M2 = 265.0 / (4 * math.pi**2 * 2.85 * (0.95 * 1.25 + 0.15))    # 60 K shield W/m2
JOINT_R_OHM = 2.4e-9                                                     # ~2.4 nOhm per cold terminal/splice joint


def cryo(Q_cold, T, I, A_cryo, n_leads=1, n_joints=2, *, settings=DEFAULTS):
    """Wall-plug W and capex $ for a cold mass at T with a 60 K shield. Cryocooler capex scales with Carnot input."""
    Q_joint = n_joints * JOINT_R_OHM * (I ** 2)
    Q_cold = Q_cold + settings.STATIC_W_M2 * A_cryo + Q_joint + 2 * settings.LEAD_20 * I / 1e3 * n_leads
    Q60 = (2 * settings.LEAD_60 * I / 1e3 * n_leads + settings.SHIELD_W_M2 * A_cryo) if T < 60 else 0.0
    if T >= 60:                                                      # 65 K: single stage, leads land on the cold mass
        Q_cold += 2 * settings.LEAD_60 * I / 1e3 * n_leads + settings.SHIELD_W_M2 * A_cryo * 0.3
    wp = Q_cold * M.cryo_wpw(Q_cold, T) + (Q60 * M.cryo_wpw(Q60, 60) if Q60 > 0 else 0.0)
    carnot = M.cryo_wpw(Q_cold, T) / M.cryo_wpw(Q_cold, 20)
    capex = M.REDUNDANCY * (M.cryo_usd(Q_cold, settings=settings) * carnot + (0.25 * M.cryo_usd(Q60, settings=settings) if Q60 > 0 else 0.0))
    return dict(Q_cold=Q_cold, Q60=Q60, wallplug=wp, capex=capex)


def cu_eddy_watts(V_cu, Br_rms_T, Bz_rms_T, T, B_T, app, s_min, t_lam_m=1e-3, w_strip_m=4e-3):
    """Thin-strip eddy-current heating (W) in laminated co-wound copper stabilizer.
    Uses strip width w_strip_m (4 mm) for perpendicular Br and lamination thickness t_lam_m (1 mm) for parallel Bz."""
    if V_cu <= 0.0:
        return 0.0
    rho = float(M._rho_cu(T, B_T))
    # RMS relative current ramp rate (1/s): from trace if provided, else sinusoidal proxy at f_hz
    di_dt_rms = app.get("dI_rel_dt_rms")
    if di_dt_rms is None:
        f_hz = app.get("f_hz", 0.5)
        di_dt_rms = 2 * math.pi * f_hz * 0.5 * (1.0 - s_min) / math.sqrt(2.0)
    return V_cu / (12.0 * rho) * ((w_strip_m * Br_rms_T) ** 2 + (t_lam_m * Bz_rms_T) ** 2) * (di_dt_rms**2)


# ------------------------------------------------------------------ protection
def hot_spot(I, E, n_sect, V, A_cu, t_det=None, *, B_T=0.0, T0=20.0, settings=DEFAULTS):
    t_det = settings.t_det_cowound if t_det is None else t_det
    tau = 2 * E / (n_sect * V * I)
    return M.t_hot(I * I * (t_det + tau / 2), A_cu, B_T=B_T, T0=T0), tau


# ------------------------------------------------------------------ roll-up
def rollup(parts, P_W, wallplug_W, cryo_capex, n_sect, s, thru_kWh_yr, extra_opex=0.0, warm_loss_W=0.0, n_units=1, V_V=None, *, settings=DEFAULTS):
    """parts: hardware $ before contingency (conductor, structure, cryostat, iron, land, ...)."""
    pcs = M.pcs_usd(P_W, P_W / s, settings=settings)
    conv_W = M.smes_conv_loss_W(P_W, s, thru_kWh_yr, V_V, settings=settings)
    ctrl = settings.CONTROLS_USD * (1 + 0.25 * (n_units - 1)) + M.SECTION_USD * n_sect
    capex = settings.MULT * (sum(parts.values()) + pcs + ctrl + cryo_capex)
    opex = (wallplug_W + warm_loss_W + conv_W) * 8760 / 1e3 * settings.ELEC + 0.02 * (capex - settings.MULT * cryo_capex) + M.CRYO_MAINT * cryo_capex + extra_opex   # cryo: own 5 %, not also 2 %
    cost = {**{k: v / 1e6 for k, v in parts.items()}, "pcs": pcs / 1e6, "controls": ctrl / 1e6, "cryo": cryo_capex / 1e6}
    return dict(capex_musd=capex / 1e6, opex_musd_yr=opex / 1e6, tco_musd=(capex + M.annuity(settings.YEARS, settings=settings) * opex + settings.MULT * pcs * M.pv_replacements(M.PCS_LIFE, settings.YEARS, settings=settings)
                                                                      - settings.MULT * (sum(parts.values()) + cryo_capex) * M.salvage(M.MAGNET_LIFE, settings.YEARS, settings=settings) - settings.MULT * pcs * M.salvage(M.PCS_LIFE, settings.YEARS, settings=settings)) / 1e6, cost_musd=cost,
                wallplug_kW=(wallplug_W + warm_loss_W) / 1e3, conv_loss_kW=conv_W / 1e3, s_min=s)


ELEC = AS.ELEC


def penalised(r):
    """DE objective: TCO with a steep penalty on normalised constraint violations."""
    if r is None or not math.isfinite(r.get("tco_musd", float("nan"))):
        return 1e9
    viol = sum(max(0.0, -v) for v in r["constraints"].values())
    return r["tco_musd"] * (1 + 20 * viol) + 10 * viol
