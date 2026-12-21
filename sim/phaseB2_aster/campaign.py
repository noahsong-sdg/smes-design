#!/usr/bin/env python3
"""Run B2 source against an explicit campaign root containing b2/ and bench/."""
import argparse
from pathlib import Path
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from smes.campaigns.aster_paths import validate_working_directory

SOURCE = Path(__file__).resolve().parent
ANALYSIS = {"b2/post.py", "bench/check_bench.py"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("script", choices=sorted(str(p.relative_to(SOURCE))
                        for group in ("b2", "bench") for p in (SOURCE / group).glob("*.py")
                        if p.name not in {"analysis_paths.py", "geom.py"}))
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    run = args.run_dir.resolve(strict=True)
    project = SOURCE.parents[1]
    if run == project or project in run.parents:
        parser.error("--run-dir must be outside the source directory")
    if args.script not in ANALYSIS:
        try:
            validate_working_directory(run)
        except ValueError as error:
            parser.error(str(error))
    working = (run / Path(args.script).parent).resolve(strict=True)
    if working == project or project in working.parents:
        parser.error("selected working directory must be outside the source directory")
    if args.script not in ANALYSIS:
        try:
            validate_working_directory(working)
        except ValueError as error:
            parser.error(str(error))
    return subprocess.call([sys.executable, str(SOURCE / args.script), *args.arguments],
                           cwd=working)


if __name__ == "__main__":
    raise SystemExit(main())
