# B2 mechanics source and retained data

`b2/` and `bench/` contain source scripts, Code_Aster command sources and templates. Solver meshes, outputs, messages, logs and historical exports moved to `/Users/noahs/omega-data/smes/phaseB2_aster/retained`, preserving the `b2/` and `bench/` layout required by `/work/b2/...` and `/work/bench/...` exports. `data/catalog/phaseB2_aster/location.json` records the location and complete migration receipt.

The retained `b2/params.json` and `b2/analysis.json` are frozen copies of the project geometry and 2D reference inputs used by the current baseline. New preparations read these selected working-run snapshots, never changing global project outputs. This prevents later project calculations from silently changing the geometry used to interpret old solver evidence.

Reanalyse without running a solver:

```sh
.venv/bin/python sim/phaseB2_aster/campaign.py --run-dir /Users/noahs/omega-data/smes/phaseB2_aster/retained b2/post.py --output-dir /Users/noahs/omega-runs/smes/phaseB2_aster/analysis/my-check/b2
.venv/bin/python sim/phaseB2_aster/campaign.py --run-dir /Users/noahs/omega-data/smes/phaseB2_aster/retained bench/check_bench.py --output-dir /Users/noahs/omega-runs/smes/phaseB2_aster/analysis/my-check/bench
```

Both JSON results exactly matched the current-source pre-migration baseline after the old data locations were removed. All failed and orientation-check evidence remains retained. No finite-element solver was run during migration.

Each analysis destination must be new. Results and plots are prepared together in a private staging directory and published only after the complete analysis succeeds; an existing destination or concurrent attempt is refused. Use a new edition directory for another check. Script imports do not read parameter snapshots, parse command arguments or start generation. The dispatcher authorizes the resolved `b2/` or `bench/` working directory, including symlink targets, before launching a script.

For new calculations, copy retained inputs to a new working campaign root outside source, remove the `.retained-campaign` marker from that **copy**, and use `campaign.py --run-dir /absolute/new/work b2/make_cases.py`. The retained original is analysis only. Docker uses `sim/phaseB2_aster/run.sh /absolute/new/work b2/comb_bonded.export`; `/work` is writable and `/source` is read-only. Copy standalone `.comm` sources into the appropriate working subdirectory before execution.

`wheels/npfix` intentionally stays with `Dockerfile.aster-rosetta`: Docker copies this generic NumPy 1.26.4 overlay into `/opt/npfix` to avoid the vendor build's Zen2 instructions causing SIGILL under Rosetta. It is a build dependency, rather than solver output. Its bytes and versions were preserved.
