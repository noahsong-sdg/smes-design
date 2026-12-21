# Steelman levers: summary

The AI-smoothing costs in the lever files use an earlier cost model. They are not the present result. `integrated/economics` and `integrated/architectures/RESULTS.md` give the present costs.

Each lever was run by a separate agent against the integrated model, with a kill criterion stated before any computation. Details are in each folder's RESULTS.md.

| # | Lever | Verdict | Headline |
|---|---|---|---|
| 1 | Weld-free structure (monolithic forged rings) | survives | RT S-N: navy 1.12 → 1.41, orbital 0.89 → 1.53 kJ/kg; with 4 K credit (ASSUMED UTS-ratio scaling) navy 2.04 (4.9 t), orbital 2.08 (19 t); bolted segmented cases killed |
| 2 | Force-balanced / virial-limit coils | narrow survivor, inconclusive as engineering | navy 1.1 → 2.2–3.0 kJ/kg at weld-limited stress; non-structure mass floor caps it near 4.1 kJ/kg; helical dipole ~15x Earth field at 10 m; VLC reported unstable |
| 3 | Tape as structure | killed | +0–5 %; tape sits at 0.02–0.04 % strain, but the case is bending-dominated and loose tape only carries tension |
| 4 | High field 15–20 T | killed | best 3.6 kJ/L vs supercap module 5.4 kJ/L; inner leg runs out of room |
| 5 | Cost curves | inconclusive (killed on central forecasts) | SMES ties at $3–5/m tape (4 mm) vs forecast $9–18/m; tape is only 14–21 % of TCO, PCS is the largest line |
| 6 | Warmer / free cooling | killed | cryo is 5.5 % of TCO, 13 % of orbital mass; 20 K stays best; passive cooling infeasible in LEO |
| 7 | Cycle life vs competitors | mostly killed; orbital narrow win | life-sized supercap falls to 0.6–0.9 kJ/kg system; SMES has the lower orbital lifetime mass at central values, loses ai_smoothing and navy |
| 8 | Multi-use magnet | killed in orbit, inconclusive on the ground | radiation shielding credit only ~0.5 t; ground value hinges on sag ride-through above ~$7/kW-yr |
| 9 | Hybrid SMES + supercap | killed | pure supercap beats the best hybrid ($8.1M vs $20.9M; 32.9 vs 36.4 t); hybrid is only a hedge if supercap shallow-cycle fade is bad |
| 10 | New topologies | material is the lever | CFRP structure gives ~2.9–3.2 kJ/kg in every topology (3.4x); ~12 t non-structure floor remains |

## Cross-cutting findings
1. **The fair comparison is life-sized competitors, not fresh modules.** L07 and L09 both find that a supercap sized for 20 years of 5e6 swings a year falls to ~0.6–1.2 kJ/kg at system level, against the 7–10 kJ/kg module figure. Earlier claims of "SMES 5–8x heavier" were against fresh modules and overstate the gap.
2. **The biggest unknown on the competitor side** is supercap shallow-cycle fade (the depth exponent k). It flips the orbital verdict (L09: 123 t vs 42.5 t at k=1). Cycling cells at 0.8 V_R and 1–15 % depth for ~1e7 cycles, about two months at 2 Hz, is the cheapest experiment that settles both apps.
3. **Combined case to run next:** L01 weld-free orbital (~1.5–2.1 kJ/kg) against L07/L09 life-sized supercaps (~0.6–1.2 kJ/kg) would put SMES ahead in orbit, if 4 K fatigue credit and supercap fade both hold. Run it on one consistent mass basis before claiming it.
4. **The real SMES lever is the structure material and topology** (L10, L02), not cost, cooling or field. The next combination to run is a CFRP force-balanced coil with the tape sharing load.
5. **Model corrections found by the levers (to apply):**
   - The Kim Ic fit is about 2x production tape, so tape cost roughly doubles (L04).
   - Every navy point, the baseline included, sits outside the stress-fit anchors; a conservative continuation takes navy from 8.9 to 12.9 t (L04). The B4 Code_Aster run is the check.
   - There is no converter-loss term (L05).
6. **Agents disagree on supercap TCO** ($8.1M L09, $20.4M L07, $23M L05), mainly over rainflow vs full-swing aging and downtime. Reconcile before quoting a number.

