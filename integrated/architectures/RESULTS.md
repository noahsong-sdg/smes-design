# Architecture competition: results

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

Source data: `compete.json` (run `compete.py`, then `compete.py --check`). Run time: 69 min on 8 cores, with other runs on the machine. The values are from the run after the audit corrections (NbTi loss factor, converter loss symmetry, joints, exact coil forces).

## Method

Each architecture has its own physics model (`archs.py`). All architectures use the cost rules in `common.py`.

**The same as the integrated toroid model:**
- Converter $/kW, controls, contingency × BOP.
- Cryostat $/m² and cryocooler cost.
- Operating cost.
- Hot-spot law.
- Rainflow-normalised AC duty.

**Optimiser:** differential evolution, two seeds for the solenoids. Each design also selects its lowest current (`s_min`, 0.30–0.95). `integrated/economics/CONVERTER.md` describes the converter. "Split", "whole" and "dcbus" are its three cost bases.

**Duties** (rack capacitors on, 10 MW/s ramp limit):

| Duty | Corner | Usable energy | Power | Grid ripple, pp over 5 s (proposed ERCOT limit 10 MW) |
|---|---|---|---|---|
| Central | 0.2 Hz | 29.6 MJ | 18.9 MW | 14.8 MW |
| ERCOT-compliant | 0.05 Hz | 77.0 MJ | 19.9 MW | 7.7 MW |

**Checks of the filament model** (`axisym.py`):
- The centre field of a thick solenoid agrees with the analytic value in 7e-5.
- The inductance of a short coil agrees with Nagaoka in −0.12 %.
- On a thin tall coil at 144 filaments, the stored energy converges to −0.4 % and the peak field in the winding to −13 %. Thus, peak values are Richardson-extrapolated from 144 and 36 filaments. On that coil, this gives approximately 6 % too high. This is conservative.
- Each design was calculated again at 576 filaments. The table in the next section shows the TCO of the best design that is feasible at both grids.

### First run withdrawn

The first run used a fixed grid of 6×6 filaments per coil. The optimiser moved all solenoids to very thin, very tall windings. In these, each "filament" was a cell 20 mm wide and 0.76 m tall. Thus, the model gave too much energy per ampere-turn and too few field samples. On a fine grid, all the best designs of that run failed pack fill (2–200 times) and axial compression (5–24 times). The values of that run ($13.8M NbTi, and others) are not valid.

The model now uses adaptive cells that are almost square. It also uses the correct self-inductance constant (−2, the GMD form for a rectangular section, not −1.75).

## Results (20-year TCO, $M)

Each cell is the best design that is feasible at 144 **and** at 576 filaments. Split basis, except where stated. Magnet cost: bottom-up. The values are the TCO at 576 filaments. `apply.json` (next sections) uses the TCO at 144 filaments of the same design. For the NbTi designs, the two values are different by not more than $0.05M.

| # | Architecture | Central | Compliant |
|---|---|---|---|
| A | REBCO toroid 20 K, welded case | 27.27 | 35.55 |
| B | **NbTi solenoid 4.2 K, unshielded, CFRP band** | **18.41** | **20.33** |
| B | NbTi solenoid, co-wound steel | 18.60 | 20.71 |
| B | MgB2 10 K solenoid, CFRP | 21.01 | 25.08 |
| B | REBCO 20 K solenoid, CFRP | 21.42 | 26.37 |
| B | MgB2 20 K solenoid, CFRP | 23.38 | 29.55 |
| B | REBCO 65 K solenoid | 87.2 | 145.1 |
| C | NbTi shielded pair, CFRP | 19.52 | 21.81 |
| C | REBCO 20 K shielded pair, CFRP | 23.44 | 29.45 |
| D | NbTi shielded, 2 / 4 / 8 modules, CFRP | 21.25 / 24.35 / 29.83 | 23.71 / 26.98 / 32.65 |
| E | iron gap, NbTi coil | 38.53 | 64.32 |
| E′ | iron gap, warm copper coil | 85.8 | 157.2 |
| F | force-balanced | 31.09 | 41.99 |
| — | Substation supercapacitor (reference) | 18.26 | 19.36 |

**NbTi against the supercapacitor on each converter basis:**

