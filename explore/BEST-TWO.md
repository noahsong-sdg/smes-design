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

## Results

Scripts: `best.py`, `best_structure.py`, `best_loss.py`, `best_quench.py`, `best_repair.py`, `best_repair_check.py`, `best_map.py`.

### The designs as drawn: A and B fail
| Check | A | B | Result |
|---|---|---|---|
| Fast model against the fine grid (E / B / hoop force) | 0.01 / 0.6 / 1.5 % | 0.02 / 0.6 / 1.6 % | pass |
| Conductor strain from the current | 0.051 % | 0.041 % | pass |
| Copper stress, cool-down plus current | 154 MPa | 136 MPa | pass |
| Copper stress range | 15 MPa | 9 MPa | pass |
| CFRP stress at full current | −276 MPa (all compression) | −296 MPa | The CFRP range passes. The CFRP carries no tension: the cool-down of the copper compresses it. |
| Radial and axial tension, p99 | none at full current, 0.1 MPa when cold | the same | pass |
| Mesh change between the two finest meshes | hoop values 0.1 %, radial and axial p99 18–22 % | 0.1 %, 20–23 % | **miss** for the radial and axial p99 (values near zero, limit 5 MPa) |
| 4 K loss of the superconductor terms | 201 W (model 201 W) | 102 W (106 W) | pass |
| Eddy loss in the solid copper (27–28 mm wide) | **73 kW** | **54 kW** | **fail**, 360 and 530 times the superconductor loss. The formula is for low frequency. The skin depth is 23 and 13 mm, thus the true value for B is lower. |
| Closed shells: 4 K steel vessel / 60 K aluminium / 300 K steel | 240 / 1,287 / 191 kW | 121 / 132 / 95 kW | **fail**. Each is calculated alone. |
| Copper divided into 0.8 mm insulated strands | 245 W, margin 0.66 K | 136 W, margin −0.19 K | **fail** in B, and A is above 1.1 times the model. With a strand coupling time of 10 ms, the loss is 5.1 and 3.9 kW. |
| Hot spot, helium lost | 24 K | 21 K | pass |
| Detection at 1 V (1e-4 of 10 kV) | 1.7 s at 14 K | 1.7 s at 14 K | pass. At 10 V: 63 and 91 s, 42 and 47 K. |
| Speed along the conductor, network against formula | 1.42 / 1.52 m/s | 1.28 / 1.51 m/s | agree in 7 and 15 % |
| Helium present | recovers | recovers | pass only where the helium touches the turn. The drawn pack is solid, thus this does not occur. |

**The cause.** The fast model adds 800 mm² of copper per turn for the Stekly rule, without its eddy loss. The rule also needs helium at each turn, but the model uses a solid pack. If the copper is divided, coupling loss and current transfer are in conflict: a transfer over centimetres needs good contact, and a low loss needs poor contact. The predictions were correct for the loss. They were wrong for the strain (too high).

### Repair
The model in `best_repair.py` has many separate windings of small current, each with its converter section. It has a ventilated square conductor, a steel strip, G10 spacers and non-metal vessels. The cost includes these. Optimization number 1 failed by the copper cool-down strain, and did not charge for empty volume. Number 2 was above the copper limit in 3D (229 MPa against 200 MPa, at alpha 2.75). Number 3 missed the fine-grid field by 3.3 % and hoop force by 4.3 %. The values below are from number 4.

| | A, recovery limit 3 kW/m² | A, 0.8 kW/m² | B, 3 kW/m² | B, 0.8 kW/m² |
|---|---|---|---|---|
| Cost, $M | 125.3 | 127.4 | 94.1 | 96.1 |
| Lowest competitor, low / central prices, $M | 132.9 / 164.6 | the same | 91.8 / 106.3 | the same |
| Below the low price | yes | yes | **no** | **no** |
| Windings, current, conductor length | 51, 251 A, 1,446 km | 88, 142 A, 2,722 km | 44, 264 A, 887 km | 76, 150 A, 1,697 km |
| Total 4 K AC loss, fine grid / model, W | 302 / 290 | 319 / 319 | 153 / 151 | 166 / 173 |
| Temperature margin | 1.06 K | 1.08 K | 1.09 K | 1.11 K |
| Copper stress, 3D | 125 MPa | 122 MPa | 125 MPa | 121 MPa |
| Copper stress range, 3D | 30 MPa | 29 MPa | 20 MPa | 19 MPa |
| Radial tension, p99, full current | 0.01 MPa | 0.01 MPa | 0.01 MPa | 0.01 MPa |
| Hot spot, helium lost, detection at 1 V | 110 K | 47 K | 67 K | 39 K |
| The same, detection at 10 V | 150.4 K | not reached in 4 s (38 K at that time) | 98 K | not reached in 4 s (38 K) |
| Bath recovers from a 10 m zone at 30 K | no. It propagates at 3 m/s. | yes | no | yes |
| B, E and hoop force against the fine grid | 0.3 % or less | 0.3 % or less | 0.3 % or less | 0.4 % or less |

