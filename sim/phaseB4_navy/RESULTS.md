# Phase B4: stress check of the navy_pulse optimum (Code_Aster 17.4)

Storage migration: original meshes, solver outputs and failed-run diagnostics are preserved in `/Users/noahs/omega-data/smes/phaseB4_navy/retained/`. Small published snapshots and SHA-256 relocation receipt are in `data/catalog/phaseB4_navy/`. Current explicit run/analysis commands are documented in [data/README.md](../../data/README.md); historical filenames below refer to that retained bundle.

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

The geometry is the navy_pulse/cowound optimum from integrated/optimize.json (2-anchor stress fit):
- 17 coils, R 0.907 m, a 0.228 m
- pack 22.6 × 153 mm
- 4.66 kA
- 31.6 mm 316LN case

The scripts are the B3 scripts. geom3 reads design.json. TETRA10 mesh at h = 10 mm. The 6 mm mesh (709k nodes) needed too much memory. Frictionless (mu=0), with the same load sequence as B3.

To repeat processing, use the explicit `--run-dir` and separate `--output-dir` commands in [data/README.md](../../data/README.md). A new FE solve requires a separately prepared writable run directory.

**Field (magpylib):** B_peak 10.08 T, B_perp 6.58 T. The integrated model gave 10.31 / 6.97. Thus, the model is 2–6 % conservative.

**Stress (von Mises at I0, max / p99 MPa):**

| Part | max / p99 MPa |
|---|---|
| Case | 174 / 139.5 (the model predicted 88) |
| Nose | 168 / 116 |
| Bucking cylinder | 83 / 76 |
| Pack | 40–71 |

The maximum displacement is 3.6 mm. The change in each cycle is 0.22 mm.

**Fatigue:** the principal stress range in the case is 121 max / 92 p99 MPa. At the navy duty (2e5/yr × 25 yr = 5e6 cycles), IIW FAT90 permits 66 MPa.
- Weld SF: 0.55 max, 0.72 p99. **The optimised design fails weld fatigue.**
- Base metal: SF approximately 4.

post3 and summarize print the B3 duties (1e8 and 6.8e5 cycles). Calculate the values for 5e6 cycles again, as above.

## Effect on the integrated model
The 2-anchor stress fit (B2, B3) gave a case stress 1.58 times too low for this design. Thus, B4 became the third anchor of the fit. Phases B5 and B6 added a fourth and a fifth anchor and replaced the form of the fit. `sim/phaseB6_deeppack/RESULTS.md` gives the current fit and the current optima.
