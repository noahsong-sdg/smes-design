# SMES against the alternatives: where it is actually useful

Twenty-year cost of ownership (TCO) = capex + replacements + losses, standby and O&M, electricity at $0.10/kWh, undiscounted.

| Application | Model | SMES ($M) | Best alternative ($M) | Verdict |
|---|---|---|---|---|
| AI training load smoothing (20 MW, real trace) | `integrated/economics/ai_smoothing.py` | 21.7 (16.1–23.7) | Supercap 15.5 (13.9–22.2); on the rack DC bus ~9.6 | Supercaps win; SMES only at bracket corners |
| Pulsed power (100 MW, 1 s, 200 k pulses/yr) | `uncertainty.py` (Monte Carlo, N = 3000) | P10/50/90 94 / 109 / 126 | Supercap 30 / 38 / 48 | Supercaps win every draw |
| Fab voltage-sag ride-through (5 MW, 1 s, 30/yr) | `compare.py` | 6.9 | Supercap 1.1 | Supercaps ~6× cheaper; flywheel UPS is the incumbent |
| Grid fast frequency response (20 MW, 10 s) | `compare.py` | 50 | Supercap 5.3 | Batteries and supercaps own this market |
| Lunar ISRU microgrid (mass-priced) | `lunar.py` | — | Composite flywheel | Flywheel lighter almost everywhere |

**Summary.** On present prices SMES is the cheapest option in none of the applications we modelled. Its costs are mostly fixed (converter, cryogenics, structure), so it loses where events are rare. Where cycling is relentless (AI smoothing), supercaps sized for their real life still win. Two directions remain open: dual-use magnets (a shield or other coil that stores energy as a side effect), and MW-class pulsed duty where volume or no-wear matters more than dollars.

## AI training load smoothing

Engine: `integrated/economics/ai_smoothing.py` → `ai_smoothing.json`. Full write-up with charts and equations: `integrated/economics/smes_economics.html` (built by `build_page.py`).

**Duty.**
- **Trace:** synthetic, 20 min at 1 kHz (`load_profile.py`), with ~1.2 s iterations, stragglers, 5-min checkpoints and one restart.
- **Controller:** 0.2 Hz low-pass, 10 MW/s ramp limit, state-of-charge feedback.
- **Rack storage:** GB300, 65 J/GPU, half usable (assumed).
- **Result:** the facility store must swing 19.7 MJ at 16.9 MW peak.

All options share the same multipliers: hardware × 1.56, 2 %/yr O&M.

| Option | 20-yr TCO ($M) | Notes |
|---|---|---|
| SMES toroid, re-optimised | **21.7** | 6.2 T, 8.9 kA, 84 km tape at $24/m, 2.2 W AC loss |
| Supercap at the substation | **15.5** | $12k/kWh, aging exponent k = 1.5, 8.3× oversize, 20 yr life |
| Supercap on the 800 V DC bus | ~9.6 | no 20 MW AC converter (DC-DC at an assumed $50/kW) |
| LFP bought only for smoothing | 48.2 (k = 1) to 24.5 (k = 1.25) | sized by power |
| LFP the site already owns (2 h) | 29.0 / 9.4 / 4.5 at k = 1 / 1.13 / 1.25 | added wear and losses only |

**What decides it, in order:**
1. **Tape price.** SMES ≈ $14.8M + $0.28M per $/m. Matching the central supercap needs ~$2/m; the forecasts are $13/m for 2030 and $8.7/m for 2035. Even free tape loses to the cheapest supercap cases, because the converter, steel and cryogenics alone cost more than a supercap bank.
2. **Supercap price.** The supercap spans $13.9–22.2M across $7–25k/kWh and four aging laws. A real multi-MW quote is the most useful missing number; ask Siemens Energy/Skeleton, Eaton or an integrator.
3. **Supercap shallow-cycle aging (k).** This moves the supercap only $14.8–17.0M, because calendar aging is 40–70 % of the damage. Settling it takes a ~2-month cell test: 2 Hz, 1–15 % depth, $`0.8\,V_R`$.
4. **LFP micro-cycle wear.** This decides whether an existing site battery (the xAI Megapack pattern) does the job almost free.

Across 320 bracket corners SMES is cheapest in 52. Nearly all of those need $5/m tape, or a supercap that is both expensive and wears on every cycle. The corners are equally weighted, not probabilities. SMES never beats the DC-bus supercap.

**Grid limit** (`sensitivity.py` → `sensitivity.json`). ERCOT's proposed rule (LLWG, 19 Jun 2026, not adopted) allows ≤ 10 MW peak-to-peak in any 5 s window, measured in the 0.1–55 Hz band. The central controller fails it at 14.8 MW, mostly because of straggler stalls.

