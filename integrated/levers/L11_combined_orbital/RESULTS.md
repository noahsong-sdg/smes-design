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

## FE update: the ring architecture in Code_Aster (sim/phaseB7_ring, added after the verdict below was first written)
The ring_rt optimum was run with its own geometry: channel, 10 mm fillets, bolted cover seam and wedged nose on a bucking cylinder. Results:
- **Stress fit.** It holds for the ring body: p99 132.8 MPa against the 137.9 MPa bare fit (0.96).
- **Fillet.** It is not the hot spot. The body's worst local SF is 1.34, against the 1.00 that L01's Kf 1.5 × margin 1.15 assumed. So the body was conservatively rated (effective Kf 1.29 on the bare fit).
- **Seam leak.** The 10 % leak into the bolts is confirmed at 10.3 %, and bolt tension SF is 1.40.
- **What L01 missed: seam shear.** The cover is a box-beam flange, so the seam carries longitudinal shear: q = 0.160 σ_fit t, 102 kN per bolt at 5 d pitch. Friction at μ 0.2 holds 49 kN, so L01's seam would slip every cycle (40 µm frictionless). Carrying the shear in bearing fails at the holes (local SF 0.37 min, 0.79 at the 1st percentile).
- **Slip-critical seam.** The bolt density needed is μ(1 − 0.15) Fp ≥ 1.25 V, with pitch ≥ 3 d. The gross section along the bolt lines then governs at an effective **Kf 1.77**. This includes KJ = 1.43, the EN 1993-1-9 ratio of plain plate (detail 160) to a slip-resistant joint (detail 112), ASSUMED to transfer to forged 316LN.
- **Wedged leg.** It slides up to 81 µm per cycle in the frictionless upper bound. There is no fretting knockdown in the numbers below; nose SF is 1.39 before any.

**Friction run on the seam (B7 section 5, added later).** The slip-critical seam was run as a periodic strip with Coulomb friction, bolt preload and 3 load cycles. It was solved exactly on the interface (`ss_dual.py`) because Code_Aster friction would not converge.
- **μ 0.3: holds.** There is no gross slip (utilisation 0.84). Cyclic slip range is 0.65 µm p95 and 2.3 µm max, so the kill rule (> 10 µm over > 5 %) is not triggered. Ratchet after cycle 2 is 0.04 µm, below the fretting regime.
- **Blind prediction partly wrong.** Stick area at I0 is 8.6 %, not > 70 %. The interface slips once (bedding, ≤ 20 µm) and then cycles elastically.
- **Prying.** It removes 6 % of the clamp, so the rule's 1.25 is really **1.19**. No gross slip needs μ ≥ 0.25.
- **μ 0.2 on the same 2-row joint: gross slip**, as the hand rule predicts. It would go into bearing, which fails at the holes.
- **The table below stands.** The μ 0.3 row needs a faying surface certified at μ ≥ 0.3 cold. If only μ 0.2 can be certified, the μ 0.2 row (42.9 t) applies.
- **Wedged-leg fretting is still unmeasured.** The full-coil friction run was stopped as non-viable.

ring_rt re-optimised with these rules (`fe_update.py`, `fe_update.json`). The Monte Carlo uses the same 400 draws (`fe_update_mc.py`, `fe_update_mc.json`); the first row reproduces the original MC exactly.

| Case | ring_rt t | t_case mm | σ MPa | Supercap / SMES | P(SMES wins) | Ratio p10 / p50 / p90 |
|---|---|---|---|---|---|---|
| L01 basis (as first published) | 35.9 | 39.2 | 159 | 1.46 | 100 % | 1.24 / 1.39 / 1.69 |
| FE-calibrated, slip-critical seam μ 0.3, margin 1.00 | 38.2 | 42.3 | 133 | 1.37 | 100 % | 1.16 / 1.30 / 1.59 |
| **FE-calibrated, slip-critical seam μ 0.3, margin 1.15** | **42.6** | 46.3 | 133 | **1.23** | **97 %** | 1.04 / 1.17 / 1.42 |
| same, μ 0.2 (more bolt rows) | 42.9 | 44.1 | 133 | 1.22 | 96 % | 1.04 / 1.16 / 1.41 |
| no joint knockdown (KJ 1.0), margin 1.00 | 31.1 | 32.5 | 184 | 1.68 | 100 % | 1.42 / 1.60 / 1.95 |
| fitted bolts in bearing (KJ 1.78 = 160/90), margin 1.15 | 47.1 | 55.0 | 108 | 1.11 | 72 % | 0.95 / 1.06 / 1.29 |
| adverse: KJ 1.78, margin 1.30, production Ic | 51.3 | 54.9 | 108 | **1.02** | **39 %** | 0.87 / 0.97 / 1.18 |

The new design basis is the bold row. The 1.15 margin is kept because it covers fit error at other geometries, and the optimum moves (t 39 → 46 mm).

