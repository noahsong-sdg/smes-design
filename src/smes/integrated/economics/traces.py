"""Measured node traces under explicitly selected scaling and input ownership.

Raw CSVs and derived unit traces stay outside the repository. A cache is admitted
only with a receipt binding its exact CSV inputs and resampling producer.
"""
import hashlib
import json
import time
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from smes.paths import PROJECT_ROOT, writable_directory
from smes.integrated.economics import crossover as X
from smes.integrated.economics import global_sensitivity as G
from smes.integrated.economics import measured as MS
from smes.integrated.parameters import DEFAULTS

AS = G.AS
MF = [0.0, 1.0, 3.0]
RACK = [False, True]
SCALES = ('sync', 'jitter', 'indep')


def units(trace_root, trace_cache):
    root = Path(trace_root).expanduser().resolve(strict=True)
    cache = Path(trace_cache).expanduser().resolve()
    sources = sorted(root.rglob('*.csv'))
    if not root.is_dir() or not sources:
        raise ValueError('Trace root must contain the selected measured CSV inputs')
    names = [p.relative_to(root).as_posix() for p in sources]
    if len({name.replace('/', '|') for name in names}) != len(names):
        raise ValueError('Trace names collide in the unit cache representation')
    identity = dict(schema='measured-trace-cache-v1', root=str(root),
                    inputs={name: hashlib.sha256(p.read_bytes()).hexdigest() for name, p in zip(names, sources)},
                    producer=dict(parser_schema='strict-measured-time-v2', time_unit='datetime', measured_sha256=hashlib.sha256(Path(MS.__file__).read_bytes()).hexdigest(),
                                  dt=AS.dt, samples=len(AS.T), numpy=np.__version__))
    receipt = cache.with_name(cache.name + '.json')
    if cache.exists() or receipt.exists():
        if not cache.is_file() or not receipt.is_file():
            raise ValueError('Trace cache requires its complete source-bound receipt')
        spec = json.loads(receipt.read_text())
        if spec.get('identity') != identity or spec.get('cache_sha256') != hashlib.sha256(cache.read_bytes()).hexdigest():
            raise ValueError('Trace cache differs from its exact inputs or producer; select a fresh cache')
        with np.load(cache, allow_pickle=False) as saved:
            if set(saved.files) != {name.replace('/', '|') for name in names}:
                raise ValueError('Trace cache does not contain exactly the selected CSVs')
            result = {name: saved[name.replace('/', '|')] for name in names}
        if any(v.ndim != 1 or not v.size or not np.isfinite(v).all() for v in result.values()):
            raise ValueError('Trace cache contains invalid unit traces')
        return result
    directory = writable_directory(cache.parent)
    retained = (Path.home() / 'omega-data').resolve()
    if PROJECT_ROOT == cache or PROJECT_ROOT in cache.parents or retained == cache or retained in cache.parents:
        raise ValueError('New trace caches must be outside source and retained evidence')
    directory.mkdir(parents=True, exist_ok=True)
    result = {}
    for name, source in zip(names, sources):
        t, power = MS.load(source)
        result[name], _ = MS.unit_trace(t, power)
    if any(value.ndim != 1 or not value.size or not np.isfinite(value).all() for value in result.values()):
        raise ValueError('Measured CSVs produced invalid unit traces')
    # Exclusive creation never overwrites an old, unbound or interrupted cache.
    with cache.open('xb') as stream:
        np.savez_compressed(stream, **{name.replace('/', '|'): value for name, value in result.items()})
    spec = dict(identity=identity, cache_sha256=hashlib.sha256(cache.read_bytes()).hexdigest())
    with receipt.open('x') as stream:
        json.dump(spec, stream, sort_keys=True, indent=1)
    return result


def job(a, *, settings=DEFAULTS):
    name, rack, unit = a
    if settings.trace_scale not in SCALES:
        raise ValueError('Trace scale must be sync, jitter or indep')
    # No global duty cache: interleaved scaling/input selections cannot alias.
    duty = AS.make_duty(rack=rack, fc=0.2, trace=MS.scale(unit, settings.trace_scale), settings=settings)
    tag = f'{name}#{rack}#{settings.trace_scale}'
    sm = {mf: G.one((0, {**X.CEN, 'magnet_factor': mf}, tag, 80),
                    settings=settings, duty=duty)['smes'] for mf in MF}
    sc = {k: AS.supercap(duty, 12000, f'k{k}', settings=G.parameters(X.CEN, base=settings))['tco_musd']
          for k in (1.0, 1.5, 2.0)}
    return dict(name=name, rack=rack, E_MJ=duty['E_range_MJ'], P_MW=duty['P_peak_MW'],
                thru=duty['thru_GWh_yr'], smes=sm, sc=sc)


def main(*, output_dir, trace_root, trace_cache, settings=DEFAULTS):
    output_dir = Path(output_dir)
    if settings.trace_scale not in SCALES:
        raise ValueError('Trace scale must be sync, jitter or indep')
    t0 = time.time()
    inputs = units(trace_root, trace_cache)
    with Pool(8) as pool:
        rows = pool.map(partial(job, settings=settings),
                        [(name, rack, inputs[name]) for name in sorted(inputs) for rack in RACK], chunksize=1)
    years = settings.YEARS
    suffix = '' if settings.trace_scale == 'sync' else '_' + settings.trace_scale
    result = dict(years=years, scale=settings.trace_scale, rows=rows, secs=time.time() - t0)
    (output_dir / f'traces_{years}{suffix}.json').write_text(json.dumps(result, indent=1, default=float))
    for row in rows:
        sm, sc = row['smes'], row['sc']
        print(f"{'rack' if row['rack'] else 'none'} {Path(row['name']).stem[:60]:60} "
              f"E {row['E_MJ']:5.1f} P {row['P_MW']:5.1f} SMES mf0/1/3 "
              f"{sm[0.0]:.2f}/{sm[1.0]:.2f}/{sm[3.0]:.2f} SC k1/1.5/2 "
              f"{sc[1.0]:.2f}/{sc[1.5]:.2f}/{sc[2.0]:.2f}")
    print(f'{time.time() - t0:.0f} s')


if __name__ == '__main__':
    raise SystemExit('Use smes study run traces --trace-root CSV_DIRECTORY --trace-cache NEW_CACHE.npz --output-dir NEW_RUN')
