# Phase C: charge lag of the metal-insulated (NI) pancake at 0.5 Hz

## Setup
- **Model:** same reduced Pancake3D model as case c: 6 turns, Cu 3.2 mm², 20 K, 8 T, metal-insulation contact layer (0.1 mm thin shell, stainless steel).
- **Contact resistivity:**
  - ρ_ct = 1e-3 Ω·m, matching case c.
  - ρ_ct = 1e-2 Ω·m (10×).
- **Heater:** off.
- **Current drive:** I_src goes 0 → 2 kA in 2 s, holds for 1 s, then I = I0·(0.75 + 0.25·cos(π(t − 3))). That is 1.0 ↔ 0.5 × I0 at 0.5 Hz for 3 cycles, ending at t = 9 s. Max time step 50 ms.
- **Commands:**
  - `python make_lag.py 1e-3 c_NI_lag1`, then the same with `1e-2 c_NI_lag10`, write `runs/c_NI_lag{1,10}.yaml`. Both had the run-type and breakpoint edits recorded in the session.
  - `./run_case.sh c_NI_lag1 runs/c_NI_lag1.yaml` and the same for lag10. Wall time 6519 s and 6523 s, run in parallel.
  - `python analyze_lag.py` writes `results_NI_lag.json` and `NI_lag.png`.

## Important finding about the FiQuS output
FiQuS's `currentThroughCoil` equals the terminal current to within 0.1 % in both runs. It does not expose the spiral/radial current split.

So I extracted the split from the **terminal impedance** at 0.5 Hz, fitting V and I phasors over t = 5–9 s:
- The model is Z = R_other + (R_ct ∥ jωL).
- R_other (terminal and joint resistance, 3.8 µΩ) is set self-consistently from the 10× run, where the contact branch carries almost nothing.
- The spiral current is I_az = I_src·R_ct / (R_ct + jωL). The bypass current is I_r = I_src − I_az.

The method checks out: the R_ct it recovers matches the analytic thin-shell value within 19 % for the 1e-3 case and 22 % for the 10× case. The contact-resistivity input is therefore active in the electromagnetic solve.

## Results (per pancake, 500 A ripple amplitude)
| Quantity | ρ_ct = 1e-3 Ω·m (case c) | ρ_ct = 1e-2 Ω·m (10×) |
|---|---|---|
| Spiral-current ripple, amplitude ratio | 0.972 | 0.9998 |
| Spiral-current phase lag behind terminal | **13.6°** | 1.0° |
| Radial bypass current, amplitude | 117 A | 8.9 A |
| Bypass as a fraction of the ripple / of I0 | 23 % / 5.9 % | 1.8 % / 0.44 % |
| Extra contact dissipation | **0.84 J per cycle** (0.42 W) | 0.072 J per cycle (0.036 W) |
| R_ct: fitted / analytic | 61 µΩ / 75 µΩ | 920 µΩ / 754 µΩ |
| L: FiQuS (from Im Z) / analytic | 4.7 µH / 57 µH | 5.2 µH / 57 µH |
| τ fitted = L_fit / R_fit | **0.077 s** | 0.0056 s |
| τ analytic, FiQuS L / R_ct analytic | 0.062 s | 0.0069 s |
| τ analytic, analytic L (Grover, N²) / R_ct analytic | 0.76 s | 0.076 s |

**Why the two τ values differ.** The FiQuS inductance (4.7 µH) is too low because the terminal contact layer of the model has 360° contact and almost no resistance (1e-9 Ω·m). It short-circuits turn 1 and turn 6 on the copper rings. The short-circuited turns carry a circulating current of approximately −2 times the source current and shield the coil. The air domain is not the cause: it changes the inductance from 57.1 to 46.8 µH only (`air_domain.py`).

**Test of this cause** (`shorted_turns.py`, `make_shorted.py`, `analyze_shorted.py`). Three 0.6 s ramps at 400 A/s used the same coil with terminal layers of 1e-9, 1e-3 and 3e-3 Ω·m. The prediction was committed before the runs.

| Terminal layer (Ω·m) | Voltage at the end (mV) | L, free fit (µH) | Series resistance, free fit (µΩ) | Decay time (s) |
|---|---|---|---|---|
| 1e-9 | 2.40 | 4.9 (from the end slope) | 1.9 | – |
| 1e-3 | 23.2 | 53.9 | 9.6 | 0.19 |
| 3e-3 | 24.3 | 57.9 | 6.7 | 0.18 |

