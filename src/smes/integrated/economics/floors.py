"""First-principles bounds on the central duty (20 yr, 5 %, net of salvage).

1. Magnet budget: the whole-magnet cost (tape + winding + copper + structure + cryostat, with contingency) at which SMES
   ties the supercap. SMES cost is linear in magnet cost, so two runs (magnet free, magnet bottom-up) give it exactly.
2. No-storage and partial-storage alternatives: a GPU power floor (dummy load fills the dips), alone or with a smaller
   supercap bank; and an LFP battery. Burned energy is discounted like every other cost.
  python floors.py -> floors.json
"""

from smes.paths import PROJECT_ROOT
import json, os, sys, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
HERE = PROJECT_ROOT / "studies/economics/evidence"
from smes.integrated.economics import global_sensitivity as G; from smes.integrated.economics import crossover as X; from smes.integrated.economics import ai_smoothing as AS; from smes.integrated import model as M   # noqa: E402

from smes.integrated.parameters import DEFAULTS
from functools import partial


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    out = {"budget": {}, "floors": []}

    settings = G.replace(G.parameters(X.CEN, base=settings), magnet_factor_scales_tape=True)

    # 1. magnet budget
    for cond in ("REBCO20", "NbTi_4K"):
        r0 = G.one((0, {**X.CEN, "magnet_factor": 0.0, "cond": cond}, "central", 80), settings=settings)
        r1 = G.one((0, {**X.CEN, "magnet_factor": 1.0, "cond": cond}, "central", 80), settings=settings)
        sc = r1["sc"]
        budget = r1["magnet"] * (sc - r0["smes"]) / (r1["smes"] - r0["smes"])
        out["budget"][cond] = dict(smes_free_magnet=r0["smes"], smes_bottom_up=r1["smes"], sc=sc,
                                   magnet_bottom_up_musd=r1["magnet"], magnet_budget_musd=budget)
        print(f"{cond:8s} SMES with free magnet {r0['smes']:.2f}  bottom-up {r1['smes']:.2f}  SC {sc:.2f}  "
              f"magnet bottom-up ${r1['magnet']:.2f}M  budget ${budget:.2f}M", flush=True)

    # 2. power floor (dummy load), alone or with storage, and LFP
    ANN = M.annuity(settings=settings)
    for f in (0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0):
        d = AS.make_duty(f, True, settings=settings)
        burn = d["waste_MW"] * 1e3 * AS.PUE_WASTE * 8760 * settings.ELEC * ANN / 1e6          # kW x h x $/kWh, discounted, $M
        sc = AS.supercap(d, 12000, "k1.5", settings=settings)["tco_musd"] if d["E_range_MJ"] > 0.05 else 0.0
        lfp = AS.lfp(d, settings=settings)["tco_musd"] if d["E_range_MJ"] > 0.05 else 0.0
        ok = d["load_pp5_MW"] <= AS.GRID_PP_LIMIT_MW                                       # compliant with no storage at all
        row = dict(floor=f, waste_MW=d["waste_MW"], burn_musd=burn, E_MJ=d["E_range_MJ"], P_MW=d["P_peak_MW"],
                   load_pp5_MW=d["load_pp5_MW"], burn_only_compliant=ok, sc_musd=sc, lfp_musd=lfp,
                   burn_plus_sc=burn + sc, burn_plus_lfp=burn + lfp)
        out["floors"].append(row)
        print(f"floor {f:4.2f}  burn {d['waste_MW']:5.2f} MW = ${burn:6.2f}M  load pp5 {d['load_pp5_MW']:5.1f} MW "
              f"{'compliant alone' if ok else 'needs storage':15s}  E {d['E_range_MJ']:5.1f} MJ  SC ${sc:5.2f}M  LFP ${lfp:5.2f}M  "
              f"burn+SC ${burn + sc:6.2f}M  burn+LFP ${burn + lfp:6.2f}M", flush=True)

    (output_dir / "floors.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    raise SystemExit("Use smes study run floors --output-dir /absolute/new-run")
