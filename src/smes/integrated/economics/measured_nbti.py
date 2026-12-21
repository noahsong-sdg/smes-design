"""Optimise the compact NbTi 4.2 K solenoid (Architecture B) directly on the 12 measured Elsayed et al. (2026) traces.

Uses the exact same filament physics (archs.evaluate_solenoid), cost roll-up (common.rollup) and
built-magnet empirical check (compete.empirical) as integrated/architectures/compete.py.

Run:
  smes study run measured_nbti --trace-files /external/trace.csv --measured-results /selected/measured.json --output-dir /absolute/new/nbti
Writes:
  measured_nbti.json in the selected new output edition
"""
from __future__ import annotations

import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from scipy.optimize import differential_evolution


from smes.integrated.economics import ai_smoothing as AS  # noqa: E402
from smes.integrated.architectures import archs as A  # noqa: E402
from smes.integrated.architectures import common as C  # noqa: E402
from smes.integrated.architectures import compete as CP  # noqa: E402
from smes.integrated.economics import measured as MS  # noqa: E402

DE = dict(maxiter=120, popsize=12, tol=1e-6, polish=False)


from smes.integrated.parameters import DEFAULTS
from functools import partial


def build_arch_duty(d: dict, *, settings=DEFAULTS) -> dict:
    """Convert an ai_smoothing duty dict into the exact dict format archs.evaluate_solenoid expects."""
    E_u = settings.ME * d["E_range_MJ"]
    Pw = settings.MP * d["P_peak_MW"]
    app, mult, neq = AS.smes_app(E_u, Pw, d["_e"], settings.TAU_COUPLING, AS.smes_in(d, settings=settings)[3], settings=settings)
    return dict(
        fc=d["fc_hz"],
        E_u=E_u * 1e6,
        P=Pw * 1e6,
        app=app,
        ac_mult=mult,
        neq=neq,
        E_range_MJ=d["E_range_MJ"],
        P_peak_MW=d["P_peak_MW"],
        grid_pp5_MW=d["grid_pp5_MW"],
    )


def optimise_one(job: tuple, *, settings=DEFAULTS) -> dict:
    fname, scaling, arch_d, basis, struct, sc_k15, sc_vonly, tor_tco, lfp_sh = job
    t0 = time.time()
    settings = AS.replace(settings, PCS_BASIS=basis)
    V = A.SOL_VARS

    def obj(v):
        x = {nm: val for (nm, _, _), val in zip(V, v)}
        try:
            r = A.finish(A.evaluate_solenoid(x, arch_d, cond="NbTi_4K", struct=struct, shielded=False, nf=A.NF, settings=settings), 1, settings=settings)
            return C.penalised(r)
        except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
            return 1e9

    res = differential_evolution(obj, [(lo, hi) for _, lo, hi in V], seed=1, **DE)
    x = {nm: float(val) for (nm, _, _), val in zip(V, res.x)}
    r = A.finish(A.evaluate_solenoid(x, arch_d, cond="NbTi_4K", struct=struct, shielded=False, nf=A.NF, settings=settings), 1, settings=settings)
    fine = A.finish(A.evaluate_solenoid(x, arch_d, cond="NbTi_4K", struct=struct, shielded=False, nf=4 * A.NF, settings=settings), 1, settings=settings)

    row = dict(
        file=fname,
        scaling=scaling,
        basis=basis,
        kind="B",
        cond="NbTi_4K",
        struct=struct,
        n_units=1,
        s_min=float(r["s_min"]),
        tco_musd=float(r["tco_musd"]),
        tco_fine_musd=float(fine["tco_musd"]),
        feasible=bool(r["feasible"]),
        feasible_fine=bool(fine["feasible"]),
        capex_musd=float(r["capex_musd"]),
        wallplug_kW=float(r["wallplug_kW"]),
        cost_musd={k: float(v) for k, v in r["cost_musd"].items()},
        info=dict(
            E_MJ=float(r["E_MJ"]),
            B_peak_T=float(r["B_peak_T"]),
            dims_m=r["dims_m"],
            cond_km_equiv=float(r["cond_km_equiv"]),
            struct_t=float(r["struct_t"]),
            ac_loss_W=float(r["ac_loss_W"]),
            fence_m=[float(v) for v in r["fence_m"]] if isinstance(r["fence_m"], (tuple, list)) else float(r["fence_m"]),
        ),
        x=x,
        secs=round(time.time() - t0, 1),
    )
    emp = CP.empirical(row)
    row["empirical"] = emp

    # Reference comparison (adjust supercap for dcbus if needed)
    life = 1.0 + C.M.annuity(settings=settings) * 0.02
    mag_tco = life * emp["bottom_up_musd"]
    non_mag_tco = row["tco_musd"] - mag_tco
    sc_ref = sc_k15                                   # the supercapacitor on the same trace and the same converter basis
    be_mult = ((sc_ref - non_mag_tco) / mag_tco) if (sc_ref is not None and mag_tco > 0) else None
    row["comparison"] = dict(
        supercap_k1_5_musd=sc_k15,
        supercap_Vonly_musd=sc_vonly,
        rebco_toroid_musd=tor_tco,
        lfp_shared_k1_13_musd=lfp_sh,
        nbti_minus_sc_musd=(row["tco_musd"] - sc_k15) if sc_ref is not None else None,
        breakeven_magnet_factor=be_mult,
        green_E_ratio=(emp["green_E_musd"] / emp["bottom_up_musd"]) if emp["bottom_up_musd"] > 0 else None,
    )
    return row


