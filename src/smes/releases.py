"""Copy or verify the closed, reviewed historical public release; never run a model.

PYTHONPATH=src python -m smes release --output /absolute/new/smes-public-bundle
PYTHONPATH=src python -m smes release --check /absolute/existing/smes-public-bundle
"""
from __future__ import annotations
from smes.paths import PROJECT_ROOT as ROOT

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tempfile

RETAINED_ROOTS = (Path.home() / 'omega-data', ROOT.parents[1] / 'omega-data')
EDITION = 'legacy-atom-v1'
RELEASE = Path('releases') / EDITION
# Independent review identities: changing a manifest cannot approve new content.
REVIEWED_FILES = {
    'manifest.json': '3ade61150811c43ae27091dca73c6a3bdd4dd6f01a55f59e9abb92fc72793b43',
    'public-study.json': 'd21dda62a93f3daffb56524b8a97fccdc9e96526fd55e8ecb7897ecc41a7c584',
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def bundle_files(root: Path = ROOT) -> dict[str, bytes]:
    """Read the closed reviewed release, preserving its original producer receipt.

    The historical producer and all rendering inputs are archived. This command
    copies its already-admitted bytes; it neither reruns nor impersonates it.
    """
    root = root.resolve(strict=True)
    directory = root / RELEASE
    if directory.resolve(strict=True) != directory or not directory.is_dir():
        raise ValueError('Public release must be an owned regular directory')
    if {path.name for path in directory.iterdir()} != set(REVIEWED_FILES):
        raise ValueError('Public release has missing or extra files')
    files = {}
    for name, expected in REVIEWED_FILES.items():
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f'Public release requires a regular file: {name}')
        data = path.read_bytes()
        if sha256(data) != expected:
            raise ValueError(f'Public release differs from its reviewed identity: {name}')
        files[name] = data
    return files


def check_bundle(directory: Path, root: Path = ROOT) -> None:
    expected = bundle_files(root)
    directory = directory.resolve(strict=True)
    if set(path.name for path in directory.iterdir()) != set(expected):
        raise ValueError('Public bundle has missing or extra files')
    for name, data in expected.items():
        path = directory / name
        if path.is_symlink() or not path.is_file() or path.read_bytes() != data:
            raise ValueError(f'Stale or modified public bundle file: {name}')


def export_bundle(directory: Path, root: Path = ROOT) -> None:
    files = bundle_files(root)  # No destination mutation before complete validation.
    directory = directory.resolve()
    source = root.resolve(strict=True)
    if directory == source or source in directory.parents:
        raise ValueError('Export public bundles outside the scientific source project')
    protected = [path.resolve() for path in RETAINED_ROOTS]
    if any(directory == path or path in directory.parents or directory in path.parents for path in protected) or any(
        (parent / '.retained-campaign').exists() for parent in (directory, *directory.parents)
    ):
        raise ValueError('Export public bundles outside retained scientific evidence')
    if directory.exists():
        raise FileExistsError('Public bundle destination already exists; check it or select a new destination')
    directory.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f'.{directory.name}.export-', dir=directory.parent))
    try:
        for name, data in files.items():
            (staging / name).write_bytes(data)
        # Completed editions are nonempty, so concurrent publication cannot replace one.
        os.rename(staging, directory)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument('--output', type=Path)
    operation.add_argument('--check', type=Path)
    operation.add_argument('--verify-source', action='store_true', help='verify the checked-in closed release without writing')
    args = parser.parse_args(argv)
    if args.verify_source:
        bundle_files()
    elif args.check is not None:
        check_bundle(args.check)
    else:
        export_bundle(args.output)


if __name__ == '__main__':
    main()
