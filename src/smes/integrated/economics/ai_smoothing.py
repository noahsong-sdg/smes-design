"""AI-smoothing economics engine: SMES, supercapacitor and LFP on one duty, with one set of margins and accounting.

Every technology gets:
  - the SAME duty: the synthetic training trace of load_profile.py (seed 42), optionally pre-filtered by
    rack-level storage (GB300-class PSU capacitors, 65 J/GPU) and a GPU power floor ("burn"), then the same grid
    controller (0.2 Hz low-pass, 10 MW/s ramp limit, SoC feedback) acting on an ideal store;
  - the SAME margins (energy x1.5, power x1.12, ASSUMED) and accounting: capex x (1+0.30)(1+0.20) as model.py,
    2 %/yr O&M, 20 yr undiscounted, $0.10/kWh; headline TCO excludes downtime, which is reported per fallback mode;
  - SMES: integrated/model.py re-optimised by DE for that duty, with weld fatigue on the rainflow-equivalent full
    swings (Basquin m = 3) and AC loss from the rainflow of the actual current history at the bracketed tau.
Aging hypotheses for the supercap (the question "can we simulate shallow-cycle aging?"):
  k1, k1.5, k2 : N(D) = N_full D^-k cycle law (fatigue-like; k unsourced)
  Vonly        : no cycle term at all; damage only from simulated time-at-voltage and self-heating along the trace.
                 This is a LOWER bound on damage: it cannot reproduce the datasheet's 1 M full-depth cycles.
All four share the simulated calendar term: cell voltage V(t) and temperature from ESR heating, integrated over the trace.
Downtime (store unavailable): hours/yr from reliability.py (SMES with this design's cryocooler count; LFP ASSUMED equal to
the supercap plant: converter modules + cell/BMS faults), priced three ways:
  none     : excluded (headline TCO)
  burn     : GPUs fall back to firmware power smoothing (floor 0.9 + ramp limit): wasted power x PUE x $/kWh
  curtail  : no fallback allowed (or the interconnection contract forbids unsmoothed load): throttle the cluster,
             $5k / 20k / 50k per hour (~ hourly rental of 12k GPUs, reliability.py band)

  .venv/bin/python integrated/economics/ai_smoothing.py   -> ai_smoothing.json
"""
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import rainflow
from scipy.optimize import differential_evolution
from scipy.ndimage import maximum_filter1d, minimum_filter1d
from scipy.signal import butter, lfilter, sosfiltfilt

from smes.paths import PROJECT_ROOT

HERE = PROJECT_ROOT / "studies/economics/evidence"
ROOT = PROJECT_ROOT

from smes.integrated import model as M  # noqa: E402
from smes.integrated.parameters import DEFAULTS, replace

from smes.engineering import reliability  # noqa: E402

