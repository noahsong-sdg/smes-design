# L11 Combined orbital case: weld-free / CFRP SMES vs life-sized supercap, one mass basis

**Question.** L01, L07, L09 and L10 each hinted that SMES could beat supercaps on orbital_dc mass. They were not comparable with each other:
- The SMES baselines came from the old 2-anchor stress fit: 43–45 t welded.
- The supercap models disagreed: 51.1 t (L07) and 32.9 t (L09).

This study puts everything on one basis:
- SMES uses the current `model.py`: the five-anchor Code_Aster stress fit with the ×1.15 margin, kept inside the anchor envelope.
- The supercap uses the L07 engine.
- Both share the same space constants, PCS and heat accounting.

**Kill criterion (fixed before computing; in `combined.py`'s docstring).** A SMES variant wins if supercap lifetime launched mass / SMES lifetime launched mass > 1, both at central values and in ≥ 50 % of Monte Carlo draws. A headline claim may rest only on variants that need no ASSUMED material credit.

## Basis (orbital_dc: 40 MJ usable, 20 MW, 5e6 cycles/yr, 10 yr)
- **Lifetime mass.** Installed mass plus replacement mass over 10 yr.
- **Shared accounting.**
  - PCS at 5 kW/kg for both.
  - Every kW of supercap loss heat or SMES cryo wall-plug is charged 15 kg/kW (solar plus radiator).
  - SMES cryocoolers are assumed to last 10 yr, and SMES has no wear-out.
- **Correction to L07.** The supercap's heat-transport loop (THERM kg/kW, already charged on the ground) is now charged in orbit too. That takes the central supercap from 51.1 to **52.3 t**.
- **Supercap central design.** Oversized ×6.96 and derated to 0.80 V_R, with 0 replacements and 231 kW of loss heat, giving 0.77 kJ/kg installed.
- **Not reconciled with L09.** L09's 32.9 t uses a different module (Maxwell BMOD0063), a calendar law that doubles per 0.15 V, and Miner damage on the rainflow of the real trace instead of 5e6 full swings/yr. Its own k = 1 case is 123 t. I did not merge the two aging models. On the L09 basis the answer below would be closer; see the caveats.

## SMES variants (DE, objective = mass alone, both quench-detection options, best feasible)

| Variant | Mass t | kJ/kg | Structure t | σ p99 MPa | B_peak T | Binding | Credit needed |
|---|---|---|---|---|---|---|---|
| welded (model.py) | 66.4 | 0.60 | 47.3 | 65 | 7.0 | weld fatigue / fits_inner_leg | none |
| **ring_rt** (L01 forged ring, RT S-N, joints) | **35.9** | **1.12** | 23.4 | 157–159 | 9.1–9.5 | base-metal fatigue | none |
| ring_cryo (S-N × 4 K/RT UTS) | 22.0 | 1.82 | 11.5 | 372 | 10.7 | base fatigue / n envelope | ASSUMED 4 K credit |
| cfrp (tension half CFRP ≤ 400 MPa, forged compression half) | 24.0 | 1.67 | 13.6 | 158 | 10.0 | n envelope / compression-half fatigue | ASSUMED composite |

Every variant carries about 7 t outside its structure: PCS 4.0 t, cryocoolers 3.0 t and power/radiator 0.3 t. On top of that come the winding and cryostat: 3–12 t.

The forged ring halves the welded mass. It does so by replacing the IIW FAT90 weld limit (a 49 MPa range at 5e7 cycles) with base-metal fatigue at Kf 1.5.

## Monte Carlo (400 draws, `results.json`)
**What is sampled.**
- Supercap: the L07 bands (k 1–2, N_full, the voltage-life laws, v_min 0.70–0.85, thermal kg/kW).
- Shared between both technologies: power/radiator 10–25 kg/kW and PCS 3–8 kW/kg.
- SMES-only: SPACE_STATIC 0.15–0.40, cryostat 10–25 kg/m², flight cryocooler 15–40 kg/W.

SMES designs stay at their central optimum, which is conservative for SMES.

| Variant | SMES t | Supercap / SMES (central) | P(SMES wins) | Ratio p10 / p50 / p90 |
|---|---|---|---|---|
| welded | 66.4 | 0.79 | **6 %** | 0.67 / 0.76 / 0.92 |
| **ring_rt** | 35.9 | **1.46** | **100 %** | 1.24 / 1.39 / 1.69 |
| ring_cryo | 22.0 | 2.37 | 100 % | 1.98 / 2.26 / 2.78 |
| cfrp | 24.0 | 2.18 | 100 % | 1.83 / 2.07 / 2.55 |

- Supercap lifetime mass, p10/50/90: 44.6 / 50.1 / 60.9 t.
- Supercap lifetime mass against its fade exponent k: 54.4 t at k = 1, falling to 45.7 t at k = 2.
- k is the strongest single driver (corr −0.54).

## Uncertainties the Monte Carlo does not sample (`sensitivity.py`, ring_rt re-optimised for each)

| Case | ring_rt t | Supercap / SMES |
|---|---|---|
| central | 35.9 | 1.46 |
| production-tape Ic (Kim fit × 0.5; L04) | 35.7 | 1.47 |
| notch factor Kf 2.0 (vs 1.5) | 43.7 | 1.20 |
| stress margin 1.30 (vs 1.15) | 38.7 | 1.35 |
| **all three together** | **48.1** | **1.09** |

**Production Ic** doubles the tape (144 → 280 km) but barely moves the mass, because tape is light. It is a cost problem, not a mass problem: capex rises to $27.5M.

## Cost (10-yr TCO including launch)
| | Capex | TCO before launch |
|---|---|---|
| ring_rt SMES | $19.3M | $23.3M |
| Supercap | $11.6M | $12.2M |

Adding launch at the Falcon Heavy list price of ~$1,500/kg gives **SMES $77M vs supercap $91M**. SMES wins on total cost when launch is above **~$680/kg**. At Starship-target prices (~$200/kg), the supercap is cheaper.

## Verdict: **survives under the kill criterion, on the credit-free variant, narrowly at the worst corner**
- **Weld-free SMES wins** on orbital lifetime launched mass with no assumed material credit: ring_rt at 1.46× central, P = 100 %. It stays ahead under each unsampled stressor individually (1.20–1.47×). With all three adverse at once the margin falls to **1.09×**.
- **Welded SMES loses**: 0.79×, P = 6 %. That reverses L07's "SMES wins orbit in 89 % of draws". L07 was computed against the old 43 t welded baseline; with the corrected stress fit, the welded design is 66 t. The win now belongs to the weld-free architecture, not to SMES as such.
- **With the 4 K S-N credit or a CFRP case** the lead is about 2.1–2.4×, but each rests on an ASSUMED material property (see the test list).
- **Duty.** The win holds at the orbital duty because the supercap must oversize ×7 and derate to 0.8 V_R to survive 5e7 cycles. At low cycle counts the supercap's 6–10 kJ/kg module density returns and SMES loses; L07 puts the crossover near 3e6 cycles/yr.

**Caveats that could flip it**
1. **The ring architecture has no FE of its own.** Its stress comes from the welded-case fit, which assumes the same channel cross-section. Kf, the cover-seam bolt leak (10 %), the joint mass and fretting at the wedged legs are all ASSUMED (L01).
2. **The supercap aging basis.** On L09's rainflow/Maxwell basis the central supercap is 32.9 t, below ring_rt's 35.9 t (although L09's k = 1 case is 123 t). Whether the real duty looks like 5e6 full swings/yr or like the AI rainflow trace decides this. L07 found the real trace is 0.8–2.5× easier on supercap life.
3. **Space constants are ASSUMED.** They are sampled, but the bands themselves are guesses. Flight 20 K cryocoolers at 15–40 kg/W and no vacuum vessel are the important ones.
4. **Not priced, and favouring SMES:** a vacuum/radiation enclosure for the supercap bank. **Not priced, and favouring supercaps:** SMES quench and fault handling in orbit, and the dipole torque (8e4 A·m² residual for the toroid; L10).

## What it would take to test for real
1. Code_Aster on the ring_rt optimum with the real channel, fillet radius, bolted cover seam and wedged legs: Kf, seam load and fretting.
2. A room-temperature and 77 K S-N campaign on forged 316LN ring stock, notched at Kt 1.5–2, out to 5e7 cycles.
3. A supercap cycling test at 0.8 V_R and the orbital depth (D ≈ 0.14) to 1e7 cycles, which settles k and whether 52 t or 33 t is right.
4. Flight-cryocooler kg/W and radiator kg/kW from real hardware.

Files: `combined.py` (`opt` → `smes.json` / `smes_all.json`; `mc` → `results.json`), `sensitivity.py` → `sensitivity.json`, plus logs.
