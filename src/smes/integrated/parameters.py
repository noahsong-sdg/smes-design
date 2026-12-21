"""Explicit parameters for a single engineering/economics evaluation.

Environment selection happens at the outer boundary. Evaluators receive a value
and never modify shared model constants or another study's parameters.
"""
from dataclasses import dataclass, replace
import math
import os


@dataclass(frozen=True)
class StudyParameters:
    IC_DERATE: float = 0.88
    CONTINGENCY: float = 0.30
    BOP: float = 0.20
    SPACE_STATIC: float = 0.25
    SPACE_CRYOSTAT_KG_PER_M2: float = 15.0
    SPACE_CRYO_KG_PER_W20: float = 25.0
    SPACE_POWER_KG_PER_KW: float = 15.0
    PCS_KW_PER_KG: float = 5.0
    TAPE_USD_PER_M: float = 24.0
    STRUCT_USD_PER_KG: float = 40.0
    WIND_FAB: float = 0.35
    TAU_COUPLING: float = 3e-3
    LEAD_20: float = 0.6
    LEAD_60: float = 42.0
    CRYO_USD_PER_W_25: float = 3000.0
    WELD_SF_MIN: float = 1.0
    CRYOSTAT_USD_PER_M2: float = 6000.
    PCS_USD_PER_KW: float = 250.0
    CONTROLS_USD: float = 250_000.0
    PCS_GRID_FRAC: float = 0.7
    PCS_BASIS: str = "split"
    CHOP_LOSS: float = 2 * 3.0 / 1800.0
    DCDC_LOSS: float = 0.010
    INV_LOSS: float = 0.015
    DEV_V_DC: float = 3600.0
    DEV_DROP: float = 3.5
    DISC: float = 0.05
    YEARS: float = 20
    SALVAGE: bool = True
    STRESS_MARGIN: float = 1.15
    ELEC: float = .10
    MULT: float = 1.56
    ME: float = 1.5
    MP: float = 1.12
    STATIC_W_M2: float = 14.5 / (4 * math.pi**2 * 2.85 * (0.95 * 1.25 + 0.15))
    SHIELD_W_M2: float = 265.0 / (4 * math.pi**2 * 2.85 * (0.95 * 1.25 + 0.15))
    SIGMA_Z_ALLOW: float = 120e6
    LOAD_FRAC: float = .70
    V_MAX_V: float = 10e3
    t_det_cowound: float = .10
    t_det_rebco: float = .5
    tape_usd_m: float = 24.
    mgb2_usd_m_mm2: float = 3.
    nbti_usd_m_mm2: float = 1.5
    cu_usd_kg: float = 12.
    steel_strip_usd_kg: float = 15.
    cfrp_usd_kg: float = 40.
    iron_usd_kg: float = 3.
    land_usd_m2: float = 50.
    learn_pr: float = .85
    sc_N_full: float = 1e6
    sc_L_cal: float = 10.
    sc_R: float = 3.4e-3
    trace_scale: str = "sync"
    conductor: str = "REBCO20"
    magnet_factor_scales_tape: bool = False
    storage_stage_factor: float = 1.


def from_environment():
    """Legacy environment selection, evaluated once by an explicit caller."""
    return StudyParameters(
        trace_scale=os.environ.get("SMES_TRACE_SCALE", "sync"),
        conductor=os.environ.get("SMES_COND", "REBCO20"),
        tape_usd_m=float(os.environ.get("SMES_TAPE", "18")),
        DISC=float(os.environ.get("SMES_DISC", "0.05")),
        YEARS=int(os.environ.get("SMES_YEARS", "20")),
        SALVAGE=os.environ.get("SMES_SALVAGE", "1") == "1",
        STRESS_MARGIN=float(os.environ.get("SMES_STRESS_MARGIN", "1.15")),
        t_det_rebco=float(os.environ.get("SMES_TDET_REBCO", "0.5")),
        V_MAX_V=float(os.environ.get("SMES_VMAX_KV", "10")) * 1e3,
        magnet_factor_scales_tape=os.environ.get("SMES_MF_TAPE") == "1",
    )


DEFAULTS = StudyParameters()


def from_sample(p, *, base=DEFAULTS):
    """One sensitivity row, with the original units/scaling and tape default."""
    return replace(base,
        PCS_USD_PER_KW=p["pcs_usd_kw"], PCS_GRID_FRAC=p["grid_frac"],
        CHOP_LOSS=p["chop_loss"], DCDC_LOSS=p["dcdc_loss"], INV_LOSS=p["inv_loss"],
        ELEC=p["elec_usd_kwh"], MULT=p["contingency_bop"],
        CRYO_USD_PER_W_25=p["cryo_usd_w"], CRYOSTAT_USD_PER_M2=p["cryostat_usd_m2"],
        STATIC_W_M2=StudyParameters.STATIC_W_M2*p["static_heat"],
        SHIELD_W_M2=StudyParameters.SHIELD_W_M2*p["static_heat"],
        LEAD_20=StudyParameters.LEAD_20*p["lead_heat"], LEAD_60=StudyParameters.LEAD_60*p["lead_heat"],
        tape_usd_m=p.get("tape_usd_m") or base.tape_usd_m,
        nbti_usd_m_mm2=p["nbti_usd_m_mm2"], steel_strip_usd_kg=p["steel_usd_kg"], land_usd_m2=p["land_usd_m2"],
        WIND_FAB=p["wind_fab"], SIGMA_Z_ALLOW=p["sigma_z_MPa"]*1e6,
        LOAD_FRAC=p["load_frac"], CONTROLS_USD=p["controls_usd"], t_det_cowound=p["t_detect_s"],
        ME=p["margin_energy"], MP=p["margin_power"], sc_N_full=p["sc_life_cycles"],
        sc_L_cal=p["sc_calendar_yr"], sc_R=StudyParameters.sc_R*p["sc_esr"],
    )
