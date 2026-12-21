"""Run one distinct exploration algorithm, or the staged free-form workflow."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from smes.exploration.files import validate_run

ALGORITHMS = (
    'best', 'best_dump', 'best_loss', 'best_map', 'best_prot', 'best_prot_dump',
    'best_quench', 'best_repair', 'best_repair_check', 'best_structure', 'best_wind',
    'blind', 'cable', 'cluster', 'contact3d', 'csc', 'duty_map', 'freeform',
    'freeform2', 'freeform3', 'hybrid', 'lim_cicc', 'lim_cicc_check', 'lim_cicc_scale',
    'lim_converter', 'lim_copper', 'lim_design', 'lim_protT', 'lim_risk', 'lim_struct',
    'lim_uncert', 'process_cost', 'ref_class', 'ref_l6', 'shared', 'should_cost',
    'solfast', 'transient',
)
# These historical studies explicitly selected the matched-converter comparison.
MATCHED_CONVERTER = {'lim_cicc_check', 'lim_cicc_scale', 'lim_converter',
                     'lim_design', 'lim_risk', 'lim_uncert', 'ref_class', 'ref_l6'}


def run(algorithm, inputs, run_dir, arguments=()):
    if algorithm not in ALGORITHMS:
        raise ValueError(f'Unknown exploration algorithm: {algorithm}')
    inputs, run_dir = validate_run(inputs, run_dir)
    run_dir.mkdir(parents=True)
    environment = dict(os.environ, SMES_EXPLORATION_INPUTS=str(inputs),
                       SMES_EXPLORATION_RUN_DIR=str(run_dir))
    # Child cwd is the run, so preserve the already imported package's absolute root.
    package_root = str(Path(__file__).resolve().parents[2])
    environment['PYTHONPATH'] = os.pathsep.join(filter(None,
        (package_root, environment.get('PYTHONPATH'))))
    args = list(arguments)
    if algorithm == 'freeform' and not args:
        args = ['run']
    if algorithm in MATCHED_CONVERTER and 'same' not in args:
        args.append('same')
    command = [sys.executable, '-m', f'smes.exploration.{algorithm}', *args]
    (run_dir / 'run.json').write_text(json.dumps({
        'algorithm': algorithm, 'inputs': str(inputs), 'arguments': args,
        'qualification': 'Re-execution does not qualify a physical device.',
    }, indent=2) + '\n')
    subprocess.run(command, cwd=run_dir, env=environment, check=True)
    return run_dir


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('algorithm', choices=(*ALGORITHMS, 'freeform-workflow'))
    parser.add_argument('--inputs', required=True, type=Path)
    parser.add_argument('--run-dir', required=True, type=Path)
    args, arguments = parser.parse_known_args(argv)
    if arguments[:1] == ['--']:
        arguments = arguments[1:]
    if args.algorithm == 'freeform-workflow':
        inputs, root = validate_run(args.inputs, args.run_dir)
        # Three different algorithms and resolutions remain distinct. Each next
        # stage consumes exactly the previous stage's generated edition.
        for algorithm in ('freeform', 'freeform2', 'freeform3'):
            inputs = run(algorithm, inputs, root / algorithm,
                         ('run',) if algorithm == 'freeform' else ())
    else:
        run(args.algorithm, args.inputs, args.run_dir, arguments)


if __name__ == '__main__':
    main()
