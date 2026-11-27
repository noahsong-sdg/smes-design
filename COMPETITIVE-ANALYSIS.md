# SMES against the alternatives: where it is actually useful

Model: `compare.py` → `out/compare.json`, `out/compare_tco.png`. Twenty-year cost of ownership (TCO) = capex + replacements + losses, standby and O&M, with electricity at $0.10/kWh.
SMES capex comes from `econ.py` (REBCO at 20 K, scaled by energy). Competitor prices are central public figures:

| | Power $/kW | Storage $/kWh | Cycle life | Standby loss | Response |
|---|---|---|---|---|---|
| Li-ion LFP | 200 | 250 | 6 k | ~0 | ~100 ms |
| Li-ion LTO | 200 | 700 | 20 k | ~0 | ~50 ms |
| Supercapacitor | 150 | 10,000 | 1 M | 1 %/h | ~ms |
| Flywheel | 300 | 6,000 | 2 M | 3 %/h | ~10 ms |
| SMES (this design) | ~1,290 total ($/kW) | ~1.85 M | unlimited | cryocooler ~ tens of kW | ~ms |

## Results (20-yr TCO, $M)

| Application | Size | Winner | SMES | Notes |
|---|---|---|---|---|
| Fab voltage-sag ride-through (SEMI F47) | 5 MW, 1 s, 30 events/yr | Supercap 1.1 | 6.9 | Supercaps win by about 6×. Flywheel UPS (~2.5) is the incumbent. |
| AI training load smoothing | 20 MW, 2 s, ~5 M cycles/yr | **SMES 29** | 29 | Supercap 37, flywheel 38. Batteries wear out. **Fragile result:** see below. |
| Pulsed power (fusion, accelerators) | 100 MW, 1 s, 200 k pulses/yr | Supercap 24 | 72 | Flywheel motor-generator sets are the incumbent. |
| Grid fast frequency response | 20 MW, 10 s, 2 k/yr | Supercap 5.3 | 50 | Batteries and supercaps own this market. |

## What this means

1. **SMES loses wherever events are rare.** Its cost is mostly fixed (coil, cryostat, cryocooler power), so a fab that sees 30 sags a year should buy supercaps or a flywheel UPS. This is why the AMSC D-SMES units (Wisconsin, TVA, 2000–01) and the Chubu voltage-dip SMES never scaled commercially.
2. **SMES only wins where cycling is relentless.** It has no wear mechanism, so millions of cycles a year cost nothing extra. AI training clusters are the one current market shaped like this: synchronized GPU power swings at 0.1–20 Hz (Microsoft/NVIDIA/OpenAI, arXiv 2508.14318).
3. **The AI result is fragile.** It counts every swing as a full-depth cycle. Real swings are partial, and supercap life at shallow depth is several times longer. With 3× the supercap life, supercaps win again. Rack-level storage is already being shipped as well (GB300 NVL72 has about 65 J per GPU). So SMES has a niche only if:
   - tape falls toward $15/m (see TAPE-PERFORMANCE-DERIVATION.md), and
   - the site needs tens of MW of buffering at the substation, with ripple above what rack caps absorb.
4. **Pulsed power is the honest second niche.** SMES is not the cheapest there, but it is compact: 37 kWh installed against 139–278 kWh, with no rotating mass and no wear. That helps at accelerators and fusion sites, where floor space is tight and the cryogenics already exist (CERN is studying HTS SMES demonstrators). When the cryoplant is shared, the SMES opex drops and the gap shrinks.
5. **Grid services: no.** Long durations and low prices favour batteries. Bulk SMES has been uneconomic since the 1980s studies, and nothing here changes that.

**Product recommendation.** Do not position this as a generic UPS or grid product. The two defensible entry points are:
- a **substation-level ripple buffer for AI training campuses**, and
- a **compact pulsed-power buffer for sites that already have cryogenics**.

Both depend on tape price, and the coil design here would need re-optimization for power rather than energy: fewer MJ, more kA.

## Limits of this model
- Prices are central estimates with about ±50 % bands. Flywheel and supercap $/kWh vary widely by vendor.
- Cycle life is counted as full-depth cycles. No rainflow counting.
- Power electronics cost is the same per kW for every technology. In practice, SMES needs a current-source or chopper PCS.
- No value is counted for avoided outages. A fab sag costs about $0.5–2 M per event (EPRI), which pays for any of these options within a year.

