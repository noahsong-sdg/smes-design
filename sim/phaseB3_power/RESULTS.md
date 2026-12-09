# Phase B3: stress and fatigue of the flat pack of the power design (Code_Aster 17.4)

Storage migration: original meshes, solver outputs and failed-run diagnostics are preserved in `/Users/noahs/omega-data/smes/phaseB3_power/retained/`. Small published snapshots and SHA-256 relocation receipt are in `data/catalog/phaseB3_power/`. Current explicit run/analysis commands are documented in [data/README.md](../../data/README.md); historical filenames below refer to that retained bundle.

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

The design is power_design.design(20e3, 3.0, 40):
- R = 2.851 m, a = 0.950 m, NI = 1.268 MA per coil.
- Flat pack 20 × 400 mm at J = 158.5 A/mm²: 2 radial layers of 10 mm, with 32 axial turns of 12.5 mm.
- 20 mm 316LN case with a bonded bearing nose (minimum 15 mm) and a separate bucking cylinder.
- Fit: the sector needs a case half-width of 0.22 m. The available half-width is 0.327 m. Thus, it fits in the chord of approximately 0.66 m.

The model is a quarter sector (mirrors at y=0, z=0 and φ=10°), with a TETRA10 mesh: 44,361 elements and 83,697 nodes.

To repeat processing, use the explicit `--run-dir` and separate `--output-dir` commands in [data/README.md](../../data/README.md). A new FE solve requires a separately prepared writable run directory.

## Model differences and assumptions
- **The friction run failed.** The μ=0.25 Coulomb run (mu025) did not converge in its first increment. The step was decreased 5 times. All results come from the frictionless **mu=0** run. Thus, the slip values are an **upper limit**.
- **Load sequence.** Cool-down (293 to 20 K) and I0 increase together. Cool-down alone gave a singular matrix. The sequence is then 0.5·I0, I0, 0.5·I0. The fatigue cycle is between I0 (t3) and 0.5·I0 (t4). Force is proportional to I². Thus, each cycle changes the Lorentz load by 75 % of the full load.
- **Pack.** The pack is a homogenized orthotropic material (E 35/35/110 GPa). The turn-layer interfaces, the pack/case side and the outer interfaces have frictionless unilateral contact. Thus, the pack carries no tension across them.
- **ASSUMED fatigue data (no source).** The 316LN fatigue strength at 1e8 cycles is **300 MPa amplitude, fully reversed**. UTS is 1250 MPa (77 K). The Basquin exponent is b = −0.09. Compare these values with cryogenic S-N data before you use a margin.
- **Weld method.** Welds use IIW FAT71/FAT90 on the principal stress range: slope m=3 up to 1e7 cycles, m=22 above 1e7 cycles. There is no mean-stress credit.

## Field (magpylib)
- B_peak is 3.25 T.
- B⊥ (normal to the tape face) has a peak of 2.81 T at the axial pack edge. There, B∥ is 0.68 T. Thus, the field there is 76° from the tape plane.
- B∥ has a peak of 3.11 T.

For comparison: for compact packs, the 1.25 peak factor of sizing.py gives a peak that is much too low. The 64 × 68 mm pack has 8.0 T (peak_check.json).

## Stress (von Mises, MPa, max / p99)
| part | I0 | 0.5·I0 |
|---|---|---|
| case | 410 / 204 | 79 / 40 |
| nose | 491 / 206 | 81 / 35 |
| bucking cylinder | 131 / 119 | 28 / 25 |
| pack layer B0 | 75 / 32 | 15 / 8 |
| pack layer B1 | 52 / 27 | 9 / 7 |

- The maxima are at the bonded re-entrant corner at the end of the nose (z ≈ 0.41 m). This is a mesh singularity. Without the 50 mm around the corner, the case has 293 / 175 MPa at I0.
- Displacement: 20.6 mm max at I0 (with cool-down shrinkage) and 11.9 mm at 0.5·I0. The change in each cycle is 8.8 mm.

