# SMES

> **Status:** Paused (December 2026). All physics/economics models, adversarial audit fixes, and the interactive explainer (`talks/spinor/explainer/index.html`) are preserved and verified (`./rebuild.sh quick`).

A scientific project for superconducting magnetic energy storage. Models, selected studies, native campaigns, recorded talks and reviewed public releases have separate owners.

## Start here

- **Interactive explainer:** serve `talks/spinor/explainer/` locally (`python3 -m http.server 8768`) and open `http://127.0.0.1:8768/?path=short`.
- **Choose the active economics study:** [current results](studies/economics/RESULTS.md), [assumptions](studies/economics/ASSUMPTIONS.md), [tape-price basis](studies/economics/REBCO-PRICE.md).
- **Run a new engineering case:** create a fresh external case with `python -m smes engineering create --run-dir /absolute/new/case`. Then choose an explicit calculation with `smes engineering run --help`.
- **Find trusted results:** [verification](docs/VALIDATION.md), [catalogued campaigns](data/README.md), [reviewed public releases](releases/README.md), and [recorded Spinor talk](talks/spinor/README.md). Existing results are evidence, not freshly reproduced calculations.

## Commands

[The operating guide](docs/OPERATING.md) owns current setup, verification, writable
run locations, optional CAD qualification and recovery instructions.

```sh
./rebuild.sh quick
export PYTHONPATH="$PWD/src"
.venv-scientific/bin/python -m smes discover
.venv-scientific/bin/python -m smes discover economics
```

Scientific verification uses its lightweight locked environment. CadQuery and
build123d keep separate capability environments and locks; use `./rebuild.sh
cadquery` or `./rebuild.sh build123d` for their explicit qualification. Verification
and discovery do not optimize or publish. Study and native execution may be expensive.

## Ownership

| Directory | Owns |
| --- | --- |
| `src/smes/` | Qualified scientific models and command implementations |
| `studies/` | Study narratives, reference inputs and preserved evidence |
| `sim/` | Phase-specific native solver templates and geometry |
| `data/` | Small campaign catalogue and retained-asset documentation |
| `talks/` | Recorded presentation and its selected input edition |
| `releases/` | Closed reviewed public bundles and retirement receipts |
| `docs/` | Current operating guide, recorded verification and historical reports |

Earlier NbTi notes are [historical](docs/historical/). They are not parallel authorities for the current REBCO economics study. The public Atom release is also historical; its exact admitted bytes remain pinned independently from the current model.

Default search omits historical report shelves; use `rg --no-ignore` or the direct
study links when tracing retained editions. Git membership is unchanged.
