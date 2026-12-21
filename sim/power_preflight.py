"""Reject unavailable B4–B6 analysis destinations before any expensive FE work."""
import sys
from contextlib import ExitStack
from pathlib import Path
from smes.campaigns.power_paths import claim_output, validate_output


def preflight(run_root):
    run_root = Path(run_root).resolve()
    with ExitStack() as claims:
        for campaign in ("phaseB4_navy", "phaseB5_orbital", "phaseB6_deeppack"):
            run = (run_root / campaign).resolve()
            output = (run_root / "analysis" / campaign).resolve()
            validate_output(run, output, analysis=True)
            claims.enter_context(claim_output(output))


if __name__ == "__main__":
    preflight(sys.argv[1])
