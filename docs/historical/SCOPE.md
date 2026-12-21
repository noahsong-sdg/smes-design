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
- **NbTi solenoid:** it costs more than the supercapacitor, but the margin in the bottom-up model is small. With its bottom-up magnet cost, it costs $0.15–1.16M more than the supercapacitor on each duty and converter basis. With the median cost of built magnets, it costs much more. In the global sensitivity study, it costs less in 9.5 % (central duty) and 4.0 % (compliant duty) of the samples. The economics page gives the values.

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
| Quench protection (MIITs, hot spot) | Graduate | derive, calculate, challenge | FiQuS Pancake3D runs a reduced coil (one pancake, 6 turns, one coarse mesh). It gives a calculated normal-zone speed of 0.19–0.34 m/s along one turn (3.2 mm² Cu). No mesh study and no measurement confirm it. |
| No-insulation coil power limit | Graduate to research | derive the closed form | Contact resistance comes from model runs, not from a coil test. |
| Supercapacitor and LFP aging | Research question | calculate the sensitivity scenarios | The shallow-cycle exponent k is not known. No cell test. |
| Load trace and grid rule | Engineering | calculate | One synthetic trace and four measured 8-GPU node traces (Elsayed et al., 2026). The scaling from one node to a facility is an assumption. |
| Proton shielding | Undergraduate to graduate | calculate | The tracer gives transmission, not dose. No material interactions. |
| Structural dynamics after a quench | Graduate | calculate | A MuJoCo spring model with Biot–Savart coil forces. The net force of the toroid on itself is zero. Stiffness comes from Code_Aster. |

## What the learner can do

- **Derive:** energy, inductance, field scaling, hysteresis scaling, the NI power limit and MIITs. The course shows each step.
- **Calculate:** each lesson has a numerical question with a tolerance.
- **Verify:** the learner can compare the analytic results with the FiQuS and dolfinx results in `VALIDATION.md`.
- **Challenge:** the economics page shows each assumption and its sensitivity scenario. The learner can see how each assumption changes the cost.

## Gaps with the highest value

1. **No quotes.** The magnet, converter and supercapacitor prices decide the result. `studies/magnet/SOURCES.md` shows the constants that have no source. `studies/economics/GLOBAL-SENSITIVITY.md` shows which of them are important.
2. **Cluster-scale measured load trace.** The project calculated the duty of four measured 8-GPU node traces (Elsayed et al., 2026). The LLM nodes have a smaller energy swing than the synthetic trace. The cost comparison on these traces is in a new run. No measured trace of a full facility is available.
3. **The shallow-cycle aging exponent k.** A two-month cell test measures it. It decides the supercapacitor and LFP costs.
4. **The coupling time constant τ.** A sample measurement on striated tape sets it. Its effect on cost is small on the present trace.
5. **A full-size quench model.** The FiQuS model has 6 turns and one mesh. With a resistive terminal layer, the calculated hot spot is 224 K, more than the 150 K limit. A mesh study and a full coil model are necessary.
6. **Transverse tension in REBCO.** Code_Aster calculates approximately 40 MPa, which is in the delamination range. `sim/phaseD_solenoid/DELAMINATION.md` calculates that a pack without case walls and with a band stays in compression by 0.4 MPa. That axisymmetric model has no contact and no toroidal effect. A 3D model and a test must confirm it.
7. **Radiation dose.** The shield result is transmission only. A Geant4 run with materials would give dose.

## Software status

`./rebuild.sh` builds the results. `requirements.lock` holds the exact package versions. `tests/` runs unit and verification tests (including `test_nz_length.py`, `test_delamination.py`, and `test_measured.py`), and `tests/mutate.py` examines whether the core suite catches 13 deliberate defects. `hooks/pre-commit` runs the tests before each local commit. The CAD file `model.py` uses CadQuery in `.venv`; the high-detail `model_b123d.py` uses `.venv-build123d` and `requirements-build123d.lock`. These environments isolate incompatible OCP namespace providers; see the README for setup.

The scripts in `sim/` and `src/smes/integrated/` calculate the results. Some old runs have no complete record: their manual edits or large output files are not in the repository. The FiQuS runs need the `smes/fiqus` Docker image. Each FiQuS quench run takes approximately 1.5 hours.
