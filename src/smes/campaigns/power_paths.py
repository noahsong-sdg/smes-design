"""Explicit paths for this retained Code_Aster campaign."""
import argparse
from pathlib import Path
from smes.campaigns.aster_paths import claim_output, mesh_destinations, validate_output


def arguments(*, analysis=False, tag=False, mesh=False, argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True,
                        help='Selected run containing design.json and solver inputs/results')
    parser.add_argument('--output-dir', type=Path, required=analysis,
                        help='Separate analysis destination (required for post-processing)')
    if tag:
        parser.add_argument('--tag', default='mu0', choices=('mu0', 'mu025'))
    if mesh:
        parser.add_argument('size', nargs='?', type=float, default=0.016)
        parser.add_argument('mesh', nargs='?', default='b3.msh')
    args = parser.parse_args(argv)
    args.run_dir = args.run_dir.resolve(strict=True)
    if not (args.run_dir / 'design.json').is_file():
        parser.error('selected run requires its original design.json snapshot')
    args.output_dir = args.output_dir if args.output_dir else args.run_dir
    try:
        validate_output(args.run_dir, args.output_dir, analysis=analysis)
        args.output_dir = args.output_dir.resolve()
        if mesh:
            args.mesh_path, args.stats_path = mesh_destinations(args.run_dir, args.output_dir, args.mesh)
    except ValueError as error:
        parser.error(str(error))
    if not analysis:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    return args