**Rule result without winding cost.** The last section adds the winding cost, and withdraws A.
- **B: withdrawn.** It costs more than the low competitor price. It is lower than the central price only.
- **A, 0.8 kW/m²: passes all limits that have a physical value, and stays below the low price by 4.1 %.** The 5 % mesh rule is missed for the radial and axial p99. These values are near zero (0.10 to 0.01 MPa, and −2.9 to −2.1 MPa), and the limit is 5 MPa. Strictly, the rule counts this as a miss.
- **A, 3 kW/m²:** passes the hot spot limit at 1 V detection, but it has no stable bath, and it is at 150.4 K with detection at 10 V.

**The margin is small.**
- A is above the low price with winding work of approximately $3.8 per metre of conductor (3 kW/m²) or $1.2 per metre (0.8 kW/m²). This cost has no winding work.
- With the 5 % quantile of built magnets, A costs $135.7M, which is above the low price and below the central price.
- With CFRP in place of steel, A costs $130.8M and B $96.7M.
- With vessels at 4 times the model cost, A costs $130.6M. With vessels at the model cost, B costs $91.83M, which is still above its low price ($91.77M).

### The 45 cells at 100 MW with the repaired model, without winding cost
Below the central price: 9 before, 5 after (4 with 0.8 kW/m²). Below the low price: 5 before, **1** after (A, with both limits). Cells at 1 and 10 MW were not run again. The single earlier win there is below the central price only.

### Not verified
- Values with the mark ASSUMED: recovery heat flux, helium film coefficient, transverse stiffness, spacer coverage, vessel cost, CFRP, G10 and steel data, bridge balance, copper limits.
- The many windings must not interleave across 10 kV. The last section gives the dump of one winding.
- A leak-tight G10 vessel of 2.5–5 m diameter for helium at 4 K, and the pulsed loss in the other metal parts.
- Training, joints, leads, seismic load, helium hydraulics and fatigue tests.
- The heat source in the fast 3D network is ideal, and the network block is 7×7 or 3×3 turns. From a 7×7 to a 9×9 block, the as-drawn detection time changes 10 %, the hot spot 1 %, and the resistive voltage approximately 55–60 % (more turns become normal).

## Winding cost and dump of one winding: rules and predictions before the runs

**Anchor.** The Los Alamos report LA-7885-MS, volume II (1979, pages 23–24) plans the winding of a 1 GWh coil: 1 m/min, a crew of three plus 50 %, 135,000 man-hours. This is 0.075 man-hours per metre for a conductor of 1.6 kg/m (3.32 t in 2.1 km). The report is a plan and not a measured rate. Searches found no measured rate.

**Cost per metre** = (h0 + h1 × kg/m) × labor rate + conductor fabrication. Joints: one for each 5 km and two for each winding. Setup: hours for each winding. All values except the anchor are ASSUMED.

| | h0, h/m | h1, h/kg | $/h | Fabrication, $/m | Joint, h | Setup for each winding, h |
|---|---|---|---|---|---|---|
| Low | 0.003 | 0.0234 | 90 | 0.2 | 4 | 40 |
| Central (agrees with the anchor at 1.6 kg/m) | 0.015 | 0.0375 | 130 | 0.5 | 8 | 80 |
| High (above the anchor) | 0.075 | 0.0375 | 180 | 1.5 | 16 | 160 |

The low and high h1 and h0 values give 0.04 and 0.135 h/m at 1.6 kg/m. The cost goes through the same overhead factors as the material.

**Rule.** The win of A is kept only with the central winding cost, with the 0.8 kW/m² recovery limit, and with all dump limits below. If the win needs the low winding cost, or the 3 kW/m² limit, it is withdrawn.

**Prediction.** The central cost adds $4–8M at 0.8 kW/m², thus A is above the low price (withdrawn). The optimizer uses fewer windings of higher current. The low cost keeps the win, and the high cost does not.

