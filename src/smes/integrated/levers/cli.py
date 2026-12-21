"""Run one named lever experiment with selected inputs and fresh output ownership."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from smes.engineering.paths import validate_case

STUDIES = {
 'L01_weldfree': ('weldfree', 'sensitivity', 'composite_bound'),
 'L02_forcebalanced': ('fbc', 'navy'),
 'L03_tapestructure': ('opt_lever', 'ceiling'),
 'L04_highfield': ('highfield', 'confirm'),
 'L05_costcurves': ('costcurves',),
 'L06_cooling': ('cooling', 'seeds', 'lng'),
 'L07_cyclelife': ('competitors', 'smes_sweep', 'sweep'),
 'L08_multiuse': ('multiuse',), 'L09_hybrid': ('hybrid',),
 'L10_topologies': ('l10_screen', 'l10_modular'),
 'L11_combined_orbital': ('combined', 'fe_update', 'fe_update_mc', 'sensitivity'),
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lever', choices=STUDIES)
    parser.add_argument('experiment')
    parser.add_argument('--inputs', type=Path, required=True, help='Selected lever edition root containing L*/evidence')
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('arguments', nargs='*')
    args = parser.parse_intermixed_args(argv)
    if args.experiment not in STUDIES[args.lever]:
        parser.error('Experiment is not available for this lever')
    inputs = args.inputs.resolve(strict=True)
    if not inputs.is_dir() or not (inputs / args.lever / 'evidence').is_dir():
        parser.error('Selected input edition must contain the lever evidence directory')
    run = validate_case(args.run_dir)
    if run == inputs or run in inputs.parents or inputs in run.parents:
        parser.error('Lever run and input edition must be disjoint')
    run.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ, SMES_LEVER_INPUTS=str(inputs), SMES_LEVER_RUN=str(run))
    return subprocess.run([sys.executable, '-m', f'smes.integrated.levers.{args.lever}.{args.experiment}', *args.arguments],
                          cwd=run, env=environment, check=False).returncode


if __name__ == '__main__':
    raise SystemExit(main())
