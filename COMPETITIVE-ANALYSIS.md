# SMES against the alternatives: where it is actually useful

Twenty-year cost of ownership (TCO) = capex + replacements + losses, standby and O&M, electricity at $0.10/kWh, undiscounted.

| Application | Model | SMES ($M) | Best alternative ($M) | Verdict |
|---|---|---|---|---|
| AI training load smoothing (20 MW, real trace) | `integrated/economics/ai_smoothing.py` | 21.7 (16.1–23.7) | Supercap 15.5 (13.9–22.2); on the rack DC bus ~9.6 | Supercaps win; SMES only at bracket corners |
| Pulsed power (100 MW, 1 s, 200 k pulses/yr) | `uncertainty.py` (Monte Carlo, N = 3000) | P10/50/90 94 / 109 / 126 | Supercap 30 / 38 / 48 | Supercaps win every draw |
| Fab voltage-sag ride-through (5 MW, 1 s, 30/yr) | `compare.py` | 6.9 | Supercap 1.1 | Supercaps ~6× cheaper; flywheel UPS is the incumbent |
| Grid fast frequency response (20 MW, 10 s) | `compare.py` | 50 | Supercap 5.3 | Batteries and supercaps own this market |
| Lunar ISRU microgrid (mass-priced) | `lunar.py` | — | Composite flywheel | Flywheel lighter almost everywhere |

**Summary.** On present prices SMES is not the cheapest option in any application we modelled. Its costs are mostly fixed (power converter, cryogenics, welded steel), so it loses where events are rare. Where cycling is relentless (AI smoothing), modern supercaps sized for their real life still win. The interesting remaining directions are dual-use magnets (a shield or other coil that stores energy as a side effect) and MW-class pulsed duty where volume or no-wear matters more than dollars.

## AI training load smoothing

Engine: `integrated/economics/ai_smoothing.py` → `ai_smoothing.json`. Readable write-up with charts: `integrated/economics/smes_economics.html` (built by `build_page.py`).

**Duty.** Synthetic 20 min, 1 kHz training trace (`load_profile.py` generator): ~1.2 s iterations, stragglers, 5-min checkpoints, one 60 s restart. Controller: 0.2 Hz low-pass, 10 MW/s grid ramp limit, state-of-charge feedback (gain scaled with the corner). This central controller does not meet the proposed ERCOT limit; see "Grid limit and controller" below. After GB300 rack storage (65 J/GPU, half usable, assumed), the facility store must swing 19.7 MJ and deliver 16.9 MW peak.

**Every option on that one duty, same multipliers** (hardware × 1.56, 2 %/yr O&M):

| Option | 20-yr TCO ($M) | Notes |
|---|---|---|
| SMES, re-optimised (integrated model, DE) | **21.7** | 6.2 T, 8.9 kA, 54 filaments, 84 km tape, 2.2 W AC loss; tape $24/m, τ 3 ms |
| Supercap at the substation | **15.5** | $12k/kWh, aging exponent k = 1.5; 106 kWh rated (8.3× oversize), 20 yr life |
| Supercap on the 800 V DC rack bus | ~9.6 | estimate: no 20 MW AC converter (DC-DC at an assumed $50/kW) |
| LFP bought only for smoothing | 48.2 (k = 1) to 24.5 (k = 1.25) | sized by power; micro-cycle wear decides |
| LFP the site already owns (2 h BESS) | 29.0 / 9.4 / 4.5 at k = 1 / 1.13 / 1.25 | added wear and losses only |

**What decides it**, in order:
1. **Tape price.** SMES ≈ $14.8M + $0.28M per $/m. Matching the central supercap needs ~$2/m; forecasts are $13/m (2030) and $8.7/m (2035). Free tape still leaves SMES above the cheapest supercap cases, because the converter, steel and cryogenics alone exceed a supercap bank.
2. **Supercap price.** $13.9–22.2M across $7–25k/kWh and four aging laws. A real multi-MW quote (Siemens Energy / Skeleton, Eaton, integrators) is the most useful missing number.
3. **Supercap shallow-cycle aging (k).** Only $14.8–17.0M at $12k/kWh, because calendar aging is 40–70 % of the damage on this trace. The voltage/heat part is simulated; the shallow-cycle exponent needs a ~2-month cell test (2 Hz, 1–15 % depth, 0.8 V_R).
4. **LFP micro-cycle wear.** Decides whether an existing site battery (the xAI Megapack pattern) does the job almost free.

