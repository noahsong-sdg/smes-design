# L07: compete on cycle life, efficiency and response

**Claim.** SMES has no wear mechanism. Once supercaps and batteries are sized and replaced honestly for 10⁶–10⁸ cycles, SMES should win somewhere, even though it loses ~6x on nameplate kJ/kg.

**Kill criterion (set before computing).** The lever survives if SMES beats the best competitor on the app's figure of merit at the specified duty, at central values and in at least half of the Monte Carlo draws. The figure of merit is TCO for ai_smoothing, installed mass for navy_pulse and lifetime launched mass for orbital_dc. The competitor is optimally oversized and derated, with replacements counted. If SMES loses everywhere, report the crossover cycle rate.

**Method** (`competitors.py`, `sweep.py`, `smes_sweep.py`)
- **Competitors.** Each is built from a datasheet unit and sized by a grid search over oversize X. The supercap search also covers top-voltage derating v. Each design gets its own aging, ESR/IR loss, cell temperature (Arrhenius), thermal-management mass and cost, replacements, PCS and electricity.
  - Supercap: Skeleton SkelMod 51V188F. 1 M cycles at 51→25.5 V and 2 M at 48→24 V give a life-voltage exponent of about 11.4. Calendar life 10 yr; 3.4 mΩ; 16 kg.
  - LTO: Toshiba SCiB 20Ah-HP. 20 k cycles at 5C, 0–100 %; 10C max; 545 g.
  - LFP: A123/Lithium Werks ANR26650M1B. 4000 cycles at 1C/1C, 100 % DOD; 8C pulse charge; 76 g.
  - Battery fade is per unit of throughput (k = 1), following Preger 2020, JES 167 120532. Supercap fade with depth is N ∝ D^-k with k = 1–2 (ASSUMED).
  - Prices: supercap $7k/12k/25k per kWh (DOE/OE-0039 gives $19.2k for the storage block). LTO $400–1000/kWh and LFP power cells $200–500/kWh (both ASSUMED; LTO taken as ~3x LFP per the Toshiba/EEPower comparison). Thermal management 3–10 kg and $500–2000 per kW of heat (ASSUMED). Launch $200–6000/kg (Falcon Heavy list price ≈ $1.5k/kg).
  - The accounting matches `model.py`: the 1.56x capex multiplier, the same PCS, 2 %/yr O&M, and undiscounted TCO. In orbit, loss heat is charged at 15 kg/kW (the model's solar plus radiator figure). All sources are in `SOURCES` in `competitors.py`.
- **SMES.** I re-optimised SMES (DE) at 10⁴–10⁸ cycles/yr. The 10³ point is not re-optimised: it is the `optimize.json` baseline re-evaluated at that rate.
- **Monte Carlo.** 300 draws over every competitor band. SMES is held at its model value.

**Pack-level kJ/kg, usable, at nameplate (sizing for life only lowers these):**

| | Supercap | LTO | LFP |
|---|---|---|---|
| Module or cell | Skeleton 11.5, Eaton XLR 10.4, Maxwell 125 V 6.2 | 258 (cell) | 325 (cell) |
| Racked pack | 10.0 | 194 | 228 |

**Results at the specified duty (central values)**

| App | SMES | Best competitor (optimised) | Comp / SMES | MC P(SMES wins) |
|---|---|---|---|---|
| ai_smoothing (5e6/yr, 20 yr): TCO | $27.0 M, 65 t | supercap: X 9.2, v 0.80, RTE 97 %, 20 yr life, 0 replacements, 62 t (**0.64 kJ/kg system**), **$20.4 M** | 0.76 | **7 %** |
| navy_pulse (2e5/yr, 25 yr): installed mass | 8.9 t | supercap: X 1.24, RTE 76 %, 4 replacements, **2.6 t** | 0.30 | **0 %** |
| orbital_dc (5e6/yr, 10 yr): lifetime launched mass | 43.2 t | supercap: X 7.0, v 0.80, 0 replacements, **51.1 t** | 1.18 | **89 %** (TCO incl. launch: 33 %) |

- Batteries are out in every case. Fade per unit of throughput makes 5e6 cycles/yr cost about 55 GWh/yr of throughput. LTO would need about 1000x oversize: 175–205 t, 3–6 replacements, $90 M. LFP is worse.
- The supercap's winning move is to oversize about 7–9x and derate to 0.8 V_R. Its system kJ/kg then falls to SMES levels (0.6–0.9 kJ/kg), not 10.

**Crossover: the cycle rate above which SMES wins (central values; `sweep.png`)**

| App | Crossover | Spec duty |
|---|---|---|
| ai_smoothing (TCO) | **1.5×10⁷ /yr** | 3x the spec |
| navy_pulse (mass) | **3.5×10⁷ /yr** | 175x the spec |
| orbital_dc (lifetime mass) | **3.0×10⁶ /yr** | the spec of 5×10⁶ is just above it |

At 10⁸ /yr, SMES leads by 1.9x on ai_smoothing TCO and 4.3x on orbital lifetime mass.

**Verdict.**
- **Killed for ai_smoothing and navy_pulse.** SMES wins only 7 % and 0 % of MC draws. The real AI rainflow trace (`out/load_profile.json`) is 0.8–2.5x easier on supercap life than the 5e6 full-swing spec, which moves ai_smoothing further from SMES.
- **Survives, narrowly, for orbital_dc on lifetime launched mass.** SMES wins 89 % of draws, at a median of 1.16x. It is only a coin-flip-or-worse on TCO including launch (33 %).
- The orbital edge rests on two things:
  1. SMES's ASSUMED space constants (flight cryocooler 25 kg/W, no vacuum vessel).
  2. The supercap's life-voltage law extrapolated to 0.8 V_R. That bound binds, and k and the voltage exponent are the main drivers (corr(k) = −0.54).

**Response time** is not a differentiator. Supercaps, LTO and SMES are all limited by the converter (ms).

**What it would take to test for real**
1. Cycle Skeleton or Maxwell cells at 0.8 V_R with 10–15 % depth, at 35 °C, for 10⁷ cycles (about 2 months at 2 Hz). This measures k and the voltage law below 0.94 V_R, which settles both the ai and orbital verdicts.
2. Get a vendor quote for a 20 MW / ~200 kWh-rated derated supercap system.
3. For orbit, base flight-cryocooler kg/W and radiator kg/kW on real hardware, and check supercap radiation and vacuum qualification. There is no flight heritage at this scale, and that is a non-mass risk against supercaps that this model does not price.
