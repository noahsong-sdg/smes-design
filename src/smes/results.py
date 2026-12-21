"""Stage scientific result files, then replace them under shared writer locks."""
import fcntl
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from contextlib import ExitStack

from smes.paths import writable_directory


def publish(entries, expected=None):
    outputs = [(writable_directory(name), content) for name, content in entries.items()]
    paths = [path for path, _ in outputs]
    if not outputs or len(set(paths)) != len(paths):
        raise ValueError("result outputs must be distinct")
    for index, (path, content) in enumerate(outputs):
        if any((parent / ".retained-campaign").exists() for parent in (path, *path.parents)):
            raise ValueError("retained evidence is read-only; result outputs must be outside retained campaigns")
        if not isinstance(content, str) or path.is_dir():
            raise ValueError("result outputs require text and file destinations")
        for previous in paths[:index]:
            if path.exists() and previous.exists() and path.samefile(previous):
                raise ValueError("result outputs must not alias each other")
    expected = {Path(name).resolve(): content for name, content in (expected or {}).items()}
    if not set(expected).issubset(paths):
        raise ValueError("in-place source checks must match result output destinations")
    staged = []
    with ExitStack() as claims:
        # Lock physical directories in one order, including aliases across entrypoints.
        directories = {}
        for parent in {path.parent for path in paths}:
            parent.mkdir(parents=True, exist_ok=True)
            descriptor = os.open(parent, os.O_RDONLY)
            claims.callback(os.close, descriptor)
            metadata = os.fstat(descriptor)
            directories.setdefault((metadata.st_dev, metadata.st_ino), descriptor)
        for identity in sorted(directories):
            fcntl.flock(directories[identity], fcntl.LOCK_EX)
        for path, original in expected.items():
            if not path.is_file() or path.read_bytes() != original.encode("utf-8"):
                raise ValueError(f"in-place source changed before publication: {path}")
        try:
            for path, content in outputs:
                descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
                temporary = Path(temporary)
                staged.append((temporary, path))
                mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
                with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as stream:
                    os.fchmod(stream.fileno(), mode)
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
            for temporary, path in staged:
                temporary.replace(path)
        finally:
            for temporary, _ in staged:
                temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    request = json.load(sys.stdin)
    publish(request["entries"], expected=request.get("expected"))
