"""SMES-specific converter improvements (SERIES-AND-CONVERTER.md). The supercapacitor keeps the central converter in every case.
Variants apply to the SMES converter only:
  base      central split basis
  cheapchop storage-side chopper at 0.5x the $/kVA of the supercap DC-DC (two switches and two diodes per leg, no bidirectional voltage stage)
  lowloss   chopper conduction loss 0.15 % (IGCT / SiC class, low end of the band)
  both      cheapchop + lowloss
  csc       current-source converter: one stage, whole basis at $250/kVA on P/s_min (no separate grid inverter)
Each variant is run at the central supercap (k 1.5, $12k/kWh) and a plausible-bull supercap (k 1.0, $18k/kWh), magnet factor 1, 2, 3, 5, 8, 12.
  python converter_smes.py -> converter_smes.json
"""

from smes.paths import PROJECT_ROOT
import json, os, time
from multiprocessing import Pool
from smes.integrated.economics.converter_summary import summarize
from pathlib import Path
from smes.integrated.economics import global_sensitivity as G

HERE = PROJECT_ROOT / "studies/economics/evidence"
M = G.M
CEN = {k: v[1] for k, v in G.PAR.items()}
from smes.integrated.parameters import DEFAULTS
from functools import partial


def converter_settings(p, variant, *, settings=DEFAULTS):
    settings = G.parameters(p, base=settings)
    if variant in ("cheapchop", "both"):
        settings = G.replace(settings, storage_stage_factor=0.5)
    elif variant == "csc":
        settings = G.replace(settings, PCS_BASIS="whole")
    return settings


def job(a, *, settings=DEFAULTS):
    variant, sc_name, sc_usd, sc_k, mf = a
    p = {**CEN, "magnet_factor": mf, "sc_usd_kwh": sc_usd, "sc_k": sc_k}
    if variant in ("lowloss", "both"):
        p["chop_loss"] = 0.0015
    r = G.one((0, p, "central", 80), settings=converter_settings(p, variant, settings=settings))
    sc_settings = G.parameters({**p, "chop_loss": CEN["chop_loss"]}, base=settings)
    sc = G.AS.supercap(G.base("central"), sc_usd, f"k{sc_k}", settings=sc_settings)["tco_musd"]
    return dict(variant=variant, sc_case=sc_name, mf=mf, smes=r["smes"], sc=sc, diff=r["smes"] - sc, viol=r["viol"])


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time()
    V = ["base", "cheapchop", "lowloss", "both", "csc"]
    S = [("central", 12000, 1.5), ("bull_sc", 18000, 1.0)]
    J = [(v, n, u, k, m) for v in V for n, u, k in S for m in (1, 2, 3, 5, 8, 12)]
    with Pool(int(os.environ.get("SMES_WORKERS", 8))) as pool:
        R = pool.map(partial(job, settings=settings), J, chunksize=1)
    summ = summarize(R, V, [n for n, _, _ in S])
    for v in V:
        for n, _, _ in S:
            r = summ[f"{v}|{n}"]
            print(f"{v:10s} {n:8s} SMES@1x {r['smes_mf1']:6.2f}  SC {r['sc']:6.2f}  diff {r['diff_mf1']:+.2f}  break-even {r['breakeven']:.2f}")
    (output_dir / "converter_smes.json").write_text(json.dumps(dict(summary=summ, rows=R, secs=time.time() - t0), indent=1, default=float))
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run converter_smes --output-dir /absolute/new-run")
