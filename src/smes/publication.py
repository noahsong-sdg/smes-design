"""Small owned publication boundary for ordinary, nonresumable studies."""
from contextlib import contextmanager
from dataclasses import asdict
import hashlib
from importlib.metadata import version, PackageNotFoundError
import json
import os
from pathlib import Path
import platform
import uuid

from smes.paths import PROJECT_ROOT, writable_directory


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def producer():
    """Bind executable Python and packaged scientific reference inputs."""
    code_root = Path(__file__).resolve().parent
    code = {'code/' + str(p.relative_to(code_root)): digest(p)
            for p in sorted(code_root.rglob('*.py'))}
    files = sorted(p for p in (PROJECT_ROOT / 'data').rglob('*') if p.is_file())
    files += sorted(p for p in (PROJECT_ROOT / 'studies').glob('*/evidence/*') if p.is_file())
    files += [PROJECT_ROOT / name for name in ('pyproject.toml', 'uv.lock') if (PROJECT_ROOT / name).is_file()]
    return {**code, **{'resource/' + str(p.relative_to(PROJECT_ROOT)): digest(p) for p in files}}


def runtime():
    selected = {}
    for name in ('numpy', 'scipy', 'cadquery', 'build123d'):
        try:
            selected[name] = version(name)
        except PackageNotFoundError:
            selected[name] = None
    return selected


def outputs(root):
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError(f'Publication output must not be an alias: {path}')
        if path.is_file() and path.name != 'completion.json':
            result[str(path.relative_to(root))] = digest(path)
    return result


@contextmanager
def study_edition(destination, *, study, settings, inputs=(), options=None):
    """Failure retains an unpublished sibling; success atomically names completion."""
    destination = writable_directory(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    claim = destination.parent / ('.' + destination.name + '.claim')
    # O_EXCL claims survive crashes, deliberately requiring owner inspection.
    fd = os.open(claim, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    stage = destination.parent / ('.' + destination.name + '.pending-' + uuid.uuid4().hex)
    try:
        if destination.exists():
            raise ValueError('Select a new study output directory')
        input_hashes = {str(Path(p).resolve()): digest(p) for p in inputs}
        source = producer()
        spec = dict(schema='smes-study-edition-v1', study=study, settings=asdict(settings),
                    inputs=input_hashes, producer=source, options=options or {},
                    python=platform.python_version(), runtime=runtime())
        stage.mkdir()
        (stage / 'run-spec.json').write_text(json.dumps(spec, indent=2, sort_keys=True))
        yield stage
        if producer() != source or any(digest(p) != sha for p, sha in input_hashes.items()):
            raise ValueError('Producer or selected input changed while study was running')
        receipt = dict(schema='smes-study-completion-v1', status='complete', outputs=outputs(stage))
        (stage / 'completion.json').write_text(json.dumps(receipt, indent=2, sort_keys=True))
        if destination.exists():
            raise ValueError('Study destination appeared during execution')
        stage.rename(destination)
    except BaseException:
        if stage.exists():
            print(f'Unpublished study diagnostics: {stage}')
        raise
    finally:
        os.close(fd)
        claim.unlink()


def admit_upstream(path):
    """Select a completed edition output; old bare files are historical only."""
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    receipt_path = path.parent / 'completion.json'
    if not receipt_path.is_file():
        raise ValueError('Selected upstream requires a completed study edition; bare files are historical only')
    receipt = json.loads(receipt_path.read_text())
    if receipt.get('schema') != 'smes-study-completion-v1' or receipt.get('status') != 'complete':
        raise ValueError('Selected upstream study is not complete')
    for name, expected in receipt.get('outputs', {}).items():
        candidate = path.parent / name
        if Path(name).is_absolute() or '..' in Path(name).parts or not candidate.is_file() or candidate.is_symlink() or digest(candidate) != expected:
            raise ValueError('Selected upstream edition is stale or altered')
    if receipt.get('outputs', {}).get(path.name) != digest(path):
        raise ValueError('Selected upstream output is absent from its completion receipt')
    return path
