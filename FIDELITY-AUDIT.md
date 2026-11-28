# Real-world fidelity audit: the five gaps and what fixing them changed

Each item gives the gap, what was done about it and the result. **Bold** marks a change to an earlier conclusion.

## 1. Quench protection: coupled 18-coil circuit (`quench_circuit.py`, `out/quench_circuit.png`)

**The gap.** Quench protection had been checked on two stand-ins:
- phase C was one 6-turn pancake
- MuJoCo assumed coil 0 dumps alone while the other 17 keep their current

**What was done.**
- Built the full 18×18 mutual-inductance matrix (Neumann integral on ring filaments, calibrated to L = 5 H).
- Gave every section its own 1 Ω dump resistor and a growing normal zone in coil 0.
- Ran three cases: the nominal dump and two failure cases.
- Fed the per-coil currents into `mujoco_sim.py`.

**Coupling.** Neighbouring coils couple at k = 0.16 and opposite coils at k = 0.002.

| Scenario | Peak net force on cold mass | Cold-mass motion | Peak section voltage | Coil 0 hot spot (3.2 mm² Cu, adiabatic) |
|---|---|---|---|---|
| Old MuJoCo assumption | 0.48 MN | 16 mm | – | – |
| **Nominal dump, all 18 sections** | **≈ 1 N** | **0.5 mm** (mostly earthquake) | 2.0 kV | 145 K (MIITs 0.91 M) |
| Coil-0 dump switch fails low (0.1 R_d) | 0.13 MN | 4.4 mm (132 kN on struts) | 2.0 kV | **burnout** (MIITs 7.0 M) |
| Coil-0 backup varistor only (3 R_d) | 0.11 MN | – | **6.0 kV** | 75 K |

**Conclusions.**
- **The asymmetric-quench load was overstated about 4× in the worst case, and about 10⁵× in a normal dump.** The protection system dumps all 18 sections together, and the coupling keeps the currents balanced. The supports and lead flexibility (±20 mm) can be relaxed to about ±5 mm.
- **The new design-critical failure is a dump switch that fails to open in the quenching section.**
  - Coil 0 then keeps its current while the others discharge. Coupling pushes it to 2.33 kA, 16 % above operating current.
  - It burns out.
  - Each section therefore needs two independent dump paths, for example a switch plus a cold diode or varistor bypass.
  - The section insulation must withstand 6 kV if the varistor backup is the one that fires.
- **No quench-back.**
  - The dump drives eddy currents in the stainless case, which warm it by only 0.06 K.
  - REBCO at 20 K has tens of K of temperature margin, so the other coils stay superconducting and the 18 sections dump through their resistors as intended.
- **Combined with phase C, the hot spot is still over 150 K.** The adiabatic estimate here is 145 K, but phase C showed the local spot is already at 96 K when detection fires, which gives about 240 K. The fix stays the same: 4–5 mm² of Cu per turn, faster detection, or metal-insulated winding, which recovered from the same disturbance without quenching.

## 2. Winding-pack properties and screening currents

**The gap.** Code_Aster's ~40 MPa of tension across the tape face depends on one assumed number: how much more the pack shrinks across its layers than the steel case during cool-down (Δε = 1.1e-3). Screening currents were not modelled at all.

**Property band.** The model is linear elastic, so the cool-down stress scales directly with Δε. The Lorentz load alone gives 21 MPa, at the inner leg.

| Winding pack | Δε vs 316LN (293 → 20 K) | Tension normal to the tape face |
|---|---|---|
| Dry-wound / no-insulation, co-wound steel | 0 to 0.3e-3 | 21 MPa (Lorentz) to about 25 MPa; unbonded layers cannot carry tension and simply separate |
| Assumed (B2 run) | 1.1e-3 | 39 MPa |
| Epoxy-impregnated with polyimide | 1.5–3e-3 | **55–105 MPa, above the REBCO c-axis strength of 10–50 MPa** |

**Design decision.** Use a **dry-wound, non-impregnated, metal-insulated pack** for the power design. Three results point the same way:
- the delamination exposure drops to the Lorentz-only ~20 MPa
- phase C showed this winding recovers from the test disturbance without quenching
- the hot-spot issue in item 1 goes away

Cost: a charge/discharge time constant, which must be checked against the 0.5 Hz swing. That run is the next one to do in FiQuS.

