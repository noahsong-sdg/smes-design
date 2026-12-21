"""Voltage lever workstream: does a higher (or lower) coil voltage make the central REBCO solenoid cheaper?

Re-optimises the central SMES (mf 1, $18/m tape, central duty, the same solenoid model and objective as
global_sensitivity.one / decomp.py) at forced coil voltages, at forced current floors s, and free, with and without
voltage-dependent cost adders that the baseline model leaves out (ground insulation, MV converter premium, HV
feedthroughs). Writes ws_voltage.json in output_dir.

    W.main(output_dir=...)        ~5 min on 6 workers
"""
import json
import math
import time
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

from scipy.optimize import differential_evolution

from smes.integrated.architectures import archs as A
from smes.integrated.architectures import common as C
from smes.integrated.economics import crossover as X
from smes.integrated.economics import global_sensitivity as G
from smes.integrated import model as M

SC_TCO = 17.03                      # central supercap, $M (RESULTS.md)

# ---- voltage adders (labels: sourced / judgement / guess)
E_DESIGN_V_MM = 10e3        # judgement: design stress of epoxy-glass/polyimide ground wrap at 20 K (intrinsic 30-50 kV/mm, 3-5x margin)
T_GROUND_MIN_MM = 1.0       # judgement: mechanical minimum wrap
INS_USD_M2_MM = 300.0       # guess: installed VPI ground-wrap cost per m2 per mm
CONV_KNEE_V = 6e3           # judgement: above ~6 kV DC a chopper needs series-stacked 3.3/4.5 kV devices or MMC cells
CONV_PREM_PER_DOUBLING = 0.15  # guess: storage-stage $/kVA premium per voltage doubling above the knee
FEEDTHRU_USD_PER_KV = 5e3   # guess: pair of cryogenic HV feedthroughs / lead insulation, per kV of rating
PASCHEN_MIN_HE_V = 156.0    # sourced (textbook Paschen minimum for helium, ~150-160 V); below it no gas gap can break down


def test_voltage(V):
    """Hipot rule 2U + 1 kV (judgement, common magnet / IEC machine practice)."""
    return 2 * V + 1e3


def adders(r, settings, *, mag_mult=None, conv_mult=None, pcs_life=None, refurb=0.0, include_om=False):
    """Extra 20-yr PV ($M) for voltage-driven items the model omits, and the diagnostics behind them.
    When called alongside ws_costs.ledger, pass mag_mult/conv_mult/pcs_life/refurb and include_om=True."""
    V = r["V_V"]
    t_mm = max(T_GROUND_MIN_MM, test_voltage(V) / E_DESIGN_V_MM)
    area = 0.0
    for r1, r2, z1, z2 in r["dims_m"]:
        area += 2 * math.pi * (r1 + r2) * (z2 - z1) + 2 * math.pi * (r2 * r2 - r1 * r1)
    ins = area * t_mm * INS_USD_M2_MM - area * T_GROUND_MIN_MM * INS_USD_M2_MM   # only the part above the minimum wrap
    storage_va = (1 - settings.PCS_GRID_FRAC) * settings.PCS_USD_PER_KW * r["P_W"] / r["s_min"] / 1e3
    prem = CONV_PREM_PER_DOUBLING * max(0.0, math.log2(V / CONV_KNEE_V)) * storage_va
    feed = FEEDTHRU_USD_PER_KV * V / 1e3
    mm = settings.MULT if mag_mult is None else mag_mult
    cm = settings.MULT if conv_mult is None else conv_mult
    pl = M.PCS_LIFE if pcs_life is None else pcs_life
    om = 0.02 * M.annuity(settings=settings) if include_om else 0.0
    ref_pv = refurb * (1 + settings.DISC) ** -10
    conv_pv = cm * (1 + om + M.pv_replacements(pl, settings.YEARS, settings=settings) + ref_pv - M.salvage(pl, settings.YEARS, settings=settings))
    mag_pv = mm * (1 + om - M.salvage(M.MAGNET_LIFE, settings.YEARS, settings=settings))
    turns_per_sect = r["turns"] / max(1, r["n_sect"])
    return dict(total=(ins * mag_pv + feed * mag_pv + prem * conv_pv) / 1e6, insulation=ins * mag_pv / 1e6,
                converter=prem * conv_pv / 1e6, feedthrough=feed * mag_pv / 1e6, ground_mm=t_mm, winding_area_m2=area,
                V_turn=V / max(turns_per_sect, 1.0))


