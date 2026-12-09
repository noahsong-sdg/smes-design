# Phase C: defect-triggered quench (case a, insulated, Cu 3.2 mm²/turn)

## Setup
- **Starting point:** the same reduced Pancake3D model as case a: 6 turns, inner radius 0.2605 m, 8 T imposed field, 20 K, L = 0.278 H, R_EE = 1 Ω.
- **No heater.** The quench is started by a local defect: FiQuS `localDefects.criticalCurrentDensity` set to 30 % of the reference Jc (2.50e10 A/m²) over 2 cm of turn 3, i.e. turns 3.000 to 3.012.
  - FiQuS ignores the defect `startTime`, so the defect is active from t = 0.
  - To make the defect quench at 2 kA, the coil is ramped 0 to 2 kA in 0.5 s and then held. This is the fallback the coordinator allowed for the timing bug.
  - The defect value is assumed to be an absolute Jc that replaces the fit. The schema docs don't say.
- **Inputs and commands:**
  - `python make_defect.py` writes `runs/a_defect.yaml`.
  - `./run_case.sh a_defect runs/a_defect.yaml` runs the case (5195 s wall time).
  - `python analyze_defect.py` writes `results_defect.json` and `defect.png`.
- **Detection, applied after the run:** FiQuS's built-in detection signal stays near zero (see RESULTS.md), so detection uses VoltageBetweenTerminals instead.
  - The baseline is the median voltage over 0.6–0.8 s, which is 18 mV: the joint resistance after the ramp.
  - 50 mV RMS Gaussian noise is added at 1 kHz.
  - The threshold is max(0.1 V, 3σ) = **0.15 V**, held for **10 ms**. Pure noise crosses this with probability 2e-29 per window.
  - Detection times come from a Monte Carlo over 500 noise realisations.
- **Hot spot with the dump (hybrid, same method as RESULTS.md):** start from the FiQuS hot-spot T at detection, then integrate Z(T) adiabatically for I = 2 kA·e^(−t/0.278 s). This uses NIST Cu at RRR 50, as in b3_protection.py.

## Results
| Quantity | Value |
|---|---|
| Hot spot passes T_cs = 30.8 K (onset) | t = 0.56 s, right after the ramp ends |
| Slow current-sharing phase | 0.56 s to about 0.95 s; the hot spot goes from 31 K to 65 K while V stays below 0.06 V |
| Detection, 0.15 V held 10 ms, 50 mV noise | t = 1.033 s, **473 ms after onset** (5–95 %: 459–485 ms) |
| Hot-spot T at detection | **92 K** |
| Hot spot with the dump (hybrid) | **229 K** (150 K limit exceeded) |
| No-dump FiQuS run | 414 K at 1.37 s (stopped at 400 K) |
| MIITs from onset to detection | 1.82e6 A²s. This is not adiabatic: the slow phase loses heat by conduction. |
| MIITs including the dump | 2.38e6 A²s |
| Normal-zone propagation velocity, longitudinal, from the voltage rise | **0.24–0.42 m/s** (lower and upper bounds, see Method) |
| Adiabatic propagation velocity, Wilson formula, same composite | 0.064 m/s |
| Cu needed for 150 K: uniform-adiabatic B3 bookkeeping with this delay | 5.1 mm² |
| Cu needed for 150 K: dump only, from the detected T | 3.6 mm² |
| Cu needed for 150 K: dump only, from 20 K (absolute floor) | ≈ 2.5 mm² |

### Method for the propagation velocity
`nz_length.py` still can't read the `.pos` file; its ElementNodeData layout isn't what I expected. The velocity was estimated from the voltage instead, with the normal-zone length ℓ = ΔV·A / (I·ρ_eff(T)). ρ_eff is the parallel composite: Cu 71 %, Hastelloy 27 %, Ag 1.6 %.
- **Lower bound:** take T = T_max.
- **Upper bound:** take T = (T_cs + T_max)/2.
- Then v = ½ dℓ/dt over detection −50 ms to +250 ms.

The ΔV growth mixes zone growth with the rising ρ(T). The model's azimuthal element (about 2.8 cm) is larger than the defect. So the number is only good to about a factor of 2.

## Verdict
- A 30 % Ic delamination quenches a 2 kA, 3.2 mm² turn slowly. The zone sits in current sharing for about 0.4 s while the terminal voltage stays below 60 mV, which is buried in 50 mV noise.
- With a 0.15 V noise-robust threshold, detection comes about 0.47 s after the hot spot passes T_cs. By then the hot spot is at about 92 K.
- After that, even the 0.278 s dump drives it to **about 230 K**.
- So the B3 design (3.2 mm² Cu, detection in 0.1 s) does **not** meet 150 K for this defect, because detection is roughly 5× slower than B3 assumes.
- Options:
  - About 3.6 mm² Cu if detection stays at 0.15 V. This is indicative only; the 5.1 mm² uniform-adiabatic figure is an over-estimate because the slow phase isn't adiabatic.
  - Lower-noise or differential (co-wound / bucking) taps, so the threshold can drop to about 20 mV.
  - A shorter dump τ: a higher R_EE, limited by V_max.

## Validation benchmark: not achieved
I could not get usable numbers for a published REBCO propagation-velocity measurement at 20–30 K:
- **Best candidate:** van Nugteren et al., *Physics Procedia* 67, 945 (2015): SuperPower SCS4050 tape, 23–47 K, 6–14 T, quasi-adiabatic, 0.5–1.0 Ic. The paper is paywalled (403) and the conference PDF sits behind a bot check.
- **Lacroix et al., SuST 35 055009 (2022):** I extracted the text, but it covers THEVA architectures at 77 K, outside the 20–30 K window.
- **Bonura & Senatore (arXiv 1606.05073):** gives a formula, and the PDF fetch failed.

So no percentage error against measurement is reported. The only check done is a consistency check against Wilson's adiabatic formula, v = J/C·√(ρk/(T_t − T0)), with the same composite. FiQuS's voltage-derived estimate is 4–6× higher (0.24–0.42 vs 0.064 m/s). The gap mostly comes from the crude ℓ(V) inversion and the element being larger than the defect, so treat FiQuS's propagation velocity as **unvalidated**.

The literature reports that REBCO tape propagation velocity is a few cm/s and set mainly by current (Bonura & Senatore; the van Nugteren abstract). That agrees with the Wilson figure.

**Next step:** get the van Nugteren SCS4050 data (tape: 4 mm wide, 2×20 µm Cu, 50 µm Hastelloy). Then run a straight 1-tape FiQuS model or a 1D FD model at 25–40 K and 0.6–0.9 Ic.

## Limitations
- **The end turns are short-circuited.** The terminal contact layer (1e-9 Ω·m, 360°) short-circuits turn 1 and turn 6. The inductance is 12 times too low. `RESULTS_NI_lag.md` gives the test. Do not use the hot-spot values for design until the runs are done again.
- Defect start time is ignored by FiQuS, so the defect is active from t = 0.
- The defect is narrower than one element (2 cm vs about 2.8 cm).
- The FiQuS dump never fired, so the dump is post-hoc and adiabatic.
- The propagation velocity comes from inverting the voltage, not from the temperature field.
- Reduced model: 6 turns, one pancake.


Campaign storage: original inputs, solver outputs, partial/failed logs and published snapshots are retained byte-for-byte at `/Users/noahs/omega-data/smes/phaseC_quench/retained/`. Project snapshots and the location identity are in `../../data/catalog/phaseC_quench/`. Relocation does not change the scientific status above. See `../../data/README.md` for explicit data/output arguments.
