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

**Why the two τ values differ.** τ_fit agrees with L_FiQuS / R_ct within about 20 %. The gap from the fully analytic τ (10×) comes entirely from inductance. FiQuS's pancake inductance is about 10× lower than the analytic 57 µH. The likely cause is the small air domain (radius 1.6× the outer radius) that I used to get past the meshing error, which truncates the field.

With the true L, the lag would be about 67° and the bypass about 93 % of the ripple, i.e. **about 9 J per cycle**. This is a 1-pancake, 6-turn reduction, so the per-pancake figure is mainly a check of the method.

## Scaling to the full power coil
Inputs come from power_design.py's best design: 20 kA, 3 T, 1141 turns, L = 0.267 H, a = 0.95 m, ripple 1.0 ↔ 0.5 × 20 kA at 0.5 Hz.

The model is the same L ∥ R_ct, with all 1141 inter-turn layers in series. I assumed a cable height of 12 mm; power_design.py does not give one.

| ρ_ct | R_radial | τ = L/R | ωτ | Bypass | J per cycle | W if cycling continuously | W at 5 M cycles/yr | vs 109 W AC loss |
|---|---|---|---|---|---|---|---|---|
| 1e-3 Ω·m | 1.6 mΩ | 168 s | 527 | ≈ 100 % of the 5 kA ripple | 4.0e4 | 2.0e4 | 6.3e3 | **×183** (continuous) / ×58 (5 M cycles/yr) |
| 1e-2 Ω·m | 16 mΩ | 17 s | 53 | ≈ 100 % | 4.0e5 | 2.0e5 | 6.3e4 | ×1830 / ×580 |

Because ωτ ≫ 1, the spiral current barely follows the 0.5 Hz swing. The whole ripple goes through the contacts, and the loss is ½·ΔI²·R_radial per second. That makes the loss **grow** with contact resistivity: a more resistive contact gets the same current but dissipates more.

## Verdict
- **The reduced FiQuS model behaves as an NI winding should.** At case c resistivity the spiral current lags about 14° and about 23 % of the ripple bypasses radially.
- **The time constant confirms τ = L/R_ct**, once FiQuS's own inductance is used (fitted 0.077 s vs 0.062 s predicted).
- **NI/MI winding is not viable for the 0.5 Hz power coil.** At full scale (τ ≈ 17–170 s) the ripple bypasses the spiral almost completely. The contact loss is 6–60 kW average at 5 M cycles/yr, which is 60–600× the 109 W AC-loss budget, and the stored-energy swing would not reach the spiral turns.
- **Insulated winding (or a much lower ρ_ct, ≲1e-6 Ω·m, with ωτ ≫ 1 kept)** is required. Note that a lower ρ_ct, with ωτ still ≫ 1, reduces the loss.

## Limitations
- The spiral current is not available as a FiQuS output; it is inferred from the impedance.
- The model inductance is about 10× low because of the truncated air domain. The contact resistance is well reproduced.
- One pancake, 6 turns. The full-coil numbers come from the analytic L ∥ R model, with an assumed cable height and no inter-pancake coupling.
