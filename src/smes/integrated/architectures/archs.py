"""Competing magnet architectures. Each `evaluate_*` maps a design vector to hardware, losses, constraints and cost
using common.py, so the only differences between architectures are physics and geometry.

A  toroid, REBCO 20 K, welded case          integrated/model.py (Code_Aster-calibrated), via ai_smoothing.smes_opt
F  force-balanced coil                      the toroid optimiser with conductor x FBC_COND and structure x FBC_STRUCT
B  unshielded solenoid family               filament engine; fenced 0.5 mT zone priced as land
C  actively shielded solenoid pair          filament engine; outer coil cancels the dipole
D  N factory-built shielded modules         C at E/N with per-unit cryo, leads, controls and a learning curve
E  iron-bounded air gap, cold coil          analytic gap + laminated warm iron with core loss
E' iron-bounded air gap, warm copper coil   same with I2R loss and no cryogenics
"""
import math

import numpy as np

from smes.integrated.architectures import axisym as X
from smes.integrated.architectures import common as C
from smes.integrated.architectures.common import M, MU0, P
from smes.integrated.parameters import DEFAULTS

LOAD_FRAC = 0.70                    # operating fraction of Ic, same as the toroid default
SIGMA_Z_ALLOW = 120e6               # ASSUMED transverse compressive limit on the winding pack (Pa)
SIGMA_R_ALLOW_REBCO = 15e6          # REBCO c-axis delamination limit (Pa; commercial tapes 10-30 MPa)
SIGMA_R_ALLOW_WIRE = 40e6           # round-wire epoxy-impregnated transverse tensile limit (Pa)
PACK_FILL_MIN = 0.75                # minimum structural+conductor fill of the winding box (<=25% spacer/cooling void)
FBC_COND, FBC_STRUCT = 1.75, 0.40   # L02 / literature: force-balanced coils need 1.5-2x conductor for ~0.4x structure
STRUCT = {
    # density, static allowable (Pa), fatigue-range allowable at the life (Pa) as a function of cycles
    "steel": dict(rho=7900.0, usd=lambda settings=DEFAULTS: settings.steel_strip_usd_kg, static=500e6,
                  frange=lambda N: M.iiw_allow(N, fat=90.0) * 1e6),           # IIW FAT 90 structural joint/clamp class
    "cfrp": dict(rho=1600.0, usd=lambda settings=DEFAULTS: settings.cfrp_usd_kg, static=600e6,
                 frange=lambda N: 300e6),                                      # ASSUMED UD CFRP tension-tension
}
NF = 144                            # filaments per coil; peaks Richardson-extrapolated with NF/4 (axisym.selftest)
V_MAX_V = DEFAULTS.V_MAX_V                       # default dump voltage ceiling (V); wide_band.py widens to 10e3
FENCE_MAX_M = 150.0                 # 0.5 mT fence ceiling (m)


def _lims(names):
    return names


SOL_VARS = [("r1", 0.3, 12.0), ("alpha", 1.01, 3.0), ("beta", 0.02, 4.0), ("I_kA", 2.0, 60.0), ("A_cu_mm2", 0.0, 400.0),
            ("n_sect", 1, 40), ("V_kV", 0.5, V_MAX_V / 1e3), ("n_fil", 1, 60), ("s_min", 0.30, 0.95)]
SHIELD_VARS = [("rho_s", 1.15, 4.0), ("beta_s", 0.3, 3.0), ("t_s", 0.005, 0.5)]


def _geometry(x, shielded, nf=NF):
    r1 = x["r1"]; r2 = r1 * x["alpha"]; h = r1 * x["beta"]
    coils = [X.coil(r1, r2, -h, h, 1.0, nf)]
    if shielded:
        rs1 = x["rho_s"] * r2; rs2 = rs1 * (1 + x["t_s"]); hs = h * x["beta_s"]
        sh = X.coil(rs1, rs2, -hs, hs, 1.0, nf)
        ratio = -np.mean(coils[0]["r"] ** 2) / np.mean(sh["r"] ** 2)
        sh["w"] *= ratio; sh["NI"] = ratio
        coils.append(sh)
    return coils


def _peaks(coils, cd):
    """Per coil: (Beff for Ic, |B| peak, max |Bz r| signed by the coil current, field samples)."""
    out = []
    for c in coils:
        pr, pz, Br, Bz = X.winding_field(coils, c)
        Babs = np.hypot(Br, Bz); sgn = math.copysign(1.0, c["NI"])
        out.append((float(np.max(np.maximum(np.abs(Br), Babs / cd["aniso"]))), float(Babs.max()),
                    float(np.max(np.abs(sgn * Bz * pr))), (pr, pz, Br, Bz, Babs)))
    return out


