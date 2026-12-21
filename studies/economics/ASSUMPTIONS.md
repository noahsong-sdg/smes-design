# Assumptions register

This is every choice or guess that moves the SMES vs supercap answer. Each one is labeled:
- **Sourced:** taken from a cited datasheet, paper or market report.
- **Judgement:** a reasoned estimate with no direct source.
- **Guess:** no good basis; treat it as a placeholder.

The "Range tested" column says where the sensitivity is run. Code locations are given so you can change a value. Results are in [RESULTS.md](RESULTS.md).

## Finance

| Choice | Value | Range tested | Basis | Where |
|---|---|---|---|---|
| Real discount rate | 5 % | 3, 7, 10 % | Judgement: data-center real cost of capital is about 4–6 % | `model.py` `DISC`, env `SMES_DISC` |
| Horizon | 20 yr | 30, 40 yr | Judgement: a typical data-center life | `SMES_YEARS` |
| Contingency × balance of plant | 1.30 × 1.20 = 1.56 | 1.2–1.9 | Judgement, applied to both technologies | `model.py` `CONTINGENCY`, `BOP` |
| O&M | 2 %/yr of capex (cryo excluded) | – | Judgement | `common.py` `rollup` |
| Electricity | $0.10/kWh | $0.05–0.15 | Sourced: US industrial average | `ai_smoothing.py` `ELEC` |
| Salvage value | Straight-line value left at the horizon, for both technologies | on/off (`SMES_SALVAGE`) | Judgement | `model.py` `salvage` |
| Magnet, structure and cryostat life | 40 yr | – | Judgement: no storage magnet has run that long | `model.py` `MAGNET_LIFE` |
| Converter life | 15 yr, both technologies | – | Judgement: typical power-electronics life | `model.py` `PCS_LIFE` |

## Load (duty)

| Choice | Value | Range tested | Basis | Where |
|---|---|---|---|---|
| Site size | 20 MW of GPUs | – | Judgement | `ai_smoothing.py` |
| Synthetic training trace | compute/stall pattern | iteration loads at 1–30 s; 42 measured traces | Judgement, checked against the Elsayed et al. 2026 traces | `ai_smoothing.py`, `favorable.py`, `traces.py` |
| Grid controller corner | 0.2 Hz | 0.02–0.2 Hz | Judgement: a guess at what utilities will ask for | `FC_HZ` |
| Grid ramp limit | 10 MW/s | – | Guess | `RAMP_W_S` |
| Rack capacitors | 65 J per GPU, 50 % usable | on/off | Sourced: the 65 J is NVIDIA's GB300 figure. The 50 % is a guess. Modelled as free, with no power limit and no wear (workstreams/rackcaps.md) | `RACK_J_PER_GPU`, `RACK_USABLE` |
| Facility IT power per GPU | 1.8 kW | – | Judgement | `GPU_KW_ALLIN` |
| Energy and power design margins | 1.5× and 1.12×, both technologies | 1.2–2.0, 1.05–1.25 | Judgement | `ME`, `MP` |
| How node traces add up | lockstep (all nodes in phase) | jitter (32 groups offset by about 50 ms), independent phases | Judgement: synchronous training keeps nodes close to lockstep. Independent phases are a lower bound | `SMES_TRACE_SCALE` |

## SMES magnet

| Choice | Value | Range tested | Basis | Where |
|---|---|---|---|---|
| Conductor | REBCO at 20 K | NbTi at 4 K | Judgement: Spinor uses REBCO | env `SMES_COND` |
| REBCO tape price | $18/m for 4 mm | $6–30/m | Sourced: market reports and the Faraday Factory learning rate. No quotes ([REBCO-PRICE.md](REBCO-PRICE.md)) | env `SMES_TAPE` |
| Tape current capacity | top-grade tape, derated × 0.88 | – | Sourced for the curve. The derate is judgement; average tape is about ±30 % | `model.py` `IC_DERATE` |
| Operating fraction of critical current | 0.70 | 0.5–0.8 | Judgement | `archs.py` `LOAD_FRAC` |
| Winding labour | 35 % of tape cost | 20–150 % | Judgement | `WIND_FAB` |
| Magnet factor | 1× bottom-up (sweep 0–5×) | 0–15× | Sourced: fit to 34 built magnets (Green-style fit). Applies to winding, copper, structure and cryostat. **Since this audit it no longer applies to bought tape.** For this design's stored energy the fit gives a median built magnet of about **13×** the bottom-up cost for REBCO (2× for the best 5 %) and about **31×** for NbTi (`series.py`) |  `global_sensitivity.py` `one` |
| Structure | 316LN steel, $15/kg co-wound strip | $8–40/kg | Judgement | `steel_usd_kg` |
| Transverse stress limit | 120 MPa | 80–150 | Judgement: REBCO delaminates at about 40 MPa in tension, but this limit is compressive | `SIGMA_Z_ALLOW` |
| Cryostat | $6000/m² | $3000–15000 | Judgement | `CRYOSTAT_USD_PER_M2` |
| Cryocooler | $3000 per W at 25 K, N+1 (×1.25) | $1500–6000 | Judgement: scaled from AL600-class cooler prices | `CRYO_USD_PER_W_25` |
| Cryo maintenance | 5 %/yr of cryo capex | – | Judgement | `CRYO_MAINT` |
| Heat leak, current leads | model values | 0.5–2×, 0.8–1.5× | Sourced: engineering correlations | `static_heat`, `lead_heat` |
| Quench detection, REBCO | **0.5 s** (added in this audit; was 0.1 s) | 0.1 vs 0.5 s in the ablation | Judgement: normal zones in REBCO spread at about cm/s, so detection takes 0.2–2 s unless the coil has fiber or co-wound sensing | env `SMES_TDET_REBCO` |
| Hot-spot limit | 150 K | – | Judgement: standard practice | `T_HOT_MAX` |
| Dump voltage cap | **10 kV** (was 5 kV) | 5 vs 10 kV in the ablation | Judgement: medium-voltage switchgear; the earlier 5 kV cap was binding | env `SMES_VMAX_KV` |
| Fringe-field fence | 0.5 mT within 150 m | – | Judgement | `FENCE_MAX_M` |

