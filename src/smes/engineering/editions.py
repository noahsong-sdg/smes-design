"""Exclusive case calculations with inspectable failures and completed snapshots."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import uuid

from .paths import validate_case
from smes.publication import producer


def hashes(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


@contextmanager
def writer(case):
    case = validate_case(case)
    with (case / '.writer.lock').open('a') as claim:
        try:
            fcntl.flock(claim, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError(f'Engineering case already has a writer: {case}') from error
        yield


def calculate(case, calculation, execute):
    """Publish a complete edition before updating the compatible working case."""
    case = validate_case(case)
    with writer(case):
        validate_case(case)
        editions = case / 'editions'
        editions.mkdir(exist_ok=True)
        identity = uuid.uuid4().hex
        stage = editions / ('.incomplete-' + identity)
        stage.mkdir()
        work = stage / 'case'
        work.mkdir()
        for name in ('params.json', 'target.json', 'calibration.json', 'out'):
            source = case / name
            if source.is_dir():
                shutil.copytree(source, work / name)
            elif source.exists():
                shutil.copy2(source, work / name)
        specification = {
            'schema': 'smes-engineering-edition-v1', 'calculation': calculation,
            'inputs': hashes(work),
            'producer': producer(),
        }
        (stage / 'specification.json').write_text(json.dumps(specification, indent=2))
        status = execute(work)
        if status:
            return status  # Failed stage remains explicitly incomplete, with its diagnostics.
        validate_case(work)
        if producer() != specification['producer']:
            raise ValueError('Engineering producer changed during execution; edition remains incomplete')
        for name, expected in specification['inputs'].items():
            original = case / name
            if not original.is_file() or hashlib.sha256(original.read_bytes()).hexdigest() != expected:
                raise ValueError('Selected engineering inputs changed during execution')
        result_hashes = hashes(work)
        manifest = dict(specification, status='complete', outputs=result_hashes,
                        changed_outputs={name: sha for name, sha in result_hashes.items()
                                         if specification['inputs'].get(name) != sha},
                        output_scope='case snapshot; unchanged prerequisite files are inherited')
        (stage / 'completion.json').write_text(json.dumps(manifest, indent=2))
        final = editions / identity
        stage.rename(final)
        # Preserve script-facing case filenames; snapshots above own their provenance.
        for source in sorted((final / 'case').rglob('*')):
            relative = source.relative_to(final / 'case')
            target = case / relative
            if source.is_dir():
                target.mkdir(exist_ok=True)
            else:
                temporary = target.with_name('.' + target.name + '.new-' + identity)
                shutil.copy2(source, temporary)
                os.replace(temporary, target)
        return 0