## Cycles and fatigue (case 316LN; cycle I0 ↔ 0.5·I0)
| quantity (MPa) | all nodes (corner) | without corner |
|---|---|---|
| σa max (σm there) | 169 (241) | 120 (174) |
| Goodman equivalent amplitude, max / p99 | 210 / 91 | 139 / 78 |
| principal range, max / p99 | 349 / 162 | 235 / 143 |

Safety factors on stress (SF_σ) and life (SF_N):

| check | 1e8 cycles (5M/yr × 20 yr) | 6.8e5 cycles (34k/yr × 20 yr) |
|---|---|---|
| base metal Goodman, corner max | SF_σ 1.43, SF_N 53 | SF_σ 2.24, SF_N 7.8e3 |
| base metal Goodman, without corner | SF_σ 2.16 (p99 3.85) | SF_σ 3.39 (p99 6.0) |
| bucking cylinder | SF_σ 5.4 | higher |
| weld FAT71, p99 range 162 | allowable 37 → SF_σ 0.23 | allowable 102 → SF_σ 0.63 |
| weld FAT90, p99 range 162 | allowable 47 → SF_σ 0.29 | allowable 129 → SF_σ 0.80 |
| weld FAT90, without corner, p99 143 | SF_σ 0.33, SF_N 0.005 | SF_σ 0.90, SF_N 0.74 |
| weld FAT71/90 at corner max 349 | SF_σ 0.11/0.14 | SF_σ 0.29/0.37 (life 1.7e4 / 3.4e4 cycles) |

**Result**
- **Base metal:** passes at the two duties, with the assumed S-N data.
- **Welds:** fail at 1e8 cycles, by a factor of approximately 3–9 on stress, in the high-stress regions of the case. At 6.8e5 cycles, the margin is small: FAT90 away from the corner gives SF 0.9.
- **Effects on the design:**
  - Put the welds in regions with a low stress range. The allowable range is 37–47 MPa or less at 1e8 cycles.
  - The transition at the end of the nose needs a radius or a detail design.
  - Alternatively, make the case thicker. Welds at 1e8 cycles need a stress range approximately 2–3 times lower.
  - The duty of 5M cycles per year sets the design.

## Slip between turns in each cycle (frictionless, thus an upper limit)
| interface | max µm | p95 µm |
|---|---|---|
| between turn layers (I0) | 106 | 90 |
| pack to case outer (IO) | 81 | 74 |
| pack side (SD) | 53 | 50 |

- The turn-layer interface also opens by up to 94 µm normal to the face at I0.
- All interfaces are in the gross-slip regime (more than 10–50 µm).
- The study found no published fretting limit for REBCO slip amplitude. There is evidence that the contact resistance between REBCO and steel becomes worse after approximately 30k pressure cycles at 4.2 K with no impregnation.
- Friction (μ 0.2–0.3) decreases this slip. The study could not calculate how much, because the friction run did not converge. Fretting at 1e8 cycles is an open risk.

## Delamination
- Transverse tension σ_ρ in the pack: B1 max 3 MPa; B0 p99 5.7 MPa (7.0 at 0.5·I0), with a local maximum of 40.6 MPa.
- The B0 local maximum is in a homogenized layer bonded to the case. This is an error of the model, because a real dry-wound stack cannot carry tension.
- At the real turn interface, the contact opens (up to 94 µm). It does not carry tension. Thus, the load does not pull the tapes apart.
- This is not delamination of the tape. But the pack lifts off and loses contact pressure under load. This adds to the fretting and contact-resistance risk above.

## Limits
- No friction. Thus, the slip is too high, and the stress distribution is approximate.
- The pack is homogenized (2 radial layers, not 64 turns).
- The corner singularity is not resolved.
- The S-N data is assumed.
- There is a weak spring on the outer leg.
- The model of the out-of-plane load from the adjacent coils is coarse (4×4 filaments).

Files: results.json (complete), results_mu0.json, plot_mu0.png, lorentz_info.json, peak_check.json, b3_stats.json, summarize.py.