**Dump model (`best_dump.py`).** The windings are equal parts of the coil, one above the other (not interleaved, because of the 10 kV). Filament inductance matrix, circuit, force and field by winding. Cases for the end, the middle and each other winding:
1. One winding dumps in its resistor, and the converters hold the other currents.
2. One winding dumps, and the other windings are short-circuited (converters trip to freewheel).
3. All windings dump together.
4. All windings dump, and the switch of one winding fails, thus it stays short-circuited.

| Limit | Value |
|---|---|
| Load of any winding on its critical current at the local field (cases 1–3) | 0.90 or less |
| Voltage on any winding | 10 kV or less |
| Axial compression in the pack | 60 MPa or less |
| Axial tension between windings without preload | 5 MPa or less |
| Copper stress (cool-down plus current) | 200 MPa or less |
| Heat flux from loss in the windings that stay cold | 0.8 kW/m² or less |
| Hot spot of the quenched winding (detection as before) and, in case 4, of the winding with the failed switch | 150 K or less |

**Prediction.** Case 1: the neighbor voltage is above 5 kV and passes. Case 2: the neighbor current increases by 30–60 %, and the load limit fails. Case 3 passes. Case 4 fails: the current of the failed winding increases many times and it quenches.

## Winding cost and dump of one winding: results
Scripts: `best_wind.py`, `best_dump.py`. Data: the JSON files with the same names.

### Winding cost: A is withdrawn
Cost in $M, with a new optimization for each winding cost.

| | A, 0.8 kW/m² | A, 3 kW/m² | B, 0.8 kW/m² | B, 3 kW/m² |
|---|---|---|---|---|
| No winding cost | 127.4 | 125.3 | 96.1 | 94.1 |
| Low | 131.1 | 127.4 | 98.7 | 95.5 |
| **Central** | **139.7** | 132.2 | 104.1 | 98.6 |
| High | 162.3 | 145.9 | 119.6 | 107.9 |
| Lowest competitor, low / central prices | 132.9 / 164.6 | the same | 91.8 / 106.3 | the same |

- **By the rule, A is withdrawn.** With the central cost and 0.8 kW/m², it is 5.1 % above the low price. Thus, no cell of the 45 is below the low price under the rule.
- With the central cost, A is below the low price only with 3 kW/m², by 0.5 %. That design has no bath that recovers.
- Cells below the central price, with low / central / high winding cost: 3 / 3 / 1 of 45 (0.8 kW/m²), and 4 / 3 / 1 (3 kW/m²).
- At 0.8 kW/m², the central cost changes A from 88 windings and 2,722 km to 43 windings and 1,179 km. The direct winding work is $4.0M. The overhead factors and the changed design add the remaining part of the $12.3M.
- Prediction: the direction, the withdrawal, the fewer windings and the low and high results were correct. The size was wrong ($12.3M, not $4–8M).

### Dump: the trip must be simultaneous and redundant
Values are for A with the central cost and 0.8 kW/m² (43 windings, 302 A), on the fine grid. The pass and fail results of cases 1–4 are the same for the repaired A, A low and B central. `best_dump.json` gives their values.

| Case | Voltage, kV | Load | Copper, MPa | Hot spot, K | Result |
|---|---|---|---|---|---|
| 1. One dumps, converters hold the others | 9.1 | 0.68 | 189 | 25 | pass |
| 2. One dumps, the others short-circuited (end / middle winding) | – | **1.44 / 1.11** | **295 / 287** | 23 | **fail** |
| 3. All dump together | 10.0 | 0.68 | 188 | 36 | pass |
| 4. All dump, one switch stays closed (end / middle) | **10.2 / 10.2** | 0.70 | **586 / 1,042** | 136 / **173** | **fail** |
| 5. Case 4 with four switches in series, one fails (added) | 10.0 | 0.84 | **223** | 53 | **fail** |
| 6. One dumps, the others trip 20 ms later (added) | **11.9** | 0.83 | **222** | 43 | **fail** |