def _radial_tensile_max(pr, Bz, J_avg, sgn, r1, r2, k_ortho=2.2, nu=0.3):
    """Peak radial tensile (peel) stress (Pa) in a thick pancake winding from 1D axisymmetric orthotropic equilibrium.
    Solves r^2 u'' + r u' - k^2 u = -(1 - nu^2/k^2) r^2 f_r(r) / E_r with sigma_r(r1) = sigma_r(r2) = 0,
    where f_r(r) = J_avg * sgn * Bz_mean(r). Independent of absolute E_r."""
    r_uniq, inv = np.unique(np.round(pr, 9), return_inverse=True)
    fr = np.bincount(inv, weights=J_avg * sgn * Bz) / np.maximum(np.bincount(inv), 1)
    # Build uniform radial grid from r1 to r2 (works even for 1-2 radial filament stations)
    nr = max(len(r_uniq) + 2, 16)
    rg = np.linspace(r1, r2, nr)
    fg = np.full(nr, float(fr[0])) if len(r_uniq) == 1 else np.interp(rg, r_uniq, fr)
    dr = rg[1] - rg[0]
    k2 = k_ortho**2
    # sigma_r = E_r / (1 - nu_rt * nu_tr) * (u' + nu * u / r); work in dimensionless E_r = 1
    A = np.zeros((nr, nr))
    b = np.zeros(nr)
    # Interior nodes: u'' + u'/r - k^2 u / r^2 = -f_r(r) * (1 - nu^2 / k^2)
    c_rhs = 1.0 - (nu**2) / k2
    for i in range(1, nr - 1):
        ri = rg[i]
        A[i, i - 1] = 1.0 / dr**2 - 1.0 / (2.0 * ri * dr)
        A[i, i] = -2.0 / dr**2 - k2 / ri**2
        A[i, i + 1] = 1.0 / dr**2 + 1.0 / (2.0 * ri * dr)
        b[i] = -fg[i] * c_rhs
    # Boundary conditions: sigma_r = 0 -> u' + nu * u / r = 0 (2nd-order one-sided)
    A[0, 0] = -3.0 / (2.0 * dr) + nu / r1
    A[0, 1] = 4.0 / (2.0 * dr)
    A[0, 2] = -1.0 / (2.0 * dr)
    A[-1, -3] = 1.0 / (2.0 * dr)
    A[-1, -2] = -4.0 / (2.0 * dr)
    A[-1, -1] = 3.0 / (2.0 * dr) + nu / r2
    u = np.linalg.solve(A, b)
    du = np.gradient(u, dr, edge_order=2)
    sigma_r = (du + nu * u / rg) / c_rhs
    return float(max(0.0, np.max(sigma_r)))