| Corner (10 MW/s ramp) | Store energy | Grid p-p | SMES $M | Supercap $M |
|---|---|---|---|---|
| 0.2 Hz (central) | 20 MJ | 14.8 MW ✗ | 21.7 | 15.5 |
| 0.1 Hz | 26 MJ | 10.9 MW ✗ | 23.5 | 15.4 |
| 0.05 Hz (cheapest compliant) | 51 MJ | 7.7 MW ✓ | 30.1 | 16.1 |
| 0.02 Hz | 116 MJ | 3.8 MW ✓ | 41.4 | 16.7 |

Compliance widens the gap from $6.3M to $14.0M, because SMES pays for energy and the supercap is sized mostly by power. A 2 MW/s ramp limit also complies, but needs 127 MJ ($48.6M against $20.8M). SMES is cheapest in none of the 28 controller cases.

**Workload ensemble.** No measured trace is available, and Choukse et al. (arXiv 2508.14318) suggest slower swings than ours. We sized every technology on 32 Latin-hypercube traces with iteration periods of 0.6–30 s, under two controllers each. SMES is cheapest on none of the 64 cases, and slower workloads hurt it most. Median SMES against supercap was $21.1M / $12.6M with the central controller and $26.4M / $14.1M with the corner scaled to the period.

**Factors that don't help SMES:**
- **Coupling time constant.** τ from 0.3 ms to 1 s moves SMES under 3 %, with the design re-optimised or frozen.
- **Downtime.** SMES is down ~20 h/yr against ~17. That is $0.04M over 20 years with firmware fallback, or ~$1.4M if the cluster must curtail at $20k/h.
- **Weld margin.** The optimiser leaves SF 1.04, and SF 1.5 / 2 adds $1.0M / $2.3M. The headline SMES figure is therefore optimistic.
- **Power floors.** A 50 % floor wastes $34M over 20 years.
- **High field.** It makes SMES worse; see below.

**High field** (`ac_scaling.py`). Per cycle, for a coil storing $`E`$ at field $`B`$:

```math
Q_\text{large swing} \propto E^{2/3} B^{2/3}, \qquad Q_\text{small swing} \propto \frac{B^{11/3}}{I_c(B)^{3}}
```

Plain-tape cold loss rises 413× from 3 T to 25 T under central assumptions (117–1,745× across the bracketed assumptions). Small cycles that stay sub-penetration at 3 T reach full penetration at 25 T. No-insulation pancakes fail on deliverability: a 25 MJ coil reaches the 19 MW peak only if $`\tau_c < 0.65`$ s, since $`P_\text{max} = E/(2\tau_c)`$; FiQuS gives 17–168 s. An earlier "~73 % lost" figure was wrong (drained coil). Lever L04 killed high field.

**Competing magnet architectures** (`integrated/architectures/`; predictions pre-registered in its README, results in `RESULTS.md`). We competed 12 architecture/conductor combinations on both duties, each with its own physics model, the same accounting and the same optimiser budget:
- **Geometry:** solenoids (unshielded and shielded), modules, iron-gap designs (cold or warm coil), force-balanced coils.
- **Conductor:** REBCO at 20 and 65 K, MgB<sub>2</sub> at 10 and 20 K, NbTi at 4.2 K.

**Results:**
- **NbTi solenoid, bottom-up:** a compact ~6 T coil at 4.2 K comes to $14.3M central and $15.5M compliant, below the supercap ($15.5M / $16.1M). That beat my prediction of $16–18.5M.
- **Magnet cost:** magnet plus cryostat comes to only ~$0.6M installed, and break-even allows up to ~$1.5M.
- **Empirical check:** Green & St. Lorant's cost scaling for superconducting solenoids (M\$, $`E`$ in MJ, escalated ×2.2),

  ```math
  C \approx 0.5\,E^{0.662} \quad\text{or}\quad C \approx 0.4\,(B\,V_\text{bore})^{0.635},
  ```

  says $3.9–12.5M for this magnet, which makes the total $18.9–31M, a loss. The same check finds the toroid's magnet ~2× under-costed, so SMES has been flattered throughout.
- **Losers on any costing:** iron gaps ($31M, 2,600 t of iron), modules (worse for every N), force-balanced coils ($25M), REBCO at 65 K ($83M).
- **DC-bus supercap:** out of reach whatever the magnet costs.

A first run with a 6×6 filament grid was void: the optimiser exploited the coarse grid. The one input that would change the verdict is a firm quote for a ~40 MJ NbTi magnet plus cryostat at ≤ $1.5M, which is a vendor question, not a simulation one.

## Pulsed power

SMES costs more than twice a supercap bank in every draw. The largest sensitivities are:
- converter $/kW;
- SMES balance of plant;
- downtime;
- tape price.

