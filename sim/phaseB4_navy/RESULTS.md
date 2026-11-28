# Phase B4: navy_pulse optimum, stress check (Code_Aster 17.4)

The geometry is the navy_pulse/cowound optimum from integrated/optimize.json (2-anchor stress fit):
- 17 coils, R 0.907 m, a 0.228 m
- pack 22.6 x 153 mm
- 4.66 kA
- 31.6 mm 316LN case

The scripts are B3's, with geom3 reading design.json. TETRA10 at h = 10 mm; the 6 mm mesh (709k nodes) exceeded memory. Frictionless (mu=0), with the same load path as B3.
Reproduce: `python mesh_b3.py 0.010; python lorentz3.py; python make_cases.py; ./run.sh /work/mu0.export; python post3.py mu0; python summarize.py`.

**Field (magpylib):** B_peak 10.08 T, B_perp 6.58 T. The integrated model gave 10.31 / 6.97, 2–6 % conservative.

**Stress (von Mises at I0, max / p99 MPa):**

| Part | max / p99 MPa |
|---|---|
| Case | 174 / 139.5 (the model predicted 88) |
| Nose | 168 / 116 |
| Bucking cylinder | 83 / 76 |
| Pack | 40–71 |

Max displacement is 3.6 mm; the swing per cycle is 0.22 mm.

**Fatigue:** the principal stress range in the case is 121 max / 92 p99 MPa. At the navy duty (2e5/yr x 25 yr = 5e6 cycles), IIW FAT90 allows 66 MPa.
- Weld SF: 0.55 max, 0.72 p99. **The design as optimised fails weld fatigue.**
- Base metal: SF about 4.

post3/summarize print B3's 1e8 and 6.8e5 duties; recompute for 5e6 as above.

## Consequence for the integrated model
The 2-anchor stress fit (B2, B3) under-predicted this case by 1.58x. B4 is now the third anchor. The form becomes sigma = C p (a/t)^beta (pa/a)^gamma, with C 0.220, beta 1.472, gamma 0.505. That is an exact fit with **no residual check**, so a fourth anchor is needed.

The optimiser exploited gamma by going below the anchors' pa/a. It is now constrained to the anchor envelope: pa/a 0.30–0.70, a/t 6.5–50.

Re-optimised (old -> new):

| Case | Old | New | Binding |
|---|---|---|---|
| navy | 8.9 t | **11.8 t** | weld fatigue and the a/t envelope edge |
| orbital_dc | 44.8 t | **57.6 t** | |
| ai_smoothing TCO | $27.0M | **$27.3M** | |
| energy_10MJ TCO | $5.7M | $5.6–5.8M | |

The lever studies (integrated/levers/) used the old fit, so their baselines are 20–30 % light on mass for the weld-limited apps.
