"""File boundaries for explicitly selected exploration inputs and fresh run outputs."""
import os
from pathlib import Path
from smes.paths import writable_directory


def input_path(name):
    root = Path(os.environ['SMES_EXPLORATION_INPUTS']).resolve(strict=True)
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f'Input must be a regular file in the selected edition: {name}')
    return path


def output_path(name):
    root = writable_directory(os.environ['SMES_EXPLORATION_RUN_DIR'])
    if not root.is_dir():
        raise ValueError('Selected run directory must already exist')
    path = (root / name).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError(f'Output must belong to the selected run directory: {name}')
    return path


def open_input(name, mode='r', **kwargs):
    if mode not in ('r', 'rb'):
        raise ValueError('Selected study inputs are read-only')
    return input_path(name).open(mode, **kwargs)


def open_output(name, mode='w', **kwargs):
    if mode not in ('w', 'wb', 'a', 'ab', 'x', 'xb'):
        raise ValueError('Output mode must write a run artifact')
    return output_path(name).open(mode, **kwargs)


def validate_run(inputs, run_dir):
    """Do all validation before creating a run; retained and source trees are immutable."""
    inputs = Path(inputs).expanduser().resolve(strict=True)
    run_dir = writable_directory(run_dir)
    if not inputs.is_dir():
        raise ValueError('Inputs must name one explicitly selected edition directory')
    if inputs.is_relative_to(run_dir) or run_dir.is_relative_to(inputs):
        raise ValueError('Run outputs must be disjoint from the selected input edition')
    if run_dir.exists():
        raise FileExistsError(f'Use a fresh run directory: {run_dir}')
    return inputs, run_dir
