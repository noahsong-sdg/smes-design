"""Explicit economics studies: discover without importing scientific engines."""
import argparse
from importlib import import_module
from pathlib import Path

from smes.paths import PROJECT_ROOT, writable_directory

STUDIES = (
    'ai_smoothing', 'sensitivity', 'global_sensitivity', 'crossover', 'rebco',
    'horizon', 'favorable', 'traces', 'hybrid', 'bull', 'bull_split',
    'converter_smes', 'converter_fair', 'floors', 'series', 'decomp',
    'ablate', 'sc_wear', 'ac_scaling', 'measured', 'measured_nbti', 'wbs', 'voi', 'ridethrough', 'alternatives',
    'ws_traces', 'ws_gridrules', 'ws_rackcaps', 'ws_geometry', 'ws_voltage', 'ws_costs', 'ws_wear', 'ws_bands',
    'ws_headline', 'ws_dc', 'ws_source', 'ws_hybrid', 'ws_time', 'ws_joint', 'ws_robust', 'ws_validate', 'ws_physics',
)


def output_directory(value):
    path = writable_directory(value)
    retained = (Path.home() / 'omega-data').resolve()
    if path == PROJECT_ROOT or PROJECT_ROOT in path.parents:
        raise ValueError('Study outputs must be outside the source project')
    if path == retained or retained in path.parents:
        raise ValueError('Retained data is read-only; select a fresh run directory')
    if path.exists():
        raise ValueError('Select a new study output directory')
    path.mkdir(parents=True)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help='list named studies without computation')
    run = commands.add_parser('run', help='explicitly execute one named study')
    run.add_argument('study', choices=STUDIES)
    run.add_argument('--output-dir', required=True, type=Path)
    run.add_argument('--samples', type=int, default=200,
                     help='sample count for global_sensitivity only')
    run.add_argument('--trace-root', type=Path, help='explicit measured CSV directory for traces')
    run.add_argument('--trace-cache', type=Path, help='explicit source-bound unit trace cache for traces')
    run.add_argument('--trace-scale', choices=('sync', 'jitter', 'indep'))
    run.add_argument('--trace-files', type=Path, nargs='+', help='explicit external CSV files for measured or measured_nbti')
    run.add_argument('--measured-results', type=Path, help='selected measured.json comparison edition for measured_nbti')
    run.add_argument('--time-unit', choices=('s', 'ms', 'us'), help='required unit for numeric measured timestamps')
    run.add_argument('--upstream', type=Path, help='completed upstream JSON edition for voi or bull_split')
    args = parser.parse_args(argv)
    if args.command == 'list':
        print('\n'.join(STUDIES))
        return
    # Reject invalid ownership before importing engines or creating output files.
    if args.samples < 2:
        parser.error('--samples must be at least 2')
    from smes.integrated.parameters import from_environment, replace
    settings = from_environment()
    if args.trace_scale is not None:
        settings = replace(settings, trace_scale=args.trace_scale)
    if args.study == 'traces':
        if args.trace_root is None or args.trace_cache is None:
            parser.error('traces requires --trace-root and --trace-cache')
        if not args.trace_root.is_dir():
            parser.error('--trace-root must be an existing measured CSV directory')
        if settings.trace_scale not in ('sync', 'jitter', 'indep'):
            parser.error('trace scale must be sync, jitter or indep')
    elif args.trace_root is not None or args.trace_cache is not None or args.trace_scale is not None:
        parser.error('trace input options apply only to traces')
    if args.study in ('measured', 'measured_nbti'):
        if not args.trace_files or not all(path.is_file() for path in args.trace_files):
            parser.error('measured studies require --trace-files naming existing external CSV files')
    elif args.trace_files is not None:
        parser.error('--trace-files applies only to measured or measured_nbti')
    if args.study == 'measured_nbti':
        if args.measured_results is None or not args.measured_results.is_file():
            parser.error('measured_nbti requires --measured-results naming an existing measured.json edition')
    elif args.measured_results is not None:
        parser.error('--measured-results applies only to measured_nbti')
    if args.time_unit is not None and args.study not in ('measured', 'measured_nbti'):
        parser.error('--time-unit applies only to measured studies')
    if args.upstream is not None and args.study not in ('voi', 'bull_split'):
        parser.error('--upstream applies only to voi or bull_split')
    from smes.publication import study_edition, admit_upstream
    upstream = admit_upstream(args.upstream) if args.upstream is not None else None
    inputs = list(args.trace_files or ())
    if args.measured_results is not None:
        inputs.append(args.measured_results)
    if args.study == 'traces':
        inputs.extend(sorted(args.trace_root.glob('*.csv')))
    if args.study in ('voi', 'bull_split'):
        historical = PROJECT_ROOT / 'studies/economics/evidence' / ('global_sensitivity.json' if args.study == 'voi' else 'bull.json')
        inputs.append(upstream or historical)
    selected_output = writable_directory(args.output_dir)
    if selected_output.exists():
        raise ValueError('Select a new study output directory')
    module = import_module(f'smes.integrated.economics.{args.study}')
    options = dict(samples=args.samples, time_unit=args.time_unit,
                   upstream=str(upstream) if upstream else None,
                   upstream_status='selected-complete' if upstream else 'historical-fixed' if args.study in ('voi', 'bull_split') else None)
    with study_edition(args.output_dir, study=args.study, settings=settings, inputs=inputs, options=options) as directory:
        kwargs = dict(output_dir=directory, settings=settings)
        if args.study == 'traces':
            module.main(trace_root=args.trace_root, trace_cache=args.trace_cache, **kwargs)
        elif args.study == 'global_sensitivity':
            module.main(args.samples, **kwargs)
        elif args.study == 'measured_nbti':
            module.main(args.trace_files, measured_results=args.measured_results, time_unit=args.time_unit, **kwargs)
        elif args.study == 'measured':
            module.main(args.trace_files, time_unit=args.time_unit, **kwargs)
        elif args.study in ('voi', 'bull_split'):
            module.main(upstream=upstream, **kwargs)
        else:
            from inspect import signature
            accepted = signature(module.main).parameters   # some workstream studies take no settings
            module.main(**{k: v for k, v in kwargs.items() if k in accepted})


if __name__ == '__main__':
    main()
