"""Engineering cases own their mutable geometry and generated results."""
import os
from pathlib import Path

from smes.paths import PROJECT_ROOT
REFERENCE_ROOT = PROJECT_ROOT / 'studies/engineering/reference'


def validate_case(path):
    from smes.paths import writable_directory
    root = writable_directory(path)
    # Scientific cases must not route generated files through filesystem aliases.
    if root.exists():
        for child in root.rglob('*'):
            if child.is_symlink():
                raise ValueError(f'Engineering case contains an aliased path (symlink alias): {child}')
            resolved = child.resolve()
            if not resolved.is_relative_to(root):
                raise ValueError(f'Engineering output escapes selected case: {child}')
            writable_directory(resolved)
    return root


def case_root():
    selected = os.environ.get('SMES_ENGINEERING_CASE')
    if not selected:
        raise ValueError('Select an engineering case with --run-dir; source inputs are read-only')
    path = validate_case(selected)
    if not path.is_dir():
        raise ValueError(f'Engineering case does not exist: {path}')
    return path
