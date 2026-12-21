"""Two checks prompted by prior work (Chen et al., Energy 2023; Mohammadi et al., arXiv:2611.03436).

1. Ride-through. Chen et al. value SMES mostly by avoided voltage-sag losses. Both technologies can ride through a sag,
   so the avoided loss is the same for both and cancels; what differs is the cost of holding the reserve. Each store
   must also carry the whole facility load (peak of the load trace) for T seconds from the bottom of its swing:
   usable energy = ME x swing + P_facility x T, rated power = max(MP x swing peak, P_facility).
2. Scale. Mohammadi et al. study a 75-160 MW site. Two ways to reach 5x the central 20 MW site:
   lockstep  the 20 MW duty x 5 (energy, power, throughput, cycle depths): the grid ramp limit grows with the site;
   grid      the 5x load through the same grid controller, whose ramp limit (10 MW/s) is absolute, with rack
             capacitors scaled to 5x the GPUs. This is the physical case; lockstep is the optimistic bound.
REBCO central case, both converter and accounting rules as everywhere else.
  smes study run ridethrough --output-dir /absolute/new-run -> ridethrough.json, ridethrough.log
"""
import json, warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
from smes.integrated.parameters import DEFAULTS

RIDE_S = (0.0, 0.2, 0.5, 1.0, 2.0)
CASES = (("20 MW", 1, "lockstep"), ("100 MW lockstep", 5, "lockstep"), ("100 MW grid", 5, "grid"))


def scaled(d, k):
    c = d["_cyc"].copy(); c[:, 0] *= k
    return {**d, "E_range_MJ": d["E_range_MJ"] * k, "P_peak_MW": d["P_peak_MW"] * k, "thru_GWh_yr": d["thru_GWh_yr"] * k,
            "_e": d["_e"] * k, "_Ps": d["_Ps"] * k, "_Pl": d["_Pl"] * k, "_cyc": c}


def site_duty(d0, k, mode):
    if k == 1 or mode == "lockstep":
        return scaled(d0, k)
    from smes.integrated.economics import ai_smoothing as AS
    n0 = AS.N_GPU
    try:
        AS.N_GPU = n0 * k                                                     # rack capacitors scale with the GPUs
        return AS.make_duty(rack=True, fc=0.2, trace=k * AS.P0 + 0.025 * (k - 1))   # 0.5 + 20 P -> k (0.5 + 20 P0) MW
    finally:
        AS.N_GPU = n0


def with_reserve(d, T, settings):
    if T <= 0:
        return d
    P_fac = float(d["_Pl"].max()) / 1e6
    return {**d, "E_range_MJ": d["E_range_MJ"] + P_fac * T / settings.ME, "P_peak_MW": max(d["P_peak_MW"], P_fac / settings.MP)}


def main(*, output_dir, settings=DEFAULTS):
    from smes.integrated.economics import global_sensitivity as G, crossover as X
    output_dir = Path(output_dir)
    s = G.parameters(X.CEN, base=settings)
    d0 = G.base("central")
    rows, lines = [], []
    for name, k, mode in CASES:
        base_d = site_duty(d0, k, mode)
        for T in RIDE_S:
            d = with_reserve(base_d, T, s)
            jobs = [{**X.CEN, "magnet_factor": mf} for mf in (0.0, 1.0)]
            r0, r1 = (G.one((0, p, "central", 80), settings=settings, duty=d) for p in jobs)
            gap = r1["smes"] - r1["sc"]
            budget = r1["magnet"] * (r1["sc"] - r0["smes"]) / (r1["smes"] - r0["smes"]) if r1["smes"] > r0["smes"] else float("nan")
            budget = budget if budget > 0 else float("nan")                      # nan: SMES loses even with a free magnet
            row = dict(case=name, scale=k, mode=mode, facility_MW=float(d0["_Pl"].max()) / 1e6 * k, ride_s=T, E_design_MJ=s.ME * d["E_range_MJ"],
                       P_design_MW=s.MP * d["P_peak_MW"], smes_tape_only=r0["smes"], smes=r1["smes"], sc=r1["sc"], gap=gap,
                       magnet_bottom_up=r1["magnet"], magnet_budget=budget)
            rows.append(row)
            line = (f"{name:16s} ride {T:3.1f} s  design {row['E_design_MJ']:6.1f} MJ {row['P_design_MW']:5.1f} MW | "
                    f"SMES tape-only {r0['smes']:6.2f}  bottom-up {r1['smes']:6.2f}  SC {r1['sc']:6.2f}  SMES-SC {gap:+6.2f} $M | "
                    f"magnet ${r1['magnet']:.2f}M, budget " + (f"${budget:.2f}M" if budget == budget else "none"))
            print(line, flush=True); lines.append(line)
    (output_dir / "ridethrough.log").write_text("\n".join(lines) + "\n")
    (output_dir / "ridethrough.json").write_text(json.dumps(dict(ride_s=RIDE_S, cases=CASES, rows=rows), indent=1, default=float))


if __name__ == "__main__":
    raise SystemExit("Use smes study run ridethrough --output-dir /absolute/new-run")
