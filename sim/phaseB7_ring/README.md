# B7 source and campaign data

This directory contains solver scripts, Code_Aster command sources and report text. Frozen solver inputs, outputs, failed attempts, messages and logs live at `/Users/noahs/omega-data/smes/phaseB7_ring/retained`. The location and hash receipt are recorded in `../../data/catalog/phaseB7_ring/location.json` (relative to the project root, `data/catalog/phaseB7_ring/`). The old source-adjacent data paths are intentionally absent.

Reanalyse the retained bundle without running a solver:

```sh
.venv/bin/python sim/phaseB7_ring/campaign.py --run-dir /Users/noahs/omega-data/smes/phaseB7_ring/retained post7.py --output-dir /Users/noahs/omega-data/smes/phaseB7_ring/analysis/my-check/post mu0
.venv/bin/python sim/phaseB7_ring/campaign.py --run-dir /Users/noahs/omega-data/smes/phaseB7_ring/retained calib.py --output-dir /Users/noahs/omega-data/smes/phaseB7_ring/analysis/my-check/calibration
```

`calib.py` and `seam_nominal.py` calculate the upper-plug bolt reaction intermediate directly from the selected run arrays, springs and geometry; they never read an old `results_mu0.json` from an output directory. Each postprocessor requires a new `--output-dir` and publishes its complete edition from claimed staging only after success. Existing completed editions cannot be reused or overwritten. Other postprocessors use the same required `--output-dir` option. All seven available retained-analysis paths were replayed after relocation; their JSON SHA-256 hashes exactly match the pre-migration analysis. This preserves numerical results and does not qualify previously failed or unconverged runs.

For new solver work, copy the retained inputs to a **new working directory** outside source, remove the `.retained-campaign` marker from that **copy**, then use `campaign.py --run-dir /absolute/new/work SCRIPT.py [arguments]` for preparation. Do not run preparation or solvers against the retained evidence. Source-relative templates are read from this directory; geometry and generated inputs come from the selected run. The seam solver's regenerable cache defaults to the working run's `.cache`, including direct execution. An explicit `SCR` override remains supported when it is outside source and retained evidence, with ancestor and symlink checks before cache creation.

Docker runs use `sim/phaseB7_ring/run.sh /absolute/new/work file.export`. The selected work directory is writable at `/work`; source is read-only at `/source`. Standalone `.comm` solver sources must be copied into the working directory before their matching export is run. No solver or new finite-element campaign was executed during relocation.

All Python commands are import-safe: importing geometry or a command does not read a design, create an output/cache, parse CLI arguments, mesh or solve. Geometry is loaded explicitly from the selected snapshot, and preparation commands enforce the writable-run boundary even when called directly. This fixes import-triggered work while preserving each command's numerical algorithm and positional CLI arguments.

Mesh outputs must use `.msh` filenames within the selected writable destination; mesh and derived statistics paths are checked for protected aliases and input collisions before loading Gmsh. The host dual solver admits only content-identified `ss_H-v2-<digest>.npz` caches, binding the assembled stiffness, interface operator, load vectors, producer source and numerical-library versions. Completed cache files publish atomically from a flushed same-directory temporary file without replacing any existing name. Historical `ss_H.npz` files are left unchanged and never reused by this edition. No new host solve was performed to validate this storage change.