**Notes on the cases.**
- **Kf held fixed.** Each case holds its effective Kf constant while the optimiser moves the design; the Kf values were calibrated at one point.
- **Seam cost.** The slip-critical seam costs about 2 t of bolts and lip. The rest of the increase is a thicker case, because the seam detail binds rather than the body.
- **Launch-price crossover.** At ~$1,500/kg launch, SMES still wins on 10-yr total cost at 42.6 t. The crossover rises from ~$680/kg to roughly **$1,150/kg**. This is estimated from the mass change; capex is not recomputed.

**Revised verdict: survives, on a thinner margin, and now rests on a specific joint.**
- **Win holds.** Weld-free SMES still wins at 1.23× central with P = 97 %.
- **Joint dependence.** That needs the cover seam to be a slip-critical preloaded joint, about 2.5× L01's bolt density at μ 0.3, and its fatigue knockdown to be no worse than EN 1993-1-9's 112/160.
- **Fitted bolts.** If the seam instead behaves like fitted bolts in bearing, the margin is 1.11× (P 72 %).
- **Worst corner.** With that and a 1.30 margin, it is a **coin flip (1.02×, P 39 %), which fails the kill criterion**.
- **Joint as the pivot.** The question has moved from "is Kf 1.5 right?" to "what is the fatigue strength of a preloaded bolted seam in forged 316LN at 5e7 cycles?". The swing between KJ 1.0 and 1.78 is 31 → 47 t, larger than any other single uncertainty in this study.

## Verdict as first published (before the ring FE; superseded by the FE update above)
**Survives under the kill criterion, on the credit-free variant, narrowly at the worst corner.**
- **Weld-free SMES wins** on orbital lifetime launched mass with no assumed material credit: ring_rt at 1.46× central, P = 100 %. It stays ahead under each unsampled stressor individually (1.20–1.47×). With all three adverse at once the margin falls to **1.09×**.
- **Welded SMES loses**: 0.79×, P = 6 %. That reverses L07's "SMES wins orbit in 89 % of draws". L07 was computed against the old 43 t welded baseline; with the corrected stress fit, the welded design is 66 t. The win now belongs to the weld-free architecture, not to SMES as such.
- **With the 4 K S-N credit or a CFRP case** the lead is about 2.1–2.4×, but each rests on an ASSUMED material property (see the test list).
- **Duty.** The win holds at the orbital duty because the supercap must oversize ×7 and derate to 0.8 V_R to survive 5e7 cycles. At low cycle counts the supercap's 6–10 kJ/kg module density returns and SMES loses; L07 puts the crossover near 3e6 cycles/yr.

**Caveats that could flip it**
1. **The ring architecture has no FE of its own.** Its stress comes from the welded-case fit, which assumes the same channel cross-section. Kf, the cover-seam bolt leak (10 %), the joint mass and fretting at the wedged legs are all ASSUMED (L01). *Now done (B7), see the FE update. Seam friction now done too: it holds at μ 0.3. Still open: the seam joint's fatigue detail, its cold slip factor, and fretting at the wedged legs.*
2. **The supercap aging basis.** On L09's rainflow/Maxwell basis the central supercap is 32.9 t, below ring_rt's 35.9 t (although L09's k = 1 case is 123 t). Whether the real duty looks like 5e6 full swings/yr or like the AI rainflow trace decides this. L07 found the real trace is 0.8–2.5× easier on supercap life.
3. **Space constants are ASSUMED.** They are sampled, but the bands themselves are guesses. Flight 20 K cryocoolers at 15–40 kg/W and no vacuum vessel are the important ones.
4. **Not priced, and favouring SMES:** a vacuum/radiation enclosure for the supercap bank. **Not priced, and favouring supercaps:** SMES quench and fault handling in orbit, and the dipole torque (8e4 A·m² residual for the toroid; L10).

## What it would take to test for real
1. ~~Code_Aster on the ring_rt optimum with the real channel, fillet radius, bolted cover seam and wedged legs~~ (done, B7). Next:
   - ~~a friction run for real seam slip~~ (done for the seam, B7 section 5: ≤ 2.3 µm at μ 0.3). Wedged-leg slip is still open; the full-coil run was not viable, so next is the condensed dual solve on the nose contact.
   - a slip-factor test of the chosen 316LN faying surface at 20 K (needs μ ≥ 0.3 certified; 0.25 is the floor)
   - a slip-factor and fatigue test of a preloaded 316LN bolted seam coupon to 5e7 cycles, which settles KJ (31–47 t)
2. A room-temperature and 77 K S-N campaign on forged 316LN ring stock, notched at Kt 1.5–2, out to 5e7 cycles.
3. A supercap cycling test at 0.8 V_R and the orbital depth (D ≈ 0.14) to 1e7 cycles, which settles k and whether 52 t or 33 t is right.
4. Flight-cryocooler kg/W and radiator kg/kW from real hardware.

Files: `combined.py` (`opt` → `smes.json` / `smes_all.json`; `mc` → `results.json`), `sensitivity.py` → `sensitivity.json`, `fe_update.py` → `fe_update.json`, `fe_update_mc.py` → `fe_update_mc.json`, plus logs.