FS, T_END = 1000, 1200.0
dt = 1 / FS
PER_YR = 3.156e7 / T_END
YEARS, ELEC = M.YEARS, 0.10
SC_LIFE_MARGIN = 1.0      # audit 2: no life margin (SMES gets none either; it made a cliff)
SC_BMS_FRAC, SC_FIRE_FRAC = 0.0, 0.03   # audit 2: BMS already inside module bop 1.15; fire protection kept   # ASSUMED: cell balancing/BMS, fire detection/suppression + spacing, of bank $
MULT = (1 + M.CONTINGENCY) * (1 + M.BOP)
ME, MP = 1.5, 1.12                  # ASSUMED energy / power design margins over the trace (same for every technology)
PUE_WASTE = 1.2                     # ASSUMED: burned GPU energy must also be cooled
GPU_KW_ALLIN = 1.8                  # ASSUMED facility IT kW per GPU at full load (GB300 ~1.4 kW GPU + CPU/network share)
RACK_J_PER_GPU = 65.0               # NVIDIA GB300 NVL72 power shelf (developer.nvidia.com blog, 2025)
RACK_USABLE = 0.5                   # ASSUMED usable fraction of the PSU capacitor energy
CRYO_UNIT_KW = 11.0                 # ASSUMED wall-plug kW per 20 K cryocooler unit (AL600 class); N+1 redundancy
CURTAIL_USD_H = (5_000.0, 20_000.0, 50_000.0)
BURN_FLOOR = 0.9                    # ASSUMED GPU power floor of the firmware fallback
FC_HZ, RAMP_W_S = 0.2, 10e6          # central grid controller: low-pass corner, ramp limit (bracketed in sensitivity.py)
SOC_GAIN_PER_HZ = 0.4 / 0.2         # SoC feedback gain scales with the corner (0.4 /s at 0.2 Hz); effective corner ~1.3 fc
# ERCOT LLWG proposed LCL limit (19 Jun 2026): active power filtered to keep 0.1-55 Hz, <= 10 MW peak-to-peak over any
# rolling 5 s window. Absolute MW, independent of facility size.
GRID_PP_LIMIT_MW, GRID_WIN_S = 10.0, 5.0
_SOS_BAND = butter(2, [0.05, 55.0], btype="bandpass", fs=FS, output="sos")   # passes 0.1-55 Hz with <6 % attenuation
_SOS_BAND01 = butter(2, [0.1, 55.0], btype="bandpass", fs=FS, output="sos")   # other reading: 0.1 Hz is the -3 dB edge


from smes.integrated.parameters import DEFAULTS
from functools import partial


def pp_window(x, band=True, sos=_SOS_BAND):
    """Max peak-to-peak of x (W) over any rolling 5 s window, optionally after the ERCOT 0.1-55 Hz band filter."""
    y = (sosfiltfilt(sos, x) if band else x)[10 * FS:-10 * FS]     # drop filter / convolution edge transients
    w = int(GRID_WIN_S * FS)
    return float((maximum_filter1d(y, w) - minimum_filter1d(y, w)).max())


# ------------------------------------------------------------------ load trace (verbatim generator of load_profile.py)
def base_trace():
    rng = np.random.default_rng(42)
    t = np.arange(0, T_END, dt)
    P = np.empty_like(t)
    ti = 0.0
    while ti < T_END:
        it = rng.normal(1.2, 0.08)
        comp = it * rng.uniform(0.55, 0.75)
        i0, i1, i2 = int(ti * FS), int((ti + comp) * FS), int((ti + it) * FS)
        P[i0:i1] = 1.0 + rng.normal(0, 0.02)
        P[i1:i2] = 0.35 + rng.normal(0, 0.03)
        if rng.random() < 0.02:
            i3 = int((ti + it + rng.uniform(1, 4)) * FS); P[i2:i3] = 0.3; ti += (i3 - i2) / FS
        ti += it
    P = P[: t.size]
    for tc in np.arange(300, T_END, 300):
        P[(t >= tc) & (t < tc + 10)] = 0.15
    P[(t >= 900) & (t < 960)] = 0.1
    return t, P


T, P0 = base_trace()
N_GPU = (0.5e6 + 20e6 * P0.max()) / (GPU_KW_ALLIN * 1e3)


def lp(x, fc):
    b = dt / (dt + 1 / (2 * math.pi * fc))
    return lfilter([b], [1, -(1 - b)], x, zi=[(1 - b) * x[0]])[0]


