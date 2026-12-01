# Best two designs: 3D structure, loss and quench

This file uses the ASD-STE100 rules. Code, file names and commands are not changed. The choice, the limits and the predictions were committed before the first run.

## Choice of the designs
The rule: use the two cells of `duty_map_same_strict.json` with the largest margin to the low competitor price (bottom-up cost).

| | A | B |
|---|---|---|
| Duty | 100 MW, 3 s, 1e8 cycles | 100 MW, 1 s, 1e8 cycles |
| Margin to the low competitor price | 13.1 % | 3.7 % |
| Cost against the built-magnet 5 % quantile (ratio to the central competitor) | 0.81 | 0.93 |

The design values come from the JSON file. The scripts do not contain copies of them.

## Limits and predictions

| Check | Limit (a miss fails the design) | Prediction |
|---|---|---|
| Fast model against the fine grid (2,304 filaments, exact shape) | B, energy and hoop force in 3 % | Pass |
| Conductor hoop strain at full current | 0.30 % or less | A and B: 0.08–0.18 %, pass |
| Copper stress range in one cycle | 90 MPa or less (ASSUMED limit for half-hard copper at 1e8 cycles) | Pass |
| Copper hoop stress, elastic | 200 MPa or less (ASSUMED half-hard yield at 4 K, with margin) | Pass |
| CFRP stress range | 300 MPa or less (the project rule) | Pass |
| Radial and axial tension, p99, with contact | 5 MPa or less (ASSUMED epoxy limit) | Pass at full current |
| Mesh change, p99 values, two finest meshes | 5 % or less | Pass |
| Total 4 K loss: hysteresis, strand, cable, stabilizer, vessel | Not more than 1.1 times the loss of the fast model | **Fail.** Solid copper gives approximately 100 times too much. A closed steel vessel also fails. |
| Temperature margin with cooling layers | 0.5 K or more | Fail as drawn, pass after a change of the copper |
| Hot spot, helium present and helium lost, with the calculated detection time | 150 K or less | Pass: the copper current density is low |
| Detection | The resistive voltage must be more than 1e-4 of the coil voltage during a cycle (ASSUMED best bridge balance) before the hot spot is at 100 K | Uncertain |
| Terminal voltage in the dump | 10 kV or less | Pass, because the model sets it |

**Repair rule.** If a check fails, the missing loss or part goes into the cost model, and the two cells are optimized again. The cell stays a "win" only if the repaired design passes all checks and costs less than the low competitor prices. If no repaired design does this, the result for that cell is withdrawn.

**Not in this study:** training, joints, leads, seismic load, helium hydraulics, fatigue tests of the cable.