None of them closes the gap. SMES stays relevant only where floor space or no-wear matters more than dollars, for example sites that already run a cryoplant (CERN is studying HTS SMES demonstrators).

## Fab ride-through and grid services

SMES loses wherever events are rare. A fab seeing 30 sags a year should buy supercaps or a flywheel UPS. That is why the AMSC D-SMES units (2000–01) and Chubu's voltage-dip SMES never scaled, and why bulk grid SMES has been uneconomic since the 1980s. Avoided outage value is not counted; at $0.5–2M per sag it would pay for any of these options.

Price basis for `compare.py`:

| | Power $/kW | Storage $/kWh | Cycle life | Standby loss | Response |
|---|---|---|---|---|---|
| Li-ion LFP | 200 | 250 | 6 k | ~0 | ~100 ms |
| Li-ion LTO | 200 | 700 | 20 k | ~0 | ~50 ms |
| Supercapacitor | 150 | 10,000 | 1 M | 1 %/h | ~ms |
| Flywheel | 300 | 6,000 | 2 M | 3 %/h | ~10 ms |

## Lunar case (`lunar.py` → `out/lunar.json`, `out/lunar_map.png`)

**Setup.**
- **Duty:** a polar ISRU microgrid with 20 load-levelling cycles a day for 10 years, sized from 10 kW to 1 MW and from 1 s to 6 h.
- **Score:** delivered mass, at ~$1M/kg landed.
- **SMES:** REBCO at 45 K in a permanently shadowed region, 3 T, carbon-composite structure. It needs no vacuum vessel, only MLI, a sun shade and one 30 kg cryocooler.
- **Other options:** must be heated, which is charged as fission-plant mass at 150 kg/kWe.

| Regime | Lightest | SMES compared with the lightest |
|---|---|---|
| ≤ 300 kW, ~1 s | Supercapacitor | SMES 1.2–6× heavier |
| 1 MW, 1 s | **SMES** (752 kg) | supercap 758 kg (a tie) |
| 10 s – 1 h, any power | Composite flywheel | SMES 1.1–3× heavier |
| ≥ 6 h (lunar-night scale) | Regenerative fuel cell | SMES 1.4–2× heavier |

**Why.** Flywheels and SMES share the virial mass bound $`E/M \lesssim \sigma/\rho`$. A flywheel's rotor *is* its structure; SMES carries structure plus ~100 km of conductor and MLI. The Moon removes the vacuum vessel and most cryogenics, but not that bound. The lunar SMES thesis (DTIC AD1213225) ranked SMES first by comparing it with batteries and fuel cells on cycle life, not with flywheels on mass.

**Where lunar SMES could still win (not modelled):**
- MW-class pulses of a second or less;
- dual use with a coil already present (a radiation shield, motor or cable);
- no moving parts on a 10-year unattended mission.

## SMES as a radiation shield (`shield.py`, `out/shield.png`)

Protons of 50 MeV–2 GeV were traced through the 3D field of the 10 MJ toroid. The protected volume is the central hole, r < 0.35 m.

| Proton energy | Reaching the volume, all directions | Equatorial (through the windings) | Polar (through the open hole) |
|---|---|---|---|
| 50–100 MeV (solar particle events) | 60–63 % | 46 % | 90–95 % |
| 500 MeV | 69 % | 58 % | 93 % |
| 1–2 GeV (cosmic-ray peak) | 80–88 % | 76–86 % | 93 % |
| 50–100 MeV at **50 % current** | 58–68 % | 46–56 % | 91 % |

$`\int B\,dl = 3.1`$ T·m, an analytic cutoff of ~110 MeV. This coil is a weak shield, for four reasons:
- the protected hole is only 0.7 m;
- the poles are open;
- cosmic rays need > 10 T·m;
- discharging it weakens the shield just when storms hit.

**The version that works runs the other way: a shield that also stores energy.** A habitat-scale toroidal shield (ESA SR2S class, > 10 T·m) stores GJ anyway. Drawing down the top 15 % of its current yields 28 % of its energy ($`1 - 0.85^2`$) and keeps 85 % of its bending power. That is hundreds of MJ of near-free pulsed storage, the most interesting dual-use direction found. Modelling it needs a much larger coil design.

## NASA and superconducting storage

No NASA document *requires* SMES. The closest items:
- ~1990 Space Station studies of HTS SMES for eclipse cover (batteries won on mass);
- the AFIT lunar thesis above;
- superconducting aircraft programmes (CHEETA), which target motors and cables; SMES there appears only in academic studies.

## Support dynamics (`mujoco_sim.py`, `out/mujoco_response.png`)

**Model.** The cold mass sits on 12 G10 bipod struts. Its 18 coils sit on radial and vertical spring keys, with stiffness from Code_Aster. One 20 s run covers:
- Lorentz cycling (0.7–1.0 I₀ at 0.5 Hz);
- a 0.3 g / 0.2 g earthquake;
- a single-coil quench.