## Update after Code_Aster B4 (navy optimum)
The 2-anchor stress fit that all levers used under-predicted the navy case by 1.58x (139.5 vs 88 MPa). With B4 as a third anchor, the weld-limited baselines get heavier:
- navy 8.9 -> 11.8 t
- orbital 44.8 -> 57.6 t
- ai_smoothing TCO +1 %

The levers that remove weld fatigue (L01, L10 CFRP) gain relative to this heavier baseline. The absolute kJ/kg they report for steel-case variants is optimistic by a similar factor. See sim/phaseB4_navy/RESULTS.md.

## Update after Code_Aster B5 (orbital optimum, fourth anchor)
The three-anchor fit predicted 65.0 MPa at the orbital optimum; Code_Aster gave 74.3 (fit 12.5 % low; weld SF 0.95 p99 at 5e7 cycles).

Leave-one-out over four anchors showed the pa/a term was carried by B4 alone. A (pr/a) form replaces it: residuals within 1 %, leave-one-out within 7 %.

Re-optimised inside the anchor envelope (now including 17–24 coils):
- navy 11.6 t
- orbital 56.1 t
- ai_smoothing TCO $26.1M
- energy_10MJ TCO $5.56M

The B4-era conclusions above hold. See sim/phaseB5_orbital/RESULTS.md and integrated/stress_fit_cv.py.

## Update after Code_Aster B6 (deep pack, fifth anchor)
The four-anchor (pr/a) fit predicted 111 MPa at pr/a 0.30; Code_Aster gave 132.6 (16 % low). That is the third blind under-prediction in a row (x1.58, x1.14, x1.19).

The model now uses:
- the (pr/pa) form, best of nine by leave-one-out (rms 9 %, worst 17 %)
- a 1.15 stress margin

Design basis (integrated/optimize.json):

| App | Result |
|---|---|
| navy | 13.2 t |
| orbital | 66.3 t |
| ai_smoothing TCO | $26.7M |
| energy_10MJ TCO | $5.21M |

Relative to the mass the levers were run against (navy 8.9 t, orbital 44.8 t), steel-case navy is about 1.5x heavier and orbital about 1.5x heavier. That strengthens the relative case for the weld-free and CFRP levers (L01, L10) and weakens every steel-case kJ/kg figure above. See sim/phaseB6_deeppack/RESULTS.md.

## L11 combined orbital case (one mass basis, five-anchor model)
Supercap (L07 engine, plus the heat loop it left out in orbit): 52.3 t lifetime.

| SMES variant | Mass | Supercap / SMES | P(SMES wins) |
|---|---|---|---|
| welded | 66.4 t | 0.79x | 6 % |
| weld-free forged ring, RT S-N (no credits) | **35.9 t** | **1.46x** | 100 % |
| 4 K credit | 22.0 t | 2.4x | |
| CFRP | 24.0 t | 2.2x | |

- The ring stays ahead under production Ic, Kf 2.0 and margin 1.30 individually (1.20–1.47x). With all three at once it is 1.09x.
- It wins on 10-yr cost too when launch is above about $680/kg.
- The welded result reverses L07's orbital win: the win belongs to the weld-free architecture.
- The open risks are:
  - the ring's own FE (Kf, seam, fretting)
  - the supercap aging basis (L09's rainflow basis gives 32.9 t)

**Ring FE update (sim/phaseB7_ring).**
- **What held.** The stress fit holds for the ring body (0.96), and the fillet is not the hot spot.
- **What L01 missed.** The bolted cover seam must carry longitudinal shear. At 5 d pitch and μ 0.2 it would slip every cycle.
- **Revised result.** With a slip-critical seam and its fatigue detail (EN 1993-1-9 112/160, ASSUMED), ring_rt is **42.6 t, 1.23x**.
- **Weaker joints.** Fitted bolts in bearing give 1.11x (P 72 %). With a 1.30 margin and production Ic as well, 1.02x (P 39 %), which fails the kill criterion.
- **The deciding test.** Fatigue of a preloaded bolted 316LN seam at 5e7 cycles is now the test that decides it (31–47 t).
- **Seam friction run (B7 section 5).** The slip-critical seam holds at μ 0.3: no gross slip, cyclic slip ≤ 2.3 µm, kill rule not triggered.
  - Prying cuts its margin from 1.25 to 1.19.
  - At μ 0.2 the same joint slips grossly, so a certified cold slip factor ≥ 0.3 joins the test list.
  - Wedged-leg fretting is still unmeasured.

See L11_combined_orbital/RESULTS.md.