**Downtime** (`reliability.py`, priced per fallback mode): SMES is down ~20 h/yr vs ~17 h/yr for supercaps (quench recovery, false trips). If the GPUs fall back to firmware power smoothing (~$600/h of wasted power) the difference is $0.04M over 20 yr; if the cluster must curtail instead ($5–50k/h), it adds ~$1.4M against SMES at $20k/h. Valuing uptime widens the gap.

**Grid limit and controller** (`integrated/economics/sensitivity.py` → `sensitivity.json`). ERCOT's proposed large-computational-load rule (LLWG, 19 Jun 2026, not adopted) is ≤ 10 MW peak-to-peak over any rolling 5 s window, with the signal filtered to keep 0.1–55 Hz. The rule is in absolute MW. The central controller fails it on the 20 MW cluster (14.8 MW in band; straggler stalls dominate) and would comply only up to ~15 MW peak. The cutoff is a first-order cost driver:

| Corner (10 MW/s ramp) | Store energy | Grid p-p | SMES $M | Supercap $M |
|---|---|---|---|---|
| 0.2 Hz (central) | 20 MJ | 14.8 MW ✗ | 21.7 | 15.5 |
| 0.1 Hz | 26 MJ | 10.9 MW ✗ | 23.5 | 15.4 |
| 0.05 Hz (cheapest compliant) | 51 MJ | 7.7 MW ✓ | 30.1 | 16.1 |
| 0.02 Hz | 116 MJ | 3.8 MW ✓ | 41.4 | 16.7 |

Compliance widens the SMES gap from $6.3M to $14.0M, because SMES pays for energy and the supercap is sized mostly by power. Tightening the ramp limit to 2 MW/s also complies but needs 127 MJ (SMES $48.6M, supercap $20.8M). A GPU power floor alone complies at 20 MW (70 % floor → 8.7 MW) but wastes ~$69M of power. SMES is not cheapest in any of the 28 controller cases.

**Workload ensemble.** No measured trace is available. Choukse et al. (arXiv 2508.14318) report FFT energy at 0.2–3 Hz and drops from about once a second to once every tens of seconds; our central trace iterates every 1.2 s. We generated 32 Latin-hypercube traces (period 0.6–30 s, idle 0.2–0.5, 1–4 desynchronised jobs, stragglers, checkpoints, restarts, slew) and sized every technology with the central controller and with the corner scaled to the period. SMES is cheapest on none of the 64 cases. Median SMES / supercap: $21.1M / $12.6M with the central controller; $26.4M / $14.1M with the scaled corner. Slower workloads hurt SMES most.

**Weld margin.** The optimiser leaves the welds at SF 1.04. Requiring SF 1.5 / 2 / 3 costs +$1.0M / +$2.3M / +$4.3M, so the headline SMES number is optimistic by ~$1–2M. A fixed-design τ sweep (central magnet frozen) gives $21.70–22.21M, the same as re-optimising: τ is genuinely unimportant here.

Not decisive: coupling time constant (τ 0.3 ms–1 s moves SMES < 3 %), power floors (burning power never pays: a 50 % floor wastes 1.6 MW, $34M over 20 yr), and higher field (worse; see below).

Across 320 bracket corners (τ × tape × aging law × supercap price) SMES is cheapest in 52, almost all needing $5/m tape or a supercap that is both expensive and wears on every cycle. These are equally weighted corners, not probabilities. SMES never beats the rack-bus supercap.