**Screening currents.**
- Nothing new to add for loss or field: the AC loss is already the screening-current (Brandt) loss, and field-quality errors don't matter for storage.
- For stress, recent REBCO insert-coil studies report peak edge stress 2–3× the uniform hoop stress.
  - Applied to B2's maximum pack hoop stress of 75 MPa, that gives 150–225 MPa.
  - Hastelloy-substrate tape tolerates about 600 MPa, irreversible near 0.45 % strain, so there is a margin of about 2.7×.
- This is a literature bound, not a calculation. A T–A formulation FEM of one pancake would confirm it.

## 3. Conductor Ic(B, θ) and degradation

**The gap, corrected.** The audit was partly wrong here. `b1_tape_band.py` already handles field angle: Blatter scaling with an anisotropy factor ε fitted to the Robinson min/max-angle data, evaluated over the full 3D field map. `power_design.py` reuses that worst-point Ic. What was really missing is **degradation**.

**What was done.**
- Added `IC_DERATE` (band 0.75 / 0.88 / 0.95) for:
  - strain and bending in winding
  - tape-to-tape Ic scatter (vendors specify the minimum over the length)
  - joints and handling
- Result: 18 tapes per cable instead of about 16, and 123 km of tape.

## 4. Cryogenic budget (`power_design.py`)

**The gap.** A fixed 25 W heat load and a fixed 40 W/W cryocooler efficiency, whatever the current or size.

**What was done.**
- Current leads now scale with current: a 42 W/kA copper section to a 60 K intercept and a 0.6 W/kA HTS section to 20 K, for each lead.
- Cryocooler efficiency now rises with capacity (Strobridge-type curve), and capital cost scales as Q^0.7.
- Added N+1 redundancy (×1.25) and maintenance at 5 % of cryo capex per year.
- Added SMES balance of plant at 20 %.

**Result for 20 kA, 3 T, 40 filaments.**
- At 20 K: 341 W, made up of the static load, the HTS leads at 7 % and AC loss of 109 W.
- At 60 K, from the current leads: **1.68 kW**. This was the largest missing term.
- Cryo wall-plug power 59 kW; cryo capex $1.0 M.

## 5. Economics (`uncertainty.py`, N = 3000, seeds 1 and 7 agree)

**What was done.**
- New bands: tape Ic derate, lead W/kA, SMES balance of plant 12–35 %, supercap balance of plant 8–25 % (containers, HVAC, fire suppression).
- The supercap balance of plant applies to both its $/kW and its $/kWh.

| AI smoothing, 20 MW | Before audit | After audit |
|---|---|---|
| SMES 20-yr cost, P10 / P50 / P90 | 18.3 / 20.7 / 23.2 $M | **25.2 / 28.6 / 32.3 $M** |
| Supercap 20-yr cost, P10 / P50 / P90 | 15.8 / 20.8 / 29.4 $M | 17.5 / 23.2 / 33.3 $M |
| P(SMES cheapest) | ≈ 50 % | **18 %** (17 % with seed 7) |

**The answer now depends on the supercap depth exponent k**, which can't be calibrated without cell test data.

| Supercap depth exponent k | P(SMES cheapest) |
|---|---|
| 1.0–1.33 (cycle life only weakly depth-dependent) | 39–43 % |
| 1.33–1.67 | 14–15 % |
| 1.67–2.0 (shallow cycling strongly extends life) | 3 % |

**Pulsed power.** SMES costs $74–101 M against $23–35 M for supercaps, so supercaps still win every draw. The main sensitivity is power-conversion $/kW.

**Verdict changed.** AI smoothing went from a coin flip to **supercaps favoured about 4:1**.

SMES wins only if two conditions hold together:
1. Supercap cycle life barely improves at shallow depth (k ≲ 1.3).
2. Supercap system prices stay above about $15 k/kWh.

The two-week cell test proposed earlier is still the most valuable measurement. It now decides the question.

## Still open (next tier)

**Open items:**
- MuJoCo spring stiffnesses come from hand calculations, damping (ζ = 0.02) is assumed, and the struts start with no cool-down preload.
- The B2 stress model leaves out the shear panels.
- The radiation-shield model uses a single energy (100 MeV), with no particle spectrum and no secondary particles.
- Normal-zone propagation velocity (phase C) was not extracted.
- Charge/discharge lag of a metal-insulated pack at 0.5 Hz: the next FiQuS run.

---

# Round 2: higher fidelity in all six domains

## Domain 3: thermal network (`thermal_network.py`, `out/thermal_network.png`)

**What replaced the lumped heat load.** Each heat path is now computed from the cryostat geometry (150 m² vessel):
- MLI radiation
- G10 strut conduction (from NIST conductivity integrals)
- radiation from the shield to the cold mass
- current leads, split into the 60 K intercept and the 20 K end
- 36–90 cable joints at 1–6 nΩ
- AC loss