- **Cause: supported.** With a resistive layer, the voltage increases 10 times, and the inductance comes near the analytic 57 µH.
- **Prediction: missed.** It said 46.8 µH in 5 %. The fits give 54 and 58 µH (15 % and 24 % high). The prediction also used an analytic series resistance (30 and 90 µΩ). The runs do not agree with it: with 90 µΩ, the 3e-3 run would give 6.5 µH, which is not possible beside the 1e-3 run. The source current does not cross the full layer.
- **Probable cause of the 0.18 s decay time and low series resistance** (an estimate from the mesh, not a test; mesh and `.pro` audit of `st_1e-3.msh` and `st_1e-3.pro`):
  1. FiQuS `Pancake3D` builds `innerTerminal` (`1000006`) and `outerTerminal` (`1000007`) as **104-mm-tall, 360° solid RRR=100 copper cylindrical sleeves** (`z = [-2, +102]` mm inner, `[-102, +2]` mm outer, cross-section ≈ 208 mm², circumferential resistance $R_{\text{sleeve}} \approx 4.1\,\mu\Omega$ at 20 K). Eddy currents in these closed copper sleeves give $\tau_{\text{sleeve}} = L_{\text{sleeve}}/R_{\text{sleeve}} \approx 0.18\text{ s}$, independent of `terminalContactLayer.resistivity`.
  2. Solid copper `transitionNotch` bridges (`1000004`, `1000005`) tie the terminal sleeves directly to the winding ends, bypassing `terminalContactLayer` for series transport current. Thus, increasing `terminalContactLayer.resistivity` removes the 360° contact-layer short on turns 1 and 6 without adding 30–90 µΩ in series.

**Effect on this file.** The lag, bypass and loss values of the table above belong to a coil with two short-circuited end turns. They are not results for a real NI pancake. With the true inductance, the lag at 1e-3 Ω·m would be approximately 67°, the bypass approximately 93 % of the ripple, and the loss **approximately 9 J per cycle**. These values come from the analytic circuit. The scaling below uses the analytic circuit only, thus it does not change.

**Effect on the other FiQuS quench runs.** Cases a, b, c and the defect run have the same terminal layer. The inductive part of their terminal voltage is 12 times too small, and the two end turns carry a wrong current. The resistive voltage that detection uses comes mostly from the hot spot in turn 3. Thus, the detection times are not clearly wrong, but no run confirms them. Treat 239 K and 229 K as values of a defective model until the runs are done again with a resistive terminal layer.

## Scaling to the full power coil
Inputs come from power_design.py's best design: 20 kA, 3 T, 1141 turns, L = 0.267 H, a = 0.95 m, ripple 1.0 ↔ 0.5 × 20 kA at 0.5 Hz.

The model is the same L ∥ R_ct, with all 1141 inter-turn layers in series. I assumed a cable height of 12 mm; power_design.py does not give one.

| ρ_ct | R_radial | τ = L/R | ωτ | Bypass | J per cycle | W if cycling continuously | W at 5 M cycles/yr | vs 109 W AC loss |
|---|---|---|---|---|---|---|---|---|
| 1e-3 Ω·m | 1.6 mΩ | 168 s | 527 | ≈ 100 % of the 5 kA ripple | 4.0e4 | 2.0e4 | 6.3e3 | **×183** (continuous) / ×58 (5 M cycles/yr) |
| 1e-2 Ω·m | 16 mΩ | 17 s | 53 | ≈ 100 % | 4.0e5 | 2.0e5 | 6.3e4 | ×1830 / ×580 |

Because ωτ ≫ 1, the spiral current barely follows the 0.5 Hz swing. The whole ripple goes through the contacts, and the loss is ½·ΔI²·R_radial per second. That makes the loss **grow** with contact resistivity: a more resistive contact gets the same current but dissipates more.

## Verdict
- **The reduced FiQuS model shows radial bypass.** But its end turns are short-circuited. At case c resistivity the spiral current lags about 14° and about 23 % of the ripple bypasses radially.
- **The time constant agrees with τ = L/R_ct for the inductance of the model** (fitted 0.077 s, calculated 0.062 s). That inductance is wrong for a real pancake (see above).
- **NI/MI winding is not viable for the 0.5 Hz power coil.** At full scale (τ ≈ 17–170 s) the ripple bypasses the spiral almost completely. The contact loss is 6–60 kW average at 5 M cycles/yr, which is 60–600× the 109 W AC-loss budget, and the stored-energy swing would not reach the spiral turns.
- **Insulated winding (or a much lower ρ_ct, ≲1e-6 Ω·m, with ωτ ≫ 1 kept)** is required. Note that a lower ρ_ct, with ωτ still ≫ 1, reduces the loss.

## Limitations
- The spiral current is not available as a FiQuS output; it is inferred from the impedance.
- The model inductance is about 12× low because the terminal layer short-circuits the two end turns.
- One pancake, 6 turns. The full-coil numbers come from the analytic L ∥ R model, with an assumed cable height and no inter-pancake coupling.


Campaign storage: original inputs, solver outputs, partial/failed logs and published snapshots are retained byte-for-byte at `/Users/noahs/omega-data/smes/phaseC_quench/retained/`. Project snapshots and the location identity are in `../../data/catalog/phaseC_quench/`. Relocation does not change the scientific status above. See `../../data/README.md` for explicit data/output arguments.
