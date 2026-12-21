# B3–B6 campaign commands

One entry point selects a phase (`B3`, `B4`, `B5`, `B6`) and an action. Each phase
selects its geometry profile from `src/smes/campaigns/power_geometry.py` and
uses the shared `sim/power-template.comm`. B3 keeps its fixed 18-coil,
20 × 400 mm pack and case rule; B4–B6 read coil count, pack and case from the
selected design. B7 and quench remain separate families.

```sh
.venv/bin/python -m smes campaign B3 mesh --run-dir /absolute/new-run 0.016 b3.msh
.venv/bin/python -m smes campaign B3 lorentz --run-dir /absolute/new-run
.venv/bin/python -m smes campaign B3 cases --run-dir /absolute/new-run
.venv/bin/python -m smes campaign B3 run --run-dir /absolute/new-run --export mu0.export
.venv/bin/python -m smes campaign B3 analyze --run-dir /absolute/selected-run --output-dir /absolute/new-analysis
```

Stage the intended original `design.json` in a fresh writable run before
calculating. Generation and solver execution reject source and retained paths.
Analysis can read retained runs, but requires a distinct, new output edition.
Mesh destinations are checked before native imports. The `run` action preserves
the solver exit status and mounts only the selected run writable.

`analyze` defaults to `--tag mu0`, replacing `summarize.py`. Select
`--tag mu025` explicitly to replace the old `post3.py` default. The phase-local
mesh/field/case/post/summary/path/Docker wrappers have been retired.

The shared `power_mesh.py`, `power_lorentz.py` and `power_cases.py` receive
explicit geometry and output arguments. No shared generator imports Gmsh or
Magpylib or performs work at import time. `tests/fixtures/power-generators.json`
records pre-extraction output hashes, array shapes/byte hashes and mesher-call
trace hashes for all four phases using deterministic synthetic fixtures. These
verify execution equivalence, not physical correctness or mesh convergence.