- The coupling between adjacent windings is 0.91. When one winding dumps, the flux stays and the neighbors take the current: +105 % at the end, and +61 % in the middle.
- In case 4, the failed winding takes 3.8 times (end) and 4.9 times (middle) the current. It becomes normal in 26–73 ms. The voltage inside it is 8.6–10.9 kV.
- Axial force is not a problem: compression is 12 MPa or less and there is no tension, in all cases. For the repaired A, it is 29 MPa.
- Cases 5 and 6 were added after the first results. Thus, they have no predictions.
- **Added scan.** Case 5 passes with 12 and with 20 series switches (196 and 192 MPa), and fails with 8 (201 MPa). Its voltage with 12 switches is 10.005 kV at 1,200 steps, which is at the 10 kV limit (tolerance 0.1 %). Case 6 with a delay of 5 ms has 198 MPa and 10.4 kV. With a delay of 2 ms, it has 191 MPa and 10.2 kV. The copper stress passes at 5 ms or less, but the voltage limit fails at each delay.
- **Thus:** the design needs converters that hold the current or a simultaneous trip, a delay of milliseconds, and at least 12 series switches for each winding. The next section adds their cost, and a dump voltage of 0.9 of the limit.
- Prediction: case 1 and case 3 were correct. Case 2 failed as predicted, but the end winding has more than the predicted 30–60 %. Case 4 failed as predicted.

**Checks.** The total energy agrees with the cost model in 0.1 %, and the smallest eigenvalue of the inductance matrix is positive. With a finer grid, load changes 1–2 %, copper stress 2–4 %, and loss flux up to 75 %. The flux stays below the limit (511 W/m² at most). Case 4 changes 0.1 % or less in copper stress between 6,000 and 12,000 steps. With 400 steps it is not converged, thus the table uses the fine steps. Case 6 uses 4,000 steps. Cases 1–3 use 400.

**Limits of the dump model.**
- Windings are stacked and not interleaved. Nested windings were not valid in this model.
- Case 4 has an adiabatic conductor without helium. It does not follow the quench of the neighbors, the heat flow or the voltage between turns.
- There is no shield, vessel, eddy or resistive-switch effect.
- The limits for copper, recovery and voltage are ASSUMED. No measured winding rate was found.

## Cost of the protection: rules and predictions before the runs

**Anchor.** Distributor list prices for a 1.7 kV, 450 A dual IGBT module are approximately $190–221, thus $95–110 for each switch. No price was found for a dump resistor, a varistor bank or a trip system. All other values are ASSUMED.

**Option S, separate switches.** Each winding has n series switches. Each switch has its own resistor, and the dump voltage is 0.9 of the 10 kV limit. The switches carry the coil current at all times, thus their conduction loss has an energy cost.

**Option V, varistors.** The converter valves open, and zinc-oxide varistors (resistors with an almost constant voltage) across each winding take the energy. No extra switch carries the current, except the redundant levels in the two converter valves. The varistors must not conduct in operation. Thus, the operating voltage is the clamp voltage divided by a protection ratio, and the coil needs more windings or current for the same power.

| | Low | Central | High |
|---|---|---|---|
| One switch, list price, $ for each 450 A | 95 | 105 | 110 |
| Factor for gate drive, snubber, cooling and assembly | 2 | 3 | 5 |
| Use of the rated current | 0.8 | 0.7 | 0.6 |
| Switches in series (option S) | 12 | 12 | 20 |
| Voltage drop of one switch, V | 1.2 | 1.6 | 2.0 |
| Resistor, $/MJ of stored energy | 100 | 300 | 1,000 |
| Varistor, $/MJ of stored energy | 500 | 1,500 | 5,000 |
| Redundant levels in each of two valves (option V) | 1 | 2 | 4 |
| Protection ratio (option V) | 1.3 | 1.5 | 1.8 |
| Fast detection and trip for each winding, two independent channels, $ | 5,000 | 15,000 | 40,000 |

**Rule.** The central winding cost is always present, and the recovery limit is 0.8 or 3 kW/m². A cell counts as below a competitor price only with the central protection cost. Option S or V is counted, whichever has the lower cost. The dump cases 1, 3, 5 and 6 (trip delay 5 ms, one of 12 sections lost) must pass for the counted design. If copper fails in the dump, one new optimization with a lower copper limit is permitted, and its cost is the result. Case 4 is reported: it is a design-basis event that the redundancy must make impossible, and no reliability is calculated here.

**Prediction.** A stays withdrawn. Central protection adds $8–14M to A with S (the conduction loss is more than half), and $5–10M with V. A stays below its central competitor price ($164.6M). B (104.1 against 106.3) goes above its central price. The number of cells below the central price (0.8 kW/m²) changes from 3 to 1 or 2. Voltage passes in cases 1, 3, 5 and 6 with V. Copper is near 200 MPa in case 6, and can fail.

