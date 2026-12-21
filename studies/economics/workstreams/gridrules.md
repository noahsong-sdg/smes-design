# Grid rules: storage needs and SMES vs supercapacitor cost

Code: `src/smes/integrated/economics/ws_gridrules.py` (`main`, `main(families=('ramp',))`, `reconcile`). Outputs: `evidence/ws_gridrules.json`, `ws_gridrules_ramp.json`, `ws_gridrules_reconcile.json`.

**Short answer.** At 20 MW, no grid rule makes SMES clearly cheaper: the two are within about $1.5M on every usable rule. At 100 MW, an NbTi coil built near materials cost wins on most rules. That win holds only below a break-even magnet factor of 1.6–3.2. A REBCO coil, or a built coil (the work breakdown in `wbs.py` points to about 4x materials), loses.

## 1. Audit: what had already been run

| Rule type | Before this workstream |
|---|---|
| Low-pass corner | Yes. 0.2 Hz central; 0.01–1 Hz with ramp 2–20 MW/s (`sensitivity.py`); 0.003–0.5 Hz with ramp 0.1–20 MW/s (`wide_band.py`); 0.02–0.2 Hz (`crossover.py`); 0.2 vs 0.05 Hz (`global_sensitivity.py`) |
| Ramp limit | Only together with a low-pass filter (same grids). Never a pure MW/min or %/min rule |
| Peak-to-peak band | Yes, one rule only: ERCOT draft, 10 MW in any 5 s window, five readings (`sensitivity.py`, `wide_band.py` at 5–200 MW) |
| Frequency band ("no content in f1–f2") | Never |
| Peak-to-peak as a % of site | Never |
| Flicker (Pst) | Never |
| Analytic energy check | Never |

`evidence/sensitivity.json` prices SMES with `ai_smoothing.smes_opt` ($27.5M on the central duty). The headline in RESULTS.md uses `global_sensitivity.one` ($18.84M for REBCO, $16.8M for NbTi). Do not mix numbers from the two.

## 2. Real rules found (December 2026)

