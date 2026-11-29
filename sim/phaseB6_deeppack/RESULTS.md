# Phase B6: deep-pack anchor, pr/a 0.30 (Code_Aster 17.4)

**Purpose.** This is a blind test of the four-anchor fit σ = C·p·(a/t)^β·(pr/a)^γ, at a pack deeper than any earlier anchor. Every four-anchor optimum had been pushed to pr/a ≈ 0.20, the edge of the data, because that fit says a deeper pack lowers case stress. Both predictions were written into `design.json` before the run.

**Geometry.** The starting point is the orbital_dc/plain four-anchor optimum, with these changes:
- n = 18
- Pack aspect 1.4, giving pr/a = 0.299 and pa/a = 0.419 (pr/pa = 0.71)
- Case 41.1 mm, set to a/t = 10, so that a/t stays inside the anchor range (as optimised it would have been 6.9, below B4's 7.2)

Resulting design:
- R 1.633 m, a 0.411 m (k = 3.97)
- Pack: 122.8 mm radial × 172.0 mm axial
- 3204 turns at 12.56 kA

**Method.**
- Mesh: TETRA10 at h = 14 mm, giving 197k nodes and about 3 elements through the wall.
- Contact: frictionless. The load path is the same as B3–B5.
- Run time: 6.4 h wall, under `caffeinate`.

Reproduce:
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
| Four-anchor (pr/a) fit, the fit in use | 111.1 | **16 % low** |
| Three-anchor (pa/a) fit, the one it replaced | 136.2 | 3 % high |

Other results:
- Max displacement 6.4 mm.
- Swing per cycle 0.30 mm.
- Interface slip under 31 µm per cycle. This is an upper bound, because the run is frictionless.

**Fatigue at the orbital duty (5e7 cycles).**
- FAT90 allowable range: 48.9 MPa.
- Principal stress range: 87.7 p99 / 102 max MPa.
- Weld SF: 0.56 p99 / 0.48 max.
- Base metal: SF about 5.

This geometry is not a design. Its job is to place an anchor.

## What it says about the fit (`integrated/stress_fit_cv.py`, five anchors)

Making the pack deeper does **not** lower case stress the way the pr/a fit claimed. The leave-one-out check after B5 (within 7 %) favoured that form, yet it failed its first blind test. With five anchors, nine forms were refitted and checked by leave-one-out (LOO):

| Form | LOO rms | Worst LOO |
|---|---|---|
| (a/t) alone | 27 % | −49 % (B3) |
| (a/t)(pa/a) | 16 % | −31 % (B3) |
| (a/t)(pr/a) | 15 % | −23 % (B3) |
| **(a/t)(pr/pa), adopted** | **9 %** | **−17 % (B3)** |
| (a/t)(pa/a)(pr/a) | 17 % | +24 % (B4) |
| others (k, n, pa+pr terms) | 27–49 % | up to −97 % |

The adopted fit is C = 0.207, β = 1.252, γ = −0.155. It reads as follows: a pack that is deep relative to its own width, i.e. squarer, spreads the inward load better than a flat one, but only weakly.

Choosing the best of nine forms on five points flatters its own LOO. And every blind prediction to date came in **low**:

| Anchor | Actual / predicted |
|---|---|
| B4 | 1.58 |
| B5 | 1.14 |
| B6 | 1.19 |

That pattern is what you expect when an optimiser hunts for the corner where the fit is most optimistic. So the model now applies **STRESS_MARGIN = 1.15** to the fitted stress, which covers the worst LOO miss. `check.py` compares the bare fit (margin 1.0) against the anchors. The optimiser runs with the margin on, and also with it off for comparison.

The envelope now includes:
- pr/a up to 0.30 (from 0.20)
- pr/pa 0.05–0.72
- The existing a/t, pa/a and coil-count bounds

The field surrogate was extended to pr/a 0.3 and 0.4 (`integrated/field_surrogate_extend.py`). The old grid is kept as `field_surrogate_pr02.npz`.

## Re-optimised with the five-anchor fit

Results are the best feasible of the two detection options for each app. Files:
- `integrated/optimize.json`: margin 1.15, the design basis.
- `optimize_5anchor_nomargin.json`: margin 1.0.

| App | 4-anchor (pr/a) | 5-anchor, no margin | **5-anchor, ×1.15 margin** |
|---|---|---|---|
| navy_pulse mass | 11.6 t | 11.9 t | **13.2 t** |
| orbital_dc mass | 56.1 t | 58.9 t | **66.3 t** |
| ai_smoothing TCO | $26.1M | $26.5M | **$26.7M** |
| energy_10MJ TCO | $5.56M | $5.21M | **$5.21M** |

Notes:
- **Pack shape.** The optima now sit inside the pack-shape envelope (pr/pa 0.42–0.54), where the anchors are well spread, so they are no longer pressed against the pr/a edge.
- **Weld fatigue** still binds everywhere except energy_10MJ/plain.
- **Mass-limited apps carry the margin.** The 1.15 margin costs navy and orbital about 12 % mass. Ground TCO moves under 1 %.
- **Major/minor radius ratio.** Navy and orbital optima sit at k ≈ 3.97–3.99. That is the top of the anchor k range (B4 and B6 are at 3.97) and of the field-surrogate grid (k = 4). The optimiser wants a slimmer ring (larger R relative to a). An anchor at k ≈ 5, together with a surrogate extension, is the next test if those masses matter.
