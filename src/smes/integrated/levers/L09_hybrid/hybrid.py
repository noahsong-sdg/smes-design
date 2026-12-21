"""Lever 9: hybrid storage. SMES takes the high-frequency share of the AI-training storage power, a supercap or
battery takes the slow share. Spectral split at crossover fc (complementary 1st-order causal filters).

  .venv/bin/python integrated/levers/L09_hybrid/hybrid.py  -> hybrid.json, hybrid.png (this folder)

Read-only use of integrated/model.py. Load trace regenerated exactly as load_profile.py (seed 42, 1 kHz, 20 min).
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rainflow
from scipy.optimize import differential_evolution

HERE = evidence_dir("L09_hybrid")
ROOT = PROJECT_ROOT
from smes.integrated import model as M  # noqa: E402
from smes.engineering import aging  # noqa: E402  (repo supercap calendar-aging rule)

# ------------------------------------------------------------------ load trace (verbatim from load_profile.py)
rng = np.random.default_rng(42)
FS, T_END = 1000, 1200.0
dt = 1 / FS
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
P = np.convolve(P, np.ones(20) / 20, mode="same")
P_load = 0.5e6 + 20e6 * P

# ------------------------------------------------------------------ total storage power, ideal (unconstrained) store
# Same controller as load_profile.py (0.2 Hz LP, 10 MW/s ramp limit, 8 MW SoC correction) but on stored energy,
# so the total storage duty does not depend on which technology delivers it.
a_lp = dt / (dt + 1 / (2 * math.pi * 0.2)); RAMP = 10e6
Pf = Pg = P_load[0]; E = 0.0; Ps = np.empty_like(t)
for n in range(t.size):
    Pf += a_lp * (P_load[n] - Pf)
    Pg += max(-RAMP * dt, min(RAMP * dt, Pf - 0.4 * E - Pg))   # E<0 (discharged) -> draw more from grid (E is energy relative to start); 8 MW per 20 MJ
    Ps[n] = P_load[n] - Pg
    E -= Ps[n] * dt
PER_YR = 3.156e7 / T_END


def split(fc):
    """slow = causal 1st-order LP of Ps at fc; fast = Ps - slow (complementary: they sum to Ps exactly)."""
    if fc <= 0:
        return np.zeros_like(Ps), Ps.copy()
    if fc == np.inf:
        return Ps.copy(), np.zeros_like(Ps)
    b = dt / (dt + 1 / (2 * math.pi * fc)); s = np.empty_like(Ps); y = 0.0
    for n in range(Ps.size):
        y += b * (Ps[n] - y); s[n] = y
    return Ps - s, s


def duty(p):
    e = -np.cumsum(p) * dt
    return dict(E_range=float(e.max() - e.min()), P_peak=float(np.abs(p).max()), e=e,
                thru_J_yr=float(np.sum(np.abs(p)) * dt * PER_YR / 2))


TOT = duty(Ps)
ME = 40e6 / TOT["E_range"]          # energy margin that makes the trace map onto the 40 MJ-usable baseline spec
MP = 20e6 / TOT["P_peak"]           # same for power (20 MW baseline)

# ------------------------------------------------------------------ SMES share via the integrated model
VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
        ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60)]
DETECT = {"ai_smoothing": "cowound", "orbital_dc": "plain"}   # best detection option per app in optimize.json


def q_cycle(dI_frac, period, Bm_full, Ic):
    Bm = Bm_full * dI_frac / 0.5
    q_h = 40 * M.brandt_q(Ic / 40, M.W_TAPE / 40, Bm)
    wt = 2 * math.pi / max(period, 1e-3) * M.TAU_COUPLING
    return q_h + (Bm**2 / M.MU0) * 2 * math.pi * 2 * wt / (1 + wt**2) * (M.W_TAPE * M.T_TAPE)


def ac_duty_mult(e, E_u, Bm_full, Ic):
    """AC loss of the actual current history vs 5 M full swings/yr at 0.5 Hz (the model's convention)."""
    E_inst = E_u / 0.75; rngE = e.max() - e.min()
    En = E_inst * 0.25 + (E_u - rngE) / 2 + (e - e.min())        # trace centred in the usable window
    I = np.sqrt(En / E_inst)[::10]                                  # I/I0 at 100 Hz
    q = sum(c * q_cycle(r, (i1 - i0) / 100 * 2, Bm_full, Ic) for r, _, c, i0, i1 in rainflow.extract_cycles(I))
    return q * PER_YR / (5e6 * q_cycle(0.5, 2.0, Bm_full, Ic))


CACHE = {}
if (HERE / "hybrid.json").exists() and "--fresh" not in sys.argv:
    _o = json.loads((HERE / "hybrid.json").read_text())
    for _app, _A in _o.get("apps", {}).items():
        CACHE[(_app, 0.0)] = _A["pure"]["SMES"]
        for _r in _A["sweep"]:
            CACHE[(_app, _r["fc"])] = _r["smes"]


def smes_opt(app, E_u_MJ, P_MW, dmult, seed=1, fc=None):
    if fc is not None and (app, fc) in CACHE:
        return CACHE[(app, fc)]
    A = {**M.APPS[app], "E_usable_MJ": E_u_MJ, "P_MW": P_MW, "duty_mult": dmult}
    obj = (lambda r: r["tco_musd"]) if A["objective"] == "tco" else (lambda r: r["mass_t"] + 2.0 * r["volume_m3"])

    def f(v):
        x = {nm: val for (nm, _, _), val in zip(VARS, v)}; x["detect"] = DETECT[app]
        try:
            r = M.evaluate(x, A)
        except (ValueError, ZeroDivisionError, OverflowError):
            return 1e9
        o = obj(r); viol = sum(max(0.0, -c) for c in r["constraints"].values())
        return o * (1 + 20 * viol) + 10 * viol if math.isfinite(o) else 1e9
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in VARS], seed=seed, maxiter=120, popsize=14, tol=1e-7, polish=False)
    x = {nm: float(val) for (nm, _, _), val in zip(VARS, res.x)}; x["detect"] = DETECT[app]
    r = M.evaluate(x, A)
    return dict(tco_musd=r["tco_musd"], mass_t=r["mass_t"], feasible=r["feasible"], E_MJ=r["E_MJ"], B_peak_T=r["B_peak_T"],
                struct_t=r["struct_t"], weld_sf=r["weld_sf"], wallplug_kW=r["wallplug_kW"], x=x)


