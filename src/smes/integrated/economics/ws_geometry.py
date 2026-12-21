"""Geometry workstream: does a different magnet shape close the SMES-vs-supercap gap?

Same duty, same converter path, same cost roll-up (common.rollup) as the central case in RESULTS.md (REBCO 20 K, $18/m, mf 1,
V_MAX at its default). Only the magnet changes. Cases:
  1. REBCO solenoid, height/radius (beta) swept, everything else re-optimised (archs.evaluate_solenoid).
  2. Solenoid with an active shield coil (archs.evaluate_solenoid shielded=True).
  3. Split into n smaller solenoids (archs.units_rollup, learning curve on fabrication).
  4. Toroid with n = 12 / 18 / 24 coils (model.evaluate physics: magpylib field surrogate, worst-angle REBCO Ic,
     Code_Aster-calibrated case stress), priced with the same parts and roll-up as the solenoid.
  5. Force-balanced coil (helical toroid): toroid tape x FBC_COND, structure x FBC_STRUCT (archs constants, literature band).
For each: tape km, peak field, structure mass vs virial floor, cryostat area, stray field at 10 / 50 m, 20-yr cost.
  W.main(output_dir=...) -> geometry.json + printed table.
"""
import json, math, time, warnings
from pathlib import Path
import numpy as np
from scipy.optimize import differential_evolution
warnings.filterwarnings("ignore")
from smes.integrated import model as M
from smes.integrated.architectures import archs as A, common as C
from smes.integrated.economics import global_sensitivity as G, crossover as X

MU0 = 4e-7 * math.pi
SC_TCO = 17.03                      # $M, central supercap (RESULTS.md, sourced from decomp.py)
MAXITER = 40


def _ctx():
    p = {**X.CEN, "magnet_factor": 1.0}
    s = G.parameters(p)
    d = G.base("central")
    E_u, Pw = s.ME * d["E_range_MJ"], s.MP * d["P_peak_MW"]
    app, _, _ = G.AS.smes_app(E_u, Pw, d["_e"], s.TAU_COUPLING, s.MP * d["thru_GWh_yr"] * 1e6, settings=s)
    return s, dict(E_u=E_u * 1e6, P=Pw * 1e6, app=app)


def _virial_floor_t(E_J, settings):
    """Minimum structure mass, all-tension members at the fatigue-limited allowable (virial theorem, Q = 1)."""
    st = A.STRUCT["steel"]
    return st["rho"] * E_J / st["static"] / 1e3, st


def _stray_solenoid(dims, NI):
    """Axial and equatorial |B| at 10 m and 50 m from the dipole moment (far field, exact to <2 % beyond 5 radii)."""
    r1, r2 = dims[0][0], dims[0][1]
    m = NI * math.pi * (r1 * r1 + r1 * r2 + r2 * r2) / 3
    if len(dims) > 1:                                   # shield coil carries the opposite moment (archs sets ratio so the dipole cancels)
        return {"10m_uT": None, "50m_uT": None, "note": "dipole cancelled by design; residual is the quadrupole"}
    return {f"{d}m_uT": round(MU0 * m / (2 * math.pi * d**3) * 1e6, 1) for d in (10, 50)}


def _sol_job(fixed, duty, settings, shielded=False, n_units=1):
    vars_ = A.SOL_VARS + (A.SHIELD_VARS if shielded else [])
    vars_ = [(n, lo, settings.V_MAX_V / 1e3 if n == "V_kV" else hi) for n, lo, hi in vars_ if n not in fixed]
    dd = dict(duty, E_u=duty["E_u"] / n_units, P=duty["P"] / n_units)

    def ev(v):
        x = {**fixed, **{n: q for (n, _, _), q in zip(vars_, v)}}
        return x, A.finish(A.evaluate_solenoid(x, dd, "REBCO20", "steel", shielded=shielded, settings=settings), n_units, settings=settings)

    def f(v):
        try:
            return C.penalised(ev(v)[1])
        except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
            return 1e9
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in vars_], seed=1, maxiter=MAXITER, popsize=8, tol=1e-6, polish=False)
    x, r = ev(res.x)
    return x, r