| Result | Value |
|---|---|
| Natural frequencies | cold mass 13 Hz lateral, 34 Hz vertical; coil on its keys 350 Hz |
| Earthquake | 0.74 mm cold-mass motion; benign (13 Hz ≫ 2.5 Hz ground spectrum) |
| **Single-coil quench** | **0.48 MN net lateral**, cold mass moves **16 mm**, struts carry 485 kN |
| Strut capacity | buckling 1.38 MN, compression 2.0 MN per strut: OK |

The asymmetric quench, not the earthquake, sizes the supports. Leads and cryocooler links must flex ±20 mm, or all 18 sections must dump together.

## Sources

- AI load and storage: [NVIDIA GB300 power smoothing](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai) · [NVIDIA 800 VDC](https://developer.nvidia.com/blog/building-the-800-vdc-ecosystem-for-efficient-scalable-ai-factories) · [Siemens Energy E-STATCOM brochure](https://assets.siemens-energy.com/dam/59ee537b-fec7-4d97-b8a4-b2c000c4147c/2025_04_09_ST1835a-008_Broschuere-E-STATCOM_for_Data_Centers_A4_Screen-pdf_Original%20file.pdf) · [ERCOT E-STATCOM deck](https://www.ercot.com/files/docs/2025/08/13/Impact-of-AI-workload-and-E-Statcom-as-a-mitigation-measure.pdf) · [Siemens–Skeleton (DCD)](https://datacenterdynamics.com/en/news/siemens-makes-strategic-investment-in-energy-infrastructure-firm-skeleton-technologies-to-bolster-ai-data-center-offering) · [xAI Megapacks (Bloomberg)](https://www.bloomberg.com/news/articles/2025-05-07/musk-s-xai-to-use-tesla-batteries-at-memphis-supercomputer) · [SemiAnalysis on training load swings](https://newsletter.semianalysis.com/p/ai-training-load-fluctuations-at-gigawatt-scale-risk-of-power-grid-blackout) · arXiv 2508.14318, 2603.00415
- Supercap cost and aging: [Thunder Said Energy](https://thundersaidenergy.com/?p=71119) · [DOE Supercapacitor TSA](https://www.energy.gov/sites/default/files/2024-02/10_Technology%20Strategy%20Assessment%20-%20%2310%20Supercapacitors_508_rev.pdf) · [Eaton XVM (DigiKey)](https://www.digikey.com/en/product-highlight/e/eaton/high-power-supercapacitor-modules-xvm-series) · [EDLC aging review](https://pmc.ncbi.nlm.nih.gov/articles/PMC10343366/) · [Płatek et al. 2019](https://zenodo.org/records/3119479/files/A%20Platek%20et%20al%20Electrochimica%20Acta%20311%20(2019)%20211-220.pdf) · [Skeleton lifespan note](https://www.skeletontech.com/skeleton-blog/supercapacitors-101-maintenance-and-lifespan-of-supercapacitors)
- Conductor and magnet cost: [PLD REBCO cost and production](https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html) · [Amemiya et al. 2018, striated-tape coupling](https://repository.kulib.kyoto-u.ac.jp/dspace/bitstream/2433/230567/1/1361-6668_aa9d24.pdf) · [Green & St. Lorant magnet cost scaling (LBL-35002)](https://digital.library.unt.edu/ark:/67531/metadc893044/m2/1/high_res_d/936254.pdf) · [Grant & Sheahen, wire cost projections](https://arxiv.org/abs/cond-mat/0202386)
- Other applications: DOE Energy Storage Grand Challenge cost report (PNNL, 2024); VYCON and Piller flywheel UPS data; AMSC D-SMES (WPS, TVA); Chubu Bi-2223 SMES (2007); EPRI and SEMI F47; CERN Indico 2025 HTS SMES talks; 10 MJ hybrid HTS module (Beijing Jiaotong Univ., 2024)
- NASA and lunar: [NASA NTRS 2024 HTS review](https://ntrs.nasa.gov/api/citations/20240008976/downloads/2024%20Navy%20HTS%20Review%20-%20Scheidler.pdf) · [NASA NTRS 2025 superconducting machines](https://ntrs.nasa.gov/api/citations/20260002357/downloads/2025%20Navy%20Review%20-%20Superconducting%20Machines%202.pdf) · [Space Power 1990](https://ssi.org/wp-content/fbs/ssisp_v09n02n03_1990/93) · [Lunar SMES thesis (DTIC)](https://apps.dtic.mil/sti/html/trecms/AD1213225/index.html) · [SMES-FCL in aircraft (IEEE)](https://ieeexplore.ieee.org/abstract/document/8668791)
