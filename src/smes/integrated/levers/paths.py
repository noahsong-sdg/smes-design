"""Lever input editions are read-only; new outputs belong to an explicit run."""
import os
from pathlib import Path
from smes.paths import PROJECT_ROOT
from smes.engineering.paths import validate_case


def evidence_dir(lever):
    selected = Path(os.environ.get('SMES_LEVER_INPUTS', PROJECT_ROOT / 'studies/levers')).resolve()
    return selected / lever / 'evidence'


def output_path(name):
    if Path(name).name != str(name):
        raise ValueError('Lever output name must be a filename')
    selected = os.environ.get('SMES_LEVER_RUN')
    if not selected:
        raise ValueError('Select a fresh lever run directory with --run-dir')
    root = validate_case(selected)
    if not root.is_dir():
        raise ValueError('Selected lever run directory must already exist')
    destination = root / name
    if destination.is_symlink():
        raise ValueError('Lever output must not be a symlink')
    return destination
