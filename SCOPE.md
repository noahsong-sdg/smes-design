# Scope: what this project knows about SMES

This memo uses the ASD-STE100 rules: short sentences, active voice, one topic per paragraph. A person did not check each word against the STE dictionary. Thus, this memo does not claim full compliance.

## Result

The physics in this project is at graduate level. Some topics touch research level. No part is at the research frontier, because no part has an experiment.

- **Foundation and undergraduate:** complete. The learner can derive and calculate each result.
- **Graduate:** mostly complete. The project uses finite-element tools that graduate research groups use (FiQuS, dolfinx, Code_Aster). It compares them with analytic results.
- **Research:** partial. The project asks research questions (shallow-cycle aging, no-insulation coil power limits, coupling loss in striated tape). It does not answer them with new data.
- **Cutting edge:** no. A cutting-edge result needs a measurement or a model that experts do not have. This project has neither.

The decision that the work can support: "Does SMES smooth AI-cluster power at lower 20-year cost than supercapacitors?" The answers:
- **REBCO toroid:** no. It costs more on each controller case and on each synthetic trace.
- **NbTi solenoid:** the project cannot decide. With its bottom-up magnet cost, it is near the supercapacitor. With the median cost of built magnets, it costs more. The duty changes the sign of the difference, and the converter basis changes its size. The economics page gives the values.

Physical validation and design authority are not available for these answers.

## Four separate levels of trust

| Level | Status | Evidence |
|---|---|---|
| Learning coverage | Good | 8 course lessons. Each lesson has a derivation, a prediction, a calculation, an observation and an error to find. |
| Benchmarks | Two, field only | A published 1 GWh coil (not blind) and a published 5 MJ coil (blind: field ratio 0.86 against 0.872). No benchmark of stress, loss or cost with a measured magnet. |
| Numerical fidelity | Good for some models | FiQuS 2D AC loss agrees with the Norris equation. Inductance agrees within approximately 1 %. The filament-loop field engine agrees within 0.1 %. |
| Physical validation | None | The project has no measurement of its own. It compares with vendor data and published papers only. |
| Design authority | None | No engineer reviewed the designs. No vendor gave a quote. No code (ASME, IIW) approval exists. |

A numerical check shows that the code solves the equations correctly. It does not show that the equations describe a real magnet. Only an experiment can show that.

## Depth by topic

| Topic | Depth | The learner can... | Limit |
|---|---|---|---|
| Stored energy, inductance, field (Biot–Savart) | Undergraduate | derive, calculate, verify | Axisymmetric for most architectures |
| Critical current Ic(B, T) | Graduate | calculate, challenge the fit | The Kim fit is extrapolated above 8 T. It over-predicts SuperPower data by 15–18 %. |
| Hysteresis loss (Norris, Brandt–Indenbom) | Graduate | derive, verify with FiQuS | Single-strip loss per tape. No stack shielding. |
| Coupling loss in striated tape | Graduate to research | calculate | The time constant τ is not measured. The project uses a range. |
| Cryogenic load and wall power | Undergraduate | calculate | A fixed Carnot fraction. No transient thermal network. |
| Stress in the solenoid winding | Graduate | derive, verify | An axisymmetric finite-element code of this project, with an analytic check (5e-5). The moduli are assumed. No cool-down stress. Three of the predictions missed. |
| Converter rating | Engineering | derive, challenge | The price split of inverter and storage stage is assumed. No quote. |
| Magnet cost | Engineering | fit, challenge | A fit to 34 built solenoids, with intervals. No quote. |
| Case stress and weld fatigue | Graduate | calculate, challenge | Code_Aster 3D contact stress. No cryogenic fatigue data past 10⁴ cycles. |
| Quench protection (MIITs, hot spot) | Graduate | derive, calculate, challenge | FiQuS Pancake3D runs a reduced coil (one pancake, 6 turns). The verified MSH 4.2 parser (`nz_length.py`) extracts per-turn azimuthal NZPV of 0.19–0.22 m/s (3.2 mm² Cu) and 0.59 m/s (1.0 mm² Cu), with 6-turn radial spread across 0.1 mm Kapton; no measurement confirms it. The 0.18 s decay mystery is resolved to 104-mm solid copper terminal sleeves (`RESULTS_NI_lag.md`). |
| No-insulation coil power limit | Graduate to research | derive the closed form | Contact resistance comes from model runs, not from a coil test. |
| Supercapacitor and LFP aging | Research question | calculate the sensitivity scenarios | The shallow-cycle exponent k is not known. No cell test. |
| Load trace and grid rule | Engineering | calculate | Replayed both the synthetic trace and four measured 20-ms 8-GPU traces from Elsayed et al. (2026) (`MEASURED-TRACES.md`, 12 scaling runs). Facility-level multi-rack synchronisation remains an assumption. |
| Proton shielding | Undergraduate to graduate | calculate | The tracer gives transmission, not dose. No material interactions. |
| Structural dynamics after a quench | Graduate | calculate | A MuJoCo spring model. Stiffness comes from Code_Aster. |

