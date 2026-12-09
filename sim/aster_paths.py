"""Shared filesystem invariants for the project's retained Code_Aster campaigns."""
import argparse
import fcntl
import os
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path


def validate_output(run_dir, output_dir, *, analysis):
    """Enforce the same boundary for CLI and direct family analysis calls."""
    if any((parent / '.retained-campaign').exists()
           for parent in (output_dir, *output_dir.parents)):
        raise ValueError('retained evidence is read-only; output must be outside retained evidence')
    if output_dir.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError('output directory must be separate from source (outside the source directory)')
    if analysis and (output_dir == run_dir or run_dir in output_dir.parents):
        raise ValueError('analysis output must be separate from retained run inputs')


@contextmanager
def claim_output(output_dir):
    """Kernel-owned claim: process exit releases it even after SIGKILL."""
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    lock = output_dir.with_name(f".{output_dir.name}.analysis-lock")
    fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise FileExistsError(f"analysis destination is claimed: {output_dir}") from error
        if output_dir.exists():
            raise FileExistsError(f"analysis destination already exists: {output_dir}")
        yield
    finally:
        # Keep the inode: unlinking could let another process lock a new inode.
        os.close(fd)


@contextmanager
def publication(output_dir):
    """Claim a destination once and publish its complete set by one rename."""
    output_dir = Path(output_dir).resolve()
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with claim_output(output_dir):
        staging = Path(tempfile.mkdtemp(prefix=f".{output_dir.name}.staging-", dir=output_dir.parent))
        try:
            yield staging
            if output_dir.exists():
                raise FileExistsError(f"analysis destination already exists: {output_dir}")
            staging.rename(output_dir)
        finally:
            if staging.exists():
                shutil.rmtree(staging)



def validate_working_directory(directory):
    directory = Path(directory).resolve(strict=True)
    if directory.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("working run must be outside the source directory")
    if any((parent / ".retained-campaign").exists()
           for parent in (directory, *directory.parents)):
        raise ValueError("retained evidence cannot be used for generation; copy inputs to a new working run")
    return directory


@contextmanager
def analysis_publication():
    """Keep legacy script arguments while owning a fresh output set."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--output-dir", type=Path, required=True)
    options, remaining = parser.parse_known_args()
    destination = options.output_dir.resolve()
    try:
        validate_output(Path.cwd().resolve(), destination, analysis=True)
    except ValueError as error:
        parser.error(str(error))
    sys.argv[1:] = remaining
    with publication(destination) as staging:
        yield staging



def mesh_destinations(run_dir, output_dir, mesh_name):
    """A mesh and its statistics share one writable owner and distinct files."""
    run_dir, output_dir = Path(run_dir).resolve(), Path(output_dir).resolve()
    requested = Path(mesh_name)
    if requested.suffix != ".msh":
        raise ValueError("mesh output must use a .msh filename")
    mesh = (output_dir / requested).resolve()
    stats = mesh.with_name(mesh.stem + "_stats.json").resolve()
    design = run_dir / "design.json"
    for target in (mesh, stats):
        if not target.is_relative_to(output_dir):
            raise ValueError("mesh outputs must remain inside the selected output directory")
        validate_output(run_dir, target, analysis=False)
        if target == design or (target.exists() and design.exists() and target.samefile(design)):
            raise ValueError("mesh output must not overwrite selected design input")
    if mesh == stats or (mesh.exists() and stats.exists() and mesh.samefile(stats)):
        raise ValueError("mesh and statistics outputs must be distinct")
    return mesh, stats