| Rule | Status | Source |
|---|---|---|
| ERCOT NPRR 1191: ramp down ≤ min(5 % of peak, 20 MW/min), ramp up ≤ min(2 %, 8 MW/min) for large loads that are not controllable | 2023 draft; I found no evidence it was adopted | [TBC comments](https://www.ercot.com/files/docs/2023/08/28/TBC%20Comments%20on%201191NPRR%20and%20256NOGRR.pdf) |
| ERCOT large-load power variation: 10 MW per 5 s (0.1–55 Hz band, per the 19 Jun 2026 working-group (LLWG) material) | Draft NOGRR, planned for Sep/Oct 2026 | [ERCOT interconnection update, Sep 2026](https://www.ercot.com/files/docs/2026/09/07/10-Interconnection-and-Grid-Analysis-Update.pdf) |
| ERCOT NOGRR 282 | Ride-through only, effective 1 Aug 2026 | same ERCOT material |
| NERC Large Loads Task Force guideline | The draft has an oscillation-mitigation section; I found no numeric limit | [LLTF work plan](https://www.nerc.com/comm/RSTC/LLTF/LLTF%20Work%20Plan.pdf); [PNNL RATLLE](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-39459.pdf) |
| PJM | Ride-through now; ramp-rate rules planned for Q1 2027 | [PJM Planning Committee, Oct 2026](https://www.pjm.com/-/media/DotCom/committees-groups/committees/pc/2026/20261006/20261006-item-07-a---1-lcl-ride-through-requirements-background---presentation.pdf) |
| EirGrid MPID345 | Ride-through, active-power recovery and RoCoF; no ramp limit | [EirGrid/SONI Nov 2025](https://cms.eirgrid.ie/sites/default/files/publications/MPID345-Large-Demand-Facility-Fault-Ride-Through-Issue-and-Proposed-Solutions-EirGrid-and-SONI-Information-Paper-November-2025.pdf) |
| IEC TR 61000-3-7 flicker | HV planning level Pst 0.8 (from memory, **not verified**) | [IEC](https://webstore.iec.ch/publication/4156) |
| 0.5 Hz forced-oscillation mode | A study case, not a rule | arXiv:2611.03436 |

No body has yet adopted a frequency-band rule. The band rows below are what-if cases.

## 3. Method

- **Load (sourced in the project):** the `ai_smoothing` synthetic trace, with rack capacitors on.
  - Swing per iteration: 14.5 MW at 20 MW.
  - Checkpoint step: 11.5 MW.
  - 60 s dip: 12.8 MW.
  - The 100 MW site is that trace times 5, as in `ridethrough.py`. Absolute limits (MW, MW/s) stay absolute.
- **Rules:**
  - Ramp-only: the grid follows the load as fast as the ramp limit R allows. The gain that returns the store to its middle charge is chosen per rule from 0.003–3 /s, for the least stored energy (judgement).
  - Low-pass: the existing controller, with no ramp limit.
  - Band: the store takes a causal 2nd-order band-pass of the load.
  - Peak-to-peak (pp): the highest low-pass corner that meets the limit.
  - Flicker: a weak 34.5 kV bus (300 MVA, X/R 3) with 0.6 % voltage change allowed gives about 5.7 MW pp (**guess**). On a strong 138 kV bus about 180 MW is allowed, so flicker does not bind there.
- **Costs:** `global_sensitivity.one` at central constants. NbTi 4 K is the default; REBCO 20 K is used in the reconcile run. Supercap: $12k/kWh, k 1.5. Optimiser: differential evolution, 40 iterations (central runs use 80; noise about ±$1M at 100 MW).
- **Analytic energy (judgement formulas):**
  - Ramp: max(ΔP²/2R, capped at ΔPτ − Rτ²/4 for the 60 s dip; ΔP_cycle·T/4 when the grid cannot follow the 1.2 s cycle).
  - Low-pass: ΔP/ω·(1 − e^(−ωτ)), with ω = 2π·1.3·fc.
  - Band-stop: ΔP/(2π f_low).

## 4. Results, 20-yr cost in $M (E is the raw trace swing; designs use 1.5x E)

### 20 MW

| Rule | E trace / analytic, MJ | NbTi SMES | Supercap | Difference |
|---|---|---|---|---|
| ramp 0.1 MW/s | 1054 / 676 | 28.6 | 28.3 | +0.3 |
| ramp 1 MW/s | 192 / 82 | 22.1 | 21.2 | +1.0 |
| ramp 10 MW/s | 22.5 / 8.2 | 19.1 | 19.0 | +0.2 |
| ramp 30 MW/s | 8.4 / 2.7 | 14.5 | 14.9 | −0.4 |
| ramp 1 %/min | 4888 / 763 | 58.5 | 83.1 | −24.6* |
| ramp 10 %/min | 1002 / 735 | 30.7 | 31.5 | −0.8 |
| ramp 20 MW/min (NPRR 1191 draft) | 670 / 245 | 34.4 | 33.1 | +1.3 |
| low-pass 0.01 Hz | 200 / 155 | 23.3 | 21.9 | +1.4 |
| low-pass 0.1 Hz | 26 / 16 | 17.1 | 17.0 | +0.2 |
| low-pass 1 Hz | 3.0 / 4.3 | 11.7 | 11.6 | +0.1 |
| no content 0.1–2 Hz | 20.4 / 20.3 | 15.9 | 15.9 | +0.1 |
| no content 0.3–0.7 Hz (notch at the 0.5 Hz mode) | 5.8 / 6.8 | 9.1 | 8.5 | +0.6 |
| no content 0.05–5 Hz | 39 / 41 | 19.0 | 18.5 | +0.4 |
| ERCOT 10 MW pp / 5 s | 89 / – | 20.0 | 19.0 | +1.0 |
| flicker, weak bus | 173 / – | 22.6 | 21.3 | +1.3 |
| pp ≤ 5 % or 2 % of site | no complying low-pass corner | – | – | – |

\*At 1 %/min the storage holds about 1.4 MWh. At that size, a battery (outside this table) is the real competitor.

### 100 MW, NbTi bottom-up (magnet factor 1)

| Rule | E trace / analytic, MJ | NbTi SMES | Supercap | Difference |
|---|---|---|---|---|
| ramp 1 MW/s | 4085 / 2931 | 125.4 | 143.0 | −17.6 |
| ramp 10 MW/s | 615 / 204 | 116.6 | 122.1 | −5.5 |
| ramp 30 MW/s | 186 / 68 | 95.7 | 101.6 | −5.9 |
| ramp 20 MW/min | 5614 / 3531 | 119.5 | 145.3 | −25.8 |
| low-pass 0.1 Hz | 131 / 78 | 79.6 | 85.9 | −6.2 |
| low-pass 1 Hz | 15 / 22 | 61.7 | 65.9 | −4.2 |
| no content 0.1–2 Hz | 102 / 102 | 71.9 | 77.9 | −6.0 |
| no content 0.3–0.7 Hz | 29 / 34 | 39.2 | 40.6 | −1.4 |
| ERCOT 10 MW pp / 5 s | 2015 / – | 105.5 | 115.2 | −9.7 |
| flicker, weak bus | 2794 / – | 100.1 | 112.7 | −12.6 |

The 20 MW and 100 MW ramp rows come from the fixed ramp follower. Of the 100 MW ramp rows, only the 1 %/min row is from the first run; the slow-ramp rows were not re-checked by the reconcile run (see Caveats).

## 5. Reconcile with ridethrough's +$15M SMES loss (100 MW)

| Rule (E raw, MJ) | REBCO mf 1 | NbTi mf 0 | NbTi mf 1 | NbTi mf 2 | NbTi mf 4 | Supercap | Break-even NbTi magnet factor |
|---|---|---|---|---|---|---|---|
| ERCOT 10 MW pp (2015) | 142.7 | 84.3 | 105.5 | 121.2 | 147.5 | 115.2 | **1.62** |
| low-pass 0.1 Hz (131) | 88.1 | 74.9 | 79.6 | 82.7 | 88.0 | 85.9 | **3.19** |
| notch 0.3–0.7 Hz (29) | 42.6 | 37.5 | 39.2 | 40.6 | 42.8 | 40.6 | **2.05** |
| ridethrough duty, 0.2 Hz + 10 MW/s (635) | 139.7 | 106.9 | 119.2 | 126.7 | 140.2 | 124.3 | **1.67** |

**Cause of the conflict: the conductor.** Neither the duty nor the optimiser explains it.
- Duty: the ridethrough duty gives 635 MJ × 1.5 = 952 MJ, which matches `ridethrough.py`'s 949 MJ.
- With REBCO, this code gives SMES − supercap = +$15.4M, which reproduces ridethrough's +$15M.
- With NbTi at materials cost, the same duty gives −$5.1M.

So the 100 MW "wins" are wins for NbTi at materials cost only.

**What a built coil would cost.** For the 103 MJ central coil, `wbs.py` gives a first-unit median of $4.5M, against $1.05M bottom-up. That is about a 4x magnet factor (judgement: the magnet factor does not scale tape, so the match is rough). At magnet factor 4, SMES loses on every rule above by $2–32M. A 100-unit build at about $2.4M (about 2.3x) would still lose on the ERCOT and ridethrough duties, roughly tie on the notch, and win only on low-pass 0.1 Hz.

## 6. Analytic vs trace

- **Band-stop:** ΔP/(2π f_low) fits the trace within 1–17 %. The low edge of the band sets the energy.
- **Low-pass:** the formula is 20–45 % low at 0.01–0.3 Hz, because the store-recharge loop and overlapping events add energy.
- **Ramp:** ΔP²/2R is 1.3–6x low (and 2.3–3.3x low for the fast ramps above 1 MW/s). A grid limited only by ramp follows the uneven compute/idle square wave unevenly, so it pumps net energy into the store every 1.2 s. Use the trace numbers.

## Caveats

- One synthetic trace, with no measured trace. The 100 MW case is that trace scaled linearly, so all jobs stay in step, which is the worst case for absolute limits.
- Optimiser at 40 iterations: about ±$1M at 100 MW. Rows within ±$1.5M are ties.
- Flicker inputs are guesses, and a STATCOM supplying reactive power is likely a cheaper fix than active-power storage. The ramp recharge-gain sweep is judgement. Batteries are left out, though they matter for the ramp rows above 1 GJ.
- The 100 MW ramp rows in section 4 for 0.1 and 0.3 MW/s and for 10 %/min were not re-checked by the reconcile run.
