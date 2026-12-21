"""One explicit entry point for B3–B6 power campaigns; no solver work on import."""
import argparse
import json
from pathlib import Path
from functools import partial
from smes.paths import PROJECT_ROOT
from smes.campaigns.power_geometry import load_geometry
import subprocess
import os
import sys

from smes.campaigns.power_paths import arguments

# Resource folder, analysis label, and original fixed-pack geometry rule.
PHASES = {
    'B3': ('phaseB3_power', 'B3 power', True),
    'B4': ('phaseB4_navy', 'B4 navy', False),
    'B5': ('phaseB5_orbital', 'B5 orbital', False),
    'B6': ('phaseB6_deeppack', 'B6 deep-pack', False),
}


def geometry_loader(phase):
    return partial(load_geometry, fixed_pack=PHASES[phase][2])


def execute(phase, action, args):
    """Dispatch only after the caller has validated explicit run/output ownership."""
    load_geometry = geometry_loader(phase)
    if action == 'analyze':
        from smes.campaigns.power_campaign import analyze
        return analyze(args.run_dir, args.output_dir, load_geometry, PHASES[phase][1], args.tag)
    geometry = load_geometry(args.run_dir / 'design.json')
    if action == 'mesh':
        from smes.campaigns.power_mesh import generate_mesh
        return generate_mesh(args, geometry)
    if action == 'lorentz':
        from smes.campaigns.power_lorentz import generate_lorentz
        return generate_lorentz(args, geometry)
    if action == 'cases':
        from smes.campaigns.power_cases import generate_cases
        return generate_cases(args, geometry, PROJECT_ROOT / 'sim/power-template.comm')
    raise ValueError(f'unknown power action: {action}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=PHASES)
    parser.add_argument('action', choices=('mesh', 'lorentz', 'cases', 'run', 'analyze'))
    selected, remaining = parser.parse_known_args(argv)
    if selected.action == 'run':
        run = argparse.ArgumentParser(description='Execute one selected Code_Aster export')
        run.add_argument('--run-dir', type=Path, required=True)
        run.add_argument('--export', default='mu0.export')
        args = run.parse_args(remaining)
        source = PROJECT_ROOT / 'sim' / PHASES[selected.phase][0]
        result = subprocess.run(['bash', str(source.parent / 'run_power.sh'), str(source),
                        str(args.run_dir), args.export], env={**os.environ, "PYTHON": sys.executable})
        if result.returncode:
            raise SystemExit(result.returncode)
        return
    args = arguments(analysis=selected.action == 'analyze',
                     tag=selected.action == 'analyze', mesh=selected.action == 'mesh',
                     argv=remaining)
    result = execute(selected.phase, selected.action, args)
    if selected.action == 'analyze':
        print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
