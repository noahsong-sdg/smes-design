# Phase B3: power-design flat-pack stress and fatigue (Code_Aster 17.4)

The design is power_design.design(20e3, 3.0, 40):
- R = 2.851 m, a = 0.950 m, NI = 1.268 MA per coil.
- Flat pack 20 × 400 mm at J = 158.5 A/mm²: 2 radial layers of 10 mm, with 32 axial turns of 12.5 mm.
- 20 mm 316LN case with a bonded bearing nose (minimum 15 mm) and a separate bucking cylinder.
- Fit: the sector needs a 0.22 m case half-width against 0.327 m available, so it fits the ~0.66 m chord.

The model is a quarter sector (mirrors at y=0, z=0 and φ=10°), meshed with TETRA10: 44,361 elements and 83,697 nodes.

To reproduce, run `python mesh_b3.py; python lorentz3.py; python make_cases.py; ../phaseB2_aster/run.sh mu0; python post3.py mu0; python summarize.py`.

## Model deviations and assumptions
- **Friction run failed.** The μ=0.25 Coulomb run (mu025) did not converge in its first increment, even after cutting the step down 5 levels. All results are from the frictionless **mu=0** run, as the coordinator allowed, so the slip values are an **upper bound**.
- **Load path.** Cool-down (293 to 20 K) and I0 are ramped together. Cool-down alone gave a singular matrix. The sequence is then 0.5·I0, I0, 0.5·I0. The fatigue cycle is taken between I0 (t3) and 0.5·I0 (t4). Force scales with I², so each cycle swings 75% of the full Lorentz load.
- **Pack.** The pack is homogenized orthotropic (E 35/35/110 GPa). The turn-layer interfaces, the pack/case side and the outer interfaces are frictionless unilateral contact, so the pack carries no tension across them.
- **ASSUMED fatigue data (not sourced).** The 316LN fatigue strength at 1e8 cycles is taken as **300 MPa amplitude, fully reversed**. UTS is taken as 1250 MPa (77 K) and the Basquin exponent as b = −0.09. These values need verification against cryogenic S-N data before any margin is relied on.
- **Weld method.** Welds use IIW FAT71/FAT90 on the principal stress range: slope m=3 up to 1e7 cycles, m=22 beyond, with no mean-stress credit.

## Field (magpylib)
- B_peak is 3.25 T.
- B⊥ (normal to the tape face) peaks at 2.81 T at the axial pack edge, where B∥ is 0.68 T, so the field there is 76° from the tape plane.
- B∥ peaks at 3.11 T.

For comparison, sizing.py's 1.25 peak factor badly underestimates the peak for compact packs: the 64 × 68 mm pack reaches 8.0 T (peak_check.json).

## Stress (von Mises, MPa, max / p99)
| part | I0 | 0.5·I0 |
|---|---|---|
| case | 410 / 204 | 79 / 40 |
| nose | 491 / 206 | 81 / 35 |
| bucking cylinder | 131 / 119 | 28 / 25 |
| pack layer B0 | 75 / 32 | 15 / 8 |
| pack layer B1 | 52 / 27 | 9 / 7 |

- The maxima are at the bonded re-entrant nose-end corner (z ≈ 0.41 m), which is a mesh singularity. Away from it (excluding 50 mm around the corner), the case is 293 / 175 MPa at I0.
- Displacement: 20.6 mm max at I0 (including cool-down shrink) and 11.9 mm at 0.5·I0. The swing per cycle is 8.8 mm.

## Cycling and fatigue (case 316LN; cycle I0 ↔ 0.5·I0)
| quantity (MPa) | all nodes (corner) | excl. corner |
|---|---|---|
| σa max (σm there) | 169 (241) | 120 (174) |
| Goodman eq. amplitude, max / p99 | 210 / 91 | 139 / 78 |
| principal range, max / p99 | 349 / 162 | 235 / 143 |

Safety factors on stress (SF_σ) and life (SF_N):

| check | 1e8 cyc (5M/yr × 20 yr) | 6.8e5 cyc (34k/yr × 20 yr) |
|---|---|---|
| base metal Goodman, corner max | SF_σ 1.43, SF_N 53 | SF_σ 2.24, SF_N 7.8e3 |
| base metal Goodman, excl. corner | SF_σ 2.16 (p99 3.85) | SF_σ 3.39 (p99 6.0) |
| bucking cylinder | SF_σ 5.4 | higher |
| weld FAT71, p99 range 162 | allow 37 → SF_σ 0.23 | allow 102 → SF_σ 0.63 |
| weld FAT90, p99 range 162 | allow 47 → SF_σ 0.29 | allow 129 → SF_σ 0.80 |
| weld FAT90, excl. corner p99 143 | SF_σ 0.33, SF_N 0.005 | SF_σ 0.90, SF_N 0.74 |
| weld FAT71/90 at corner max 349 | SF_σ 0.11/0.14 | SF_σ 0.29/0.37 (life 1.7e4 / 3.4e4 cycles) |

**Verdict**
- **Base metal** passes at both duties, on the assumed S-N data.
- **Welds** fail at 1e8 cycles by a factor of about 3–9 on stress in the highly stressed case regions. At 6.8e5 cycles they are marginal: FAT90 away from the corner gives SF 0.9.
- **Implications:**
  - Welds must be placed in low-range regions, with an allowable range of ≤ 37–47 MPa at 1e8 cycles.
  - The nose-end transition needs radiusing or detail design.
  - Alternatively, the case needs to be thicker. Roughly 2–3× lower stress range is needed for welds at 1e8 cycles.
  - The 5M swings/yr duty is the design driver.

## Inter-turn slip per cycle (frictionless, so an upper bound)
| interface | max µm | p95 µm |
|---|---|---|
| between turn layers (I0) | 106 | 90 |
| pack to case outer (IO) | 81 | 74 |
| pack side (SD) | 53 | 50 |

- The turn-layer interface also opens by up to 94 µm normal to the face at I0.
- All interfaces are in the gross-slip regime (>10–50 µm).
- No published REBCO fretting threshold for slip amplitude was found. There is evidence that contact resistance between REBCO and steel degrades after about 30k cycles of pressure loading at 4.2 K without impregnation.
- Friction (μ 0.2–0.3) would reduce this slip. That could not be quantified because the friction run did not converge. Fretting is an open risk at 1e8 cycles.

## Delamination
- Transverse tension σ_ρ in the pack: B1 max 3 MPa; B0 p99 5.7 MPa (7.0 at 0.5·I0), with a local maximum of 40.6 MPa.
- The B0 local maximum sits inside a homogenized layer bonded to the case. That is a modelling artefact, because a real dry-wound stack can't carry tension.
- Across the actual turn interface the contact separates (up to 94 µm) rather than carrying tension, so the tapes are not pulled apart.
- This is not delamination of the tape itself. It does mean the pack lifts off and loses contact pressure under load, which bears on the fretting and contact-resistance risk above.

## Limitations
- No friction, so slip is overstated and the stress redistribution is approximate.
- The pack is homogenized (2 radial layers, not 64 turns).
- The corner singularity is unresolved.
- The S-N data is assumed.
- There is a weak outer-leg spring.
- The out-of-plane load from neighbouring coils is only coarsely represented (4×4 filaments).

Files: results.json (complete), results_mu0.json, plot_mu0.png, lorentz_info.json, peak_check.json, b3_stats.json, summarize.py.