**High field makes it worse** (`integrated/economics/ac_scaling.py`). For fixed energy, ampere-metres ∝ E^(2/3) B^(−1/3); large-swing hysteresis per cycle ∝ B^(2/3), small-swing ∝ B^(11/3)/I_c³. On the real trace small cycles cross into full penetration at high field, so plain-tape cold loss rises 413× from 3 T to 25 T under the central assumptions (23 kW at 20 K, ~1.7 MW wall-plug). Over the factorial of field-orientation, swing, operating-point, aspect and high-field I_c assumptions the ratio spans 117–1,745×, driven by the swing and perpendicular-field fractions: "> 100×" is robust, the exact factor is not. No-insulation pancakes fail on deliverability, not efficiency. A coil storing 25 MJ can deliver the trace's 19 MW peak only if τ_c < 0.65 s (maximum deliverable power E/2τ_c). FiQuS gave 17–168 s for a full coil, which would need 26–258× more stored energy. Below τ_c ≈ 0.1 s contact loss is ≤ 3.5 %. An earlier "~73 % lost" figure came from a drained coil and counted undelivered power as loss; it was wrong. Lever L04 killed high field for this duty.

**Competing magnet architectures** (`integrated/architectures/`, predictions pre-registered in its README, results in `RESULTS.md`). We competed 12 architecture/conductor combinations on both duties with their own physics models and the same accounting and optimiser budget:
- solenoids, unshielded and actively shielded;
- factory-built modules;
- iron-bounded air gaps, with cold or warm coils;
- a force-balanced coil;
- REBCO at 20 and 65 K, MgB2 at 10 and 20 K, and NbTi at 4.2 K.

**Results:**
- On bottom-up costs, a compact ~6 T NbTi solenoid at 4.2 K wins: $14.3M central and $15.5M compliant. That is below the substation supercap ($15.5M / $16.1M) and beat my prediction ($16–18.5M).
- Its magnet plus cryostat costs only ~$0.6M installed, so the total sits on the converter floor. Break-even needs ≤ ~$1.5M for a 39 MJ magnet.
- The Green & St. Lorant cost scaling for superconducting solenoids, escalated to today, says $3.9–12.5M. That puts the total at $18.9–31M, a loss.
- The same check says the calibrated toroid's own magnet is ~2× under-costed, so SMES has been flattered throughout.
- Iron gaps ($31M, 2,600 t of iron), modules (worse for every N), force-balanced coils ($25M) and REBCO at 65 K ($83M) lose on any costing.
- The DC-bus supercap (~$9.6M) is out of reach whatever the magnet costs.

**What would change this:** a firm quote for a ~40 MJ NbTi magnet plus cryostat at ≤ $1.5M. That is a vendor question, not a simulation one.

A first competition run (6×6 filament grid) was void. The optimiser exploited the coarse grid, and every winner failed on re-check.

## Pulsed power

SMES costs more than twice a supercap bank in every draw. The largest sensitivities are converter $/kW, SMES balance of plant, downtime and tape price; none of them closes the gap. SMES stays relevant only where floor space or no-wear matters more than dollars, for example accelerator or fusion sites that already run a cryoplant (CERN is studying HTS SMES demonstrators).

## Fab ride-through and grid services

SMES loses wherever events are rare: a fab seeing 30 sags a year should buy supercaps or a flywheel UPS. This is why the AMSC D-SMES units (Wisconsin, TVA, 2000–01) and Chubu's voltage-dip SMES never scaled. Bulk grid SMES has been uneconomic since the 1980s studies, and nothing here changes that. (Avoided outage value is not counted: a fab sag costs ~$0.5–2M per event, which pays for any of these options.)

Price basis for `compare.py`:

| | Power $/kW | Storage $/kWh | Cycle life | Standby loss | Response |
|---|---|---|---|---|---|
| Li-ion LFP | 200 | 250 | 6 k | ~0 | ~100 ms |
| Li-ion LTO | 200 | 700 | 20 k | ~0 | ~50 ms |
| Supercapacitor | 150 | 10,000 | 1 M | 1 %/h | ~ms |
| Flywheel | 300 | 6,000 | 2 M | 3 %/h | ~10 ms |

## Lunar case (`lunar.py` → `out/lunar.json`, `out/lunar_map.png`)