| | P10 / P50 / P90 |
|---|---|
| 20 K load | 173 / 214 / 260 W (nominal 182 W; the previous estimate was 341 W) |
| 60 K load | 1.88 / 2.00 / 2.15 kW (current leads 1.68 kW, MLI 150 W, struts 114 W) |
| Wall-plug power | 50 / 54 / 58 kW |

**Cryocooler trip.** If every cryocooler trips, the 30 t cold mass warms from 20 K to about 26 K (current sharing) in **about 3.7 h**. That leaves ample time for a controlled dump. **A single cryocooler failure needs no action** because of the N+1 spare.

`power_design.py` now takes its static loads from this network, scaled by cryostat area.

## Domain 4: real load spectrum and closed-loop control (`load_profile.py`, `out/load_profile.png`)

**The load.** A 20-minute, 1 kHz synthetic trace of a training cluster:
- an iteration period of about 1.2 s, alternating compute and communication phases
- stragglers
- a checkpoint every 5 min
- one 60 s job restart

**The controller.** The grid follows a 0.2 Hz low-pass of the load, with a state-of-charge correction and a **10 MW/s ramp limit**. The converter current loop has a 1 ms time constant.

**First version: found a failure, now fixed.** With a plain low-pass grid controller, the 60 s restart drained the SMES. The converter saturated, and the grid saw steps of up to 8 GW/s. The ramp-limited controller has **zero saturation**.

| | Raw load | Grid after SMES |
|---|---|---|
| Ripple above 0.1 Hz (MW rms) | 6.0 | 2.1 |
| Max ramp (MW/s) | 1015 | **10.0** |

**What changed:**
- **Store size.** Only **20 MJ of the 40 MJ usable store is used**, and the current stays between 0.60 and 0.86 I0. Storage sized for the 0.5 Hz sine was 2× too big. AI smoothing now needs 1 s of full power, not 2 s.
- **SMES cycling.** The real trace gives **1.2 % of the sine's AC loss** and **34 k fatigue-equivalent full swings per year, not 5 M**. Most cycles are small iteration-level wiggles.
- **Supercap life.** On the same trace it is 0.8× to 2.5× what the sine predicted, depending on the depth exponent k.

## Domain 5: reliability and learning curves (`reliability.py`, `uncertainty.py`)

**Downtime** (N+1 cryocoolers and converter modules, false trips, real quenches with local warm-up):

| | Downtime, P10 / P50 / P90 (h/yr) |
|---|---|
| SMES | 10 / 21 / 43 |
| Supercap | 8 / 17 / 33 |

Downtime is priced at $5–50 k/h, the cost of throttling a 20 MW GPU cluster.

**Learning curves:**
- REBCO tape: 12–25 % cheaper per doubling of cumulative output, with output doubling every 1.5–4 yr
- supercaps: 5–15 % cheaper per doubling, every 3–6 yr

| AI smoothing, 20-yr cost ($M) | SMES, P10 / P50 / P90 | Supercap, P10 / P50 / P90 | P(SMES cheapest) |
|---|---|---|---|
| Round 1 (sine, 2 s) | 25.2 / 28.6 / 32.3 | 17.5 / 23.2 / 33.3 | 18 % |
| Real trace, 1 s store | 19.3 / 22.3 / 25.2 | 9.6 / 12.3 / 17.8 | 3 % |
| + downtime, built 2026 | 27.2 / 33.9 / 43.1 | 16.2 / 21.8 / 30.6 | **0.3 %** (seeds 1 and 7 agree) |
| Built 2030 | 25.7 / 32.4 / 41.5 | 15.8 / 21.5 / 30.6 | 0.9 % |
| Built 2035 | 24.4 / 30.9 / 39.9 | 15.3 / 20.9 / 29.5 | 1.2 % |

**Verdict: supercaps (and flywheels, at about $25 M) beat SMES for AI smoothing on every axis we can now model.**

The real load spectrum hurts SMES twice:
- The real trace halves the required storage. Supercaps scale down with energy, but SMES keeps its fixed costs: current leads, cryogenics and the power converter.
- The real trace is far gentler than the sine. That is what extended supercap life, the main weakness the earlier analysis relied on.

Tape learning curves narrow the gap only slowly: P(SMES cheapest) reaches about 1 % by 2035. **The supercap cell test no longer decides the question.** Even with k = 1.0–1.33, SMES wins only 1–4 % of draws.

## Domain 6: validation (so far)

