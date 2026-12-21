"""Create a case, then run a selected engineering calculation in that case."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from .paths import REFERENCE_ROOT, validate_case

ANALYSES = ('analysis', 'calibrate', 'econ', 'b1_tape_band', 'b3_protection',
            'load_profile', 'power_design', 'quench_circuit', 'thermal_network',
            'shield', 'mujoco_sim', 'reliability', 'validate')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    create = actions.add_parser('create', help='Create a new case without overwriting another case')
    create.add_argument('--run-dir', required=True, type=Path)
    create.add_argument('--target', type=Path, help='Target JSON; defaults to the reference sizing target')
    run = actions.add_parser('run', help='Run one selected calculation; prerequisites belong to the case')
    run.add_argument('calculation', choices=ANALYSES)
    run.add_argument('--run-dir', required=True, type=Path)
    cad = actions.add_parser('cad', help='Build CAD using the chosen environment and backend')
    cad.add_argument('--run-dir', required=True, type=Path)
    cad.add_argument('--backend', choices=('cadquery', 'build123d', 'build123d-detail'), required=True)
    cad.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    case = validate_case(args.run_dir)
    if args.action == 'create':
        from .sizing import TARGET, size
        target = json.loads(args.target.read_text()) if args.target else TARGET
        calibration = REFERENCE_ROOT / 'calibration.json'
        params = size(target, calibration)
        case.mkdir(parents=True, exist_ok=False)
        shutil.copy2(calibration, case / 'calibration.json')
        (case / 'target.json').write_text(json.dumps(target, indent=2))
        (case / 'params.json').write_text(json.dumps(params, indent=2))
        (case / 'out').mkdir()
        return 0
    if not (case / 'params.json').is_file():
        parser.error('Selected case is missing params.json; create a case first')
    if args.action == 'cad':
        from .editions import writer
        from smes.publication import study_edition
        from smes.integrated.parameters import DEFAULTS
        inputs = [case / name for name in ('params.json', 'target.json', 'calibration.json')]
        with writer(case), study_edition(args.output_dir, study='engineering-cad:' + args.backend,
                                        settings=DEFAULTS, inputs=inputs) as output:
            if args.backend == 'build123d-detail':
                environment = dict(os.environ, SMES_ENGINEERING_CASE=str(case))
                result = subprocess.run([sys.executable, '-m', 'smes.engineering.cad_build123d',
                                         '--output-dir', str(output)],
                                        cwd=case, env=environment, check=False)
                if result.returncode:
                    raise RuntimeError(f'CAD calculation failed with exit {result.returncode}')
            else:
                from .cad import _build_with_build123d, _build_with_cadquery
                params = json.loads((case / 'params.json').read_text())
                if args.backend == 'cadquery':
                    import cadquery
                    _build_with_cadquery(cadquery, params, output)
                else:
                    _build_with_build123d(params, output)
        return 0
    from .editions import calculate
    def execute(work):
        environment = dict(os.environ, SMES_ENGINEERING_CASE=str(work))
        return subprocess.run([sys.executable, '-m', 'smes.engineering.' + args.calculation],
                              cwd=work, env=environment, check=False).returncode
    return calculate(case, args.calculation, execute)


if __name__ == '__main__':
    raise SystemExit(main())
