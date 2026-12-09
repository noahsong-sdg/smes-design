# SMES design

Models and learning material for superconducting magnetic energy storage and its economics.

| Start | Purpose |
|---|---|
| [Scope](SCOPE.md) | Findings and limits |
| [Validation](VALIDATION.md) | Numerical checks and evidence |
| [Technical note](TECHNICAL-NOTE.md) | Model details |
| [Site](site/) | Lessons and interactive material |
| [Scientific data](data/README.md) | Catalog snapshots, retained campaigns, explicit run commands |
| [CAD and render assets](data/ASSETS.md) | Retained inputs and fresh generation destinations |

Run tests with `.venv/bin/python -m unittest discover -s tests`. Run `./rebuild.sh quick` for tests, benchmarks, and the site; it writes outputs. See `rebuild.sh` for full and finite-element runs.

The models have no project-owned physical measurements or design authority; see the scope and validation documents before using their results.

## Local environments

Use Python 3.11 and the primary model lock:

```sh
uv venv --python 3.11 .venv
uv pip sync --python .venv/bin/python requirements.lock
uv pip check --python .venv/bin/python
./rebuild.sh quick
.venv/bin/python model.py --output-dir /tmp/smes-cad
```

The detailed CAD tool has its own environment:

```sh
uv venv --python 3.11 .venv-build123d
uv pip sync --python .venv-build123d/bin/python requirements-build123d.lock
uv pip check --python .venv-build123d/bin/python
.venv-build123d/bin/python model_b123d.py --output-dir /tmp/smes-cad-b123d
```

CadQuery 2.8 requires full OCCT 7.9; build123d 0.13 requires OCCT 8 without VTK.
Their wheels own the same `OCP` namespace and cannot share an environment—even
same-version full/no-VTK wheels overwrite each other. Separate locks preserve
both tool versions and prevent installation-order-dependent imports.

The primary lock retains the original non-build123d tools and versions; the
CAD-specific lock is resolved from `requirements-build123d.txt`. Install the
matching lock into a fresh environment when switching CAD providers.
