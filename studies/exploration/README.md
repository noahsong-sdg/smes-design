# Exploration runs

The 38 algorithms are distinct studies, not 38 alternative entry points to one model. Their Python source lives in `src/smes/exploration/`. Historical narratives live under `history/`; `evidence/` contains their byte-preserved result edition; `evidence-manifest.json` records the original files.

Choose one input edition and a fresh external output directory:

```sh
PYTHONPATH=src .venv/bin/python -m smes exploration best --inputs "$PWD/studies/exploration/evidence" --run-dir "$HOME/smes-runs/best-001"
```

The command validates paths before creating the run, records the selected algorithm/input directory in `run.json`, and starts a separate Python process. Inputs are read-only. New outputs cannot be written into source, a retained campaign, or the input edition. Reusing an existing run directory is refused. Algorithms have no optimization or output-writing behavior during import.

`cable` needs both `duty_map_same.json` and a selected economics `wide_band.jsonl`. The historical exploration evidence does not silently search for the latter. Build an explicitly selected input edition before running it:

```sh
mkdir "$HOME/smes-inputs/cable-001"
cp studies/exploration/evidence/duty_map_same.json "$HOME/smes-inputs/cable-001/"
cp /absolute/path/to/selected/economics/edition/wide_band.jsonl "$HOME/smes-inputs/cable-001/"
PYTHONPATH=src .venv/bin/python -m smes exploration cable --inputs "$HOME/smes-inputs/cable-001" --run-dir "$HOME/smes-runs/cable-001"
```

Free-form geometry uses three different algorithms and resolutions. `freeform-workflow` runs them in order, with each next stage consuming exactly the preceding stage’s outputs:

```sh
PYTHONPATH=src .venv/bin/python -m smes exploration freeform-workflow --inputs "$PWD/studies/exploration/evidence" --run-dir "$HOME/smes-runs/freeform-001"
```

This command launches substantial numerical work. It is not part of quick verification. Solver algorithms, seeds, resolutions and physical qualification limits are unchanged. The existing `solfast.npz` surrogate is read lazily; a missing table is an error rather than a surprise field-table generation during import. Native geometry/FE studies still need their documented dependencies.