def opt(job):
    """job: (tag, V_lo_kV, V_hi_kV, s_lo, s_hi, with_adders, sample_overrides)."""
    tag, vlo, vhi, slo, shi, add, over = job
    p = {**X.CEN, "magnet_factor": 1.0, **over}
    settings = G.parameters(p, base=replace(G.DEFAULT_STUDY, V_MAX_V=max(vhi, 10.0) * 1e3))
    d = G.base("central")
    E_u, Pw = settings.ME * d["E_range_MJ"], settings.MP * d["P_peak_MW"]
    app, _, _ = G.AS.smes_app(E_u, Pw, d["_e"], settings.TAU_COUPLING, settings.MP * d["thru_GWh_yr"] * 1e6, settings=settings)
    dd = dict(E_u=E_u * 1e6, P=Pw * 1e6, app=app)
    bounds = {"V_kV": (vlo, vhi), "s_min": (slo, shi)}
    var = [(n, *bounds.get(n, (lo, hi))) for n, lo, hi in A.SOL_VARS]

    def ev(v):
        x = {n: q for (n, _, _), q in zip(var, v)}
        r = A.finish(A.evaluate_solenoid(x, dd, settings.conductor, "steel", settings=settings), settings=settings)
        if r is not None and add:
            r["tco_musd"] += adders(r, settings, include_om=True)["total"]
        return r

    def f(v):
        try:
            return C.penalised(ev(v))
        except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
            return 1e9
    res = differential_evolution(f, [(lo, hi) for _, lo, hi in var], seed=1, maxiter=80, popsize=8, tol=1e-6, polish=False)
    r = ev(res.x)
    ad = adders(r, settings, include_om=True)
    mag = settings.MULT * sum(r["cost_musd"][k] for k in ("conductor", "winding", "copper", "structure", "cryostat"))
    return dict(tag=tag, with_adders=add, tco=r["tco_musd"], adders=ad, V_kV=r["V_V"] / 1e3, s=r["s_min"],
                I_kA=float(res.x[[n for n, _, _ in var].index("I_kA")]), E_MJ=r["E_MJ"], n_sect=r["n_sect"],
                T_hot_K=r["T_hot_K"], tau_dump_s=r["tau_dump_s"], pcs=settings.MULT * r["cost_musd"]["pcs"], magnet=mag,
                cryo_wallplug_kW=r["wallplug_kW"], conv_loss_kW=r["conv_loss_kW"], feasible=r["feasible"],
                worst_con=min(r["constraints"].items(), key=lambda t: t[1]))


def main(*, output_dir):
    out_dir = Path(output_dir); out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    VS = (1.0, 2.0, 5.0, 10.0, 20.0, 40.0)
    SS = (0.5, 0.6, 0.7, 0.8, 0.9)
    jobs = []
    for add in (False, True):
        jobs += [(f"forceV{v:g}", 0.97 * v, v, 0.30, 0.95, add, {}) for v in VS]          # coil voltage pinned
        jobs += [(f"capV{v:g}", 0.5, v, 0.30, 0.95, add, {}) for v in (2.0, 10.0, 40.0)]  # free below a cap
    jobs += [(f"forceS{s:g}", 0.5, 40.0, s, s + 1e-3, True, {}) for s in SS]             # current floor pinned
    jobs += [(f"leads2x_forceV{v:g}", 0.97 * v, v, 0.30, 0.95, True, {"lead_heat": 2.0}) for v in (2.0, 40.0)]
    with Pool(6) as pool:
        rows = pool.map(opt, jobs, chunksize=1)
    for r in rows:
        print(f"{r['tag']:20} add={r['with_adders']!s:5} TCO {r['tco']:6.2f}  V {r['V_kV']:5.1f} kV  s {r['s']:.3f}  I {r['I_kA']:5.1f} kA  "
              f"E {r['E_MJ']:5.1f} MJ  pcs {r['pcs']:4.2f}  mag {r['magnet']:4.2f}  cryo {r['cryo_wallplug_kW']:4.0f} kW  "
              f"adders {r['adders']['total']:.3f} (ins {r['adders']['insulation']:.3f} conv {r['adders']['converter']:.3f})  "
              f"gnd {r['adders']['ground_mm']:.1f} mm  Vturn {r['adders']['V_turn']:.0f} V  Thot {r['T_hot_K']:.0f} K  feas {r['feasible']} {r['worst_con'][0]} {r['worst_con'][1]:.3f}", flush=True)
    (out_dir / "ws_voltage.json").write_text(json.dumps(dict(sc_tco=SC_TCO, rows=rows), indent=1, default=float))
    print("done %.0f s" % (time.time() - t0))
