# Phase B5: stress check of the orbital_dc optimum, and the fourth anchor of the stress fit (Code_Aster 17.4)

Storage migration: original meshes, solver outputs and failed-run diagnostics are preserved in `/Users/noahs/omega-data/smes/phaseB5_orbital/retained/`. Small published snapshots and SHA-256 relocation receipt are in `data/catalog/phaseB5_orbital/`. Current explicit run/analysis commands are documented in [data/README.md](../../data/README.md); historical filenames below refer to that retained bundle.

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

**Purpose.** This is a blind test of the three-anchor stress fit, σ = C·p·(a/t)^β·(pa/a)^γ. That fit went exactly through B2, B3 and B4. The prediction of the fit was written into `design.json` before the run.

**Geometry.** The orbital_dc/cowound optimum of the three-anchor fit, saved as `x.json`, with n rounded from 23.8 to 24:
- R 1.567 m, a 0.442 m (k = 3.55)
- Pack: 86.3 mm radial × 146.0 mm axial
- 3792 turns at 9.66 kA, with 13 tapes per turn
- 316LN case, 59.1 mm thick

This point is different from the anchors in some ways: n = 24 (the anchors have 17–18), pr/a = 0.195 (the anchors have 0.021–0.159), and k = 3.55. Its a/t is 7.5, near the B4 value of 7.2. Its pa/a is 0.33, near the B2 value of 0.32.

**Method.** The scripts are the B4 scripts.
- Mesh: TETRA10 at h = 16 mm. This gives 142.5k nodes and approximately 4 elements through the case wall.
- Contact: frictionless (μ = 0). The load sequence is the same as B3/B4: cool-down with I0, then 0.5 I0, I0, 0.5 I0.
- Run time: 3.2 h.
- The first run stopped at the CPU-time limit (its log is in the git history). Code_Aster reported 6.3 h for one Newton iteration. The container measured 1187 s. Probably, the host went to sleep and the run got the time. The second run used `caffeinate`.

To repeat processing, use the explicit `--run-dir` and separate `--output-dir` commands in [data/README.md](../../data/README.md). A new FE solve requires a separately prepared writable run directory.
`python mesh_b3.py 0.016; python lorentz3.py; python make_cases.py; ./run.sh /work/mu0.export; python post3.py mu0; python summarize.py`

**Field (magpylib, `lorentz_info.json`).**
- B_max in the pack: 8.14 T. The model gave 8.20 T. Thus, the model is 0.7 % high.
- B_perp max: 4.12 T.
- Inward force: 1.09 MN on each coil.

## Stress (von Mises at I0)

| Part | max (MPa) | p99 (MPa) |
|---|---|---|
| Case | 92.8 | **74.3** |
| Nose | 113 | 80 |
| Bucking cylinder | 64 | 61 |
| Pack (B0 / B1) | 21 / 21 | 18 / 18 |

| Prediction | Case p99 (MPa) | Error |
|---|---|---|
| Three-anchor fit (blind) | 65.0 | **−12.5 %** (FE / fit = 1.14) |
| Four-anchor pr/a fit (see below) | 75.0 | +0.9 % |

Other results:
- Maximum displacement 6.3 mm.
- Change in each cycle 0.22 mm.
- The slip at the interfaces is less than 17 µm in each cycle. This is an upper limit, because the run is frictionless.

## Fatigue at the orbital duty

The duty is 5e6 cycles/yr × 10 yr = 5e7 cycles.
- IIW FAT90 allowable range at 5e7: **48.9 MPa** (m = 3 up to 1e7, then m = 22).
- Principal stress range in the case, 0.5 I0 to I0: 60.0 MPa max, **51.2 MPa p99**.

| Basis | Weld SF |
|---|---|
| FE principal range, max | 0.82 |
| FE principal range, p99 | **0.95** |
| Model proxy (0.75·σ_vm p99 from FE) | 0.88 |
| Base metal (Goodman) | approximately 9 |

The optimised design is **approximately 5 % short on weld fatigue** at p99. It fails at the hot spot.

Here, the 0.75·σ_vm proxy of the model for the range is conservative. The ratio of FE range to von Mises is 0.69 (0.66 at B4).

NOTE: `post3.py` and `summarize.py` print the B3 duties (1e8 and 6.8e5 cycles). The 5e7 values above are calculated by hand from the p99 and max ranges.

## Effect on the integrated model (`integrated/stress_fit_cv.py`)

With four anchors, the study examined four forms of the fit. Each form was a least-squares fit to all four anchors. Then a leave-one-out (LOO) check: fit on three anchors and predict the fourth.

| Form | Residuals, B2/B3/B4/B5 (%) | LOO, B2/B3/B4/B5 (%) |
|---|---|---|
| C p (a/t)^β | +18 / −6 / −15 / +6 | +25 / −48 / −25 / +10 |
| C p (a/t)^β (pa/a)^γ (previous) | +6 / −2 / +1 / −5 | +12 / −28 / **+90** / −13 |
| **C p (a/t)^β (pr/a)^γ (selected)** | −1 / 0 / 0 / +1 | **−2 / +7 / −3 / +2** |
| C p (a/t)^β ((pa+pr)/a)^γ | +8 / −3 / +1 / −5 | +13 / −31 / +239 / −15 |

The selected fit is C = 0.186, β = 1.113, γ = −0.290. It shows that a deeper winding pack decreases the case stress. This is physically possible: a deeper pack carries and spreads more of the inward load before the load gets to the case wall.

The axial width of the pack was the wrong variable. In the previous fit, γ on pa/a came from one point only (B4).

The new fit has 4 points and 3 parameters. Thus, it has one degree of freedom. LOO in 7 % is good evidence for interpolation. It gives no evidence for extrapolation. Thus, the optimiser must stay in the anchor envelope:
- a/t 6.5–50
- pr/a 0.02–0.20
- pa/a 0.30–0.70. This limit stays as a coverage limit, although pa is not in the fit now.

The fit does not include these items:
- **Friction.** All the anchors are frictionless. The μ = 0.25 runs did not converge at B3.
- **Weld detail.** The weld detail class is assumed, not measured.
- **Mesh convergence.** B5 is not mesh-converged. B4 used h = 10 mm on a 31.6 mm wall. B5 used 16 mm on a 59 mm wall. Thus, both have approximately 3–4 elements through the wall.

## Optima with the four-anchor fit

NOTE: Phase B6 showed that this fit is not correct for deeper packs, and replaced it. `sim/phaseB6_deeppack/RESULTS.md` gives the current fit and optima. This section shows why B6 was necessary.

The first optimisation limited only a/t, pr/a and pa/a. It moved navy to n = 12. This is outside the anchor range of 17–24 coils. Thus, `stress_fit_n` (17–24 coils) was added, and the optimisation was done again. The table gives the better of the two detection options for each application.

| Application | Mass | Limits that apply |
|---|---|---|
| navy_pulse | **11.6 t** (5.2 m³) | weld fatigue; k at the anchor edge (3.96) |
| orbital_dc | **56.1 t** (22.5 m³) | weld fatigue; fits_inner_leg |

The 20-year cost of AI smoothing comes from the economics model, not from this table. See `integrated/economics/smes_economics.html`.

All optima are at **pr/a ≈ 0.20**. This is the top of the anchor envelope and of the field-surrogate grid. The fit gives a lower stress for deeper packs. Thus, the optimiser goes to that edge. A fifth anchor at pr/a ≈ 0.3, with a larger field-surrogate grid, can show whether the trend continues.

Navy and orbital are also at k ≈ 3.96. This is the top of the anchor k range (3.0–3.97).