def make_duty(floor=0.0, rack=False, fc=FC_HZ, ramp=RAMP_W_S, trace=None, *, settings=DEFAULTS):
    """Facility-level storage duty after (optional) GPU power floor and rack PSU capacitors, then the grid controller."""
    Pr = P0 if trace is None else trace
    P = np.maximum(Pr, floor)
    waste_W = 20e6 * float(np.mean(P - Pr))
    P = np.convolve(np.r_[np.full(10, P[0]), P, np.full(10, P[-1])], np.ones(20) / 20, mode="same")[10:-10]   # no step at the ends
    Pl = 0.5e6 + 20e6 * P
    rack_fc = None
    if rack:
        E_r = RACK_J_PER_GPU * N_GPU * RACK_USABLE
        for fr in np.geomspace(0.05, 200, 80):        # lowest corner the rack caps can hold
            y = lp(Pl, fr); e = np.cumsum(Pl - y) * dt
            if e.max() - e.min() <= E_r:
                rack_fc = float(fr); Pl = y; break
    # grid controller on an ideal store (hybrid.py / load_profile.py)
    a_lp = dt / (dt + 1 / (2 * math.pi * fc)); k_soc = SOC_GAIN_PER_HZ * fc; dP = ramp * dt
    Pf = Pg = Pl[0]; E = 0.0; Ps = np.empty_like(Pl)
    for n in range(Pl.size):
        Pf += a_lp * (Pl[n] - Pf)
        Pg += max(-dP, min(dP, Pf - k_soc * E - Pg))
        Ps[n] = Pl[n] - Pg
        E -= Ps[n] * dt
    Pg_tr = Pl - Ps
    e = -np.cumsum(Ps) * dt
    cyc = np.array([(r, c) for r, _, c, *_ in rainflow.extract_cycles(e[::10])])
    return dict(floor=floor, rack=rack, fc_hz=fc, ramp_MW_s=ramp / 1e6, rack_fc_hz=rack_fc, waste_MW=waste_W / 1e6,
                waste_musd_20yr=waste_W * PUE_WASTE * 8760 * M.annuity(settings=settings) * settings.ELEC / 1e9,   # discounted like every other cost
                E_range_MJ=float(e.max() - e.min()) / 1e6, P_peak_MW=float(np.abs(Ps).max()) / 1e6,
                thru_GWh_yr=float(np.sum(np.abs(Ps)) * dt * PER_YR / 2 / 3.6e12),
                grid_max_ramp_MW_s=float(np.abs(np.diff(Pg_tr)).max() * FS / 1e6),
                load_max_ramp_MW_s=float(np.abs(np.diff(Pl)).max() * FS / 1e6),
                Ps_rms_MW=float(np.sqrt(np.mean(Ps**2))) / 1e6,
                load_pp5_MW=pp_window(Pl) / 1e6, grid_pp5_MW=pp_window(Pg_tr) / 1e6,
                grid_pp5_edge01_MW=pp_window(Pg_tr, sos=_SOS_BAND01) / 1e6,
                grid_pp5_unfiltered_MW=pp_window(Pg_tr, band=False) / 1e6,
                max_compliant_peak_MW=float(Pl.max()) / 1e6 * GRID_PP_LIMIT_MW / max(pp_window(Pg_tr) / 1e6, 1e-9),
                _e=e, _cyc=cyc, _Ps=Ps, _Pl=Pl)


# ------------------------------------------------------------------ SMES via the integrated model
VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
        ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60), ("s_min", 0.30, 0.95)]
S_TAB = np.linspace(0.30, 0.95, 14)
_xb = json.loads((PROJECT_ROOT / "studies/magnet/evidence/optimize.json").read_text())["ai_smoothing/cowound"]["x"]
_rb = M.evaluate(_xb, "ai_smoothing")
_rM = M.field_ratios(int(round(_xb["n"])), _xb["k"], _rb["pack_mm"][0] / 1e3 / _rb["a_m"], _rb["pack_mm"][1] / 1e3 / _rb["a_m"])[2]
BM_FULL = 0.25 * _rM * _rb["B_id_T"]
IC_REF = M.ic_tape(_rb["B_perp_T"])


def q_cycle(dI_frac, period, tau):
    Bm = BM_FULL * dI_frac / 0.5
    q_h = 40 * M.brandt_q(IC_REF / 40, M.W_TAPE / 40, Bm)
    wt = 2 * math.pi / max(period, 1e-3) * tau
    return q_h + (Bm**2 / M.MU0) * 2 * math.pi * 2 * wt / (1 + wt**2) * (M.W_TAPE * M.T_TAPE)


