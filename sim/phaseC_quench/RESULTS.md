# Phase C: FiQuS Pancake3D quench model of one SMES pancake (reduced)

## What was run
- **Tools:** FiQuS 2026.11.0 and CERNGetDP 4.0.0 in Docker image `smes/fiqus`.
- **Generate inputs:** `python3 make_inputs.py` writes `inputs/*.yaml`. The final per-run YAMLs are `runs/*_m200.yaml`.
- **Run a case:** `./run_case.sh <case> runs/<case>_m200.yaml`. `./run_all.sh` regenerates the inputs and runs all three.
- **Post-process on the host:** `python analyze_hybrid.py m200` writes `results_m200.json` and `quench_m200.png`.

## Model reduction
| Item | Setting |
|---|---|
| Geometry | One pancake, 6 turns, inner radius 0.2605 m, height 4 mm |
| Cable | Homogenized, 6 Fujikura FYSC tapes per turn |
| Ic | HTSFujikura fit, referenced to 2996 A at 20 K, 8 T |
| Field | Imposed 8 T, parallel to the tape face |
| Turn build (a, c) | 1.127 mm thick, 3.2 mm² Cu |
| Turn build (b) | 0.567 mm thick, 0.96 mm² Cu |
| Contact layer | 0.1 mm thin-shell. a and b: Kapton, perfectly insulating. c: stainless steel, ρ = 1e-3 Ω·m |
| Circuit | EE circuit with L = 0.278 H in series and R_EE = 1 Ω, so τ = 0.278 s |
| Current | Ramp 0 to 2000 A over 5 s |
| Quench trigger | 200 W heater for 50 ms starting at t = 5.5 s, at the start of turn 3 |
| Mesh | NAZ 60, hexahedra, about 4–5k nodes |

## Results
"Detected" is the time after heater start, including the 10 ms discrimination window. "Peak T, no dump" is the FiQuS value; the dump never fired in the model (see Limitations). "MIITs" counts from heater start to the end of the dump.

| Case | Quench | 0.1 V crossed / detected (ms) | T at detection (K) | Peak T, no dump, FiQuS (K) | Hybrid hot spot with dump (K) | Adiabatic T at the same MIITs (K) | B3 estimate (K) | MIITs (A²s) | Wall time (s) |
|---|---|---|---|---|---|---|---|---|---|
| a: insulated, 3.2 mm² | yes | 78 / 88 | 96 | 434 | **239** | 135 | 156.5 | 8.68e5 | 5762 |
| b: insulated, ~1 mm² | yes | 9 / 19 | 104 | 413 (at +64 ms) | **burnout (∞)** | ∞ | ∞ | 6.13e5 | 5754 |
| c: metal-insulated, 3.2 mm² | no; peak 56 K, recovers to 20.3 K | none | – | 56 | – | – | – | – | 4701 |

The hybrid hot spot uses Z(T_hot) = Z(T_det) + I0²·τ/2 / A². Here T_det is the FiQuS temperature at detection. Cu properties are NIST with RRR 50, the same as b3_protection.py.

## Verdict
- **Case a (3.2 mm²):** the B3 MIITs bookkeeping matches.
  - The real budget to detection is 312k A²s (88 ms), close to B3's allowance of 400k A²s (0.1 s).
  - The adiabatic temperature at the same MIITs is 135 K, under the 150 K limit.
  - The hot spot is still too hot. At detection it is already at 96 K, because the heater dumps energy into a very small volume. Continuing adiabatically from there gives about 240 K.
  - Conclusion: B3's uniform-adiabatic assumption is optimistic when the normal zone is local and slow. The 150 K limit needs one of: more Cu (about 4–5 mm²), faster detection (a lower threshold or a shorter discrimination time), or a heater-type spreading action.
  - This is pessimistic for a natural quench. The 200 W heater sits on top of joule heating, and real disturbances are smaller.
- **Case b (tapes-only, ~1 mm²):** burnout, as expected. The hot spot reaches 400 K within 64 ms, even before any dump.
- **Case c (metal-insulated):**
  - The same 200 W × 50 ms disturbance that quenches the insulated coil is shared radially through the 1e-3 Ω·m layer. The coil recovers (peak 56 K).
  - The coil current tracked the source with no visible lag.
  - The analytic charge-delay estimate τ = L_pancake / R_radial was not computed from the model output.

## Limitations
- **Built-in detection doesn't fire.** The FiQuS resistive-voltage signal (`resistiveVoltage_0`) stayed near 3e-5 V while the hot spot reached 400 K, so the dump switch never opened and the runs heated to the 400 K stop. Detection and the dump were therefore applied after the run, from `VoltageBetweenTerminals`. The dump phase is adiabatic and has no 3D current-sharing or propagation.
- **NZPV not extracted.** `nz_length.py`, a manual MSH 4.2 parser of `Temperature-DefaultFormat.pos`, fails because the file's `$ElementNodeData` layout doesn't match the expected per-element lines, so it needs more work. From the voltage-rise times, NZ growth is of order cm/s, but that is not quantified.
- **Defect trigger unusable.** `localDefects` `startTime` is overwritten by the validator, so defects start at t = 0. The heater was used instead.
- **Reduced model.** 6 turns rather than the full coil, one pancake, a coarse azimuthal mesh, homogenized cable, an imposed uniform 8 T field, and L lumped into the circuit.
- **Superseded runs.** Earlier solutions (`Solution_1`, `heater30W`, `h200`, `h1000`) had the heater at the terminal joint or underpowered.