## Converters

| Choice | Value | Range tested | Basis | Where |
|---|---|---|---|---|
| Grid inverter | $175/kW (0.7 × $250) | $150–400/kW total; cheap converters for both (`converter_fair.py`) | Judgement: utility-scale inverter prices. **Converters are $11–12M of each $17–19M total, the largest cost for both technologies** | `PCS_USD_PER_KW`, `PCS_GRID_FRAC` |
| Storage-side stage | $75/kVA of the device's own rating | – | Judgement, the same for both technologies | `model.py` `pcs_usd` |
| SMES chopper | 6.5 kV switches at 3.5 V drop, plus 1 %/pass switching loss | 3.3–3.8 V | Sourced: device datasheets (audit 2) | `DEV_V_DC`, `DEV_DROP` |
| Supercap DC-DC and inverter losses | 1 % and 1.5 % per pass | 0.5–2 %, 1–2.5 % | Judgement | `DCDC_LOSS`, `INV_LOSS` |
| Controls | $250k plus $20k per section | $150k–1M | Guess | `CONTROLS_USD` |

## Supercapacitor

| Choice | Value | Range tested | Basis | Where |
|---|---|---|---|---|
| Module | Skeleton-class 51 V, 188 F, 3.4 mΩ | ESR 0.7–1.4× | Sourced: datasheet | `ai_smoothing.py` `SC` |
| Price | $12k/kWh installed module | $6–25k/kWh | Judgement from public quotes. No quote for this project | `sc_usd_kwh` |
| Calendar life | 10 yr at rated voltage and temperature, doubling every −3 V | 7–15 yr | Sourced: datasheet curves | `L_cal`, `p_cal` |
| Cycle life | 10⁶ full cycles | 5×10⁵–2×10⁶ | Sourced: datasheet | `N_full` |
| **Depth exponent k** | **1.5** | 1, 2, voltage-only | **Guess, and probably the wrong form.** Any throughput-driven wear gives k ≈ 1 at 0.5–5 % depth; the real unknown is the throughput share **w** of datasheet cycle wear (0–1, unmeasured). Mechanism model in `ws_wear.py`; see workstreams/wear.md | `SC_HYP` |
| Fire protection | 3 % of bank | – | Judgement | `SC_FIRE_FRAC` |
| Battery management | inside module balance of plant (1.15) | – | Judgement | `supercap(bop=)` |
| Thermal management | $1000 per kW of heat | – | Judgement | `supercap` |

## What these assumptions leave out

- **SMES reliability, availability and insurance.** Neither technology carries a failure-rate cost.
- **Siting and permitting for a strong-field magnet**, beyond the 0.5 mT fence and the land it takes.
- **Ride-through and grid-code revenue.** Both technologies are sized to smooth the load only.
- **Flywheel price:** $1,200/kW central including the machine drive, sweep $600–2,400 (PNNL/DOE 2019; low end excludes install, high end is Beacon's installed 20 MW plant). Sourced range, judgement central. `alternatives.py`
- **Flywheel module:** 333 kW, 1.5 kWh usable (the PNNL low-end unit). Sourced.
- **Flywheel rotor fatigue:** 125,000 full cycles design life (Beacon Gen4, sourced); S-N exponent in energy 3/6/10 (guess). Calendar life 20 yr (judgement).
- **Flywheel standby loss:** 1 % of rating, sweep 0.5–3 % (judgement).
- **Shared site battery:** 20 MW / 40 MWh already owned; only extra wear and losses are charged (judgement, lower bound). Shallow-cycle wear ratio r = 0.05–1 per full-equivalent cycle (unmeasured; Naumann 2020 finds shallow mid-SoC cycles harsh, so r ≥ 1 is possible; workstreams/wear.md).
- **Value of protecting against voltage sags:** assumed equal for SMES and supercaps, so it cancels. `ridethrough.py` costs the reserve each would hold.
- **Damping grid oscillations (e.g. a 0.5 Hz mode):** only as a 0.3–0.7 Hz notch rule (workstreams/gridrules.md); closed-loop damping is not simulated.
- **Voltage-dependent costs** (insulation, series converter devices, HV feedthroughs) are not in the main model; workstreams/voltage.md shows they make raising V_MAX above 10 kV cost $1–1.8M, so keep the cap.
- **Quench dump resistor and DC breaker** are missing from the main SMES parts list (about $0.25M; workstreams/costs.md).
- **Cheaper ways to smooth power without storage:** a dummy-load power floor is costed in `floors.py` ($43M, far worse). Staggered or rescheduled jobs, which cost compute instead, are not.
- **Learning curves** in the main runs. They appear only in `series.py`, which hasn't been rerun for REBCO.