## Sources
- Supercap and storage costs: DOE Energy Storage Grand Challenge cost report (PNNL, 2024); Thunder Said Energy supercapacitor cost notes
- Flywheel UPS: VYCON and Piller product data (10–30 s ride-through, ~0.4 MW per unit)
- D-SMES: AMSC deployments at WPS and TVA; Chubu Electric Bi-2223 voltage-dip SMES (2007)
- Fab sag cost and SEMI F47 ride-through curve: EPRI; SEMI F47
- AI training power swings: arXiv 2508.14318; storage layering review arXiv 2603.00415
- Pulsed HTS SMES: CERN Indico 2025 HTS SMES talks; 10 MJ hybrid HTS module (Beijing Jiaotong Univ. with Guangdong Power Grid, 2024)

---

# Update: power-optimized coil (`power_design.py`) and narrowed estimates (`uncertainty.py`)

## Why the energy design fails in power duty
- **Power is capped by the current.** P = V·I, so the 2 kA coil reaches only 4 MW at the 2 kV terminal limit (2 MW at half current).
- **AC loss dominates.** Every swing dissipates hysteresis loss in the REBCO: Q/length ≈ I_c · w_filament · B_m.
- **Applied to the energy design:** run on the AI-smoothing duty (40 MJ usable, 5 M cycles/yr), the 2 kA, 8 T coil dissipates **55 kW at 20 K, about 2.2 MW wall-plug**.
  - That is 2,000× the radiation heat load.
  - So the earlier comparison, which ignored AC loss, flattered SMES.

## Power design (sweep over I_op 2–40 kA × B_peak 1–8 T × 1/10/40 filaments)

| | Energy design | **Power design (chosen)** |
|---|---|---|
| Operating current | 2 kA, 3 tapes/turn | **20 kA cable**, ~14 tapes (stacked or Roebel) |
| Peak field | 8 T | **3 T** |
| Tape | plain 4 mm | **striated into 40 filaments** (laser scribe, ~+15 % cost) |
| Major radius | 1.48 m (this duty) | 2.85 m (footprint ≈ 7 m) |
| Inductance | 27 H | 0.27 H |
| AC loss at 20 K | 55 kW | **0.6 kW** |
| 20-yr TCO | $361 M | **≈ $22 M** |

- **Cost versus field:** the cost is nearly flat from 1 to 4 T ($19–23 M). Below 3 T the coil grows past 9 m, so 3 T is the practical choice.
- **What drives the result:** striation is worth about 40× on AC loss, more than any other lever.
- **Tape quantity:** about 100 km of tape in every case, because energy and field set the ampere-metres.

## Narrowed estimates (Monte Carlo, 2,000 draws, triangular bands in `uncertainty.py`)

| Application | SMES P10/P50/P90 ($M) | Best alternative P10/P50/P90 ($M) | P(SMES cheapest) |
|---|---|---|---|
| AI training smoothing (20 MW, 40 MJ) | 21 / 24 / 28 | Supercap 15 / 20 / 29 | **26 %** (supercap 73 %) |
| Pulsed power (100 MW, 100 MJ) | 52 / 62 / 72 | Supercap 20 / 25 / 29 | **0 %** |

What drives the AI result (Spearman rank correlation with the SMES-minus-best-alternative gap):
1. supercap life under shallow cycling, +0.54
2. supercap rated cycle life, +0.53
3. supercap $/kWh, −0.43
4. AC-loss model, +0.31
5. tape price, +0.26
6. cryocooler $/W, +0.24

**Verdict.** The earlier SMES "win" in AI smoothing does not hold up. It is roughly a 1-in-4 bet, and it hinges on supercap aging, which test data can resolve. To make it a real product:
- Measure supercap fade under 10⁷ shallow cycles. If life is ≤ 1 M equivalent cycles, SMES wins.
- Measure AC loss on striated stacked-tape cable at 20 K. A lab test will pin the ±3× band.
- Tape needs to stay ≤ $20/m.

Pulsed power is out on cost. It stays only where volume or no-wear matters more than dollars.