def smes_duty(e, E_u, tau, s=0.5):
    """AC-loss multiplier (vs 5e6 sine swings at 0.5 Hz), round-wire Bean linear multiplier, and weld-fatigue swings/yr."""
    E_inst = E_u / (1 - s * s); rngE = e.max() - e.min()
    En = E_inst * s * s + (E_u - rngE) / 2 + (e - e.min())
    I = np.sqrt(En / E_inst)[::10]
    q = 0.0; q_bean = 0.0; neq = 0.0
    for r, mean, c, i0, i1 in rainflow.extract_cycles(I):
        q += c * q_cycle(r, (i1 - i0) / 100 * 2, tau)
        # Round-wire NbTi / MgB2 filaments (Bp ~ 6-9 mT) are fully penetrated on nearly every swing -> Q(r) scales linearly with r
        q_bean += c * (r / max(1 - s, 1e-6))
        neq += c * (((mean + r / 2) ** 2 - (mean - r / 2) ** 2) / (1 - s * s)) ** 3
    return q * PER_YR / (5e6 * q_cycle(1 - s, 2.0, tau)), max(neq * PER_YR, 1e3), q_bean * PER_YR / 5e6


def smes_app(E_u_MJ, P_MW, e, tau, thru_kWh_yr, *, settings=DEFAULTS):
    tab = [smes_duty(e, E_u_MJ * 1e6, tau, float(s)) for s in S_TAB]
    s_table = (S_TAB, np.log([m for m, _, _ in tab]), np.log([n for _, n, _ in tab]))
    s_table_bean = (S_TAB, np.log([max(mb, 1e-9) for _, _, mb in tab]))
    # RMS relative current ramp rate (1/s) directly from the trace e(t) (1 ms grid, decimated by 10 -> 10 ms)
    didt = []
    if len(e) >= 20:
        rngE = float(np.max(e) - np.min(e)); e0 = np.asarray(e) - float(np.min(e))
        for s in S_TAB:
            E_inst = E_u_MJ * 1e6 / (1 - float(s) ** 2)
            En = E_inst * float(s) ** 2 + (E_u_MJ * 1e6 - rngE) / 2 + e0
            I_rel = np.sqrt(np.maximum(En / E_inst, 0.0))[::10]
            didt.append(max(float(np.sqrt(np.mean((np.diff(I_rel) / 0.01) ** 2))), 1e-6))
        s_table_didt = (S_TAB, np.log(didt))
    else:
        s_table_didt = None
    mult, neq, _ = smes_duty(e, E_u_MJ * 1e6, tau)
    out = {**M.APPS["ai_smoothing"], "E_usable_MJ": E_u_MJ, "P_MW": P_MW, "cycles_per_yr": neq,
           "duty_mult": mult * 5e6 / neq, "years": settings.YEARS,
           "s_table": s_table, "s_table_bean": s_table_bean, "thru_kWh_yr": thru_kWh_yr}
    if s_table_didt is not None:
        out["s_table_didt"] = s_table_didt
    return out, mult, neq


def smes_in(d, *, settings=DEFAULTS):
    """Duty tuple for smes_opt / smes_app."""
    return settings.ME * d["E_range_MJ"], settings.MP * d["P_peak_MW"], d["_e"], settings.MP * d["thru_GWh_yr"] * 1e6


