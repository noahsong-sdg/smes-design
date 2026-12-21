"""Splits the bull stack of bull.py: SMES-side constants only (supercap central) vs supercap-side only. -> bull_split.json"""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import json, os
from multiprocessing import Pool
from smes.integrated.economics import bull as B
HERE = PROJECT_ROOT / "studies/economics/evidence"


from smes.integrated.parameters import DEFAULTS
from functools import partial


def main(*, output_dir, settings=DEFAULTS, upstream=None):
    output_dir = Path(output_dir)
    source = Path(upstream) if upstream is not None else B.HERE / "bull.json"
    d = json.loads(source.read_text()); bull = d["bull_constants"]
    SC = {"sc_usd_kwh", "sc_k", "sc_life_cycles", "sc_calendar_yr", "sc_esr"}
    smes = {**B.CEN, **{k: v for k, v in bull.items() if k not in SC and k != "magnet_factor"}}
    sc = {**B.CEN, **{k: bull[k] for k in SC}}
    J = B.mf_sweep("smes_side", smes) + B.mf_sweep("sc_side", sc) + B.mf_sweep("all", bull, mfs=(20, 30, 50))
    with Pool(int(os.environ.get("SMES_WORKERS", 8))) as p:
        R = p.map(partial(B.job, settings=settings), J, chunksize=1)
    out = {}
    for g in ("smes_side", "sc_side", "all"):
        rs = [r for r in R if r["name"].startswith(g + "|")]
        out[g] = dict(breakeven=B.breakeven(rs), rows=[(r["p"]["magnet_factor"], r["smes"], r["sc"]) for r in rs])
        print(g, out[g])
    (output_dir / "bull_split.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    raise SystemExit("Use smes study run bull_split --output-dir /absolute/new-run")