def _sol_row(name, x, r, settings, n_units=1):
    E_J = r["E_MJ"] * 1e6 * n_units
    floor, _ = _virial_floor_t(E_J, settings)
    st = _stray_solenoid(r["dims_m"], r["NI_MA"] * 1e6) if n_units == 1 else {"note": f"{n_units} units; depends on layout"}
    viol = -min(0.0, min(r["constraints"].values()))
    return dict(case=name, beta_h_over_r=round(x.get("beta", float("nan")), 3), tape_km=round(r["cond_km_equiv"] * n_units, 1),
                B_peak_T=round(r["B_peak_T"], 2), struct_t=round(r["struct_t"] * n_units, 2), virial_floor_t=round(floor, 2),
                A_cryo_m2=round(r["A_cryo_m2"] * n_units, 1), fence_0p5mT_m=[round(v, 1) for v in r["fence_m"]], stray=st,
                land_musd=round(r["cost_musd"].get("land", 0.0) * n_units, 3),
                magnet_musd=round(settings.MULT * sum(r["cost_musd"][k] for k in ("conductor", "winding", "copper", "structure", "cryostat", "land")), 3),
                tco_musd=round(float(r["tco_musd"]), 3), gap_musd=round(float(r["tco_musd"]) - SC_TCO, 3), max_violation=round(viol, 4),
                x={k: round(float(v), 4) for k, v in x.items()})


def _toroid(n, base_x, duty, settings):
    """Toroid sized for the same stored energy, current, current floor, voltage and sections as the optimum solenoid."""
    s = base_x["s_min"]; app = dict(M.at_s(duty["app"], s)); app["E_usable_MJ"] = duty["E_u"] / 1e6
    fixed = dict(I_kA=base_x["I_kA"], n=n, n_sect=n, V_kV=base_x["V_kV"], n_fil=base_x["n_fil"], A_cu_mm2=base_x["A_cu_mm2"], detect="rebco")
    vars_ = [("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("aspect", 1.5, 20.0), ("t_case_mm", 5.0, 150.0)]
    drop = ("power", "dump_voltage") + (("stress_fit_n",) if n < 17 else ())

    def ev(v):
        x = {**fixed, **{nm: q for (nm, _, _), q in zip(vars_, v)}}
        t = M.evaluate(x, app, settings=settings)
        nf = max(1, int(round(x["n_fil"]))); I = x["I_kA"] * 1e3
        cond = t["tape_km"] * 1e3 * settings.tape_usd_m * (1 + (M.STRIATION_PREMIUM if nf > 1 else 0))
        pr = t["pack_mm"][0] / 1e3; tc = x["t_case_mm"] / 1e3
        A_cryo = 4 * math.pi**2 * t["R_m"] * (t["a_m"] + pr / 2 + tc + 0.15)
        cu_len = t["N"] * 2 * math.pi * t["a_m"]
        parts = dict(conductor=cond, winding=cond * settings.WIND_FAB, copper=x["A_cu_mm2"] * 1e-6 * cu_len * 8960 * settings.cu_usd_kg,
                     structure=t["struct_t"] * 1e3 * A.STRUCT["steel"]["usd"](settings), cryostat=A_cryo * settings.CRYOSTAT_USD_PER_M2, land=0.0)
        cr = C.cryo(t["ac_loss_W"], 20, I, A_cryo, n_joints=n * 2, settings=settings)
        out = C.rollup(parts, duty["P"], cr["wallplug"], cr["capex"], x["n_sect"], s, app["thru_kWh_yr"], V_V=x["V_kV"] * 1e3, settings=settings)
        T_hot, _ = C.hot_spot(I, t["L_H"] * I * I / 2, x["n_sect"], x["V_kV"] * 1e3, t["tapes_per_turn"] * M.CU_PER_TAPE + x["A_cu_mm2"] * 1e-6, settings.t_det_rebco)
        cons = {k: v for k, v in t["constraints"].items() if k not in drop}
        cons["hot_spot"] = 1 - T_hot / M.T_HOT_MAX
        cons["energy"] = t["E_MJ"] * 1e6 * (1 - s * s) / duty["E_u"] - 1
        return x, t, parts, A_cryo, {**out, "constraints": cons}

    def f(v):
        try:
            return C.penalised(ev(v)[4])
        except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
            return 1e9
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in vars_], seed=1, maxiter=MAXITER, popsize=10, tol=1e-6, polish=False)
    return ev(res.x)