def smes_opt(args, *, settings=DEFAULTS):
    (E_u_MJ, P_MW, e, thru), tau, tape, seed, *rest = args
    settings = replace(settings, TAU_COUPLING=tau, TAPE_USD_PER_M=tape,
                       WELD_SF_MIN=rest[0] if rest else 1.0,
                       PCS_BASIS=rest[1] if len(rest) > 1 else "split")
    A, mult, neq = smes_app(E_u_MJ, P_MW, e, tau, thru, settings=settings)

    def f(v):
        x = {nm: val for (nm, _, _), val in zip(VARS, v)}; x["detect"] = "cowound"
        try:
            r = M.evaluate(x, A, settings=settings)
        except (ValueError, ZeroDivisionError, OverflowError):
            return 1e9
        viol = sum(max(0.0, -c) for c in r["constraints"].values())
        return r["tco_musd"] * (1 + 20 * viol) + 10 * viol if math.isfinite(r["tco_musd"]) else 1e9
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in VARS], seed=seed, maxiter=150, popsize=14, tol=1e-7, polish=False)
    x = {nm: float(val) for (nm, _, _), val in zip(VARS, res.x)}; x["detect"] = "cowound"
    r = M.evaluate(x, A, settings=settings)
    return dict(tco_musd=r["tco_musd"], feasible=r["feasible"], E_MJ=r["E_MJ"], B_peak_T=r["B_peak_T"], I_kA=x["I_kA"],
                n_fil=x["n_fil"], tape_km=r["tape_km"], ac_loss_W=r["ac_loss_W"], wallplug_kW=r["wallplug_kW"],
                capex_musd=r["capex_musd"], cost_musd=r["cost_musd"], weld_sf=r["weld_sf"], struct_t=r["struct_t"],
                s_min=r["s_min"], conv_loss_kW=r["conv_loss_kW"], pcs_basis=settings.PCS_BASIS, ac_mult=mult, fatigue_eq_swings_yr=neq, tau_ms=tau * 1e3, tape_usd_m=tape, weld_sf_min=settings.WELD_SF_MIN,
                x={k: v for k, v in x.items() if k != "detect"})


# ------------------------------------------------------------------ supercap: Skeleton SkelMod 51V188F (L07 constants)
SC = dict(C=188.0, V_R=51.0, R=3.4e-3, m=16.0, I_pk=3120.0, N_full=1e6,
          p_cyc=math.log(2) / math.log(51 / 48), L_cal=10.0, p_cal=math.log(2500 / 1500) / math.log(51 / 48),
          Rth=0.41, cool_gain=3.0, I_pulse_frac=0.5)
SC_HYP = ("k1", "k1.5", "k2", "Vonly")
X_SC = np.geomspace(1.0, 300.0, 90)
V_SC = np.linspace(0.80, 1.0, 9)


