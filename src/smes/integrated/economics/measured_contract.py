"""Admission contract for new measured comparisons; historical lists remain reports."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

import numpy
import scipy
from smes.publication import producer, admit_upstream

SCHEMA = 'measured-results-v2'
SCALINGS = ('sync', 'jitter', 'indep')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def identity(paths, settings, *, time_unit=None):
    paths = [Path(p) for p in paths]
    names = [p.name for p in paths]
    if not paths or len(set(names)) != len(names):
        raise ValueError('Measured inputs require unique nonempty CSV basenames')
    return dict(settings=asdict(settings),
                inputs={p.name: digest(p) for p in paths},
                parser=dict(schema='strict-measured-time-v2', time_unit=time_unit or 'datetime'),
                producer=producer(),
                runtime=dict(numpy=numpy.__version__, scipy=scipy.__version__))


def envelope(spec, rows):
    return dict(schema=SCHEMA, identity=spec, rows=rows)


def read_report(path):
    """Read historical rows without qualifying them for a new comparison."""
    data = json.loads(Path(path).read_text())
    return data if isinstance(data, list) else data['rows']


def admit(path, paths, settings, *, time_unit=None):
    path = admit_upstream(path)
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or data.get('schema') != SCHEMA:
        raise ValueError('Historical measured report is unbound; select a qualified measured-results-v2 edition')
    if data.get('identity') != identity(paths, settings, time_unit=time_unit):
        raise ValueError('Measured comparison input, settings, parser or producer identity differs')
    rows = data.get('rows', [])
    keys = [(r['file'], r['scaling']) for r in rows]
    expected = {(Path(p).name, scaling) for p in paths for scaling in SCALINGS}
    if len(set(keys)) != len(keys) or set(keys) != expected:
        raise ValueError('Measured comparison requires exactly one row per selected trace and scaling')
    return rows
