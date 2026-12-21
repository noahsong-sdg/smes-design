# Recorded validation of the models

This file records numerical checks of the physics models. Recorded results are not claims that a new execution has reproduced them. Current commands and verification are in [the operating guide](OPERATING.md). `smes engineering run validate --run-dir /absolute/selected/case` writes the selected case’s `out/validation.json`. The text uses ASD-STE100 rules.

A numerical check shows that a code solves its equations correctly. It does not show that the equations describe a real magnet. No check in this file is an experiment. The [historical scope report](historical/SCOPE.md) gives its edition’s levels of trust.

## Checks against analytic results

| # | Check | Result | Status |
|---|---|---|---|
| A1 | FiQuS 2D tape AC loss against the analytic Norris strip (phase A) | +5.8 / +3.2 / −1.9 / −11.3 % over the current range | **Pass.** The mesh limits the −11 % case at the highest current. |
| A2 | dolfinx coax field against the analytic solution (phase A) | relative L2 error 1.6×10⁻³, convergence rate ≈ 2 | **Pass** |
| A3 | Axisymmetric orthotropic thermo-elastic FE (`sim/phaseD_solenoid/delamination.py`) | Free contraction: maximum stress 4e-11 MPa. Two-ring Lamé shrink-fit: error 3.2e-5. Comparison with 3D Code_Aster (B2): combined σ_r 38.5 against 39 MPa, Lorentz σ_r 14.5 against 20–21 MPa, cool-down σ_z 42.7 against 50 MPa. | **Pass** for the analytic checks. The Code_Aster comparison is **not a pass** (`DELAMINATION.md`) |
| V1 | Inductance: analytic `sizing.py` against flux linkage in the 3D magpylib model | 6.09 H in the coil plane, 3.97 H at mid-gap, mean **5.03 H** against 5.00 H | **Pass (approximately 1 %).** The ±20 % difference between coil plane and gap is the ripple of the 18 coils. A direct ∫B²/2μ₀ integral gave +31 %. The singular field near the filament line currents causes this error. It is not a design error. |
| V1b | Bore field against the ideal toroid μ₀NI/2πr | in 2 % at r = R ± a/2 | **Pass** |
| V2 | Kim fit extrapolation: fit at B ≤ 5 T, prediction at 5–8 T | 6 of 7 tapes in 2–7 %. The fit **over-predicts SuperPower HM by 15–18 %**. | **Pass with a caution.** Above 8 T, Kim extrapolations can be up to 15–20 % too high. |
| V4 | Quench hot spot: closed-form MIITs against a time-stepped heat balance | 150.0 K against 150.02 K | **Pass** |
| V6 | AC loss: slab equation in `power_design.py` against the Brandt–Indenbom thin-strip result | at x = B_m/B_d ≈ 1, the slab equation gives **5.1 times** more loss | **Conservative.** The slab equation gives up to 5 times too much hysteresis loss. *But* the model does not include coupling loss between the 40 filaments through the copper. This loss can cancel the decrease from striation if the cable has no twist or transposition. The net effect is not known. A measurement is necessary. |

## V8: an error that the study found and corrected

`econ.cost()` set the peak field back to 8 T inside `power_design.py`. Thus, the cryostat and the cooling of the 3 T design had the price of an 8 T geometry. The error is corrected. The cost model that contained it is no longer part of the results.

## V5 and V9: 3D stress (Code_Aster, phase B2)

Details are in `sim/phaseB2_aster/RESULTS.md`.

**Estimates.** The magnetic pressure is 16 MPa. The hoop estimate is 51 MPa.

**Setup.**
- Code_Aster 17.4 operates in a Docker image with a Rosetta patch.
- The Lamé thick-cylinder benchmark agrees with the analytic result in 0.02 %.
- The model is a quarter of one coil and a 10° sector of the bucking cylinder: 60k TETRA10 elements.
- Frictionless penalty contact converged. The Lagrange method failed because of zero pivots.

**Combined load (cool-down and Lorentz force):**

| | Contact | Bonded |
|---|---|---|
| Case von Mises p99 / max (MPa) | 181 / 224 | 176 / 210 |
| Bucking cylinder max (MPa) | 141 | 219 |
| Winding pack max (MPa) | 82 | 82 |
| Displacement (mm) | 3.8 | 3.76 |

The raw case maximum of 711 MPa is at the artificial anchor spring. The table does not include it. All values are less than the yield of 316LN at 20 K (approximately 1 GPa). The results agree with the estimates in order of magnitude.