## NASA and superconducting storage
- I found no NASA document that *requires* SMES. The closest items:
  - **Space Station, about 1990:** NASA-related studies looked at HTS SMES to cover the 35.7-minute eclipse and recharge in the 58.7-minute sunlit phase. Batteries won on mass.
  - **Lunar surface power:** an Air Force Institute of Technology thesis (DTIC AD1213225) chose SMES over batteries, fuel cells, supercaps and flywheels for MW-scale storage at lunar mining and processing sites. The permanently shadowed craters (~40 K) give free cooling, and the vacuum gives free insulation.
  - **Electric aircraft:** NASA's superconducting programmes (CHEETA, 5 MW, ≥ 20 kW/kg motors) target motors and cables. SMES-plus-fault-current-limiter studies for aircraft are academic (IEEE).
- **The lunar case is the strongest "real" SMES niche we found.** Cryogenics and vacuum cost nothing there, which removes the two largest SMES cost items, and cycle life is unlimited. Analysing it means changing the cost model: cryostat ≈ 0, cryo ≈ radiator, and mass as the figure of merit.

Sources: [NASA NTRS 2024 HTS review](https://ntrs.nasa.gov/api/citations/20240008976/downloads/2024%20Navy%20HTS%20Review%20-%20Scheidler.pdf) · [NASA NTRS 2025 superconducting machines](https://ntrs.nasa.gov/api/citations/20260002357/downloads/2025%20Navy%20Review%20-%20Superconducting%20Machines%202.pdf) · [Space Power 1990, HTS SMES for the space station](https://ssi.org/wp-content/fbs/ssisp_v09n02n03_1990/93) · [Lunar SMES thesis (DTIC)](https://apps.dtic.mil/sti/html/trecms/AD1213225/index.html) · [SMES-FCL in electric aircraft (IEEE)](https://ieeexplore.ieee.org/abstract/document/8668791)

---

# Lunar case (`lunar.py` → `out/lunar.json`, `out/lunar_map.png`)

**Setup.**
- A polar ISRU microgrid with 20 load-levelling cycles per day for 10 years, sized from 10 kW to 1 MW and from 1 s to 6 h.
- **Score:** delivered mass, at about $1 M/kg landed.
- **SMES:** REBCO at 45 K in a permanently shadowed region (PSR) at a 3 T peak field.
  - It needs no vacuum vessel: only MLI and a sun shade, plus one 30 kg cryocooler for margin.
  - The structure is carbon composite (500 MPa, virial bound ×2).
- **Everything else:** must be heated in the PSR. The heater power is charged as fission-plant mass at 150 kg/kWe.

**Result: the Moon helps SMES, but not enough. A composite flywheel is lighter almost everywhere.**

| Regime | Lightest | SMES compared with the lightest |
|---|---|---|
| ≤ 300 kW, ~1 s | Supercapacitor | SMES 1.2–6× heavier |
| 1 MW, 1 s | **SMES** (752 kg) | supercap 758 kg (a tie) |
| 10 s – 1 h, any power | Composite flywheel | SMES 1.1–3× heavier |
| ≥ 6 h (lunar-night scale) | Regenerative fuel cell | SMES 1.4–2× heavier |

**Why.**
- **Mass bound:** both a flywheel and an SMES are limited by the virial theorem, E/M ≲ σ/ρ of the structure.
  - The flywheel's rotor *is* its structure.
  - The SMES carries its structure and also about 100 km of conductor and the MLI.
- **What the Moon removes:** the vacuum vessel and most of the cryogenics. Those were the main SMES cost items on Earth, but they don't change this mass bound.
- **Lunar SMES thesis:** it ranked SMES first, but it compared SMES with batteries and fuel cells mainly on cycle life. It did not compare with composite flywheels on delivered mass.
- **Our model agrees on batteries:** Li-ion loses badly here (heating plus 15 replacements).

**Where lunar SMES could still win (not modelled):**
1. **MW-class pulses of seconds or less.** Examples: mass drivers, electromagnetic regolith launchers, radar or laser pulses. Here SMES draws level with supercaps at 1 MW, and it pulls ahead as the power rises.
2. **Dual use.** A coil that is already present for something else stores the energy for almost no extra mass. Examples: a magnetic radiation shield for a habitat (a NASA NIAC topic), or a superconducting motor or cable already in the PSR.
3. **No moving parts.** A flywheel's bearings and containment are a reliability risk in dust and on a 10-year unattended mission. Our mass model doesn't score this.

The lunar route is worth pursuing only as an **MW pulsed-power** niche or as a **dual-use magnet**, not as general storage.

---

# Update: supercap aging model (`aging.py`)

The supercap is now modelled with physics-based aging instead of a fixed cycle life.
- **Calendar aging:** 10 years at 25 °C and 2.7 V. Life doubles for every 10 °C cooler and every 0.15 V lower.
- **Cycle aging:** N(D) = N_full·D^−k, with N_full = 0.5–1.5 M and k = 1–2.
- **Combining them:** the two are added with Miner's rule.
- **Swing depth is optimized per draw:** the designer may oversize the bank so each swing is shallower.

| Application | SMES P10/P50/P90 ($M) | Supercap P10/P50/P90 ($M) | P(SMES cheapest) | Supercap design chosen |
|---|---|---|---|---|
| AI smoothing | 22 / 26 / 30 | **14 / 17 / 23** | **4 %** (was 26 %) | 15 % swing depth (≈6.7× oversized); replaced every ~3 yr |
| Pulsed power | 55 / 65 / 75 | 18 / 23 / 27 | 0 % | 35 % depth; ~7.7 yr life |

**Aging made supercaps *more* competitive, not less.** The cheapest supercap design oversizes the bank so swings are shallow, and replaces it every few years. At $10 k/kWh, a 6.7× oversize of a few-tens-of-kWh bank is still cheap.
- **What drives the gap now:**
  1. the depth exponent k, +0.52
  2. supercap $/kWh, −0.39
  3. AC-loss model, +0.37
  4. tape price, +0.29
- **What it would take for SMES to win AI smoothing:** fast supercap fade under shallow cycling (k near 1) *and* a measured AC loss well below our conservative slab estimate (see VALIDATION.md, V6).

# Update: SMES as a radiation shield (`shield.py`, `out/shield.png`)

We traced protons (50 MeV to 2 GeV) through the real 3D field of the 10 MJ toroid at full and at 50 % current. The protected volume is the central hole (r < 0.35 m).

| Proton energy | Reaching the volume, all directions | Equatorial (through the windings) | Polar (through the open hole) |
|---|---|---|---|
| 50–100 MeV (solar particle events) | 60–63 % | 46 % | 90–95 % |
| 500 MeV | 69 % | 58 % | 93 % |
| 1–2 GeV (cosmic-ray peak) | 80–88 % | 76–86 % | 93 % |
| 50–100 MeV at **50 % current** | 58–68 % | 46–56 % | 91 % |

The field-off case gives 100 % by construction. The radial bending power is ∫B·dl = 3.1 T·m, which gives an analytic cutoff of about 110 MeV.

**Yes, in principle the same coil is both a battery and a shield. In practice our 10 MJ coil is a weak shield:**
- **The volume is tiny:** the protected region is a 0.7 m hole, big enough for electronics, not for people.
- **The poles are open:** a toroid's top and bottom are open, so particles from above and below pass straight through.
- **Cosmic rays mostly get through:** it roughly halves equatorial solar-particle protons, but does little against galactic cosmic rays, which need more than 10 T·m.
- **Storage and shielding conflict:** discharging the battery weakens the shield, and solar storms are exactly when you would want both.

**The version that works runs the other way: a shield that also stores energy.**
- A habitat-scale toroidal shield (the ESA SR2S study class: metres across, more than 10 T·m) stores GJ of energy anyway.
- Using only the top 15 % of its current gives **28 % of its stored energy** (1 − 0.85²) while keeping 85 % of its bending power. That is hundreds of MJ of "free" pulsed storage on a lunar or Mars base.
- This is the most interesting dual-use direction we found. Modelling it would mean a new, much larger coil design.

---

# Update: narrowed confidence bands

Three changes since the last run:
1. **AC loss is computed from physics instead of a ×0.5–3 fudge band.**
   - Hysteresis now uses the Brandt–Indenbom thin-strip formula (validated in V6). The old slab form overstated it about 10×.
   - Inter-filament coupling loss is added explicitly, with a coupling time constant τ of 0.3–30 ms for a twisted or transposed striated cable.
   - The coupling share is about 25 % at τ = 3 ms.
2. **Supercap price is re-sourced.**
   - Thunder Said Energy gives about $10 k/kWh at system level, and other estimates run $10–30 k/kWh.
   - Distributor module prices work out to $54–75 k/kWh, from Eaton XVM list prices.
   - New band: $7 k / 12 k / 25 k per kWh.
3. **Tape price is re-sourced.** The 2025–26 street price for mass-produced PLD REBCO is $15–30/m, so the band is now $15 / 22 / 30 per metre.

| AI smoothing, 20 MW | Before (P10 / P50 / P90, $M) | Now (P10 / P50 / P90, $M) |
|---|---|---|
| SMES (20 kA, 3 T, 40 filaments) | 22.4 / 25.7 / 29.6 (width 7.2) | **18.3 / 20.7 / 23.2 (width 4.9, −32 %)** |
| Supercap (aged, optimally oversized) | 13.8 / 17.2 / 22.6 | 15.8 / 20.8 / 29.4 |
| P(SMES cheapest) | 4 % | **≈ 50 %** (50.3 % with N = 4000, seed 1; 51.4 % with seed 7) |

**The SMES side is now well constrained.** Almost all of the remaining spread is on the supercap side:
- depth exponent k: +0.60
- supercap $/kWh: −0.58
- rated cycle life: +0.29
- tape price: +0.19

The AI-smoothing case is a genuine coin flip. It turns on three numbers:
1. **The supercap depth exponent k.** A two-week test of a few cells at 15 % and 100 % depth would settle it.
2. **A real quote for a multi-MW supercap system.**
3. **Measured coupling τ on a striated cable sample.**

These three measurements would narrow the result more than any further modelling.

Pulsed power is unchanged. SMES costs $54–74 M against $20–30 M for supercaps, and the result is insensitive to everything modelled.

# MuJoCo: support dynamics (`mujoco_sim.py`, `out/mujoco_response.png`)

**The model.** It has a cold mass on 12 G10 bipod struts, with 18 coils on radial and vertical spring keys whose stiffness comes from the Code_Aster displacement. Three load cases run in one 20 s simulation:
- Lorentz load cycling, with the current swinging between 0.7 and 1.0 × I₀ at 0.5 Hz
- an earthquake with 0.3 g horizontal and 0.2 g vertical ground acceleration
- a quench of coil 0 alone

| Result | Value |
|---|---|
| Natural frequencies | cold mass 13 Hz lateral and 34 Hz vertical; coil on its keys 350 Hz |
| Earthquake | 0.74 mm cold-mass motion. The 13 Hz mode sits far above the 2.5 Hz ground spectrum, so this is benign. |
| **Single-coil quench** | the centering forces stop cancelling, leaving **0.48 MN net lateral load**. The cold mass moves **16 mm**, and the strut set carries 485 kN. |
| Strut capacity | buckling 1.38 MN and compression 2.0 MN per strut, so this is OK |

**Design consequence.** Asymmetric quench, not the earthquake, sets the size of the cold-mass supports. The cryostat gaps (75 mm to the shield) absorb 16 mm. The current leads and cryocooler links, however, must be flexible to about ±20 mm, or the dump sequence must keep coil currents balanced, for example by dumping all 18 sections together.

Sources:
- [Thunder Said Energy: supercapacitor costs](https://thundersaidenergy.com/?p=71119)
- [DOE Technology Strategy Assessment: Supercapacitors](https://www.energy.gov/sites/default/files/2024-02/10_Technology%20Strategy%20Assessment%20-%20%2310%20Supercapacitors_508_rev.pdf)
- [Eaton XVM modules (DigiKey)](https://www.digikey.com/en/product-highlight/e/eaton/high-power-supercapacitor-modules-xvm-series)
- [PLD REBCO cost and production](https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html)
- [Supercapacitor aging review (PMC10343366)](https://pmc.ncbi.nlm.nih.gov/articles/PMC10343366/)
- [Skeleton: supercapacitor lifespan](https://www.skeletontech.com/skeleton-blog/supercapacitors-101-maintenance-and-lifespan-of-supercapacitors)


> **Superseded (fidelity audit):** once current-lead heat, cryocooler scaling, tape degradation and balance of plant are included, the AI-smoothing median rises to $28.6M and P(SMES cheapest) falls to about 18%, conditional on the supercap depth exponent k. See FIDELITY-AUDIT.md.