# ------------------------------------------------------------------ competitors (sources in RESULTS.md)
TECH = {
    # $/kW, $/kWh, Wh/kg (storage, pack level), max power W/kg or C-rate, DoD window, cycles at full depth, depth exponent,
    # calendar yr, storage round-trip efficiency, O&M fraction
    "supercap": dict(c_kW=150, c_kWh=12_000, Wh_kg=2.3, W_kg=1700, C=None, dod=0.75, N_full=1e6, k=1.5, cal=10, eff=0.95, om=0.01),
    "LTO": dict(c_kW=200, c_kWh=700, Wh_kg=89 * 0.7, W_kg=None, C=10, dod=0.9, N_full=20_000, k=1.0, cal=20, eff=0.92, om=0.02),
    "LFP": dict(c_kW=200, c_kWh=250, Wh_kg=165 * 0.7, W_kg=None, C=4, dod=0.9, N_full=6_000, k=1.0, cal=15, eff=0.90, om=0.02),
}
COMP_BOP = 1.15                        # FIDELITY-AUDIT supercap balance-of-plant band 8-25 %, midpoint
YEARS = {"ai_smoothing": 20, "orbital_dc": 10}


def comp_size(tech, d, app, k=None):
    """Cheapest (ai) or lightest (orbital) oversize of a competitor bank for duty d. Miner on rainflow depth spectrum."""
    T = TECH[tech]; k = T["k"] if k is None else k; Y = YEARS[app]
    if d["P_peak"] < 1:
        return dict(tco_musd=0.0, mass_t=0.0, E_kWh=0.0, life_yr=np.inf)
    E_req = ME * d["E_range"] / T["dod"] / 3.6e6                    # kWh
    P_kW = MP * d["P_peak"] / 1e3
    cyc = np.array([(r, c) for r, _, c, *_ in rainflow.extract_cycles(d["e"][::10])])
    best = None
    # supercaps may run derated cell voltage: energy and power per kg scale (V/2.7)^2, calendar life per aging.py rule
    vgrid = (2.7, 2.5, 2.3) if tech == "supercap" else (None,)
    for V, m in [(V, m) for V in vgrid for m in np.geomspace(1, 200, 160)]:
        fV = (V / 2.7) ** 2 if V else 1.0
        Wh_kg = T["Wh_kg"] * fV
        cal = aging.calendar_life_yr(25.0, V) if V else T["cal"]
        E_inst = m * E_req
        if T["C"]:
            E_inst = max(E_inst, P_kW / T["C"])
        else:
            E_inst = max(E_inst, P_kW * 1e3 / (T["W_kg"] * fV) * Wh_kg / 1e3)
        D = np.maximum(cyc[:, 0] / 3.6e6 / E_inst, 1e-4)
        dmg = np.sum(cyc[:, 1] * PER_YR / (T["N_full"] * D ** -k)) + 1 / cal
        life = 1 / dmg; repl = max(0, math.ceil(Y / life - 1e-9) - 1)
        loss_W = d["thru_J_yr"] * MP * (1 - T["eff"]) / 3.156e7
        store_usd = COMP_BOP * T["c_kWh"] * E_inst; pcs_usd = COMP_BOP * T["c_kW"] * P_kW
        capex = store_usd + pcs_usd
        opex = loss_W * 8.76 * 0.10 * (app == "ai_smoothing") + T["om"] * capex
        tco = capex + repl * store_usd + Y * opex
        m_store = E_inst * 1e3 / Wh_kg
        mass = m_store * (1 + repl) + P_kW / M.PCS_KW_PER_KG + M.SPACE_POWER_KG_PER_KW * loss_W / 1e3 * (app == "orbital_dc")
        key = tco if app == "ai_smoothing" else mass
        if best is None or key < best["_key"]:
            best = dict(_key=key, tco_musd=tco / 1e6, mass_t=mass / 1e3, E_kWh=E_inst, oversize=m, life_yr=life, repl=repl, V_cell=V)
    best.pop("_key"); return best


