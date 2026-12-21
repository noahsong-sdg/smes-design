"""Select recorded render inputs or one explicit engineering case; never search for alternatives."""
import argparse
from dataclasses import dataclass
from pathlib import Path

from smes.engineering.paths import PROJECT_ROOT, REFERENCE_ROOT, validate_case


@dataclass(frozen=True)
class RenderInputs:
    params: Path
    reel: Path
    motion: Path
    architectures: Path


def selected_inputs(argv):
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--reel-data', type=Path)
    parser.add_argument('--architecture-results', type=Path)
    options, _ = parser.parse_known_args(argv[argv.index('--') + 1:] if '--' in argv else argv[1:])
    if options.run_dir is None:
        params = REFERENCE_ROOT / 'params.json'
        reel = PROJECT_ROOT / 'studies/rendering/evidence/reel_data.json'
        motion = PROJECT_ROOT / 'studies/engineering/evidence/mujoco_track.json'
    else:
        case = validate_case(options.run_dir)
        params, reel, motion = case / 'params.json', case / 'render/reel_data.json', case / 'out/mujoco_track.json'
    return RenderInputs(params, options.reel_data or reel, motion,
                        options.architecture_results or PROJECT_ROOT / 'studies/architectures/evidence/compete.json')
