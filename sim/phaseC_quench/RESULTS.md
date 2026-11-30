# Phase C: FiQuS Pancake3D quench model of one SMES pancake (reduced)

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Runs
- **Tools:** FiQuS 2026.11.0 and CERNGetDP 4.0.0 in Docker image `smes/fiqus`.
- **Generate inputs:** `python3 make_inputs.py` writes `inputs/*.yaml`. The final per-run YAMLs are `runs/*_m200.yaml`.
- **Run a case:** `./run_case.sh <case> runs/<case>_m200.yaml`. `./run_all.sh` regenerates the inputs and runs all three.
- **Post-processing on the host:** `python analyze_hybrid.py m200` writes `results_m200.json` and `quench_m200.png`.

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
"Detected" is the time after the heater starts, with the 10 ms discrimination window. "Peak T, no dump" is the FiQuS value. The dump did not operate in the model (see Limits). "MIITs" is from the heater start to the end of the dump.

| Case | Quench | 0.1 V crossed / detected (ms) | T at detection (K) | Peak T, no dump, FiQuS (K) | Hybrid hot spot with dump (K) | Adiabatic T at the same MIITs (K) | B3 estimate (K) | MIITs (A²s) | Wall time (s) |
|---|---|---|---|---|---|---|---|---|---|
| a: insulated, 3.2 mm² | yes | 78 / 88 | 96 | 434 | **239** | 135 | 156.5 | 8.68e5 | 5762 |
| b: insulated, ~1 mm² | yes | 9 / 19 | 104 | 413 (at +64 ms) | **burnout (∞)** | ∞ | ∞ | 6.13e5 | 5754 |
| c: metal-insulated, 3.2 mm² | no; peak 56 K, recovers to 20.3 K | none | – | 56 | – | – | – | – | 4701 |

The hybrid hot spot uses Z(T_hot) = Z(T_det) + I0²·τ/2 / A². T_det is the FiQuS temperature at detection. The Cu properties are NIST with RRR 50, as in b3_protection.py.

## Result
- **Case a (3.2 mm²):** the B3 MIITs calculation agrees.
  - The real budget to detection is 312k A²s (88 ms). B3 permits 400k A²s (0.1 s).
  - The adiabatic temperature at the same MIITs is 135 K. This is less than the 150 K limit.
  - But the hot spot is too hot. At detection, it is already at 96 K, because the heater puts energy into a very small volume. An adiabatic calculation from that point gives approximately 240 K.
  - Conclusion: the uniform-adiabatic assumption of B3 is optimistic when the normal zone is local and slow. To stay at 150 K, the design needs one of these: more Cu (approximately 4–5 mm²), faster detection (a lower threshold or a shorter discrimination time), or a heater that spreads the normal zone.
  - This result is pessimistic for a natural quench. The 200 W heater adds to the joule heat, and real disturbances are smaller.
- **Case b (tapes only, approximately 1 mm²):** burnout, as expected. The hot spot gets to 400 K in 64 ms, before a dump.
- **Case c (metal-insulated):**
  - The same 200 W × 50 ms disturbance quenches the insulated coil. In this coil, the current goes radially through the 1e-3 Ω·m layer. The coil recovers (peak 56 K).
  - The coil current followed the source with no visible delay.
  - The study did not calculate the analytic charge delay τ = L_pancake / R_radial from the model output.

## Limits
- **The end turns are short-circuited.** The terminal contact layer (1e-9 Ω·m, 360°) short-circuits turn 1 and turn 6. The inductance is 12 times too low. `RESULTS_NI_lag.md` gives the test. Do not use the hot-spot values for design until the runs are done again.
- **The built-in detection does not operate.** The FiQuS resistive-voltage signal (`resistiveVoltage_0`) stayed near 3e-5 V while the hot spot increased to 400 K. Thus, the dump switch did not open, and the runs continued to the 400 K stop. Thus, a post-processing script applied detection and dump from `VoltageBetweenTerminals`. The dump phase is adiabatic. It has no 3D current sharing or propagation.
- **No NZPV.** `nz_length.py` is a manual MSH 4.2 parser of `Temperature-DefaultFormat.pos`. It fails, because the `$ElementNodeData` layout of the file is different from the expected lines for each element. It needs more work. The voltage-rise times show a normal-zone growth of the order of cm/s. This value is not calculated.
- **The defect trigger cannot be used.** The validator overwrites the `startTime` of `localDefects`. Thus, the defects start at t = 0. The study used the heater.
- **Reduced model.** 6 turns, not the full coil. One pancake, a coarse azimuthal mesh, a homogenized cable, an imposed uniform 8 T field, and L lumped into the circuit.
- **Old runs.** The earlier solutions (`Solution_1`, `heater30W`, `h200`, `h1000`) had the heater at the terminal joint or had too little heater power. Do not use them.