## Cost of the protection: results
Scripts: `best_prot.py` (optimization), `best_prot_dump.py` (dump, 4,000 steps, fine grid).

**Only option S passes the dump. With it and the central winding cost, A costs $146.2M** (0.8 kW/m²), against $132.9M (low) and $164.6M (central) for the competitor. A stays withdrawn. Costs in $M:

| | A, 0.8 | A, 3 | B, 0.8 | B, 3 |
|---|---|---|---|---|
| Central winding, no protection | 139.7 | 132.2 | 104.1 | 98.6 |
| S, low | 143.7 | 136.1 | 107.8 | 102.3 |
| **S, central** | **146.2** | 138.2 | 109.8 | 103.9 |
| S, high | 154.8 | 146.0 | 117.1 | 110.7 |
| V, low | 143.0 | 135.1 | 106.9 | 100.9 |
| V, central (fails the dump) | 148.3 | 139.7 | 111.0 | 104.4 |
| V, high | 163.4 | 153.2 | 122.2 | 114.3 |
| Lowest competitor, low / central | 132.9 / 164.6 | the same | 91.8 / 106.3 | the same |

Cells of the 45 below the central price, with central protection: **1** at 0.8 kW/m² (A), and 3 at 3 kW/m² (A, B, and 100 MW for 0.3 s with 1e9 cycles). No cell is below the low price. The three S designs at 3 kW/m² pass the dump cases, but have no bath that recovers. With high protection cost, only A is below the central price.

**Where the S cost goes (A, 0.8 kW/m²):** $4.3M for the conduction loss of the switches (245 kW) over 20 years, and $1.5M for hardware after the overhead factors. The other part is the operating cost of the hardware and the changed design. Low to high protection is $143.7–154.8M.

### Dump with the protection
A, S, 0.8 kW/m² (38 windings, 336 A). All values are the worst of the windings.

| Case | Voltage, kV | Load | Copper, MPa | Hot spot, K | Result |
|---|---|---|---|---|---|
| 1. One dumps, converters hold | 8.1 | 0.68 | 188 | 25 | pass |
| 3. All dump | 9.0 | 0.68 | 188 | 37 | pass |
| 5. All dump, one of 12 sections lost | 9.0 | 0.72 | 195 | 47 | pass |
| 6. One dumps, others 5 ms later | 9.3 | 0.71 | 195 | 44 | pass |
| 2. Others short-circuited | – | 1.43 | 298 | – | **fail** (the coordinated trip prevents it) |
| 4. One switch chain stays closed | 9.2 | 0.70 | 948 | 166 | **fail** (12 series switches must prevent it) |

All five S designs that were run (A and B at both limits, and the 0.3 s cell at 3 kW/m²) have the same pass and fail pattern. Their copper is 183–197 MPa in cases 1, 3, 5 and 6, against 200 MPa.

**Option V fails for a physical reason.** A varistor has an almost constant voltage, thus the windings do not balance. If one of 12 sections of a varistor is lost, that winding keeps its current while the others go down. Its current goes to 2.2–3.1 times, its load is 1.1–2.0, and its hot spot is up to 398 K. The resistor balances, because its voltage goes down with its current. The repeat with a lower copper limit (86–150 MPa) does not remove this. It costs A $144–170M. Also, in case 6 the voltage is 10.0–10.05 kV, which is above the 10 kV limit by the varistor exponent.

**Predictions.**
- Correct: A stays withdrawn and below its central price. At 0.8 kW/m², B goes above its central price. The number of cells goes from 3 to 1. The conduction loss is more than half of the added S cost.
- Wrong: S adds $6.5M (not $8–14M). At 3 kW/m², B stays below its central price. V passes cases 1 and 3, but not 5 and 6. I did not predict the instability of V.
- V adds $8.7M, which is in the predicted range, but V fails.

### Not verified
- **Case 4 has no reliability number.** The design needs the switch chain not to stay closed: 12 series switches, two trip channels. The common-cause failure of the switches and the trip is not calculated. A mechanical backup switch is not in the cost.
- Switch, resistor and trip costs are ASSUMED, except the list price of one module. No offer or measured installation cost was found.
- The switches need a short-circuit and cooling design. Semiconductors that carry the current for 20 years with 1e8 cycles have no life check.
- The varistor exponent is ASSUMED (30). Its energy limit is not sized. The resistor mass and temperature are not sized.
- The dump does not include trip-time spread between windings, except one winding before all others.
