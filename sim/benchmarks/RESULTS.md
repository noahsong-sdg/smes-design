# Benchmarks against published coils

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Predictions (committed before the published results were read)
The inputs are in `published_coils.py`. Some results were already visible, and are not blind: the energy, the inductance and the 4.7 T operating field of coil A, and the 1.25 H target of coil B.

| Quantity | Prediction | Blind |
|---|---|---|
| A, inductance | 3170 H | no |
| A, energy | 3.96 × 10¹² J | no |
| A, field on the inner face of the winding | 4.6 T | no |
| A, total radial force | see the program output in the commit message | yes |
| A, axial force on each half of the coil | not calculated | – |
| B, inductance | 1.31 H | no |
| B, max perpendicular / max parallel field on the conductor | 0.86 | yes |

Coil B: I take the pancake thickness (10.6 mm) as the radial thickness. The paper is not clear in the part that I read.
