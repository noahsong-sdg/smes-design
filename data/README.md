# SMES scientific data

`catalog/` contains small, project-owned published result/design snapshots used by models and the site. Their values and scientific assumptions are unchanged. A campaign's `relocation.json` records every moved artifact's original location, destination, byte count, and SHA-256. The receipt distinguishes preserved original results from a replay of today's analysis source.

Large campaign payloads live under `/Users/noahs/omega-data/smes/<campaign>/retained/`. This includes original meshes, field grids, solver outputs, failed-run diagnostics and historical receipts. A move is storage organization, never validation of a failed run or permission to restart a scientific campaign. The receipts identify the retained bytes and their original relocation. Current recovery procedures and the distinction between source checkpoints and retained campaign payloads are in [the operating guide](../docs/OPERATING.md#recovery).

## B3–B6 execution

Every Python campaign command requires `--run-dir /absolute/selected/run`. Missing design snapshots fail; importing geometry never invents a replacement. Generation commands write in that selected run by default. Mesh names must end in `.msh` and remain within their selected output directory; resolved mesh and statistics paths are checked against source, retained evidence and selected-design aliases before importing Gmsh. `power_cli.py B3 cases` reads its checked-in source template, independent of the caller's working directory.

For a fresh calculation, create a separate writable run directory and explicitly stage the intended design, mesh and field inputs. Preserve the retained historical bundle. Docker uses `.venv/bin/python -m smes campaign B3 run --run-dir /absolute/writable/run --export mu0.export`, with source mounted read-only at `/source` and only the selected run writable at `/work`.

One invocation computes the intermediate and summary from the same selected run, then publishes a complete output edition:

```sh
.venv/bin/python -m smes campaign B3 analyze --run-dir /Users/noahs/omega-data/smes/phaseB3_power/retained --output-dir /tmp/b3-analysis
```

The output destination must be new. A sibling staging directory and kernel-owned exclusive claim prevent concurrent or failed attempts from replacing a completed set. The stable lock file is intentionally retained; its kernel lock releases when a writer exits or is killed, so a dead writer cannot block retry. A killed attempt may leave an unpublished staging directory, which is never reused. FE rebuilds preflight all three analysis destinations before starting work. `analyze` recomputes the selected run instead of reading arbitrary `results_mu0.json`; `analyze --tag mu025` selects the historical frictional post-processing case; the default `--tag mu0` emits the complete frictionless summary. Edition 2 adds `analysis.json`, labels plots from the selected design's source identifier (or run name), and directs peak-field notes to that run's actual design/field metadata. The receipt separates the numerical analysis profile from selected-design identity, using the same design read as geometry and summary. It preserves the numerical algorithms and campaign-specific exclusions and contact signs.

The four migration replays under each campaign's `analysis/replay-20261208/` exactly matched the current-source pre-migration JSON baseline, including the failed friction contact notes. No new finite-element solve was performed. `rebuild.sh fe` requires `SMES_RUN_ROOT` pointing to explicitly prepared writable campaign directories; it does not use retained evidence as a solver work directory.

The `.retained-campaign` marker is an explicit protection boundary: generation and Docker launchers reject these directories as writable runs. Analysis outputs must be outside retained run directories. Copy intended inputs to a fresh work directory rather than removing the marker.

## Phase C quench execution

Original Phase C inputs, run trees, failed and partial logs, and historical results live in `/Users/noahs/omega-data/smes/phaseC_quench/retained/`. The `.retained-campaign` marker prevents generators and solver launchers from overwriting retained evidence. Stage the intended inputs in a separate fresh campaign for a new calculation. `run_all.sh /absolute/writable/campaign` generates base inputs and starts the three original cases; `run_case.sh /absolute/writable/campaign CASE [campaign-relative.yaml]` runs one case. `run_mesh.sh /absolute/writable/campaign` retains the one-CPU mesh-study limit. Docker mounts campaign source read-only at `/source` and only the selected campaign writable at `/work`; failures retain logs and return failure status.

Every Phase C generator requires `--campaign-dir /absolute/writable/campaign`. Analysis additionally requires a distinct `--output-dir` outside campaign and source. For example:

```sh
.venv/bin/python sim/phaseC_quench/analyze_hybrid.py m200 --campaign-dir /Users/noahs/omega-data/smes/phaseC_quench/retained --output-dir /tmp/quench-analysis
.venv/bin/python sim/phaseC_quench/postprocess_res_term.py --campaign-dir /Users/noahs/omega-data/smes/phaseC_quench/retained --output-dir /tmp/quench-analysis
```

The unchanged shared adiabatic model is in `quench_model.py`, replacing execution of a text prefix from `analyze.py`. All six analysis commands were replayed from `/tmp` with original source data directories absent; their JSON exactly matched the pre-migration current-source baseline. The external migration receipt records SHA-256 hashes for all 524 moved files (2,014,038,823 bytes); baseline source/results and replay reports are preserved alongside it. All four derived PNG files also matched byte-for-byte. No solver ran. `nz_length.py` already takes explicit input/output paths; `air_domain.py` now requires `--output-file`.

## CAD and render assets

See [ASSETS.md](ASSETS.md) for retained CAD/render inputs, explicit generation destinations, and the movie preparation flow. These assets have their own relocation receipt under `catalog/render-assets/`.

## Bundled Docker build inputs

Two large vendored inputs intentionally remain with source: `sim/cerngetdp/cerngetdp.tar.gz` (33,802,191 bytes) is copied by `sim/Dockerfile.fiqus`; `sim/phaseB2_aster/wheels/` contains the NumPy wheel and extracted `npfix` overlay copied by `Dockerfile.aster-rosetta` (915 files, 64,668,866 logical bytes). These are reproducible image-build inputs, rather than simulation outputs. Both remain unchanged.

## Phase A Norris benchmark

`sim/phaseA_fiqus/base.yaml` and `CAC_CC_constJc_template.pro` remain source inputs. Original generated YAML, field files and logs are archived under `/Users/noahs/omega-data/smes/phaseA_fiqus/retained/`; all 94 moved files (156,464,456 bytes) have verified SHA-256 identities in the external migration receipt. The published table and plot live in `catalog/phaseA_fiqus/`. Both current-source outputs replayed byte-identically with original source data absent, without running FE.

For new calculations, use `sim/phaseA_fiqus/run_all.sh /absolute/fresh/campaign` or `run_one.sh /absolute/fresh/campaign Ia_amps`. Source and custom template mount read-only; the selected campaign alone mounts writable. Analysis requires `--campaign-dir` and a separate `--output-dir`. Writable paths in any marked retained ancestor, including sibling campaigns and symlink aliases, are rejected. Solver failure statuses and logs remain visible. `sim/cerngetdp/cerngetdp.tar.gz` stays as a real `Dockerfile.fiqus` COPY input.
