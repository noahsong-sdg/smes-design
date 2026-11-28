# Lever 6: cheaper or free cooling. Verdict: KILLED (all three routes)

**Claim tested.** Cheaper or free refrigeration cuts SMES TCO (ai_smoothing) or mass (orbital_dc) materially, by one of three routes: (a) running warmer (30–50 K), (b) using co-located LH2 or LNG cold, or (c) passive radiative cooling in orbit.

**Kill criteria (set before computing).**
- The best re-optimised design must beat the 20 K baseline by ≥ 5 % on the app's objective, and the gain must be larger than the spread across optimiser seeds.
- For (c) only: the passive radiator plus sunshield must weigh less than the cryocooler and power mass it replaces, in an orbit where a data centre would actually fly.

**Upper bound, checked first.** At the 20 K baseline, cryo-related cost (capex, wall-plug, maintenance) is only about $1.5 M of the $27.0 M ai_smoothing TCO (~5.5 %). Cryocoolers plus their power are 5.8 t of the 44.8 t orbital_dc mass (13 %). Even perfectly free cooling cannot do better than this.

## Method (`cooling.py`, `lng.py`, `seeds.py`; model.py imported read-only, cryo terms post-processed)
- **Ic(B,T).** Kim fits to the FFJ YBCO worst-angle data at each temperature from 20 to 50 K (Robinson figshare [10.6084/m9.figshare.23536374](https://figshare.com/articles/dataset/Critical_current_characterisation_of_Faraday_Factory_Japan_YBCO_Low_Temperature_2G_HTS_superconducting_wire/23536374); rms error 0.9–3.3 %, stored in `kim_fits.json`). The 20 K fit reproduces the model's KIM exactly.
  - Ic at 3 T relative to 20 K: 0.67 at 30 K, 0.43 at 40 K, 0.26 at 50 K.
- **Other temperature effects.** Wherever the model hard-codes 20 K, the post-processing uses T_op instead:
  - Carnot factor in `cryo_wpw`.
  - Hot-spot integral, which now starts at T_op.
  - Static load into the cold mass. Radiation scales as (60⁴−T⁴). G10 strut and HTS-lead conduction scale as (60²−T²) (ASSUMED: k ∝ T).
- **Cryocooler cost and mass vs temperature.** From ter Brake & Wiegerinck, *Cryogenics* 42 (2002) 705 ([pdf](https://ris.utwente.nl/ws/files/6849622/Brake02low.pdf)):
  - Eq. 5: cost ∝ P_in^0.79.
  - Eq. 4: mass = 157·e^(−0.0533T)·Q^(0.009T+0.1275).
  - Each is applied as a ratio to the model's 20 K cost and mass. The 60 K shield stage is unchanged.
- **Re-optimisation.** Full differential evolution (same 11 variables and penalties as `optimize.py`, cowound detection) at T = 20, 25, …, 50 K. Seeds 2–4 were re-run at the key temperatures to measure optimiser noise.
- **Check.** At 20 K the wrapper reproduces `optimize.json` exactly (TCO 26.979, mass 44.830).

## Numbers vs baseline

| case | best T | objective | change vs 20 K | notes |
|---|---|---|---|---|
| ai_smoothing, cryocooler | **20 K** | TCO $27.0 M | 25 K +6.6 %, 30 K +15 %, 40 K +36 %, 50 K +78 % | tape cost $4.4 M → $8.3 M at 40 K; cryo savings are only a few $100 k |
| orbital_dc, cryocooler | 40 K | 41.5 t (0.96 kJ/kg) | **−3.7 %** (best of 4 seeds 43.1 → 41.5 t; seed means 43.8 → 42.2 t) | cryo mass 4.4 → 2.9 t, offset by more tape; tape $ +$6.7 M; seed noise ±0.9 t |
| ai_smoothing, LH2 (no cooler) | 20 K | $25.7–25.8 M | −4.5 % | 171 kg/day H₂ boil-off (0.6 % of a 20 MW fuel-cell site's ~29 t/day); ASSUMED HX = 20 % of cooler capex |
| ai_smoothing, LH2 + backup cooler | 20 K | $26.2–26.6 M | −1.3 to −2.8 % | the realistic case, because a supply outage must not quench |
| ai_smoothing / navy_pulse, LNG intercept | 20 K | $26.3 M / 8.70 t | −2.5 % / −2.5 % | CH₄ boils at 111.7 K, above Tc ≈ 92 K, so LNG can only take the 300 K end of the shield and leads (Q60 −70 %) |
| orbital_dc, passive at L2 | — | never selected | 0 % | at 40 K a 30 W cold stage needs 390 m² of radiator: 2.0 t radiator + 0.6 t shield vs 0.5 t active; the 60 K, 1 kW stage needs ~2800 m² (18 t) vs 4.4 t active |
| orbital_dc, passive in LEO (dawn-dusk SSO) | — | infeasible | — | a 35 K radiator needs an Earth view factor below 3.5×10⁻⁴; Earth's ~240 W/m² IR swamps the 0.08 W/m² it can emit |

Passive sources:
- Radiator areal mass: 3.5 / 5 / 10 kg/m² (Airbus HiPeR datasheet <3.5 kg/m² excluding structure; ISS PV radiator 7.8 kg/m², SAE 932151; legacy systems ~10 kg/m², US 5267605).
- Demonstrated passive cooling: L2 V-groove systems reach the ~40 K range only at loads of ~1 W (Planck 46 K; JWST 36–40 K; ARIEL study, [Exp. Astron. 2022](https://link.springer.com/article/10.1007/s10686-022-09851-y)). This SMES needs 30–50 W at 40 K and ~1 kW at 60 K.
- Orbit: Suncatcher-type data centres fly in dawn-dusk SSO ([Google Research](https://research.google/blog/exploring-a-space-based-scalable-ai-infrastructure-system-design/)).
- Sunshield areal mass of 1 kg/m² is ASSUMED. JWST's film alone (50 + 4×25 µm Kapton) is 0.21 kg/m².

## Verdict
- **(a) Running warmer: KILLED.** For TCO the best temperature is 20 K: tape cost grows faster than cryo cost falls (Ic at field drops ~2.3× by 40 K). For orbital mass, 40 K is best but saves only 3.7 % (−1.6 t). That is under the 5 % bar, close to seed noise, and costs +$6.7 M of tape.
- **(b) LH2 / LNG cold: KILLED as a lever, but a real small win.**
  - LH2 saves at most ~4.5 % of TCO (the whole cryo share), or ~2–3 % once a backup cooler is kept.
  - LNG saves ~2.5 % (it can only cool the shield).
  - Worth taking at an H₂ hub or on an LNG ship, but it changes no decision.
- **(c) Passive radiative cooling: KILLED.**
  - At L2 the radiator plus shield is 4–5× heavier than the cooler it replaces at 40 K. Break-even is only near 55–60 K, where Ic is too low.
  - In LEO it is physically infeasible.
- **Overall.** Cooling is not where the mass or cost sits. Structure (65–69 %) and tape dominate, which matches the brief's virial argument.

## What it would take to test for real
- Measure Ic(B, θ, T) at 30–40 K on coil-wound FFJ tape. The Robinson data are short-sample.
- Get vendor quotes for 30–50 W cryocoolers at 20 K vs 40 K (cost and kg/W), plus a flight-cooler kg/W. `SPACE_CRYO_KG_PER_W20` = 25 is still ASSUMED.
- For LH2: a site with a firm LH2 send-out, a supply-interruption analysis using the 3.7 h ride-through, and an HX cost quote.