- **V11: magpylib peak field against `sizing.py` for the power design. This check caught a real error.**
  - `sizing.py` reuses the peak factor of 1.25 calibrated on the 8 T energy design. At 1.27 MA per coil, the pack's own field dominates, and a compact pack reaches 7–8 T.
  - **A true 3 T design needs a flat pack of about 20 × 400 mm** (J ≈ 158 A/mm²). That pack fits the 0.66 m inner-leg chord.
  - The tape count and the AC loss stay valid for that geometry. The case and structure volume grows (not yet re-costed).
- **V12: MuJoCo stiffness against Code_Aster.** MuJoCo's K_RADIAL assumes 0.5 mm of displacement under the centering load. Code_Aster B2 gives 0.46 mm for the Lorentz load alone, which agrees within 8 %.
- **V13: FiQuS metal-insulated charge lag at 0.5 Hz** (`sim/phaseC_quench/RESULTS_NI_lag.md`).
  - Reduced pancake: 13.6° lag and 0.84 J per cycle at ρ_ct = 1e-3 Ω·m. FiQuS's own pancake inductance is about 12× below analytic (a small air domain), so the true lag is larger.
  - Scaled to the full power coil (τ 17–168 s, so ωτ ≫ 1): contact loss is 6–63 kW at 5 M cycles per year, against a 109 W AC loss. **A metal-insulated winding is ruled out for the power design. It must be insulated.** This reverses the earlier "dry-wound, metal-insulated" design action.
- **V14: FiQuS defect-started quench** (Jc at 30 % over 2 cm, insulated, 3.2 mm² Cu; `RESULTS_defect.md`).
  - Detection takes **473 ms**, not the 88–100 ms assumed (slow current-sharing phase under 60 mV, with 50 mV noise). The hot spot reaches **229 K, over the 150 K limit.**
  - Fix: about 3.6 mm² Cu per turn, lower-noise co-wound voltage taps, or a faster dump.
  - FiQuS propagation velocity is 0.24–0.42 m/s, 4–6× the adiabatic Wilson estimate.
- **Not achieved: no published benchmark at 20–30 K.** The usable data (van Nugteren 2015) is paywalled, so FiQuS's propagation velocity remains unvalidated against measurement.
- **V15: Code_Aster B3, power design on the flat 20 × 400 mm pack** (`sim/phaseB3_power/RESULTS.md`).
  - Only the frictionless run converged (μ = 0.25 failed), so slip values are an upper bound.
  - Field: B_peak 3.25 T; B⊥ peaks at 2.81 T at the axial pack edge. The tape current capacity must be re-derived at that B⊥ (open).
  - Stress at full current: case 293 MPa away from the singular nose corner (410 MPa at it). Displacement swing is 8.8 mm per cycle.
  - **Fatigue: the base metal passes (SF 2.2 at 1e8 cycles), but welds fail at 1e8 cycles (SF 0.26–0.33) and are marginal at 6.8e5 (0.71–0.90).** Welds need a stress range of 37–47 MPa or less, so they must go in low-range regions, or the nose transition must be redesigned. The 316LN S-N data is assumed, not sourced.
  - Slip is 50–106 µm per cycle (gross slip). Fretting of REBCO at 1e8 cycles is an open risk with no published threshold.
  - The turn interface opens by up to 94 µm under load (lift-off, no delamination). Pre-load is needed.
- **V16: Ic re-derived at the real B⊥.** `power_design.py` scaled B⊥ as 0.63 × B_peak, which is the compact 8 T pack's ratio, giving 1.88 T at 3 T. The flat pack's actual B⊥ is 2.81 T.
  - Ic per tape drops from 1,670 A to 1,386 A (−17 %), so tapes per turn rise from 18 to 21.
  - The hysteresis field amplitude rises 1.5×, which takes the cold AC loss from 0.11 to 0.39 kW.
  - Thermal network: the 20 K load P50 goes from 214 to 522 W, wall-plug from 54 to 75 kW, and cryocooler-trip ride-through falls from 3.7 h to 1.45 h.
  - `power_design.py` now uses `bperp_ratio()` (2.81/3 for B_peak ≤ 4 T), and `load_profile.py` uses it too.
