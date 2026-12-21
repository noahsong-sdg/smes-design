"""Explicit entry points; discovery never imports solvers or optimizers."""
import argparse
import sys
import os


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", help="Explicit resource checkout for an installed wheel")
    areas = ("engineering", "study", "exploration", "campaign", "release", "lever", "discover")
    parser.add_argument("area", choices=areas)
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--project-root']:
        if len(argv) < 3:
            parser.error('--project-root requires a path and command')
        selected = os.path.realpath(os.path.expanduser(argv[1]))
        loaded = sys.modules.get('smes.paths')
        if loaded is not None and str(loaded.PROJECT_ROOT) != selected:
            parser.error('Select a different project root in a fresh command process')
        os.environ['SMES_PROJECT_ROOT'] = selected
        argv = argv[2:]
    if not argv or argv[0] not in areas:
        parser.parse_args(argv)
    args = argparse.Namespace(area=argv[0])
    remaining = argv[1:]
    if args.area == "discover":
        from smes.study_catalog import main as run
    elif args.area == "engineering":
        from smes.engineering.cli import main as run
    elif args.area == "study":
        from smes.integrated.economics.cli import main as run
    elif args.area == "exploration":
        from smes.exploration.cli import main as run
    elif args.area == "lever":
        from smes.integrated.levers.cli import main as run
    elif args.area == "campaign":
        from smes.campaigns.power_cli import main as run
    else:
        from smes.releases import main as run
    return run(remaining)