**Setup.**
- A polar ISRU microgrid with 20 load-levelling cycles per day for 10 years, sized from 10 kW to 1 MW and from 1 s to 6 h.
- **Score:** delivered mass, at about $1 M/kg landed.
- **SMES:** REBCO at 45 K in a permanently shadowed region (PSR) at a 3 T peak field, with no vacuum vessel (MLI and a sun shade, one 30 kg cryocooler for margin) and a carbon-composite structure (500 MPa, virial bound ×2).
- **Everything else** must be heated in the PSR; heater power is charged as fission-plant mass at 150 kg/kWe.

| Regime | Lightest | SMES compared with the lightest |
|---|---|---|
| ≤ 300 kW, ~1 s | Supercapacitor | SMES 1.2–6× heavier |
| 1 MW, 1 s | **SMES** (752 kg) | supercap 758 kg (a tie) |
| 10 s – 1 h, any power | Composite flywheel | SMES 1.1–3× heavier |
| ≥ 6 h (lunar-night scale) | Regenerative fuel cell | SMES 1.4–2× heavier |

**Why.** Flywheels and SMES share the virial mass bound E/M ≲ σ/ρ. The flywheel's rotor *is* its structure; the SMES carries structure plus ~100 km of conductor and MLI. The Moon removes the vacuum vessel and most cryogenics, but not that bound. (The lunar SMES thesis, DTIC AD1213225, ranked SMES first by comparing mainly on cycle life against batteries and fuel cells, not against flywheels on mass. Our model agrees that Li-ion loses badly here.)

**Where lunar SMES could still win (not modelled):** MW-class pulses of a second or less (mass drivers, radar or laser pulses); dual use with a coil already present (a habitat radiation shield, a superconducting motor or cable); and no moving parts on a 10-year unattended mission in dust.

## SMES as a radiation shield (`shield.py`, `out/shield.png`)

Protons (50 MeV–2 GeV) traced through the 3D field of the 10 MJ toroid; protected volume is the central hole (r < 0.35 m).

| Proton energy | Reaching the volume, all directions | Equatorial (through the windings) | Polar (through the open hole) |
|---|---|---|---|
| 50–100 MeV (solar particle events) | 60–63 % | 46 % | 90–95 % |
| 500 MeV | 69 % | 58 % | 93 % |
| 1–2 GeV (cosmic-ray peak) | 80–88 % | 76–86 % | 93 % |
| 50–100 MeV at **50 % current** | 58–68 % | 46–56 % | 91 % |

Radial bending power ∫B·dl = 3.1 T·m (analytic cutoff ~110 MeV). Our 10 MJ coil is a weak shield: the protected hole is 0.7 m, the poles are open, cosmic rays need > 10 T·m, and discharging the battery weakens the shield exactly when storms hit.

**The version that works runs the other way: a shield that also stores energy.** A habitat-scale toroidal shield (ESA SR2S class, > 10 T·m) stores GJ anyway; using the top 15 % of its current gives 28 % of its energy (1 − 0.85²) while keeping 85 % of its bending power. That is hundreds of MJ of near-free pulsed storage on a lunar or Mars base, and the most interesting dual-use direction found. Modelling it needs a new, much larger coil design.

## NASA and superconducting storage

No NASA document *requires* SMES. Closest items: ~1990 Space Station studies of HTS SMES for eclipse cover (batteries won on mass); the AFIT lunar thesis above; NASA's superconducting aircraft programmes (CHEETA) target motors and cables, with SMES-plus-fault-limiter studies only academic.

## Support dynamics (`mujoco_sim.py`, `out/mujoco_response.png`)

Cold mass on 12 G10 bipod struts, 18 coils on radial and vertical spring keys (stiffness from Code_Aster). One 20 s run covers Lorentz cycling (0.7–1.0 I₀ at 0.5 Hz), a 0.3 g / 0.2 g earthquake, and a single-coil quench.

| Result | Value |
|---|---|
| Natural frequencies | cold mass 13 Hz lateral, 34 Hz vertical; coil on its keys 350 Hz |
| Earthquake | 0.74 mm cold-mass motion; benign (13 Hz ≫ 2.5 Hz ground spectrum) |
| **Single-coil quench** | centering forces stop cancelling: **0.48 MN net lateral**, cold mass moves **16 mm**, struts carry 485 kN |
| Strut capacity | buckling 1.38 MN, compression 2.0 MN per strut: OK |

