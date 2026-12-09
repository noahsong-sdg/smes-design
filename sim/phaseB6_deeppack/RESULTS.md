# Phase B6: deep-pack anchor at pr/a 0.30 (Code_Aster 17.4)

Storage migration: original meshes, solver outputs and failed-run diagnostics are preserved in `/Users/noahs/omega-data/smes/phaseB6_deeppack/retained/`. Small published snapshots and SHA-256 relocation receipt are in `data/catalog/phaseB6_deeppack/`. Current explicit run/analysis commands are documented in [data/README.md](../../data/README.md); historical filenames below refer to that retained bundle.

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

**Purpose.** This is a blind test of the four-anchor fit σ = C·p·(a/t)^β·(pr/a)^γ, with a pack deeper than all earlier anchors. That fit says that a deeper pack decreases the case stress. Thus, all four-anchor optima went to pr/a ≈ 0.20, the edge of the data. The two predictions were written into `design.json` before the run.

**Geometry.** The start point is the orbital_dc/plain four-anchor optimum, with these changes:
- n = 18
- Pack aspect 1.4. This gives pr/a = 0.299 and pa/a = 0.419 (pr/pa = 0.71).
- Case 41.1 mm, set to a/t = 10. Thus, a/t stays in the anchor range. The optimised value was 6.9, below the B4 value of 7.2.

The design:
- R 1.633 m, a 0.411 m (k = 3.97)
- Pack: 122.8 mm radial × 172.0 mm axial
- 3204 turns at 12.56 kA

**Method.**
- Mesh: TETRA10 at h = 14 mm. This gives 197k nodes and approximately 3 elements through the wall.
- Contact: frictionless. The load sequence is the same as B3–B5.
- Run time: 6.4 h, with `caffeinate`.

To repeat processing, use the explicit `--run-dir` and separate `--output-dir` commands in [data/README.md](../../data/README.md). A new FE solve requires a separately prepared writable run directory.
`python mesh_b3.py 0.014; python lorentz3.py; python make_cases.py; ./run.sh /work/mu0.export; python post3.py mu0; python summarize.py`

**Field.** The pack maximum is 9.03 T. A direct magpylib calculation with Richardson extrapolation (NF 18/36) gives 9.03 T. The extended field surrogate gives 9.04 T.

## Stress (von Mises at I0)

| Part | max (MPa) | p99 (MPa) |
|---|---|---|
| Case | 160 | **132.6** |
| Nose | 156 | 111 |
| Bucking cylinder | 86 | 76 |
| Pack | 34–42 | 29 |

| Prediction (blind) | Case p99 (MPa) | Result |
|---|---|---|
| Four-anchor (pr/a) fit, the fit in use at the time | 111.1 | **16 % low** |
| Three-anchor (pa/a) fit, the fit before it | 136.2 | 3 % high |

Other results:
- Maximum displacement 6.4 mm.
- Change in each cycle 0.30 mm.
- Interface slip less than 31 µm in each cycle. This is an upper limit, because the run is frictionless.

**Fatigue at the orbital duty (5e7 cycles).**
- FAT90 allowable range: 48.9 MPa.
- Principal stress range: 87.7 p99 / 102 max MPa.
- Weld SF: 0.56 p99 / 0.48 max.
- Base metal: SF approximately 5.

This geometry is not a design. Its function is to give an anchor point.

## Result for the fit (`integrated/stress_fit_cv.py`, five anchors)

A deeper pack does **not** decrease the case stress as the pr/a fit said. After B5, the leave-one-out check (in 7 %) selected that form. But the form failed its first blind test. With five anchors, the study did a new fit of nine forms and a leave-one-out (LOO) check of each:

| Form | LOO rms | Worst LOO |
|---|---|---|
| (a/t) alone | 27 % | −49 % (B3) |
| (a/t)(pa/a) | 16 % | −31 % (B3) |
| (a/t)(pr/a) | 15 % | −23 % (B3) |
| **(a/t)(pr/pa), selected** | **9 %** | **−17 % (B3)** |
| (a/t)(pa/a)(pr/a) | 17 % | +24 % (B4) |
| others (k, n, pa+pr terms) | 27–49 % | up to −97 % |

The selected fit is C = 0.207, β = 1.252, γ = −0.155. Its meaning: a pack that is deep relative to its own width (thus, more square) spreads the inward load better than a flat pack. But the effect is weak.

When you select the best of nine forms on five points, its LOO value looks better than it is. Also, all blind predictions until now were **too low**:

| Anchor | Actual / predicted |
|---|---|
| B4 | 1.58 |
| B5 | 1.14 |
| B6 | 1.19 |

This pattern is expected when an optimiser finds the region where the fit is most optimistic. Thus, the model now multiplies the fitted stress by **STRESS_MARGIN = 1.15**. This covers the worst LOO error. `check.py` compares the fit with no margin (1.0) with the anchors. The optimiser operates with the margin, and also without it for comparison.

The envelope now includes:
- pr/a up to 0.30 (before: 0.20)
- pr/pa 0.05–0.72
- The existing a/t, pa/a and coil-count limits

The field surrogate now includes pr/a 0.3 and 0.4 (`integrated/field_surrogate_extend.py`). The previous grid is in the git history.

## Optima with the five-anchor fit

The results are the best feasible results of the two detection options for each application. `integrated/optimize.json` holds the design basis (margin 1.15).

| Application | No margin | **×1.15 margin** |
|---|---|---|
| navy_pulse mass | 11.9 t | **13.2 t** |
| orbital_dc mass | 58.9 t | **66.3 t** |

The 20-year cost of AI smoothing comes from the economics model, not from this table. See `integrated/economics/smes_economics.html`.

Notes:
- **Pack shape.** The optima are now in the pack-shape envelope (pr/pa 0.42–0.54), where the anchors have a good spread. They are not at the pr/a edge now.
- **Weld fatigue** is the limit in all applications, but not in energy_10MJ/plain.
- **The mass-limited applications pay for the margin.** The 1.15 margin adds approximately 12 % mass to navy and orbital.
- **Ratio of major to minor radius.** The navy and orbital optima are at k ≈ 3.97–3.99. This is the top of the anchor k range (B4 and B6 are at 3.97) and of the field-surrogate grid (k = 4). The optimiser wants a thinner ring (larger R relative to a). If those masses are important, the next test is an anchor at k ≈ 5, with a larger surrogate grid.
