# Design changes and deep simulation

This file uses the ASD-STE100 rules. Code, file names and commands are not changed. The rules and the predictions were committed before the first run.

## Start: what the two sides share
SMES and the supercapacitor both need a converter. The table is for the duty of design A (100 MW, 3 s, 1e8 cycles), in $M for 20 years.

| | SMES A, 0.8 kW/m², option S | Supercapacitor, central | Supercapacitor, low |
|---|---|---|---|
| Converter with 2 % yearly maintenance | 59.2 | 55.4 | 55.4 |
| Conversion loss, without the dump switches | 31.7 | 33.3 | 33.3 |
| All other cost | 55.3 | 75.9 | 44.2 |
| Total | 146.2 | 164.6 | 132.9 |

The converter is almost equal, thus it cancels. The decision is in the last row: $55M against $44–76M. Earlier text gave the converter share of 65 % as the reason to study it first. That was the wrong basis.

## Common rule
A change "wins" only if, with central values, the duty is below the **low** competitor price, and the same converter rule applies to both sides. The base is option S, $146.2M (0.8 kW/m²). Values without a source are ASSUMED. A change that fails its physical limits has no cost result.

## Design changes: method and prediction

| # | Change | Method | Prediction |
|---|---|---|---|
| 1 | Converter valves interrupt, and a thyristor branch (off in operation) puts a resistor across the winding (option T). Two redundant levels in each valve. | Cost model, 100 MW, all 45 cells | Saves $2.5–4M. A stays above the low price. |
| 2 | One converter model for both sides: silicon IGBT, SiC MOSFET, and IGCT, conduction plus switching loss, device temperature cycle and wear | Time-domain device model on the duty of A and B, loss and wear for SMES and supercapacitor | The difference changes by less than $5M, and no device changes the sign. The wear needs an oversize on both sides. |
| 3 | Cable-in-conduit at 5–20 kA, strand loss with n·tau 10 / 40 / 100 ms (PF insert: 15 ms new, above 40 ms after 10,000 cycles, design limit 100 ms), supercritical helium | Optimization with its own model | More expensive than the small conductor at 40 and 100 ms. At 10 ms, within $15M of it. |
| 4 | Factory modules: 10 MW with a road width limit of 3.6 m, against one 100 MW coil. Learning 85 / 90 / 95 % on the magnet, 100 units | Cost model | 10 MW modules cost more for each MW before learning. With 85 % and 100 units they are near the 100 MW unit. |
| 5 | Larger plants: 300 MW and 1,000 MW, 45 cells each | Cost model and the same competitor model | The gap to the low price becomes smaller. At least one cell wins at 1,000 MW. |
| 6 | Reserve energy for ride-through: the energy below the normal minimum current, at reduced power, against the reserve of the supercapacitor | Closed form from both designs | The supercapacitor has less reserve than the SMES. The value is not priced. |

## Deep simulations: method and limits

| # | Simulation | Check |
|---|---|---|
| L1 | Converter time-domain with junction temperature (part of change 2) | Step halved: 1 % |
| L2 | Cable-in-conduit: 1D helium and conductor, quench, pressure and hot spot (if change 3 is at a useful cost) | Mesh and step halved: 5 % |
| L3 | Strand network with contact resistances: n·tau against strand count and contact resistance | Matches the analytic two-strand loop in 5 % |
| L4 | 3D winding of option S: full current, cool-down, and the worst dump state as body force | Mesh: 5 % on hoop values |
| L5 | Fault tree and Monte Carlo of the trip and switches: rate of case 4 | 1e6 samples against the closed form, 5 % |
| L6 | Paired uncertainty of SMES and all competitors: 4,000 samples, common values shared, probability that SMES is below each competitor | Split half: probability in 2 points |
| L7 | Site dispatch with the measured traces | Uses the sweep, when it ends |

**Prediction for L5:** with independent devices the rate of case 4 is below 1e-6 for each year. Common cause (2 %) gives 1e-4 to 1e-2 for each year, and controls it.
**Prediction for L6:** SMES A is below the lowest competitor in 15–35 % of the samples with the built-magnet uncertainty, and in 30–50 % without it.