def supercap(d, usd_kwh, hyp, bop=1.15, *, settings=DEFAULTS):
    E_u, P = settings.ME * d["E_range_MJ"] * 1e6, settings.MP * d["P_peak_MW"] * 1e6
    e = d["_e"][::50]; e = e - e.min(); Ps = d["_Ps"][::50]
    rng_, cnt = d["_cyc"][:, 0], d["_cyc"][:, 1]
    best = None
    for v in V_SC:
        Vt = v * SC["V_R"]; E_mod = 0.75 * 0.5 * SC["C"] * Vt**2
        for X in X_SC:
            Nm = X * E_u / E_mod
            Ewin = Nm * E_mod                                           # usable window (Vt -> Vt/2)
            E_bot = Nm * 0.5 * SC["C"] * (Vt / 2) ** 2
            En = E_bot + (Ewin - (e.max())) / 2 + e                     # trace centred in the window
            V = np.sqrt(2 * En / Nm / SC["C"])
            Emid = E_bot + Ewin / 2                                     # limits of the design swing E_u, centred in the window
            Vlo, Vhi = (math.sqrt(2 * (Emid + sg * E_u / 2) / Nm / SC["C"]) for sg in (-1, 1))
            i_pk = P / Nm / Vlo
            if i_pk > SC["I_pulse_frac"] * SC["I_pk"]:
                continue
            q_mod = settings.sc_R * float(np.mean((settings.MP * Ps / Nm / V) ** 2))   # ESR heat per module, W
            Tc = 25 + q_mod * SC["Rth"] / SC["cool_gain"]
            if Tc > 65:
                continue
            arr = 2 ** ((Tc - 25) / 10)
            cal_rate = float(np.mean((np.maximum(V, 0.8 * SC["V_R"]) / SC["V_R"]) ** SC["p_cal"])) * arr / settings.sc_L_cal
            if hyp == "Vonly":
                cyc_rate = 0.0
            else:
                k = float(hyp[1:])
                D = np.maximum(rng_ / Ewin, 1e-5)
                cyc_rate = float(np.sum(cnt * PER_YR / (settings.sc_N_full * (1 / v) ** SC["p_cyc"] * D**-k))) * arr
            L = 1 / (cal_rate + cyc_rate)
            n_rep = max(0, math.ceil(settings.YEARS * SC_LIFE_MARGIN / L - 1e-9) - 1)
            bank = Nm * 0.5 * SC["C"] * SC["V_R"] ** 2 / 3.6e6 * usd_kwh * (bop + SC_BMS_FRAC + SC_FIRE_FRAC)
            th = 1000.0 * q_mod * Nm / 1e3
            pcs = M.pcs_usd(P, P * Vhi / Vlo, settings=settings)
            loss_kWh = 2 * settings.MP * d["thru_GWh_yr"] * 1e6 * (settings.DCDC_LOSS + (settings.INV_LOSS if settings.PCS_BASIS != "dcbus" else 0.0))
            capex = settings.MULT * (bank + th + pcs + settings.CONTROLS_USD)
            opex = q_mod * Nm / 1e3 * 8760 * settings.ELEC + loss_kWh * settings.ELEC + 0.02 * capex
            tco = (capex + settings.MULT * bank * M.pv_replacements(L / SC_LIFE_MARGIN, settings=settings) + settings.MULT * pcs * M.pv_replacements(M.PCS_LIFE, settings=settings) + M.annuity(settings=settings) * opex
                   - settings.MULT * bank * M.salvage(L / SC_LIFE_MARGIN, settings=settings) - settings.MULT * pcs * M.salvage(M.PCS_LIFE, settings=settings))
            if best is None or tco < best["tco"]:
                best = dict(tco=tco, bank_usd=bank, thermal_usd=th, capex_usd=capex, opex_usd_yr=opex, pcs_usd=pcs, rating_ratio=Vhi / Vlo, loss_kWh=loss_kWh, X=float(X), v=float(v), life_yr=L, n_rep=n_rep, T_C=Tc, kWh_rated=Nm * 0.5 * SC["C"] * SC["V_R"] ** 2 / 3.6e6,
                            cal_share=cal_rate / (cal_rate + cyc_rate))
    best["tco_musd"] = best.pop("tco") / 1e6
    return best


# ------------------------------------------------------------------ LFP energy-cell BESS (Megapack class)
LFP_PCS_FRAC = M.PCS_GRID_FRAC      # grid-tie inverter only, no DC-DC stage (ASSUMED)


def lfp(d, usd_kwh=200.0, efc=6000.0, k=1.0, c_max=1.0, L_cal=15.0, rte=0.95, *, settings=DEFAULTS):
    E_u, P = settings.ME * d["E_range_MJ"] * 1e6, settings.MP * d["P_peak_MW"] * 1e6
    rng_, cnt = d["_cyc"][:, 0], d["_cyc"][:, 1]
    thru_kWh = d["thru_GWh_yr"] * 1e6
    best = None
    for E_kWh in np.geomspace(max(P / 1e3 / c_max, E_u / 3.6e6 / 0.9), 2e6, 200):
        D = np.maximum(rng_ / (E_kWh * 3.6e6 * 0.9), 1e-7)
        L = 1 / (float(np.sum(cnt * PER_YR / (efc * D**-k))) + 1 / L_cal)
        n_rep = max(0, math.ceil(settings.YEARS / L - 1e-9) - 1)
        bank = E_kWh * usd_kwh
        pcs = LFP_PCS_FRAC * settings.PCS_USD_PER_KW * P / 1e3
        capex = settings.MULT * (bank + pcs + settings.CONTROLS_USD)
        opex = thru_kWh * settings.MP * (1 - rte) * settings.ELEC + 0.02 * capex
        # same accounting as supercap and SMES: converter replaced every PCS_LIFE, value left at the horizon credited
        tco = (capex + settings.MULT * bank * M.pv_replacements(L, settings=settings) + settings.MULT * pcs * M.pv_replacements(M.PCS_LIFE, settings=settings)
               + M.annuity(settings=settings) * opex - settings.MULT * bank * M.salvage(L, settings=settings) - settings.MULT * pcs * M.salvage(M.PCS_LIFE, settings=settings))
        if best is None or tco < best["tco"]:
            best = dict(tco=tco, MWh=E_kWh / 1e3, life_yr=L, n_rep=n_rep, hours_at_P=E_kWh / (P / 1e3))
    best["tco_musd"] = best.pop("tco") / 1e6
    return best


