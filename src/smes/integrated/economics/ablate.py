"""What each audit fix changes on the central duty (20 yr, 5 %, REBCO $18/m, SC $12k k1.5). Run with env toggles:
  SMES_MF_TAPE=1 (magnet factor also scales tape, the old definition), SMES_SALVAGE=0/1, SMES_VMAX_KV=5/10, SMES_TDET_REBCO=0.1/0.5 -> prints SMES at mf 0/1 and the supercap."""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import os; from smes.integrated.economics import global_sensitivity as G; from smes.integrated.economics import crossover as X

HERE = PROJECT_ROOT / "studies/economics/evidence"


from smes.integrated.parameters import DEFAULTS
from functools import partial


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    r = {mf: G.one((0, {**X.CEN, "magnet_factor": mf}, "central", 80), settings=settings) for mf in (0.0, 1.0)}
    print(" ".join(f"{k}={os.environ.get(k, '-')}" for k in ("SMES_MF_TAPE", "SMES_SALVAGE", "SMES_VMAX_KV", "SMES_TDET_REBCO")),
          f"SMES mf0 {r[0.0]['smes']:.2f} mf1 {r[1.0]['smes']:.2f} SC {r[1.0]['sc']:.2f}")


if __name__ == "__main__":
    raise SystemExit("Use smes study run ablate --output-dir /absolute/new-run")