# ------------------------------------------------------------------ sweep
def main():
    FC = [0.003, 0.01, 0.03, 0.1, 0.3, 0.5, 1.0, 3.0]
    # reference field/Ic for the AC-loss multiplier: the baseline ai optimum
    xb = json.loads((PROJECT_ROOT / "studies/magnet/evidence/optimize.json").read_text())["ai_smoothing/cowound"]["x"]
    rb = M.evaluate(xb, "ai_smoothing")
    pr, pa = rb["pack_mm"][0] / 1e3, rb["pack_mm"][1] / 1e3
    rM = M.field_ratios(int(round(xb["n"])), xb["k"], pr / rb["a_m"], pa / rb["a_m"])[2]
    Bm_full = 0.25 * rM * rb["B_id_T"]; Ic = M.ic_tape(rb["B_perp_T"])
    out = {"trace": dict(E_range_MJ=TOT["E_range"] / 1e6, P_peak_MW=TOT["P_peak"] / 1e6, ME=ME, MP=MP,
                         ac_mult_pure=ac_duty_mult(TOT["e"], 40e6, Bm_full, Ic)), "apps": {}}
    print("trace", out["trace"], flush=True)
    for app in ("ai_smoothing", "orbital_dc"):
        key = "tco_musd" if app == "ai_smoothing" else "mass_t"
        pure = {"SMES": smes_opt(app, 40.0, 20.0, out["trace"]["ac_mult_pure"], fc=0.0)}
        for tech in TECH:
            pure[tech] = comp_size(tech, TOT, app)
        rows = []
        for fc in FC:
            fast, slow = split(fc); df, ds = duty(fast), duty(slow)
            Eu = ME * df["E_range"] / 1e6; Pm = MP * df["P_peak"] / 1e6
            sm = smes_opt(app, max(Eu, 0.05), Pm, ac_duty_mult(df["e"], Eu * 1e6, Bm_full, Ic), fc=fc)
            row = dict(fc=fc, fast_E_MJ=Eu, fast_P_MW=Pm, slow_E_MJ=ME * ds["E_range"] / 1e6, slow_P_MW=MP * ds["P_peak"] / 1e6,
                       smes=sm, hybrids={})
            for tech in TECH:
                c = comp_size(tech, ds, app)
                row["hybrids"][f"SMES+{tech}"] = dict(tco_musd=sm["tco_musd"] + c["tco_musd"], mass_t=sm["mass_t"] + c["mass_t"],
                                                     feasible=sm["feasible"], slow=c)
            cf, cs = comp_size("supercap", df, app), comp_size("LTO", ds, app)
            row["hybrids"]["supercap+LTO"] = dict(tco_musd=cf["tco_musd"] + cs["tco_musd"], mass_t=cf["mass_t"] + cs["mass_t"], feasible=True)
            rows.append(row)
            print(app, f"fc {fc:6.3f}  fast {Eu:5.1f} MJ {Pm:5.1f} MW | slow {row['slow_E_MJ']:5.1f} MJ {row['slow_P_MW']:5.1f} MW | "
                  + " ".join(f"{h} {v[key]:.2f}" for h, v in row["hybrids"].items()), flush=True)
        # k-sensitivity of the supercap (the dominant uncertainty in COMPETITIVE-ANALYSIS)
        ksens = {}
        for kk in (1.0, 1.5, 2.0):
            ksens[f"k={kk}"] = {"pure_supercap": comp_size("supercap", TOT, app, k=kk)[key],
                                "best_SMES+supercap": min(r["smes"][key] + comp_size("supercap", duty(split(r["fc"])[1]), app, k=kk)[key]
                                                          for r in rows)}
        out["apps"][app] = dict(metric=key, pure=pure, sweep=rows, supercap_k_sensitivity=ksens)
        print(app, "pure", {k: round(v[key], 2) for k, v in pure.items()}, "k-sens", ksens, flush=True)
    (output_path(Path(HERE / "hybrid.json").name)).write_text(json.dumps(out, indent=1, default=float))

    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for a, (app, d) in zip(ax, out["apps"].items()):
        k = d["metric"]; fcs = [r["fc"] for r in d["sweep"]]
        for h in d["sweep"][0]["hybrids"]:
            a.plot(fcs, [r["hybrids"][h][k] for r in d["sweep"]], "o-", label=h)
        for i, (p, v) in enumerate(d["pure"].items()):
            a.axhline(v[k], ls=":", color=f"C{i + 4}", label=f"pure {p}")
        a.set_xscale("log"); a.set_yscale("log"); a.set_xlabel("crossover fc (Hz)"); a.set_ylabel("TCO $M" if k == "tco_musd" else "mass t")
        a.set_title(app); a.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(output_path(Path(HERE / "hybrid.png").name), dpi=130)


if __name__ == "__main__":
    main()
