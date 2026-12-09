"""Content admission for the exact B7 dual interface response; no solver work."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
from zipfile import BadZipFile

import numpy as np
import scipy

PROFILE = 'B7-dual-H-v2'


def assembly_identity(matrix, interface, loads, producer_path):
    """Identify every assembled quantity used to construct H and load responses."""
    digest = hashlib.sha256()

    def field(name, value):
        array = np.asarray(value)
        if array.dtype.hasobject:
            raise ValueError('assembly identity requires non-object arrays')
        metadata = json.dumps([name, array.dtype.str, array.shape], separators=(',', ':')).encode()
        digest.update(len(metadata).to_bytes(8, 'big'))
        digest.update(metadata)
        contents = array.tobytes(order='C')
        digest.update(len(contents).to_bytes(8, 'big'))
        digest.update(contents)

    field('profile', PROFILE)
    field('numpy', np.__version__)
    field('scipy', scipy.__version__)
    field('producer_sha256', hashlib.sha256(Path(producer_path).read_bytes()).hexdigest())
    for name in ('dim', 'val', 'rows', 'cols'):
        field('matrix/' + name, matrix[name])
    if getattr(interface, 'format', None) != 'csr':
        raise ValueError('interface identity requires the assembled CSR matrix')
    field('interface/shape', np.asarray(interface.shape, dtype=np.int64))
    for name in ('indptr', 'indices', 'data'):
        field('interface/' + name, getattr(interface, name))
    for name in sorted(loads):
        field('load/' + name, loads[name])
    return digest.hexdigest()


def cached_response(path, identity, n, load_names):
    """Admit an exact cache or reject it; existing invalid caches never trigger reuse."""
    path = Path(path)
    if not path.exists() and not path.is_symlink():
        return None
    try:
        with np.load(path, allow_pickle=False) as cache:
            stored_identity = cache['identity']
            if stored_identity.shape != () or stored_identity.item() != identity:
                raise ValueError('cache identity differs from selected assembly')
            stored_n = cache['n']
            if stored_n.shape != () or stored_n.dtype.kind not in 'iu' or stored_n.item() != n:
                raise ValueError('cache interface node count differs')
            H = cache['H']
            gx = {name: cache['g_' + name] for name in load_names}
            for name, array, shape in [('H', H, (3 * n, 3 * n)),
                                       *((name, value, (3 * n,)) for name, value in gx.items())]:
                if array.shape != shape or array.dtype.kind not in 'fiu' or not np.isfinite(array).all():
                    raise ValueError(f'cache {name} has invalid shape or values')
            return H, gx
    except (OSError, ValueError, KeyError, TypeError, EOFError, BadZipFile) as error:
        raise ValueError(f'invalid dual response cache {path}: {error}') from error


def store_response(path, identity, n, H, gx):
    """Publish one fully written cache without replacing any existing edition."""
    path = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w+b', prefix=f'.{path.name}.',
                                         suffix='.tmp', dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            np.savez(stream, identity=identity, n=n, H=H,
                     **{'g_' + name: value for name, value in gx.items()})
            stream.flush()
            os.fsync(stream.fileno())
        # A hard link atomically claims the final name and refuses existing files.
        os.link(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
