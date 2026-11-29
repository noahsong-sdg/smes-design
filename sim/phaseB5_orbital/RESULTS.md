# Phase B5: orbital_dc optimum, stress check and fourth stress-fit anchor (Code_Aster 17.4)

**Purpose.** This is a blind test of the three-anchor stress fit, σ = C·p·(a/t)^β·(pa/a)^γ, which passed exactly through B2, B3 and B4. The fit's prediction was written into `design.json` before the run.

**Geometry.** This is the orbital_dc/cowound optimum of the three-anchor fit, saved as `x_orbital_3anchor.json`, with n rounded from 23.8 to 24:
- R 1.567 m, a 0.442 m (k = 3.55)
- Pack: 86.3 mm radial × 146.0 mm axial
- 3792 turns at 9.66 kA, with 13 tapes per turn
- 316LN case, 59.1 mm thick

Against the anchors, this point is new in several ways: n = 24 (the anchors have 17–18), pr/a = 0.195 (the anchors span 0.021–0.159), and k = 3.55. Its a/t is 7.5, close to B4's 7.2. Its pa/a is 0.33, close to B2's 0.32.

**Method.** The scripts are B4's.
- Mesh: TETRA10 at h = 16 mm, giving 142.5k nodes and about 4 elements through the case wall.
- Contact: frictionless (μ = 0). The load path is the same as B3/B4: cool-down plus I0, then 0.5 I0, I0, 0.5 I0.
- Run time: 3.2 h wall.
- A first attempt stopped at the CPU-time limit (`mu0_attempt1.mess`). Code_Aster reported 6.3 h for one Newton iteration, against 1187 s elapsed as the container measured it. The host most likely slept and the time was charged to the run. The rerun used `caffeinate`.

Reproduce:
`python mesh_b3.py 0.016; python lorentz3.py; python make_cases.py; ./run.sh /work/mu0.export; python post3.py mu0; python summarize.py`

**Field (magpylib, `lorentz_info.json`).**
- B_max in the pack: 8.14 T. The model gave 8.20 T, so the model is 0.7 % high.
- B_perp max: 4.12 T.
- Inward force: 1.09 MN per coil.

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
- Max displacement 6.3 mm.
- Swing per cycle 0.22 mm.
- Slip at the interfaces is under 17 µm per cycle. This is an upper bound, because the run is frictionless.

## Fatigue at the orbital duty

The duty is 5e6 cycles/yr × 10 yr = 5e7 cycles.
- IIW FAT90 allowable range at 5e7: **48.9 MPa** (m = 3 to 1e7, then m = 22).
- Principal stress range in the case, 0.5 I0 to I0: 60.0 MPa max, **51.2 MPa p99**.

| Basis | Weld SF |
|---|---|
| FE principal range, max | 0.82 |
| FE principal range, p99 | **0.95** |
| Model proxy (0.75·σ_vm p99 from FE) | 0.88 |
| Base metal (Goodman) | about 9 |

The design as optimised is **about 5 % short on weld fatigue** at p99, and fails at the hot spot.

The model's 0.75·σ_vm proxy for the range is conservative here. The ratio of FE range to von Mises is 0.69 (it was 0.66 at B4).

Note that `post3.py` and `summarize.py` print B3's duties (1e8 and 6.8e5 cycles). The 5e7 numbers above are recomputed by hand from the p99 and max ranges.

## Consequence for the integrated model (`integrated/stress_fit_cv.py`)

With four anchors I checked four forms of the fit. Each form was least-squares fitted to all four anchors, then cross-checked by leave-one-out (LOO): fit on three anchors and predict the fourth.

| Form | Residuals, B2/B3/B4/B5 (%) | LOO, B2/B3/B4/B5 (%) |
|---|---|---|
| C p (a/t)^β | +18 / −6 / −15 / +6 | +25 / −48 / −25 / +10 |
| C p (a/t)^β (pa/a)^γ (previous) | +6 / −2 / +1 / −5 | +12 / −28 / **+90** / −13 |
| **C p (a/t)^β (pr/a)^γ (adopted)** | −1 / 0 / 0 / +1 | **−2 / +7 / −3 / +2** |
| C p (a/t)^β ((pa+pr)/a)^γ | +8 / −3 / +1 / −5 | +13 / −31 / +239 / −15 |

The adopted fit is C = 0.186, β = 1.113, γ = −0.290. It says a deeper winding pack lowers case stress. That is plausible: a deeper pack carries and spreads more of the inward load before it reaches the case wall.

Pack axial width was the wrong variable. The previous fit's γ on pa/a came from one point, B4.

The new fit has 4 points and 3 parameters, so one degree of freedom. LOO within 7 % is good evidence for interpolation and says nothing about extrapolation. The optimiser is therefore held inside the anchor envelope:
- a/t 6.5–50
- pr/a 0.02–0.20
- pa/a 0.30–0.70. This constraint is kept as a coverage limit even though pa no longer appears in the fit.

What this does not cover:
- **Friction.** All the anchors are frictionless, and the μ = 0.25 runs did not converge at B3.
- **Weld detail.** The weld detail class is assumed, not measured.
- **Mesh convergence.** B5 was not mesh-converged. B4 used h = 10 mm on a 31.6 mm wall and B5 used 16 mm on a 59 mm wall, so both have about 3–4 elements through the wall.

## Re-optimised with the four-anchor fit (`integrated/optimize.json`)

A first pass bounded only a/t, pr/a and pa/a. It moved navy to n = 12, outside the 17–24 coils the anchors span (`optimize_4anchor_unbounded_n.json`). I added `stress_fit_n` (17–24 coils) and re-ran. Results below are the better of the two detection options for each app.

| App | 3-anchor fit | 4-anchor fit | Now binding |
|---|---|---|---|
| navy_pulse | 11.8 t | **11.6 t** (5.2 m³) | weld fatigue, k at the anchor edge (3.96) |
| orbital_dc | 57.6 t | **56.1 t** (22.5 m³) | weld fatigue, fits_inner_leg |
| ai_smoothing TCO | $27.3M | **$26.1M** | pr/a at the edge |
| energy_10MJ TCO | $5.6M | **$5.56M** | weld fatigue / pr/a |

The B4 jump (8.9 → 11.8 t navy, 44.8 → 57.6 t orbital) stands. B5 moves the optima by only 1–4 %.

Every optimum now sits at **pr/a ≈ 0.20**, the top of both the anchor envelope and the field-surrogate grid. The fit rewards deeper packs, so the next extrapolation pressure is there. A fifth anchor at pr/a ≈ 0.3, with a field-surrogate extension, would test whether the trend continues.

Navy and orbital also sit at k ≈ 3.96, the top of the anchor k range (3.0–3.97).
