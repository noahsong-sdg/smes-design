# Phase D: results

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

Source data: `results.json` (run `fe.py`). The designs are the 12 lowest-cost type B solenoids of `integrated/architectures/compete.json`, each with its own `s_min`.

## Checks
- **Analytic check:** the hoop stress of a thick cylinder agrees within 7.5e-4, 2.0e-4 and 5.1e-5 on 4, 8 and 16 elements.
- **Field check:** the results with 576 and with 2304 filaments differ by not more than 0.8 %.

## Stress at full current (MPa)
Each pair is FE / model. A negative radial value is compression.

| Duty | Conductor | Reinforcement | r2/r1 | Hoop | Ratio | Peak axial | Ratio | Maximum radial |
|---|---|---|---|---|---|---|---|---|
| central | NbTi_4K | steel | 1.16 | 156 / 500 | 0.31 | 46.4 / 100.9 | 0.46 | -0.05 |
| central | NbTi_4K | cfrp | 1.15 | 156 / 600 | 0.26 | 44.5 / 95.6 | 0.47 | -0.05 |
| central | REBCO20 | steel | 2.70 | 169 / 346 | 0.49 | 2.5 / 2.3 | 1.08 | 0.29 |
| central | REBCO20 | cfrp | 1.92 | 142 / 596 | 0.24 | 4.3 / 4.0 | 1.09 | 0.00 |
| central | MgB2_10 | steel | 1.09 | 69 / 368 | 0.19 | 5.5 / 5.7 | 0.97 | -0.01 |
| central | MgB2_10 | cfrp | 1.09 | 75 / 600 | 0.13 | 5.5 / 5.2 | 1.05 | -0.01 |
| compliant | NbTi_4K | steel | 1.16 | 167 / 500 | 0.33 | 47.4 / 112.6 | 0.42 | -0.05 |
| compliant | NbTi_4K | cfrp | 1.13 | 159 / 600 | 0.26 | 45.6 / 113.9 | 0.40 | -0.06 |
| compliant | REBCO20 | steel | 2.71 | 230 / 444 | 0.52 | 3.5 / 3.3 | 1.07 | 0.42 |
| compliant | REBCO20 | cfrp | 2.33 | 186 / 492 | 0.38 | 3.6 / 3.4 | 1.06 | 0.04 |
| compliant | MgB2_10 | steel | 1.09 | 83 / 468 | 0.18 | 5.4 / 5.3 | 1.02 | -0.01 |
| compliant | MgB2_10 | cfrp | 1.09 | 76 / 532 | 0.14 | 5.5 / 5.3 | 1.04 | -0.01 |

## Comparison with the predictions (README)
| Quantity | Prediction | Result | |
|---|---|---|---|
| Hoop, FE / model | 0.5–0.8 | 0.13–0.52; 1 of 12 in the range | missed |
| Axial, FE / model | 1.2–1.7 | 0.40–1.09; 0 of 12 in the range | missed |
| Radial stress, r2/r1 more than 1.4 | tension, 2–10 MPa | tension in 4 of 4 windings, maximum 0.42 MPa | sign correct, value missed |
| Designs that fail 120 MPa axial | not more than one third | none | correct |

## Decision
**The rule does not reject the NbTi design.** Its FE hoop stress and its FE axial stress are less than the allowable values. This does not show that the coil can be built.

- The axial model is **not** conservative for 7 of the 12 designs. Its value is up to 9 % too low. These are REBCO and MgB2 designs with an axial stress of less than 6 MPa, and the limit is 120 MPa. The decision does not change.
- The hoop model is conservative by a factor of 1.9–8.0. Thus, a model with the FE stress can use less reinforcement. The optimiser did not use this result.

## Limits
- The winding is a homogeneous material with assumed moduli. The run does not resolve turns or insulation.
- There is no cool-down stress, no winding tension and no preload. For the epoxy and the band, these can be larger than the magnetic stress.
- The winding is free. There are no supports.
- There is no fatigue limit in this run, and no measured coil to compare with.