Asymmetric quench, not the earthquake, sizes the cold-mass supports. Current leads and cryocooler links must be flexible to about ±20 mm, or all 18 sections must dump together.

## Sources

- AI load and storage: [NVIDIA GB300 power smoothing](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai) · [NVIDIA 800 VDC](https://developer.nvidia.com/blog/building-the-800-vdc-ecosystem-for-efficient-scalable-ai-factories) · [Siemens Energy E-STATCOM brochure](https://assets.siemens-energy.com/dam/59ee537b-fec7-4d97-b8a4-b2c000c4147c/2025_04_09_ST1835a-008_Broschuere-E-STATCOM_for_Data_Centers_A4_Screen-pdf_Original%20file.pdf) · [ERCOT E-STATCOM deck](https://www.ercot.com/files/docs/2025/08/13/Impact-of-AI-workload-and-E-Statcom-as-a-mitigation-measure.pdf) · [Siemens–Skeleton (DCD)](https://datacenterdynamics.com/en/news/siemens-makes-strategic-investment-in-energy-infrastructure-firm-skeleton-technologies-to-bolster-ai-data-center-offering) · [xAI Megapacks (Bloomberg)](https://www.bloomberg.com/news/articles/2025-05-07/musk-s-xai-to-use-tesla-batteries-at-memphis-supercomputer) · [SemiAnalysis on training load swings](https://newsletter.semianalysis.com/p/ai-training-load-fluctuations-at-gigawatt-scale-risk-of-power-grid-blackout) · arXiv 2508.14318, 2603.00415
- Supercap cost and aging: [Thunder Said Energy](https://thundersaidenergy.com/?p=71119) · [DOE Supercapacitor TSA](https://www.energy.gov/sites/default/files/2024-02/10_Technology%20Strategy%20Assessment%20-%20%2310%20Supercapacitors_508_rev.pdf) · [Eaton XVM (DigiKey)](https://www.digikey.com/en/product-highlight/e/eaton/high-power-supercapacitor-modules-xvm-series) · [EDLC aging review](https://pmc.ncbi.nlm.nih.gov/articles/PMC10343366/) · [Płatek et al. 2019](https://zenodo.org/records/3119479/files/A%20Platek%20et%20al%20Electrochimica%20Acta%20311%20(2019)%20211-220.pdf) · [Skeleton lifespan note](https://www.skeletontech.com/skeleton-blog/supercapacitors-101-maintenance-and-lifespan-of-supercapacitors)
- Conductor: [PLD REBCO cost and production](https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html) · [Amemiya et al. 2018, striated-tape coupling](https://repository.kulib.kyoto-u.ac.jp/dspace/bitstream/2433/230567/1/1361-6668_aa9d24.pdf)
- Other applications: DOE Energy Storage Grand Challenge cost report (PNNL, 2024); VYCON and Piller flywheel UPS data; AMSC D-SMES (WPS, TVA); Chubu Bi-2223 SMES (2007); EPRI and SEMI F47; CERN Indico 2025 HTS SMES talks; 10 MJ hybrid HTS module (Beijing Jiaotong Univ., 2024)
- NASA and lunar: [NASA NTRS 2024 HTS review](https://ntrs.nasa.gov/api/citations/20240008976/downloads/2024%20Navy%20HTS%20Review%20-%20Scheidler.pdf) · [NASA NTRS 2025 superconducting machines](https://ntrs.nasa.gov/api/citations/20260002357/downloads/2025%20Navy%20Review%20-%20Superconducting%20Machines%202.pdf) · [Space Power 1990](https://ssi.org/wp-content/fbs/ssisp_v09n02n03_1990/93) · [Lunar SMES thesis (DTIC)](https://apps.dtic.mil/sti/html/trecms/AD1213225/index.html) · [SMES-FCL in aircraft (IEEE)](https://ieeexplore.ieee.org/abstract/document/8668791)
