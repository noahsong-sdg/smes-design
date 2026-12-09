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

## 3D Normal-Zone Propagation Velocity (MSH 4.2, `nz_length.py`)

`nz_length.py` was rewritten to parse Gmsh MSH 4.2 `$Entities` + entity-block `$ElementNodeData`, filter strictly to winding hexahedra (physical groups `1000000..1000003`, excluding terminal tetrahedra), compute exact 6-tet hexahedral volumes, and separate per-turn azimuthal propagation from radial turn-to-turn spread (`results_nzpv.json`, regression-tested by `tests/test_nz_length.py`).

| Case | Azimuthal NZPV, fastest turn (m/s) | Total-volume equivalent speed (m/s) | Turns above $T_{cs}$ (30.8 K) | Peak $T$ in `.pos` (K) |
|---|---:|---:|---:|---:|
| `a_ins_3p2_m200` (insulated, 3.2 mm² Cu, heater, terminals with a short) | 0.223 (turn 4) | 1.19 | 6 of 6 | 434 |
| `a_ins_3p2_res_term` (insulated, 3.2 mm² Cu, heater, `1e-3 Ω·m` terminal layer) | 0.336 (turn 4) | 1.71 | 6 of 6 | 400 |
| `b_ins_1p0_m200` (insulated, ~1 mm² Cu, heater) | 0.592 (turn 4) | 4.89 | 4 of 6 (in 14 ms) | 413 |
| `a_defect` (insulated, 3.2 mm² Cu, natural defect) | 0.190 (turn 4) | 0.83 | 6 of 6 | 414 |
| `c_NI_3p2_m200` (metal-insulated, 3.2 mm² Cu) | recovers (max arc 5.5 cm) | — | 6 of 6 | 56.4 |

### Run with a resistive terminal layer (`a_ins_3p2_res_term`)

Re-running Case a with `terminalContactLayer.resistivity = 1e-3 Ω·m` (`make_corrected_quench.py`, `postprocess_res_term.py`, `results_res_term.json`, wall time `5810 s`) removes the 360° end-turn contact short. Two time steps of this run did not converge (error ratios 15.1 and 6.4):

| Metric | Old shorted (`a_ins_3p2_m200`) | Corrected (`a_ins_3p2_res_term`) | Change |
|---|---:|---:|---:|
| 0.1 V crossed / detected (ms after heater) | 78 / 87.9 | **63.5 / 73.5** | −14.5 ms |
| $T_{\text{det}}$ at detection (K) | 95.9 | **90.1** | −5.8 K |
| Hybrid hot spot with dump (K) | 238.6 | **223.9** | **−14.8 K** |
| Adiabatic $T$ at total MIITs (K) | 135 | **122.9** | −12.1 K |
| Azimuthal NZPV on turn 4 (m/s) | 0.223 | **0.336** | +51 % |

The design result does not change: the calculated hot spot (224 K) is more than the 150 K limit. The analysis uses one coarse mesh (27 mm elements). There is no mesh study. The speed is a fit up to 400 K with no dump, and the normal-zone front has few elements. No measurement confirms it.

Dividing total hot volume by one-turn cross-section overstates single-turn NZPV by approximately 5× because radial heat conduction across the 0.1 mm Kapton lights up 5–6 adjacent turns within 0.35–0.7 s. The calculated per-turn azimuthal NZPV is 0.19–0.34 m/s (3.2 mm² Cu) and 0.59 m/s (1.0 mm² Cu).

## Limits
- **End-turn contact short.** The `*_m200` runs and `a_defect` have the short. The `1e-3 Ω·m` run changes the hybrid hot spot from 239 K to 224 K and the azimuthal speed from 0.223 to 0.336 m/s. The model still has copper terminal sleeves 104 mm high (`RESULTS_NI_lag.md`). Do not use these values for design until a mesh study is complete.
- **The built-in detection does not operate.** The FiQuS resistive-voltage signal (`resistiveVoltage_0`) stayed near 3e-5 V while the hot spot increased to 400 K. Thus, the dump switch did not open, and the runs continued to the 400 K stop. Thus, a post-processing script applied detection and dump from `VoltageBetweenTerminals`. The dump phase is adiabatic. It has no 3D current sharing or propagation.
- **The defect trigger cannot be used.** The validator overwrites the `startTime` of `localDefects`. Thus, the defects start at t = 0. The study used the heater.
- **Reduced model.** 6 turns, not the full coil. One pancake, a coarse azimuthal mesh, a homogenized cable, an imposed uniform 8 T field, and L lumped into the circuit.
- **Old runs.** The earlier solutions (`Solution_1`, `heater30W`, `h200`, `h1000`) had the heater at the terminal joint or had too little heater power. Do not use them.


Campaign storage: original inputs, solver outputs, partial/failed logs and published snapshots are retained byte-for-byte at `/Users/noahs/omega-data/smes/phaseC_quench/retained/`. Project snapshots and the location identity are in `../../data/catalog/phaseC_quench/`. Relocation does not change the scientific status above. See `../../data/README.md` for explicit data/output arguments.
