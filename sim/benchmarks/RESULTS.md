# Benchmarks against published coils

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

The predictions are in the git history, in the commit before this file had results. The inputs are in `published_coils.py`.

| Quantity | Model | Published | Blind |
|---|---|---|---|
| A: 1 GWh NbTi coil, inductance | 3169 H | 3170 H | no |
| A, stored energy | 3.962 × 10¹² J | 3.96 × 10¹² J | no |
| A, maximum field at the winding | 4.50 T (mid-height), 4.59 T (z = 18.8 m) | 4.5 T | no (a 4.7 T operating field was visible) |
| A, total radial force | 8.73 × 10¹⁰ N | not found in the report | no comparison |
| B: 5 MJ HTS solenoid, max perpendicular / max parallel field | 0.86 | 3.76 T / 4.31 T = 0.872 | **yes**, −1.4 % |
| B, inductance | 1.306 H | 1.25 H (design target) | no, +4.5 % |

Sources:
- **A:** LA-7885-MS, volumes I and II (Los Alamos, 1979), Tables A-I and II-I. The report gives two radial thicknesses, 0.30 m and 0.20 m. I used 0.30 m. The report values are themselves calculated, not measured.
- **B:** arXiv 1511.00807, Table II, a design that nobody built. I take 10.6 mm as the radial thickness of the pancake. The target of 1.25 H is for the necessary energy, and is not an output for this geometry. Thus, 4.5 % is not an error of the model only.

**What these benchmarks show.** The filament engine gives the correct inductance, energy and field ratio for a graded coil with 23 blocks and for a thin, tall coil. Before, the project had only its own closed-form checks for this engine.

**What these benchmarks do not show.** They do not test the Code_Aster stress, the AC loss, the quench model, or a measured magnet. The search did not find a measured 10–100 MJ NbTi coil with its geometry and a published stress or loss. Those remain open.
