"""Physics checks on the two coils the conclusions lean on: the 20 MW REBCO headline design and the ~420 MJ NbTi coil
for the 100 MW site (0.1 Hz rule).

1. Virial bound (Moon 1982; Eyssa & Boom): any magnet storing E needs structure in tension of at least M = Q E rho / sigma,
   Q >= 1 (a solenoid needs Q ~ 1 in hoop tension plus axial compression members). The model sizes steel from the hoop
   load it computes; its steel mass should sit at or above the Q = 1 bound at the same allowable stress.
2. Hand hoop stress: an infinite thin solenoid with bore field B has magnetic pressure B^2/2mu0; at mean radius r with a
   winding-plus-structure build t the average hoop stress is ~ B^2 r / (2 mu0 t). Compared with the model's allowable.
3. Real-system benchmark: specific energy E / (steel mass), against ~12.5 kJ/kg for steel-structured SMES at 100 MPa
   (LBL SMES review) and the BPA 30 MJ coil (4.13 T).
4. Quench: the model's hot-spot temperature and dump time constant, against its 200-ish K limit.

  smes study run ws_physics --output-dir /abs/new-dir
"""
import json, math
from pathlib import Path

from smes.integrated import model as M
from smes.integrated.architectures import archs as AR
from smes.integrated.economics import ws_costs as C
from smes.integrated.parameters import DEFAULTS

MU0 = 4e-7 * math.pi


def design(site):
    from smes.integrated.economics import global_sensitivity as G, crossover as X, ws_time as TM
    q = C.revised(1); grid, chop = q["grid"], q["chop"]
    p = {**X.CEN, "magnet_factor": q["mult"]["magnet"] / q["mult"]["converter"], "pcs_usd_kw": grid + chop,
         "grid_frac": grid / (grid + chop), "elec_usd_kwh": q["elec"], "contingency_bop": q["mult"]["converter"]}
    if site == "100MW":
        p["cond"] = "NbTi_4K"
    d = TM.duty(site)
    o = G.one((0, p, "central", 300 if site == "100MW" else 80), settings=G.DEFAULT_STUDY, return_evaluation=True, duty=d)
    return o, d


def check(o, st=DEFAULTS):
    E = o["E_MJ"] * 1e6; m_steel = o["struct_t"] * 1e3
    rho = AR.STRUCT["steel"]["rho"]; static = AR.STRUCT["steel"]["static"]
    r1, r2, z1, z2 = o["dims_m"][0]; r = 0.5 * (r1 + r2); t = r2 - r1; B = o["B_peak_T"]
    virial_static = E * rho / static; virial_100 = E * rho / 100e6
    hoop = B * B * r / (2 * MU0 * t)
    return dict(E_MJ=o["E_MJ"], B_peak_T=B, r_mean_m=r, build_m=t, height_m=z2 - z1, steel_t=o["struct_t"],
                virial_min_t_at_500MPa=virial_static / 1e3, virial_min_t_at_100MPa=virial_100 / 1e3,
                steel_over_virial_500=m_steel / virial_static, hand_hoop_MPa=hoop / 1e6,
                specific_energy_kJ_kg=E / m_steel / 1e3 if m_steel else float("nan"),
                T_hot_K=o["T_hot_K"], tau_dump_s=o["tau_dump_s"], fence_m=o["fence_m"],
                conductor_km=o["cond_km_equiv"], constraints_min=min(o["constraints"].values()))


def main(*, output_dir, settings=DEFAULTS):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    res = {}
    for site in ("20MW", "100MW"):
        o, d = design(site)
        res[site] = c = check(o)
        print(f"{site}: E {c['E_MJ']:.0f} MJ  B {c['B_peak_T']:.1f} T  r {c['r_mean_m']:.2f} m  build {c['build_m']:.3f} m  h {c['height_m']:.2f} m  "
              f"steel {c['steel_t']:.1f} t vs virial {c['virial_min_t_at_500MPa']:.1f} t @500 MPa ({c['steel_over_virial_500']:.2f}x), "
              f"{c['virial_min_t_at_100MPa']:.0f} t @100 MPa  hand hoop {c['hand_hoop_MPa']:.0f} MPa  "
              f"{c['specific_energy_kJ_kg']:.0f} kJ/kg steel  T_hot {c['T_hot_K']:.0f} K  tau {c['tau_dump_s']:.1f} s  "
              f"min constraint {c['constraints_min']:+.3f}", flush=True)
    (out / "ws_physics.json").write_text(json.dumps(dict(sites=res, note=__doc__), indent=1, default=float))
    return res


if __name__ == "__main__":
    import sys
    main(output_dir=sys.argv[1])