## What the learner can do

- **Derive:** energy, inductance, field scaling, hysteresis scaling, the NI power limit and MIITs. The course shows each step.
- **Calculate:** each lesson has a numerical question with a tolerance.
- **Verify:** the learner can compare the analytic results with the FiQuS and dolfinx results in `VALIDATION.md`.
- **Challenge:** the economics page shows each assumption and its sensitivity scenario. The learner can see how each assumption changes the cost.

## Gaps with the highest value

1. **No quotes.** The magnet, converter and supercapacitor prices decide the result. `integrated/SOURCES.md` shows the constants that have no source. `integrated/economics/GLOBAL-SENSITIVITY.md` shows which of them are important.
2. **Cluster-scale measured telemetry.** Single-node 20-ms 8-GPU traces from Elsayed et al. (2026) are now replayed in `integrated/economics/MEASURED-TRACES.md` (raw CSVs kept outside the repo per CC BY-NC-ND 4.0); real node duties are 38–46 % lower in energy swing and 63–69 % lower in throughput than the synthetic trace, and both REBCO toroids (12/12) and DE-optimised compact NbTi solenoids (16/16 across `split` and `dcbus`, even at 1× bottom-up magnet cost) lose to supercapacitors. Full multi-rack cluster synchronisation telemetry is still needed.
3. **The shallow-cycle aging exponent k.** A two-month cell test measures it. It decides the supercapacitor and LFP costs.
4. **The coupling time constant τ.** A sample measurement on striated tape sets it. Its effect on cost is small on the present trace.
5. **A full-size quench model.** The FiQuS model has 6 turns; its terminal-sleeve eddy physics (`0.18 s`), MSH 4.2 3D NZPV (`0.19–0.59 m/s`), and corrected non-shorting-terminal rerun (`a_ins_3p2_res_term`: detection `73.5 ms`, hybrid hot spot `224 K` vs `239 K` shorted, azimuthal NZPV `0.336 m/s`) are now complete (`sim/phaseC_quench/RESULTS.md`). A full-size multi-pancake coil model is still needed for design authority.
6. **Transverse tension in REBCO (mitigated in FE, untested in hardware).** `sim/phaseD_solenoid/DELAMINATION.md` reproduces Code_Aster's 39 MPa tension within 1.3 % and shows that matching epoxy CTE to steel alone still leaves 14.4 MPa Lorentz pull-off at a bonded inner wall, whereas a dry/slip liner with a 20 mm 316LN or CFRP overband makes σ_r ≤ −0.41 MPa strictly compressive everywhere. A cyclic pancake coupon test is still required to validate fretting life.
7. **Radiation dose.** The shield result is transmission only. A Geant4 run with materials would give dose.

## Software status

`./rebuild.sh` builds the results. `requirements.lock` holds the exact package versions. `tests/` runs unit and verification tests (including `test_nz_length.py`, `test_delamination.py`, and `test_measured.py`), and `tests/mutate.py` examines whether the core suite catches 13 deliberate defects. `hooks/pre-commit` runs the tests before each local commit. The CAD file `model.py` in the root automatically falls back to `build123d` when `cadquery` conflicts with OCP 7.8+, so both `model.py` and `model_b123d.py` run cleanly in `.venv`.

The scripts in `sim/` and `integrated/` calculate the results. Some old runs have no complete record: their manual edits or large output files are not in the repository. The FiQuS runs need the `smes/fiqus` Docker image. Each FiQuS quench run takes approximately 1.5 hours.
