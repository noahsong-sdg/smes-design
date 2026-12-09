#!/usr/bin/env python3
"""Run B7 source against an explicitly selected writable working bundle.

Example: campaign.py --run-dir /data/work/B7 post7.py --output-dir /data/analysis/B7 mu0
The selected directory supplies all solver inputs. Analysis has a separate required output directory.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

SOURCE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("script", choices=sorted(p.name for p in SOURCE.glob("*.py")
                        if p.name not in {"campaign.py", "analysis_paths.py", "geom3.py"}))
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    run = args.run_dir.resolve(strict=True)
    project = SOURCE.parents[1]
    if run == project or project in run.parents:
        parser.error("--run-dir must be outside the source directory")
    analyses = {"post7.py", "post7f.py", "calib.py", "seam_nominal.py", "ss_post.py",
                "ss_dual_post.py", "ss_as_post.py", "ss_lin_post.py"}
    if any((directory / ".retained-campaign").exists() for directory in (run, *run.parents)) and args.script not in analyses:
        parser.error("retained evidence cannot be used for generation; copy inputs to a new working run")
    environment = dict(os.environ)
    environment.setdefault("SCR", str(run / ".cache"))
    return subprocess.call([sys.executable, str(SOURCE / args.script), *args.arguments],
                           cwd=run, env=environment)


if __name__ == "__main__":
    raise SystemExit(main())