- **V17: structure re-costed from the B3 geometry.** The 20 mm case around the 20 × 400 mm pack, doubled for nose and bucking cylinder, is about 31 t of 316LN. The virial-minimum × 3 rule priced only 4.2 t (7× too low). The flat-pack design now costs from the larger of the two.
  - **Combined effect (V16 + V17):** power-design TCO goes from $27.4M to $32.9M. That makes the 3 T design no longer the cheapest point: the 8 T compact variant is $31.1M (still on the compact-pack ratio, which is valid there).
  - AI smoothing, P50 TCO: SMES $37.2M (was $33.9M), supercap $21.4M, flywheel $24.8M. **P(SMES cheapest): 0.05 % (2026), 0.05 % (2030), 0.25 % (2035)**, down from 0.3 / 0.9 / 1.2 %.
- **V18: weld fatigue data — sourced, but not at our cycle count.**
  - Published 4.2 K data for 316LN-class welds stops at 3 × 10⁴ cycles, the ITER TF design life. JJ1 base metal is 1,032 MPa and the welded joint 848 MPa there (ratio 0.82). The design curve with safety factors is 516 / 424 MPa. The ITER authors also recommend putting welds in low-cyclic-stress regions.
  - Modified 316LN conduit welds have 4 K S-N tests (Toplosky et al., NHMFL), but none reaches 10⁸ cycles.
  - **No cryogenic weld data exists at 10⁶–10⁸ cycles.** The room-temperature IIW FAT71/90 classes used in B3 remain the best sourced basis. They are conservative, since fatigue strength rises at 4–20 K. The weld failure at 1e8 cycles (SF 0.26–0.33) stands. A 20 K weld S-N test campaign to 10⁸ cycles is a required programme item, not something simulation can close.

## Integrated model and whole-design optimisation (2026-11-27)

`integrated/` couples every domain model into one `evaluate(x, app)`: magpylib field surrogate (Richardson NF 18/36), Kim Ic at B_perp, Brandt + coupling AC loss, thermal/cryo, case stress fitted to Code_Aster B2/B3 (C 0.0904, beta 1.589), IIW weld fatigue, adiabatic Cu hot spot, dump voltage, cost/TCO, mass, volume.

**Cross-check (`check.py`): 16/16 within tolerance** of the point designs. Two references were corrected rather than the model:
- Power Q20: thermal_network's 388 W AC term is sine-duty Brandt at B_peak; only static 20 K terms are comparable (70.9 vs 73.1 W).
- Energy B_peak: calibration.json (1.249 x B_nom, 4 filaments/side) under-resolves the pack edge. Direct NF 18/36 gives 1.338 x B_nom = 8.57 T. **The energy design actually peaks ~8.6 T, not 8.0 T.**

**Optimisation (`optimize.py`, differential evolution, 11 variables, penalty constraints), all feasible:**

| app | detect | objective | E MJ | a m | B_peak T | mass t | vol m3 |
|---|---|---|---|---|---|---|---|
| ai_smoothing | cowound | TCO $27.0M (point design 31.8) | 53.4 | 0.56 | 5.8 | 65 | 34 |
| navy_pulse | cowound | 8.9 t + vol | 13.4 | 0.23 | 10.3 | 8.9 | 4.7 |
| energy_10MJ | cowound | TCO $5.7M | 10.0 | 0.34 | 5.1 | 9.1 | 7.9 |

Plain (no co-wound fibre) detection costs 0.5–3 %, so it is not a design driver at these sizes.

Findings:
- AI smoothing: going compact and higher field (5.8 T, a 0.56 m) cuts TCO ~15 % vs the 3.3 T flat-pack point design.
- Navy / mass-driven uses (incl. orbital data centres): optimum is ~1.1 kJ/kg system. Supercapacitor packs are ~7–10 kJ/kg, so 10 MJ is ~1–1.5 t vs 8.9 t. **SMES loses on mass by ~6x**; its case would have to rest on cycle life, power density or radiation tolerance, not mass.
- Caveat: navy optimum (10.3 T, k 3.97) sits at the edge of the stress fit (two anchors at 3–8 T) and the k grid; needs a Code_Aster run before it is trusted.

### Orbital data centre case (`orbital_dc`)
40 MJ usable / 20 MW AI-training smoothing, mass-priced, sunshielded. The space constants are ASSUMED (`model.py`): static heat x0.25, no vacuum vessel, 25 kg/W flight cryocooler, 15 kg/kW solar + radiator.
Optimum (plain detection): **~45 t**, a 0.37 m, B_peak 9.8 T, 54 MJ total. Structure is 31 t (69 %), and **weld fatigue binds** (SF 1.02). k=4 sits at the edge of the surrogate grid.
That is ~0.9 kJ/kg vs ~7–10 kJ/kg for supercapacitor packs, so ~5–8x heavier. As in the navy case, the lever is the fatigue-limited welded structure, not the superconductor.