| Duty | Basis | NbTi | Supercapacitor | Lower cost |
|---|---|---|---|---|
| Central | split | 18.41 | 18.26 | supercapacitor by 0.15 |
| Central | whole | 19.30 | 18.79 | supercapacitor by 0.51 |
| Central | DC bus | 9.63 | 9.48 | supercapacitor by 0.15 |
| Compliant | split | 20.33 | 19.36 | supercapacitor by 0.97 |
| Compliant | whole | 21.76 | 20.60 | supercapacitor by 1.16 |
| Compliant | DC bus | 11.14 | 10.17 | supercapacitor by 0.97 |

**Seed spread:** the two seeds agree in $0.33M for all solenoid designs, and in $0.01M for the NbTi designs of type B.

## Result of the decision rule
The rule in `CONVERTER.md` was: keep "NbTi costs less than the supercapacitor" only if NbTi has the lower cost on the two bases and the two duties. NbTi has the higher cost on the two duties and the three bases. Thus, the statement is **withdrawn**. The correct statement is: **in the bottom-up model, NbTi costs $0.15–1.16M more than the supercapacitor on each duty and basis.** At 144 filaments, the difference is $0.16–1.12M. The economics page uses these values. The global sensitivity (`integrated/economics/GLOBAL-SENSITIVITY.md`) gives a wider picture: SMES costs less in 9.5 % of the samples on the central duty and in 4.0 % on the compliant duty.

### Scenarios for the lowest-cost NbTi solenoid (optimised again, split basis)

| Scenario | Central | Compliant |
|---|---|---|
| NbTi $0.8 / 3.0 per m·mm² | 18.13 / 18.91 | 19.87 / 21.13 |
| Land $500/m² | 19.77 | 22.33 |
| Steel $40/kg (CFRP design) | 18.42 | 20.32 |
| CFRP $80/kg | 18.58 | 20.62 |

Only one scenario gives NbTi the lower cost: NbTi at $0.8 for each m·mm² on the central duty ($18.13M against $18.26M). With land at $500/m², the shielded pair costs less than the unshielded solenoid (central 19.74, compliant 22.08).

## Empirical magnet-cost check
A bottom-up material model does not include engineering, tooling, cold-mass supports, tests and assembly. The built-magnet data set of 34 solenoids (`integrated/magnet_cost`) and its fit show a much higher cost. The table gives the break-even magnet cost: the installed cost at which SMES and the supercapacitor (k 1.5, $12k/kWh) have the same total. Source: `integrated/magnet_cost/apply.json`.

| Duty | Basis | Stored energy | Bottom-up | Break-even | Built magnets, 5 % / median / 95 % | Median / break-even |
|---|---|---|---|---|---|---|
| Central | split | 118 MJ | 0.98 | 0.87 | 6.7 / 27.5 / 113 | 32 |
| Central | whole | 175 MJ | 1.26 | 0.90 | 8.6 / 35.6 / 147 | 40 |
| Central | DC bus | 115 MJ | 0.97 | 0.86 | 6.6 / 27.1 / 111 | 31 |
| Compliant | split | 218 MJ | 1.47 | 0.79 | 9.9 / 41.1 / 171 | 52 |
| Compliant | whole | 323 MJ | 1.94 | 1.14 | 12.6 / 53.2 / 224 | 47 |
| Compliant | DC bus | 219 MJ | 1.47 | 0.79 | 9.9 / 41.2 / 171 | 52 |

The break-even cost is below the bottom-up cost of the design itself in each row, and much below the 5 % quantile of built magnets. Thus, these designs do not cost less than the supercapacitor with any magnet cost in the 90 % interval of the data. The designs are optimised for the bottom-up cost and not for the built cost. A design with a low stored energy costs more in the converter. A design optimised for the built cost is in `integrated/economics/WIDE-BAND.md`.

## Comparison with the predictions written before the run (README)
Those predictions were for the earlier cost model, where the converter cost was the same for all technologies. Comparing them with the new values is not a fair test. The predictions for this run are in `CONVERTER.md`.

## Fidelity, and what can change the result
- **Not in the model:** quench propagation in NbTi during cycles; conductor training and degradation; cold-mass supports; eddy currents in the cryostat; effects of the fringe field on equipment outside the fence.
- **An axisymmetric FE model of the winding** is in `sim/phaseD_solenoid`.
- **The result stays an unmeasured cost estimate.** It is not more accurate than the magnet, supercapacitor and converter costs in it.