def main(paths: list[str], *, output_dir, measured_results, settings=DEFAULTS, time_unit=None) -> None:
    output_dir = Path(output_dir)
    t0 = time.time()
    from .measured_contract import admit, digest, envelope, identity
    meas = admit(measured_results, paths, settings, time_unit=time_unit)
    meas_by_key = {(r["file"], r["scaling"]): r for r in meas}

    jobs = []
    for p in paths:
        fname = Path(p).name
        t, P = MS.load(p, time_unit=time_unit)
        u, _ = MS.unit_trace(t, P)
        for how in ("sync", "jitter", "indep"):
            d = AS.make_duty(rack=True, trace=MS.scale(u, how), settings=settings)
            ad = build_arch_duty(d, settings=settings)
            mr = meas_by_key[(fname, how)]
            for basis in ("split", "dcbus") if how == "sync" else ("split",):
                basis_settings = AS.replace(settings, PCS_BASIS=basis)
                jobs.append((fname, how, ad, basis, "cfrp", AS.supercap(d, 12000.0, "k1.5", settings=basis_settings)["tco_musd"], AS.supercap(d, 12000.0, "Vonly", settings=basis_settings)["tco_musd"],
                             mr["smes_toroid_musd"] if basis == "split" else None, mr["lfp_shared_k1_13"]))

    print(f"Prepared {len(jobs)} NbTi solenoid optimisations in {time.time() - t0:.1f} s", flush=True)
    with Pool(8) as pool:
        rows = []
        for r in pool.imap(partial(optimise_one, settings=settings), jobs, chunksize=1):
            rows.append(r)
            cmp = r["comparison"]
            print(f"  done [{len(rows)}/{len(jobs)}] {r['file'][:22]} {r['scaling']:6s} {r['basis']:5s}: NbTi=${r['tco_musd']:.2f}M vs SC=${cmp['supercap_k1_5_musd']:.2f}M ({r['secs']}s)", flush=True)

    (output_dir / "measured_nbti.json").write_text(json.dumps(envelope(dict(identity(paths, settings, time_unit=time_unit), comparison_source_sha256=digest(Path(measured_results))), rows), indent=1, default=float))
    print(f"\nCompleted {len(rows)} NbTi runs in {time.time() - t0:.1f} s:")
    for r in rows:
        cmp = r["comparison"]
        emp = r["empirical"]
        tag = f"{r['file'][:22]:22s} {r['scaling']:6s} {r['basis']:5s}"
        diff_s = f"{cmp['nbti_minus_sc_musd']:+5.2f}" if cmp["nbti_minus_sc_musd"] is not None else "  n/a"
        be_s = f"{cmp['breakeven_magnet_factor']:5.2f}x" if cmp["breakeven_magnet_factor"] is not None else "   n/a"
        print(
            f"  {tag} | NbTi {r['tco_musd']:5.2f} (fine {r['tco_fine_musd']:5.2f}, feas {r['feasible']}/{r['feasible_fine']}) "
            f"| SC {cmp['supercap_k1_5_musd']:5.2f} | diff {diff_s} | BE {be_s} | Green-E {emp['tco_green_E']:5.2f} | B {r['info']['B_peak_T']:.1f}T E {r['info']['E_MJ']:.1f}MJ"
        )


if __name__ == "__main__":
    raise SystemExit("Use smes study run measured_nbti --trace-files /external/trace.csv --measured-results /selected/measured.json --output-dir /absolute/new-run")
