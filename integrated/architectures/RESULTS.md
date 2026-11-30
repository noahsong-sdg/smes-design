# Architecture competition: results

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

Source data: `compete.json` (run `compete.py`, then `compete.py --check`). Run time: 46 min on 8 cores.

## Method

Each architecture has its own physics model (`archs.py`). All architectures use the cost rules in `common.py`.

**The same as the integrated toroid model:**
- Converter $/kW, controls, contingency × BOP.
- Cryostat $/m² and cryocooler cost.
- Operating cost.
- Hot-spot law.
- Rainflow-normalised AC duty.

**Optimiser:** the same differential-evolution budget for each architecture: 150 generations, population 15 per variable, 2 seeds.

**Duties** (rack capacitors on, 10 MW/s ramp limit):

| Duty | Corner | Usable energy | Power | Grid ripple, pp over 5 s (proposed ERCOT limit 10 MW) |
|---|---|---|---|---|
| Central | 0.2 Hz | 29.6 MJ | 18.9 MW | 14.8 MW |
| ERCOT-compliant | 0.05 Hz | 77.0 MJ | 19.9 MW | 7.7 MW |

**Checks of the filament model** (`axisym.py`):
- The centre field of a thick solenoid agrees with the analytic value in 7e-5.
- The inductance of a short coil agrees with Nagaoka in −0.12 %.
- On a thin tall coil at 144 filaments, the stored energy converges to −0.4 % and the peak field in the winding to −13 %. Thus, peak values are Richardson-extrapolated from 144 and 36 filaments. On that coil, this gives approximately 6 % too high. This is conservative.
- Each lowest-cost design was calculated again at 576 filaments. Its TCO changed by less than 0.7 %.

### First run withdrawn

The first run used a fixed grid of 6×6 filaments per coil. The optimiser moved all solenoids to very thin, very tall windings. In these, each "filament" was a cell 20 mm wide and 0.76 m tall. Thus, the model gave too much energy per ampere-turn and too few field samples. On a fine grid, all the best designs of that run failed pack fill (2–200 times) and axial compression (5–24 times). The values of that run ($13.8M NbTi, and others) are not valid.

The model now uses adaptive cells that are almost square. It also uses the correct self-inductance constant (−2, the GMD form for a rectangular section, not −1.75).

## Results (20-year TCO, $M)

Each cell is the best design that is feasible at 144 filaments **and** at the 576-filament check. Some optima pass at 144 filaments, but exceed an active constraint by 0.05–2.4 % at 576. This is a resolution effect at the constraint limit. Its cost effect is less than $0.1M. The table shows these optima separately and does not use them as results.

| # | Architecture | Central | Compliant | B peak | Notes |
|---|---|---|---|---|---|
| A | REBCO toroid 20 K, welded case (calibrated) | 21.72 | 30.10 | 6.2 / 7.7 T | baseline |
| B | **NbTi solenoid 4.2 K, unshielded**, co-wound steel (central) / CFRP band (compliant) | **14.27** | **15.47** | 6.4 / 6.5 T | 0.5 mT fence ≈ 15–21 m |
| B | same, CFRP band on the central duty | 14.08* | | 6.3 T | *axial limit exceeded by 0.7 % at 576 filaments |
| B | MgB2 10 K solenoid | 15.55 | 18.82 | 1.9 T | |
| B | REBCO 20 K solenoid | 16.52 | 20.44 | 5.8 / 4.6 T | |
| B | MgB2 20 K solenoid | 17.58 | 22.88 | 1.3 T | |
| B | REBCO 65 K solenoid | 82.6 | 145.7 | 0.7 T | conductor approximately 20 times the $/kA·m |
| C | NbTi shielded pair | 14.77 | 16.26 | 6.3 T | fence 5–8 m |
| C | REBCO 20 K shielded pair | 17.94 | 23.18 | 12 / 10 T | |
| D | NbTi shielded, 2 / 4 / 8 modules | 15.35 / 16.7 / 21.0 | 17.3 / 18.8 / 23.4 | | learning curve 0.85 |
| E | iron gap, NbTi coil (2,600 / 6,700 t iron) | 31.2 | 59.6 | gap 2.2 T (at limit) | iron is 7.8 / 20 M$ |
| E′ | iron gap, warm copper coil | 84.7 | 167.0 | | |
| F | force-balanced (toroid × 1.75 conductor, × 0.4 structure) | 25.4 | 35.5 | | |
| — | Substation supercapacitor (reference) | 15.5 | 16.1 | | |
| — | Supercapacitor on the 800 V DC bus | approximately 9.6 | | | |

**Seed spread:** for the best designs, the two seeds agree in $0.01M. The steel and CFRP variants are different by approximately $0.2M.

### Sensitivity scenarios for the lowest-cost solenoid (optimised again)

