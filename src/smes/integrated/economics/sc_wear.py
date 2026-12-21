"""Supercap wear on the datacenter duty: life, replacements, calendar share, TCO under each aging law (SC-WEAR.md)."""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import json; from smes.integrated.economics import global_sensitivity as G; from smes.integrated.economics import ai_smoothing as AS

HERE = PROJECT_ROOT / "studies/economics/evidence"


from smes.integrated.parameters import DEFAULTS
from functools import partial


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    R = {}
    for fc in (0.02, 0.05, 0.2):
        d = AS.make_duty(rack=True, fc=fc, settings=settings)
        for h in ("Vonly", "k2", "k1.5", "k1"):
            b = AS.supercap(d, 12000, h, settings=settings); R[f"{fc}_{h}"] = b
            print(f"fc {fc:<5} {h:6} life {b['life_yr']:5.1f} yr  replace {b['n_rep']}  calendar share {b['cal_share']:.0%}  "
                  f"T {b['T_C']:.0f}C  v {b['v']:.2f}  oversize {b['X']:.1f}  TCO {b['tco_musd']:.2f}")
    json.dump(R, open(output_dir / "sc_wear.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    raise SystemExit("Use smes study run sc_wear --output-dir /absolute/new-run")