def _tor_row(name, x, t, parts, A_cryo, r, settings, tape_mult=1.0, struct_mult=1.0):
    parts = dict(parts, conductor=parts["conductor"] * tape_mult, winding=parts["winding"] * tape_mult, structure=parts["structure"] * struct_mult)
    I = x["I_kA"] * 1e3
    cr = C.cryo(t["ac_loss_W"] * tape_mult, 20, I, A_cryo, n_joints=x["n"] * 2, settings=settings)
    out = C.rollup(parts, r_P[0], cr["wallplug"], cr["capex"], x["n_sect"], x_s[0], r_P[1], V_V=x["V_kV"] * 1e3, settings=settings)
    floor, _ = _virial_floor_t(t["E_MJ"] * 1e6, settings)
    viol = -min(0.0, min(r["constraints"].values()))
    # unavoidable one-turn poloidal loop of a helically advancing winding (cancelled if the winding is counter-wound)
    m1 = I * math.pi * t["R_m"] ** 2
    return dict(case=name, tape_km=round(t["tape_km"] * tape_mult, 1), B_peak_T=round(t["B_peak_T"], 2), B_perp_T=round(t["B_perp_T"], 2),
                struct_t=round(t["struct_t"] * struct_mult, 2), virial_floor_t=round(floor, 2), A_cryo_m2=round(A_cryo, 1),
                R_m=round(t["R_m"], 2), a_m=round(t["a_m"], 2), E_MJ=round(t["E_MJ"], 1),
                stray={f"{d}m_uT_one_turn": round(MU0 * m1 / (2 * math.pi * d**3) * 1e6, 3) for d in (10, 50)},
                magnet_musd=round(settings.MULT * sum(parts.values()) / 1e6, 3), tco_musd=round(out["tco_musd"], 3),
                gap_musd=round(out["tco_musd"] - SC_TCO, 3), max_violation=round(viol, 4),
                x={k: (round(float(v), 4) if not isinstance(v, str) else v) for k, v in x.items()})


r_P, x_s = [None, None], [None]


def main(*, output_dir):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time(); settings, duty = _ctx(); rows = []
    # 1. solenoid, free and at fixed height/radius
    xb, rb = _sol_job({}, duty, settings)
    rows.append(_sol_row("solenoid, free optimum (baseline)", xb, rb, settings))
    for beta in (0.1, 0.5, 1.0, 2.0, 4.0):
        x, r = _sol_job({"beta": beta}, duty, settings)
        rows.append(_sol_row(f"solenoid, h/r1 = {beta}", x, r, settings))
    # 2. active shield
    x, r = _sol_job({}, duty, settings, shielded=True)
    rows.append(_sol_row("solenoid + active shield coil", x, r, settings))
    # 3. distributed
    for nu in (2, 4, 8):
        x, r = _sol_job({}, duty, settings, n_units=nu)
        rows.append(_sol_row(f"{nu} small solenoids", x, r, settings, n_units=nu))
    # 4/5. toroids at the baseline converter operating point
    r_P[:] = [duty["P"], M.at_s(duty["app"], xb["s_min"])["thru_kWh_yr"]]; x_s[0] = xb["s_min"]
    for n in (12, 18, 24):
        x, t, parts, A_cryo, r = _toroid(n, xb, duty, settings)
        rows.append(_tor_row(f"toroid, {n} coils" + (" (stress fit extrapolated)" if n < 17 else ""), x, t, parts, A_cryo, r, settings))
        if n == 18:
            rows.append(_tor_row("force-balanced helical (18-coil toroid x FBC factors)", x, t, parts, A_cryo, r, settings, A.FBC_COND, A.FBC_STRUCT))
    # stray-field cost bracket for the baseline solenoid: exclusion to 0.1 mT at $500/m2 (guess, urban site)
    b = rows[0]; m = rb["NI_MA"] * 1e6 * math.pi * sum(v * w for v, w in [(rb["dims_m"][0][0], rb["dims_m"][0][0]), (rb["dims_m"][0][0], rb["dims_m"][0][1]), (rb["dims_m"][0][1], rb["dims_m"][0][1])]) / 3
    r01 = (MU0 * m / (4 * math.pi) / 1e-4) ** (1 / 3)          # equatorial 0.1 mT radius, dipole
    stray_bracket = dict(radius_0p1mT_eq_m=round(r01, 1), land_musd_at_500=round(settings.MULT * math.pi * r01**2 * 500 / 1e6, 3))
    res = dict(sc_tco_musd=SC_TCO, rows=rows, stray_bracket=stray_bracket, runtime_s=round(time.time() - t0))
    (out / "geometry.json").write_text(json.dumps(res, indent=1, default=float))
    for r in rows:
        print(f"{r['case']:<58} tape {r['tape_km']:6.1f} km  Bpk {r['B_peak_T']:5.2f}  struct {r['struct_t']:6.2f} t (floor {r['virial_floor_t']:.2f})  "
              f"cryostat {r['A_cryo_m2']:6.1f} m2  magnet ${r['magnet_musd']:.2f}M  TCO ${r['tco_musd']:.2f}M  gap {r['gap_musd']:+.2f}  viol {r['max_violation']}  stray {r['stray']}")
    print(stray_bracket, f"{res['runtime_s']} s")
    return res