def lfp_shared_marginal(d, E_site_MWh=40.0, usd_kwh=200.0, efc=6000.0, k=1.0, rte=0.95, *, settings=DEFAULTS):
    """Site already owns a >=20 MW, 2 h BESS for backup/arbitrage: marginal cost of ALSO smoothing = extra wear + loss (discounted PV)."""
    rng_, cnt = d["_cyc"][:, 0], d["_cyc"][:, 1]
    D = np.maximum(rng_ / (E_site_MWh * 3.6e9 * 0.9), 1e-7)
    dmg_yr = float(np.sum(cnt * PER_YR / (efc * D**-k)))
    ann = M.annuity(settings=settings)
    wear = dmg_yr * ann * E_site_MWh * 1e3 * usd_kwh * settings.MULT
    loss = d["thru_GWh_yr"] * 1e6 * settings.MP * (1 - rte) * settings.ELEC * ann
    return dict(tco_musd=(wear + loss) / 1e6, extra_life_fraction_used_20yr=dmg_yr * settings.YEARS)


def downtime(hours, burn_usd_h, *, settings=DEFAULTS):
    """hours = P10/P50/P90 per yr. 20-yr cost ($M) of the store being down, per fallback mode (median hours)."""
    h = hours[1]
    return dict(hours_yr=hours, burn_musd=h * burn_usd_h * settings.YEARS / 1e6,
                curtail_musd={f"{int(c / 1e3)}k": h * c * settings.YEARS / 1e6 for c in CURTAIL_USD_H})