| Scenario | Central | Compliant |
|---|---|---|
| NbTi $0.8–3.0 per m·mm² | 13.9–14.4 | 15.2–16.0 |
| Land $500/m² (not $50) | 14.75 | 16.72 |
| Steel $40/kg, CFRP $80/kg | ≤ 14.16 | ≤ 15.66 |

The scenarios use the CFRP variant. Some scenario optima exceed an active constraint by 2.4 % or less at 576 filaments. This is the same limit effect as above.

### Why the solenoid has the lowest cost in this model

The cost of the lowest-cost design (NbTi unshielded, central duty), before contingency and BOP (structure: $0.04M for CFRP, $0.12M for steel):

| Item | $M |
|---|---|
| Converter | 4.74 |
| Cryocoolers | 0.60 |
| Controls | 0.27 |
| Conductor | 0.15 |
| Structure | 0.04–0.12 |
| Cryostat | 0.11 |
| Land | 0.04 |

- The magnet hardware cost is now very small compared with the converter.
- A compact NbTi coil of approximately 6 T (r ≈ 0.8–1.0 m, 0.8–1.0 m high) needs very little conductor at $1–2/kA·m.
- At this size, the hoop load is small, and there are no welds.
- The 4.2 K refrigeration (28 kW wall power) is a real cost, but small.

## Empirical magnet-cost check

A bottom-up material model does not include engineering, tooling, cold-mass supports, tests and assembly. Thus, each lowest-cost design was compared with the Green & St. Lorant cost fit (LBL-35002, 1993) for superconducting solenoids (magnet and cryostat), multiplied by CPI ×2.2. The fit has two forms:
- C = 0.5·E^0.662 M$ (E in MJ).
- C = 0.4·(B·V_bore)^0.635 M$.

For calibration: for CMS, the energy form gives $93M and the B·V form gives $41M. The built cost was approximately $55M.

| Design | Bottom-up magnet (installed) | Green E-form → TCO | Green BV-form → TCO |
|---|---|---|---|
| A toroid, central | 6.6 | 12.5 → 30.1 | — |
| B NbTi, central | 0.61 | 12.5 → 31.0 | 3.91 → 18.9 |
| C NbTi shielded, central | 0.93 | 12.5 → 31.0 | 3.50 → 18.4 |
| B NbTi, compliant | 0.94 | 23.6 → 47.2 | 7.42 → 24.5 |

**Break-even magnet cost** against the substation supercapacitor: approximately $1.5M installed for 39 MJ, or approximately $1.4M for 103 MJ (compliant). This is:
- 2–8 times less than the two empirical fits;
- less than an extrapolation from MRI volume production (approximately $0.5M for an MRI magnet of approximately 4 MJ, scaled by E^0.66 to approximately $2.3M at 39 MJ; ASSUMED).

The same check gives a bottom-up cost for the calibrated toroid magnet that is approximately 2 times too low. Thus, all the SMES values of the project are optimistic, not only this one.

## Comparison with the predictions written before the run (README)

| Prediction | Result |
|---|---|
| B REBCO solenoid $17–19M | **$16.5M**, a little better than the prediction |
| C shielded $19–22M | REBCO $17.9M; NbTi $14.8M. Better than the prediction |
| D worse than C for N > 4 | worse than C for **each** N ≥ 2 |
| E iron gap $18–30M | **$31.2M**, worse than the prediction, also with the gap field at its 2.2 T limit |
| E′ copper > $40M | $84.7M ✓ |
| F worse than A | $25.4M against $21.7M ✓ |
| NbTi/MgB2 cost $1–3M less than REBCO | NbTi by $2.4M ✓; MgB2 10 K by $1.0M ✓; MgB2 20 K costs *more* than REBCO ✗ |
| Best architecture $16–18.5M, not below the substation supercapacitor | **Wrong with bottom-up costs:** $14.3M, below the supercapacitor on the two duties |

**Stop criterion as written:** an architecture costs less than the substation supercapacitor on the two duties at central prices. Thus, the NbTi solenoids continue to the next check. The criterion needs an FE check before a claim. But the empirical cost check above must come first, because a magnet cost in 2 times of the published fits removes the margin. Status: **lower cost in the bottom-up model only.** The result needs an installed 40 MJ magnet at approximately $1M. Nobody has shown this. No SMES can cost less than the DC-bus supercapacitor (approximately $9.6M), for any magnet cost: the converter and controls alone cost approximately $10.6M in 20 years.

## Fidelity, and what can change the result

- **Not in the model:**
  - FE of the solenoid structure;
  - quench propagation in NbTi during cycles;
  - conductor training and degradation over approximately 1.6 billion cycles;
  - cold-mass supports;
  - eddy currents in the cryostat;
  - effects of the fringe field on equipment outside the fence.
- **One item can make the case real:** a quote for a 40 MJ NbTi magnet and cryostat at $1.5M installed or less. The next step is a vendor quote (MRI-magnet manufacturers), not more simulation.
- **One item stops the case:** a magnet cost near the empirical fits.