**The 1 GPa hot spot of the 2D model was not real.** In the bonded 3D model, it is a singularity at the bearing edge. It increases from 634 to 868 MPa when the mesh becomes finer, and the p99 decreases. The design needs a conforming inner-leg bearing that can slide. The design now has a 10 mm "nose". This sets the outer radius of the bucking cylinder to 0.5133 m.

**Risk: transverse tension in the winding pack (mitigation study in `sim/phaseD_solenoid/DELAMINATION.md`).**
- The tension normal to the tape face in the bonded 4-sided 316LN box case is 38.5–41.5 MPa (39–40 MPa in Code_Aster). This is in the delamination range of REBCO (10–50 MPa).
- A filler that matches the contraction of the steel decreases the calculated cool-down tension to 1.1 MPa. The Lorentz load then gives 14.4 MPa at the bonded inner wall.
- Without case walls and with a 20 mm band, the calculated σ_r is not more than −0.41 MPa. The axisymmetric model has no contact and no toroidal effect, so it does not show that a real pack stays in compression. A 3D run with contact and a cyclic coupon test are necessary.

## V10: quench (FiQuS, phase C)

Details are in `sim/phaseC_quench/RESULTS.md`.

**Setup.** A reduced FiQuS Pancake3D model: one pancake, 6 turns, 8 T, 2 kA. A 200 W heater starts the quench. The quench detection of FiQuS did not operate. Thus, a post-processing script applies detection and dump from the terminal voltage (0.1 V for 10 ms).

| Case | Detected (ms) | Hot spot with dump | B3 estimate |
|---|---|---|---|
| Insulated, 3.2 mm² Cu | 88 | **239 K** | 156 K |
| Insulated, tapes only | 19 | burnout | burnout |
| Metal-insulated, 3.2 mm² | no quench; the coil recovers | – | – |

**The B3 MIITs budget is correct, but its uniform-adiabatic hot-spot assumption is optimistic.** In the insulated case:
- B3 permits 400k A²s before detection. Only 312k A²s occur.
- But the local spot is already at 96 K at detection.

To stay at 150 K, the insulated design needs 4–5 mm² of Cu per turn or faster detection. A metal-insulated winding prevents the problem for this disturbance.

**Limits.**
- **Run with a resistive terminal layer (`a_ins_3p2_res_term`):** detection is at 73.5 ms, not 87.9 ms. The hybrid hot spot is 224 K, not 239 K. Both are more than the 150 K limit. Two time steps did not converge. There is no mesh study.
- **Calculated normal-zone speed (`nz_length.py`):** 0.34 m/s with the resistive layer and 0.22 m/s with the short (3.2 mm² Cu). 0.59 m/s at approximately 1 mm² Cu. 0.19 m/s from a defect. No measurement confirms these values.
- The model is coarse and has only 6 turns.
- The heater energy adds to the joule heat. Thus, the result is pessimistic.

## V15: measured 8-GPU node traces (Elsayed et al., 2026)

Details are in [the measured-trace study](../studies/economics/MEASURED-TRACES.md) (`measured.py`, `measured.json`, `measured_nbti.py`, `measured_nbti.json`, `tests/test_measured.py`). Four 20-ms, 15-minute 8-GPU node traces (B200 LLM seq2048/seq4096, H100 LLM seq2048, B200 Image Generation) were replayed under `sync`, `jitter` (50 ms s.d.), and `indep` scaling. Real 8-GPU LLM traces demand 38–46 % less energy swing (`10.7–12.2 MJ` vs `19.7 MJ`) and 63–69 % less annual throughput (`7.2–8.5 GWh/yr` vs `22.9 GWh/yr`) than the synthetic central trace, even under lockstep `sync` scaling. Both the REBCO toroid (`12/12`) and the DE-optimised compact NbTi solenoid (`16/16` across `split` and `dcbus`, even with a `$0` magnet) cost more than supercapacitors on every measured trace. Raw CSVs remain outside this repository per CC BY-NC-ND 4.0.

## Not validated

- **Cost inputs:** these are public central estimates, not quotes. Vendor quotes for tape, cryocoolers and supercapacitors are necessary.
- **Radiation shield tracing (`shield.py`):**
  - The only built-in check: with no field, each particle gets to the protected volume.
  - The model has no material interactions, no secondary particles and no real space spectra. The results are transmission fractions, not dose.
- **Coupling loss in striated tape:** no measurement (see V6).
- **Full-size quench:** the FiQuS model has 6 turns only (see V10).
