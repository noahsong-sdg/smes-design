"""Fair version of converter_smes.py: the same converter improvement is given to BOTH technologies (SERIES-AND-CONVERTER.md).
  cheap  storage-side stage at 0.5x $/kVA for SMES chopper AND supercap DC-DC
  low    SMES chopper loss 0.15 % AND supercap DC-DC loss 0.5 % (low ends of both bands)
  both   cheap + low
  python converter_fair.py -> converter_fair.json
"""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import json, os, time
from multiprocessing import Pool
from smes.integrated.economics.converter_summary import summarize
from smes.integrated.economics import converter_smes as S
G, M, CEN = S.G, S.M, S.CEN


from smes.integrated.parameters import DEFAULTS
from functools import partial


def job(a, *, settings=DEFAULTS):
    variant, sc_name, sc_usd, sc_k, mf = a
    p = {**CEN, "magnet_factor": mf, "sc_usd_kwh": sc_usd, "sc_k": sc_k}
    if variant in ("low", "both"):
        p.update(chop_loss=0.0015, dcdc_loss=0.005)
    settings = S.converter_settings(p, "cheapchop" if variant in ("cheap", "both") else "base", settings=settings)
    r = G.one((0, p, "central", 80), settings=settings)
    return dict(variant=variant, sc_case=sc_name, mf=mf, smes=r["smes"], sc=r["sc"], diff=r["smes"] - r["sc"], viol=r["viol"])


HERE = PROJECT_ROOT / "studies/economics/evidence"


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    t0 = time.time(); V = ["base", "cheap", "low", "both"]; SC = [("central", 12000, 1.5), ("bull_sc", 18000, 1.0)]
    J = [(v, n, u, k, m) for v in V for n, u, k in SC for m in (1, 2, 3, 5, 8)]
    with Pool(int(os.environ.get("SMES_WORKERS", 8))) as pool:
        R = pool.map(partial(job, settings=settings), J, chunksize=1)
    summ = summarize(R, V, [n for n, _, _ in SC])
    for v in V:
        for n, _, _ in SC:
            r = summ[f"{v}|{n}"]
            print(f"{v:6s} {n:8s} SMES@1x {r['smes_mf1']:6.2f}  SC {r['sc']:6.2f}  diff {r['diff_mf1']:+.2f}  break-even {r['breakeven']:.2f}")
    (output_dir / "converter_fair.json").write_text(json.dumps(dict(summary=summ, rows=R, secs=time.time() - t0), indent=1, default=float))
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    raise SystemExit("Use smes study run converter_fair --output-dir /absolute/new-run")