def evaluate_solenoid(x, duty, cond="REBCO20", struct="steel", shielded=False, nf=NF, stray=True, *, settings=DEFAULTS):
    cd = C.CONDUCTORS[cond]; st = STRUCT[struct]; S_MIN = x["s_min"]; app = M.at_s(duty["app"], S_MIN)
    E_inst = duty["E_u"] / (1 - S_MIN**2)
    coils = _geometry(x, shielded, nf)
    E1 = X.energy(coils)
    if not (E1 > 0):
        return None
    NI = math.sqrt(E_inst / E1)
    coarse = _geometry(x, shielded, max(4, nf // 4))
    for c in coils + coarse:
        c["w"] = c["w"] * NI; c["NI"] *= NI
    # peak quantities converge ~linearly in cell size: Richardson from nf and nf/4 (never below the fine value)
    pk = [tuple(max(f, 2 * f - g) for f, g in zip(F[:3], G[:3])) + (F[3],) for F, G in zip(_peaks(coils, cd), _peaks(coarse, cd))]
    I = x["I_kA"] * 1e3; V = x["V_kV"] * 1e3; ns = int(round(x["n_sect"]))
    N_life = app["cycles_per_yr"] * settings.YEARS
    s_allow = min(st["static"], st["frange"](N_life) / (1 - S_MIN**2))
    V_cond = 0.0; V_cu = 0.0; m_struct = 0.0; cons = {}; Bpk = 0.0; q_ac = 0.0; cu_eddy_W = 0.0; tot_turns = 0.0; A_cu_turn = None
    sr_allow = SIGMA_R_ALLOW_REBCO if cd["df"] is None else SIGMA_R_ALLOW_WIRE
    for j, c in enumerate(coils):
        r1, r2, z1, z2 = c["box"]
        Beff, Bmax, hoop, (pr, pz, Br, Bz, Babs) = pk[j]
        Bpk = max(Bpk, Bmax)
        je = cd["je"](Beff)
        if je <= 0:
            return None
        if cd["df"] is None:
            tapes = max(1, math.ceil(I / (settings.LOAD_FRAC * je * M.W_TAPE * M.T_TAPE)))
            A_c = tapes * M.W_TAPE * M.T_TAPE
        else:
            A_c = I / (settings.LOAD_FRAC * je)                               # conductor cross-section per turn
        A_x = x["A_cu_mm2"] * 1e-6
        Nt = abs(c["NI"]) / I; tot_turns += Nt
        r_mean = 0.5 * (r1 + r2); turn_len = 2 * math.pi * r_mean
        J_avg = abs(c["NI"]) / c["area"]
        f_cond = Nt * (A_c + A_x) / M.FILL / c["area"]
        sgn = math.copysign(1.0, c["NI"])
        f_s = J_avg * hoop / s_allow
        upper = pz >= 0.5 * (z1 + z2)
        Fz = float(np.sum((J_avg * sgn * Br * 2 * math.pi * pr)[upper])) * c["area"] / (2 * upper.sum())
        sigma_z = abs(Fz) / (math.pi * (r2 * r2 - r1 * r1)) / max(1 - f_s, 0.1)
        sigma_r_max = _radial_tensile_max(pr, Bz, J_avg, sgn, r1, r2)
        cons[f"pack_fill_{j}"] = 1 - (f_cond + f_s)
        cons[f"pack_void_{j}"] = (f_cond + f_s) - PACK_FILL_MIN
        cons[f"axial_{j}"] = 1 - sigma_z / settings.SIGMA_Z_ALLOW
        cons[f"radial_delam_{j}"] = 1 - sigma_r_max / sr_allow
        v_cond_j = Nt * A_c * turn_len
        v_cu_j = Nt * A_x * turn_len
        V_cond += v_cond_j; V_cu += v_cu_j
        m_struct += f_s * c["area"] * turn_len * st["rho"] * 1.15     # +15% bobbin / supports
        if cd["df"] is None:
            # Filament-wise Brandt hysteresis (avoids Jensen underestimate on |Br|^4)
            q_cell = float(np.mean([C.ac_loss_per_m3_cycle(cond, 0.5 * (1 - S_MIN) * abs(br), 0.5 * (1 - S_MIN) * ba, Beff, x["n_fil"], settings=settings)
                                    for br, ba in zip(Br, Babs)]))
            q_ac += q_cell * v_cond_j
        else:
            Bm_perp = 0.5 * (1 - S_MIN) * float(np.mean(np.abs(Br)))
            Bm_abs = 0.5 * (1 - S_MIN) * float(np.mean(Babs))
            q_ac += C.ac_loss_per_m3_cycle(cond, Bm_perp, Bm_abs, Beff, x["n_fil"], settings=settings) * v_cond_j
        # Laminated co-wound Cu stabilizer eddy-current heating (1 mm insulated strips)
        Br_rms = float(np.sqrt(np.mean(Br**2)))
        Bz_rms = float(np.sqrt(np.mean(Bz**2)))
        cu_eddy_W += C.cu_eddy_watts(v_cu_j, Br_rms, Bz_rms, cd["T"], float(np.mean(Babs)), app, S_MIN)
        A_cu_turn = min(A_cu_turn, A_c * cd["cu"] + A_x) if A_cu_turn is not None else (A_c * cd["cu"] + A_x)
    ac_W = C.ac_watts(q_ac, 1.0, app, round_wire=(cd["df"] is not None), s_min=S_MIN) + cu_eddy_W
    # cryostat: one annular vessel spanning all coils, 0.15 m clearances
    r_in = max(coils[0]["box"][0] - 0.15, 0.0); r_out = max(c["box"][1] for c in coils) + 0.15
    H = 2 * max(c["box"][3] for c in coils) + 0.3
    A_cryo = 2 * math.pi * (r_in + r_out) * H + 2 * math.pi * (r_out**2 - r_in**2)
    cr = C.cryo(ac_W, cd["T"], I, A_cryo, n_joints=len(coils) * (ns + 1), settings=settings)   # two terminals, and one joint between sections
    T_hot, tau = C.hot_spot(I, E_inst, ns, V, A_cu_turn, settings.t_det_rebco if cond.startswith("REBCO") else settings.t_det_cowound, B_T=Bpk, T0=cd["T"], settings=settings)
    R_ax, R_eq = X.stray_radius(coils) if stray else (0.0, 0.0)
    nf = max(1, int(round(x["n_fil"])))
    cond_usd = V_cond * cd["usd"](settings) * (1 + (M.STRIATION_PREMIUM if (cd["df"] is None and nf > 1) else 0))
    parts = dict(conductor=cond_usd, winding=cond_usd * settings.WIND_FAB, copper=V_cu * 8960 * settings.cu_usd_kg, structure=m_struct * st["usd"](settings),
                 cryostat=A_cryo * settings.CRYOSTAT_USD_PER_M2, land=math.pi * R_eq**2 * settings.land_usd_m2)
    cons.update(power=V * S_MIN * I / duty["P"] - 1, hot_spot=1 - T_hot / M.T_HOT_MAX, dump_voltage=1 - V / settings.V_MAX_V,
                fence=1 - R_eq / FENCE_MAX_M)
    return dict(parts=parts, V_V=V, P_W=duty["P"], s_min=S_MIN, thru=app["thru_kWh_yr"] * duty.get("share", 1.0), wallplug_W=cr["wallplug"], cryo_capex=cr["capex"], n_sect=ns,
                constraints=cons, B_peak_T=Bpk, E_MJ=E_inst / 1e6, NI_MA=NI / 1e6, turns=tot_turns,
                cond_km_equiv=V_cond / (M.W_TAPE * M.T_TAPE) / 1e3 if cd["df"] is None else V_cond * 1e6 / 1e3,
                cond_m3=V_cond, struct_t=m_struct / 1e3, ac_loss_W=ac_W, Q_cold_W=cr["Q_cold"],
                fence_m=(R_ax, R_eq), T_hot_K=T_hot, tau_dump_s=tau, A_cryo_m2=A_cryo,
                dims_m=[[round(v, 3) for v in c["box"]] for c in coils])


def units_rollup(r, n_units=1, *, settings=DEFAULTS):
    """Aggregate n identical factory-built modules (each sized for E/n, P/n) with a learning curve."""
    if r is None:
        return None
    lr = settings.learn_pr ** math.log2(n_units) if n_units > 1 else 1.0
    parts = {}
    for k, v in r["parts"].items():
        if k == "conductor" and "winding" in r["parts"]:   # tape priced separately: bought, no learning
            parts[k] = n_units * v
        elif k == "conductor":                   # material is bought, winding fabrication learns
            fab = v * settings.WIND_FAB / (1 + settings.WIND_FAB)
            parts[k] = n_units * (v - fab + fab * lr)
        elif k in ("winding", "structure", "cryostat"):
            parts[k] = n_units * v * lr
        else:
            parts[k] = n_units * v
    out = C.rollup(parts, r["P_W"] * n_units, r["wallplug_W"] * n_units, r["cryo_capex"] * n_units,
                   r["n_sect"] * n_units, r["s_min"], r["thru"] * n_units, n_units=n_units, V_V=r.get("V_V"), settings=settings)
    return {**r, **out, "n_units": n_units, "feasible": all(v >= 0 for v in r["constraints"].values())}


# ------------------------------------------------------------------ iron-bounded air gap
IRON_VARS = [("B_g", 0.3, 2.2), ("gamma", 0.03, 1.0), ("B_fe", 0.6, 1.7), ("I_kA", 2.0, 60.0), ("A_cu_mm2", 0.0, 400.0),
             ("n_sect", 1, 40), ("V_kV", 0.5, V_MAX_V / 1e3), ("J_cu_A_mm2", 0.1, 4.0), ("s_min", 0.30, 0.95)]
RHO_FE, K_HYST = 7650.0, 0.0073     # J/kg/cycle at 1 T amplitude, Steinmetz exponent 1.6 (ASSUMED, NGO steel)
RHO_CU_300 = 1.72e-8
WATER_USD_PER_W = 0.20              # ASSUMED warm heat-rejection capex


def evaluate_irongap(x, duty, cond="NbTi_4K", *, settings=DEFAULTS):
    S_MIN = x["s_min"]; app = M.at_s(duty["app"], S_MIN); E_inst = duty["E_u"] / (1 - S_MIN**2)
    Bg, g_ap, Bfe = x["B_g"], x["gamma"], x["B_fe"]
    u = Bg**2 / (2 * MU0)
    a_p = (E_inst / (u * g_ap * (1 + 0.5 * g_ap))) ** (1 / 3)        # fringe adds ~gap/2 of energy volume
    g = g_ap * a_p
    NI = 1.05 * Bg * g / MU0                                           # +5% iron MMF
    phi = Bg * a_p**2 * (1 + g_ap)                                     # gap + leakage flux through the yoke
    A_y = phi / Bfe
    I = x["I_kA"] * 1e3; V = x["V_kV"] * 1e3; ns = int(round(x["n_sect"]))
    cons = {}
    if cond == "copper":
        A_coil = NI / (x["J_cu_A_mm2"] * 1e6 * 0.8)
    else:
        cd = C.CONDUCTORS[cond]; je = cd["je"](Bg)
        A_c = I / (settings.LOAD_FRAC * je); A_x = x["A_cu_mm2"] * 1e-6
        A_coil = (NI / I) * (A_c + A_x) / M.FILL * 1.1                 # +10% coil case / spacers
    s_c = math.sqrt(A_coil)
    turn_len = 4 * (a_p + s_c)
    w_y = A_y / a_p
    l_path = 2 * (a_p + 2 * s_c + w_y) + 2 * (g + 2 * s_c)
    m_fe = RHO_FE * (A_y * l_path + 2 * a_p**2 * s_c)
    Bm_fe = 0.5 * (1 - S_MIN) * Bfe
    core_W = K_HYST * Bm_fe**1.6 * m_fe * app["cycles_per_yr"] / 3.156e7 * app["duty_mult"]
    if cond == "copper":
        V_cu = NI * turn_len / (x["J_cu_A_mm2"] * 1e6)
        warm = RHO_CU_300 * (x["J_cu_A_mm2"] * 1e6) ** 2 * V_cu         # DC bias current always flows
        parts = dict(conductor=V_cu * 8960 * settings.cu_usd_kg * (1 + settings.WIND_FAB), iron=m_fe * settings.iron_usd_kg,
                     cooling=(warm + core_W) * WATER_USD_PER_W)
        wp, cc, Thot = 0.0, 0.0, 0.0
        cons.update(power=V * S_MIN * I / duty["P"] - 1, dump_voltage=1 - V / settings.V_MAX_V)
        extra = dict(warm_loss_W=warm + core_W)
    else:
        V_cond = (NI / I) * A_c * turn_len
        q = C.ac_loss_per_m3_cycle(cond, 0.5 * (1 - S_MIN) * Bg * 0.5, 0.5 * (1 - S_MIN) * Bg, Bg, 20, settings=settings) * V_cond
        ac_W = C.ac_watts(q, 1.0, app, round_wire=(cd["df"] is not None), s_min=S_MIN)
        A_cryo = 2 * 2 * turn_len * (s_c + 0.3) * 2                    # two pole coils, rectangular annular vessels
        cr = C.cryo(ac_W, cd["T"], I, A_cryo, n_joints=ns + 1, settings=settings)
        Thot, tau = C.hot_spot(I, E_inst, ns, V, A_c * cd["cu"] + A_x, settings.t_det_rebco if cond.startswith("REBCO") else settings.t_det_cowound, B_T=Bg, T0=cd["T"], settings=settings)
        parts = dict(conductor=V_cond * cd["usd"](settings), winding=V_cond * cd["usd"](settings) * settings.WIND_FAB, copper=(NI / I) * A_x * turn_len * 8960 * settings.cu_usd_kg,
                     iron=m_fe * settings.iron_usd_kg, cryostat=A_cryo * settings.CRYOSTAT_USD_PER_M2,
                     cooling=core_W * WATER_USD_PER_W)
        wp, cc = cr["wallplug"], cr["capex"]
        cons.update(power=V * S_MIN * I / duty["P"] - 1, hot_spot=1 - Thot / M.T_HOT_MAX, dump_voltage=1 - V / settings.V_MAX_V)
        extra = dict(warm_loss_W=core_W)
    cons["iron_sat"] = 1 - Bfe / 1.7
    return dict(parts=parts, V_V=V, P_W=duty["P"], s_min=S_MIN, thru=app["thru_kWh_yr"] * duty.get("share", 1.0), wallplug_W=wp, cryo_capex=cc, n_sect=ns, constraints=cons,
                iron_t=m_fe / 1e3, gap_m=g, pole_m=a_p, NI_MA=NI / 1e6, core_loss_kW=core_W / 1e3, T_hot_K=Thot,
                E_MJ=E_inst / 1e6, **extra)


def finish(r, n_units=1, *, settings=DEFAULTS):
    if r is None:
        return None
    if n_units > 1 or "warm_loss_W" not in r:
        return units_rollup(r, n_units, settings=settings)
    out = C.rollup(r["parts"], r["P_W"], r["wallplug_W"], r["cryo_capex"], r["n_sect"], r["s_min"], r["thru"], warm_loss_W=r["warm_loss_W"], V_V=r.get("V_V"), settings=settings)
    return {**r, **out, "n_units": 1, "feasible": all(v >= 0 for v in r["constraints"].values())}
