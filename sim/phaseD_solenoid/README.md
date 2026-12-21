# Phase D: stress in the solenoid winding (axisymmetric FE)

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Purpose
The architecture study selected solenoids with two formulas only: hoop stress J·B·r carried by the reinforcement, and the mean axial stress on the midplane. No FE run examined them. This phase does that.

## Predictions, written before the first design run
| Quantity | Prediction |
|---|---|
| Hoop stress in the reinforcement, FE / model | 0.5–0.8. The model is conservative, because the conductor also carries load. |
| Peak axial compression, FE / model | 1.2–1.7. The mean value does not show the peak. |
| Radial stress | tension in all windings with r2/r1 more than 1.4; maximum 2–10 MPa. The model has no limit for it. |
| Designs that fail a limit of 120 MPa axial | not more than one third |

**Rule.** If the FE hoop stress or the FE axial stress is more than the allowable value for the lowest-cost NbTi design, that design is not feasible. The report must then say so, and not only show a margin.

## Numerical command contract
`fe.py --diagnostic` prints the analytic rotating-ring mesh errors without an acceptance claim. The quick rebuild uses this mode because no analytic error tolerance has been admitted for this benchmark.

`fe.py --verify --verify-tolerance FRACTION` requires every reported relative hoop-stress error to be finite and at most the selected nonnegative fraction (for example, 0.01 means 1%). The selected tolerance is an explicit caller criterion, not a newly established physical-validation threshold. Missing or invalid tolerances fail. Existing campaign receipts remain historical.
