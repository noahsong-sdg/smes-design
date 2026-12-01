# Architecture competition: results

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

Source data: `compete.json` (run `compete.py`, then `compete.py --check`). Run time: 100 min on 8 cores, with other runs on the machine.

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

Each cell is the best design that is feasible at 144 **and** at 576 filaments. Split basis, except where stated. Magnet cost: bottom-up.

| # | Architecture | Central | Compliant |
|---|---|---|---|
| A | REBCO toroid 20 K, welded case | 27.27 | 35.55 |
| B | **NbTi solenoid 4.2 K, unshielded, CFRP band** | **17.48** | **19.48** |
| B | NbTi solenoid, co-wound steel | none feasible on the fine grid (17.64) | 19.83 |
| B | MgB2 10 K solenoid, CFRP | 20.33 | 24.47 |
| B | REBCO 20 K solenoid, CFRP | 21.42 | 26.34 |
| B | MgB2 20 K solenoid, CFRP | 23.02 | 29.17 |
| B | REBCO 65 K solenoid | 85.5 | 142.1 |
| C | NbTi shielded pair, CFRP | 18.19 | 20.57 |
| C | REBCO 20 K shielded pair, CFRP | 23.44 | 29.34 |
| D | NbTi shielded, 2 / 4 / 8 modules, CFRP | 19.23 / 21.40 / 25.80 | 21.85 / 24.20 / 28.91 |
| E | iron gap, NbTi coil | 37.58 | 63.78 |
| E′ | iron gap, warm copper coil | 85.8 | 157.2 |
| F | force-balanced | 31.09 | 41.99 |
| — | Substation supercapacitor (reference) | 18.26 | 19.36 |

**NbTi against the supercapacitor on each converter basis:**

| Duty | Basis | NbTi | Supercapacitor | Lower cost |
|---|---|---|---|---|
| Central | split | 17.48 | 18.26 | NbTi by 0.8 |
| Central | whole | 16.96 | 17.25 | NbTi by 0.3 |
| Central | DC bus | 8.70 | 9.48 | NbTi by 0.8 |
| Compliant | split | 19.48 | 19.36 | supercapacitor by 0.1 |
| Compliant | whole | 19.42 | 19.01 | supercapacitor by 0.4 |
| Compliant | DC bus | 10.29 | 10.17 | supercapacitor by 0.1 |

**Seed spread:** the two seeds agree in $0.1M for all solenoid designs, and in $0.02M for the NbTi designs of type B.

## Result of the decision rule
The rule in `CONVERTER.md` was: keep "NbTi costs less than the supercapacitor" only if NbTi has the lower cost on the two bases and the two duties. It has the lower cost on the central duty and the higher cost on the compliant duty, on both bases. Thus, the statement is **withdrawn**. The sign does not change with the converter basis. Thus, the part of the rule about the converter uncertainty does not apply. The correct statement is: **in the bottom-up model, NbTi costs less on the central duty and more on the compliant duty. The difference is not more than $0.8M on any duty or basis.** The global sensitivity (`integrated/economics/GLOBAL-SENSITIVITY.md`) gives a wider picture: SMES costs less in 16.5 % of the samples on the central duty and in 5.5 % on the compliant duty.

### Scenarios for the lowest-cost NbTi solenoid (optimised again, split basis)

| Scenario | Central | Compliant |
|---|---|---|
| NbTi $0.8 / 3.0 per m·mm² | 17.18 / 17.99 | 19.02 / 20.32 |
| Land $500/m² | 18.61 | 21.34 |
| Steel $40/kg (CFRP design) | 17.48 | 19.48 |
| CFRP $80/kg | 17.61 | 19.76 |

The shielded pair costs less than the unshielded solenoid only with land at $500/m² (central 18.32, compliant 20.83).

## Empirical magnet-cost check
A bottom-up material model does not include engineering, tooling, cold-mass supports, tests and assembly. The built-magnet data set of 34 solenoids (`integrated/magnet_cost`) and its fit show a much higher cost. The table gives the break-even magnet cost: the installed cost at which SMES and the supercapacitor (k 1.5, $12k/kWh) have the same total.

| Duty | Basis | Stored energy | Bottom-up | Break-even | Built magnets, 5 % / median / 95 % | Median / break-even |
|---|---|---|---|---|---|---|
| Central | split | 99 MJ | 0.88 | 1.44 | 6.0 / 24.6 / 100 | 17 |
| Central | whole | 154 MJ | 1.16 | 1.37 | 8.0 / 32.8 / 135 | 24 |
| Central | DC bus | 101 MJ | 0.89 | 1.45 | 6.1 / 24.9 / 102 | 17 |
| Compliant | split | 205 MJ | 1.42 | 1.33 | 9.5 / 39.5 / 164 | 30 |
| Compliant | whole | 307 MJ | 1.88 | 1.59 | 12.3 / 51.5 / 216 | 32 |
| Compliant | DC bus | 207 MJ | 1.44 | 1.36 | 9.6 / 39.7 / 165 | 29 |

The break-even cost is below the 5 % quantile of built magnets in each row. The break-even for the compliant duty is below the bottom-up cost of the design itself. Thus, these designs do not cost less than the supercapacitor with a magnet cost in the 90 % interval of the data. The designs are optimised for the bottom-up cost and not for the built cost. The stored energy is larger than in the first run because the optimiser selects a high `s_min`. A design with a low stored energy costs more in the converter. A design optimised for the built cost is in `integrated/economics/WIDE-BAND.md`.

## Comparison with the predictions written before the run (README)
Those predictions were for the earlier cost model, where the converter cost was the same for all technologies. Comparing them with the new values is not a fair test. The predictions for this run are in `CONVERTER.md`.

## Fidelity, and what can change the result
- **Not in the model:** quench propagation in NbTi during cycles; conductor training and degradation; cold-mass supports; eddy currents in the cryostat; effects of the fringe field on equipment outside the fence.
- **An axisymmetric FE model of the winding** is in `sim/phaseD_solenoid`.
- **The result stays an unmeasured cost estimate.** It is not more accurate than the magnet, supercapacitor and converter costs in it.
