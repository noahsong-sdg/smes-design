"""Explicit Phase A data and analysis locations; importing never touches campaign data."""
import argparse
from pathlib import Path


def is_retained(path):
    return any((parent / ".retained-campaign").exists() for parent in (path, *path.parents))


def arguments(*, analysis=False):
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-dir", required=True, type=Path,
                        help="Selected campaign containing inputs/ and runs/")
    parser.add_argument("--output-dir", required=analysis, type=Path,
                        help="Separate destination for derived analysis")
    parser.add_argument("values", nargs="*")
    args = parser.parse_args()
    args.campaign_dir = args.campaign_dir.resolve(strict=True)
    if not args.campaign_dir.is_dir():
        parser.error("--campaign-dir must be a directory")
    if not analysis and is_retained(args.campaign_dir):
        parser.error("retained evidence is read-only; copy inputs into a new campaign")
    source = Path(__file__).resolve().parent
    if args.campaign_dir == source or source in args.campaign_dir.parents:
        parser.error("campaign data must be outside source")
    if analysis:
        args.output_dir = args.output_dir.resolve()
        if is_retained(args.output_dir):
            parser.error("retained evidence is read-only; choose a separate analysis output")
        if args.output_dir == source or source in args.output_dir.parents:
            parser.error("analysis output must be outside source")
        if args.output_dir == args.campaign_dir or args.campaign_dir in args.output_dir.parents:
            parser.error("analysis output must be outside the retained campaign")
        args.output_dir.mkdir(parents=True, exist_ok=True)
    return args