def strip(d):
    return {k: v for k, v in d.items() if not k.startswith("_")}


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time()
    FLOORS = (0.0, 0.5, 0.6, 0.7, 0.8, 0.9)
    duties = {(f, r): make_duty(f, r, settings=settings) for r in (False, True) for f in FLOORS}
    print("duties %.0f s, N_GPU %.0f" % (time.time() - t0, N_GPU), flush=True)
    for key, d in duties.items():
        print(key, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in strip(d).items()}, flush=True)

    TAUS = (0.3e-3, 3e-3, 30e-3, 300e-3, 1.0)
    TAPES = (5.0, 15.0, 24.0, 30.0)
    jobs = [(k, 3e-3, 24.0) for k in duties]                                     # central SMES on every duty
    for key in ((0.0, False), (0.0, True)):
        jobs += [(key, tau, tp) for tau in TAUS for tp in TAPES if not (tau == 3e-3 and tp == 24.0)]
    args = [(smes_in(duties[k], settings=settings), tau, tp, 1) for k, tau, tp in jobs]
    with Pool(6) as pool:
        sm = pool.map(partial(smes_opt, settings=settings), args)
    SMES = {(k, tau, tp): r for (k, tau, tp), r in zip(jobs, sm)}
    print("SMES done %.0f s" % (time.time() - t0), flush=True)

    SC_PRICES = (7000.0, 12000.0, 19200.0, 25000.0)
    LFP_BR = {"price": (150.0, 200.0, 280.0), "efc": (4000.0, 6000.0, 10000.0), "k": (1.0, 1.13, 1.25)}
    out = {"assumptions": dict(ME=settings.ME, MP=settings.MP, MULT=settings.MULT, YEARS=settings.YEARS, ELEC=settings.ELEC, PUE_WASTE=PUE_WASTE, N_GPU=N_GPU,
                               rack_J_per_gpu=RACK_J_PER_GPU, rack_usable=RACK_USABLE, lfp_pcs_frac=LFP_PCS_FRAC),
           "duties": [], "brackets": {}}
    burn_usd_h = duties[(BURN_FLOOR, True)]["waste_MW"] * 1e3 * PUE_WASTE * settings.ELEC
    dt_sc = reliability.downtime_h_yr("supercap")
    out["assumptions"].update(burn_usd_per_h=burn_usd_h, curtail_usd_per_h=CURTAIL_USD_H, cryo_unit_kW=CRYO_UNIT_KW,
                              supercap_lfp_downtime_h_yr=dt_sc)
    for key, d in duties.items():
        row = dict(strip(d))
        row["smes"] = SMES[(key, 3e-3, 24.0)]
        row["supercap"] = {f"{h}@{int(p)}": supercap(d, p, h, settings=settings) for h in SC_HYP for p in SC_PRICES}
        row["lfp"] = {f"p{int(p)}_efc{int(n)}_k{k}": lfp(d, p, n, k, settings=settings) for p in LFP_BR["price"] for n in LFP_BR["efc"] for k in LFP_BR["k"]}
        row["lfp_shared_marginal"] = {f"k{k}": lfp_shared_marginal(d, k=k, settings=settings) for k in LFP_BR["k"]}
        n_cc = math.ceil(row["smes"]["wallplug_kW"] / CRYO_UNIT_KW) + 1
        row["downtime"] = {"smes": {**downtime(reliability.downtime_h_yr("smes", n_cc), burn_usd_h, settings=settings), "n_cryocoolers": n_cc},
                           "supercap": downtime(dt_sc, burn_usd_h, settings=settings), "lfp": downtime(dt_sc, burn_usd_h, settings=settings)}
        out["duties"].append(row)
        c = row["supercap"]["k1.5@12000"]["tco_musd"]; l = row["lfp"]["p200_efc6000_k1.0"]["tco_musd"]
        print(f"floor {key[0]:.1f} rack {key[1]!s:5}  waste ${row['waste_musd_20yr']:5.1f}M  E {row['E_range_MJ']:5.1f} MJ "
              f"P {row['P_peak_MW']:5.1f} MW | SMES {row['smes']['tco_musd']:5.1f}  SC(k1.5,12k) {c:5.1f}  LFP(central) {l:5.1f}", flush=True)
    for key in ((0.0, False), (0.0, True)):
        out["brackets"][f"floor{key[0]}_rack{key[1]}"] = {f"tau{tau*1e3:g}ms_tape{tp:g}": SMES[(key, tau, tp)] for tau in TAUS for tp in TAPES}
    # converter bases on the central duty (CONVERTER.md)
    dc = duties[(0.0, True)]; out["bases"] = {}
    with Pool(6) as pool:
        bs = pool.map(partial(smes_opt, settings=settings), [(smes_in(dc, settings=settings), 3e-3, 24.0, s, 1.0, b) for b in ("whole", "dcbus") for s in (1, 2)])
    for i, b in enumerate(("split", "whole", "dcbus")):
        basis_settings = replace(settings, PCS_BASIS=b)
        sms = [SMES[((0.0, True), 3e-3, 24.0)]] if b == "split" else [r for r in bs[2 * i - 2:2 * i] if r["feasible"]]
        out["bases"][b] = dict(smes=min(sms, key=lambda r: r["tco_musd"]),
                               supercap={f"{h}@{int(p)}": supercap(dc, p, h, settings=basis_settings) for h in SC_HYP for p in SC_PRICES})

    (output_dir / "ai_smoothing.json").write_text(json.dumps(out, indent=1, default=float))
    print("done %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    raise SystemExit("Use smes study run ai_smoothing --output-dir /absolute/new-run")
