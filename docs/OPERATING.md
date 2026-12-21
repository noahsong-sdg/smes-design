# Operating SMES

This is the current command guide. [Recorded validation](VALIDATION.md) and
[historical reports](historical/README.md) preserve earlier findings; their status
tables and old commands do not define current execution.

## Choose a question

From the resource checkout, set `export PYTHONPATH="$PWD/src"`. Then run
`python -m smes discover` or `python -m smes discover QUESTION`. Discovery uses only
the standard library and does not import scientific engines or create outputs.

| Question | Read first | Action |
| --- | --- | --- |
| Current REBCO lifecycle cost | [Results](../studies/economics/RESULTS.md), [assumptions](../studies/economics/ASSUMPTIONS.md) | `smes study list` |
| Unknown inputs that reverse a cost conclusion | [Recorded wide-band study](../studies/economics/WIDE-BAND.md) | `smes discover wide-band` |
| Measured node traces | [Recorded comparison](../studies/economics/MEASURED-TRACES.md) | `smes discover measured` |
| A new engineering design | [Cases](../studies/engineering/README.md) | `smes engineering --help` |
| Design alternatives | [Levers](../studies/levers/README.md), [exploration](../studies/exploration/README.md) | `smes discover levers` or `exploration` |
| Field, stress and quench campaigns | [Data catalogue](../data/README.md) | `smes discover native` |
| An admitted public edition | [Releases](../releases/README.md), [Spinor talk](../talks/spinor/README.md) | `smes release --verify-source` |

Commands written as `smes` require an installed package; from source use
`.venv-scientific/bin/python -m smes` after scientific setup below. A wheel's
resource-dependent commands require `--project-root /absolute/smes-design` or
`SMES_PROJECT_ROOT`. Pure numerical functions and discovery need no checkout.

## Scientific verification

```sh
./rebuild.sh quick
```

This synchronizes `.venv-scientific` from the scientific group in `uv.lock` on
every managed invocation, then runs scientific unit checks, analytic point-design checks, stress-fit checks,
published-coil and solenoid diagnostics and the closed release check. Only named acceptance gates enforce admitted tolerances; diagnostic plots/numbers do not establish scientific validation.
It does not optimize a design, launch native solvers or publish a site. An existing
scientific interpreter can be selected explicitly with `SMES_SCIENTIFIC_PYTHON`;
that externally managed interpreter is not synchronized. Failed syncs stop the
gate before scientific execution, and `--locked` rejects stale declarations.

For manual setup:

```sh
UV_PROJECT_ENVIRONMENT=.venv-scientific uv sync --locked --only-group scientific --python 3.11
export PYTHONPATH="$PWD/src"
.venv-scientific/bin/python -m smes discover
```

## CAD capability qualification

CadQuery and build123d use incompatible OCCT providers. Their environments and
installations remain separate from scientific verification and from each other.
All three capability groups are mutually exclusive; select exactly one. Their
complete previously qualified package closures are pinned in `pyproject.toml`,
with artifact resolution in the single `uv.lock`:

```sh
UV_PROJECT_ENVIRONMENT=.venv uv sync --locked --only-group cadquery --python 3.11
./rebuild.sh cadquery

UV_PROJECT_ENVIRONMENT=.venv-build123d uv sync --locked --only-group build123d --python 3.11
./rebuild.sh build123d
```

Run the relevant capability qualification when changing CAD code or its lock.
Missing capabilities are errors, not skipped checks or alternate backends. Existing
environments are synchronized on every rebuild to remove stale packages.
No default group installs CAD. Plain `uv sync` selects no capabilities and may
remove capability packages from its target; use the explicit commands above.
The frozen former requirements files and their SHA-256 identities are retained at
`/Users/noahs/Backups/omega-package-reuse-20261210/smes/`. Historical receipts keep
their original lock identity; do not rewrite those receipts to name the new lock.
[Asset instructions](../data/ASSETS.md) show explicit generation destinations.

## Inputs and fresh outputs

Source and all `~/omega-data` are read-only inputs. Choose a new output directory
under, for example, `~/omega-runs/smes/`. Do not reuse completed editions or remove
protection markers from retained evidence. New campaigns stage only their chosen
inputs into a writable workspace; analysis may read retained data directly.

Economics studies, lever experiments and exploration can launch optimizers. Help,
discovery and verification do not. For a new engineering case:

```sh
.venv-scientific/bin/python -m smes engineering create --run-dir "$HOME/omega-runs/smes/case-001"
.venv-scientific/bin/python -m smes engineering run --help
```

Measured studies require `--trace-files` naming external licensed CSVs. NbTi
comparison additionally requires `--measured-results` selecting the derived
`measured.json` edition. It does not silently compare against checkout evidence.
Raw CSVs stay outside Git. These actions optimize and are not quick checks.

Native execution remains explicit. B3–B6 use `smes campaign`; [B2](../sim/phaseB2_aster/README.md),
[B7](../sim/phaseB7_ring/README.md), and [quench](../data/README.md#phase-c-quench-execution)
have their own documented entrypoints. `./rebuild.sh fe` requires `SMES_RUN_ROOT`
with deliberately prepared writable campaigns and launches native work.

## Recovery

Retained data is described by `data/catalog/*/location.json` and relocation
receipts. A source checkpoint does not include the external solver payloads or
required CAD environments. Check a selected receipt and its actual destination
before claiming recoverability; an old path printed in a report is not proof.

Workspace capture/restore is owned by `../research/workspace-tools/recovery.py`;
run `python3 ../research/workspace-tools/recovery.py --help` for current commands.
Retained scientific snapshots remain at `~/omega-data`; this guide does not move,
rewrite or newly validate them. The duplicate teaching renderer is archived under
the exact path and hashes in `releases/retired-renderer-receipt.json`.

## Meaning of a passing check

Software tests and analytic comparisons establish numerical and implementation
properties. They do not establish physical validation, vendor quotes, design
authority or hardware safety. Recorded results remain tied to their original
assumptions and input editions. New scientific claims need their own evidence.

## Completed study editions

Ordinary `smes study run` commands publish a fresh directory only after success.
`run-spec.json` binds selected settings, direct inputs, producer/reference bytes
and runtime; `completion.json` hashes the completed outputs. Interrupted jobs
retain a hidden `.pending-*` sibling for inspection and cannot be selected as
completed upstream editions. An exclusive `.claim` prevents two writers selecting
the same name; after a crashed process, inspect its pending directory before
manually removing that claim. Choose a new output directory for a new edition.

`voi` and `bull_split` accept `--upstream /completed/edition/result.json`. The
default retained source is explicitly historical in the new run specification.
Measured numeric CSV times require `--time-unit s`, `ms` or `us`; omitted units
select the qualified datetime schema. Measured NbTi comparisons require a new,
completed measured edition; historical bare result lists remain readable reports.
These receipts establish software execution identity, not physical validation.
