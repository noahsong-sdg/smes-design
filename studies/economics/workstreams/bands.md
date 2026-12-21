# Workstream: wide-band uncertainty runs

Code: `src/smes/integrated/economics/ws_bands.py`. Run (about 1 h on an idle 10-core machine; it took 5 h under the load of the parallel workstreams):

    smes study run ws_bands --output-dir /abs/new-dir        # or: python -m smes.integrated.economics.ws_bands /abs/new-dir

Size and limits come from environment variables (spawned workers can't see changes made in memory): `SMES_BANDS_N`, `SMES_BANDS_N_WIDTH`, `SMES_BANDS_MAXITER`, `SMES_BANDS_TIMEOUT_S`, `SMES_WORKERS`. A pool that stalls now raises a timeout instead of hanging.

Outputs: `ws_bands.json`, `ws_bands.log`, and caches (`library.pkl`, `rows_w*.pkl`, `check.pkl`) in the output directory. A rerun in the same directory reuses the caches. This edition's result is `evidence/ws_bands.json`. An independent rerun at n = 1,200 (400 per narrower band) gave P(SMES cheaper) 10.5 % and EVPI $2.3M on the wide bands, against 10.6 % and $2.7M here; at narrower widths the two runs differ by up to 5 points (n = 400 there), so read those rows to about ±5 points. The rerun's 40-sample check against the full optimizer: surrogate SMES cost a median 0.6 % high (90th percentile 5.9 %, worst 14 %), no winner flips; in 7 of 40 the surrogate came out slightly *lower*, so it does not strictly overstate SMES cost: the full optimizer is itself not exact.

## What `wide_band.py` is, and why it is not in the rebuild

`wide_band.py` is the older **NbTi** sweep. It answers a different question: which vendor answers would flip the result. It samples about 600 points and runs two full solenoid optimisations per sample. One uses the bottom-up magnet cost. The other uses the median and 5 % cost of the 34 built magnets. Each sample takes minutes, so the sweep takes hours. It writes resumable rows into a sealed "edition" directory, with a hash of the code that produced them. That is why it needs `--run-dir` and why the rebuild skips it. It describes the historical NbTi design. It does not use the current REBCO baseline, it has no lockstep traces and no discount, horizon or tape-price bands, and it reports no EVPI.

`ws_bands.py` takes over its job for the current REBCO model. It does not replace the built-magnet comparison. Here a magnet factor of up to 30× stands in for that comparison: the built-magnet median is about 20× in total cost.

## Method

- **Bands:** all 27 inputs in the global-sensitivity register, plus tape price, discount rate and horizon. Every band is wider than the judgement band. The main ones:

  | Input | Band |
  |---|---|
  | Tape | $3–40/m |
  | Magnet factor | 1–30× |
  | Supercap price | $4k–30k/kWh |
  | Wear exponent k | 0.8–3; 15 % of samples have no cycle wear (calendar ageing only) |
  | Converter | $80–600/kW |
  | Discount rate | 2–12 % |
  | Horizon | 10–40 yr |
  | Electricity | $30–200/MWh |
  | Energy margin | 1.1–2.5 |
  | Contingency | 1.1–2.2 |
  | Cryostat | $2k–25k/m² |
  | Winding factor | 0.1–2 |
  | Steel | $5–60/kg |
  | Controls | $0.1–2M |

  The full table is in `WIDE` in the code. Values are log-uniform where the band is wide, and drawn by Latin hypercube.
- **Duty families** (categorical, drawn uniformly):

  | Factor | Options |
  |---|---|
  | Trace | the measured central trace, or lockstep square waves (35 % ↔ 100 % load) with periods of 1, 3, 10 or 30 s |
  | Rack caps | on or off |
  | Grid filter | fc 0.05 Hz; fc 0.2 Hz; fc 0.2 Hz with a 1 MW/s-per-20-MW ramp limit |
  | Site size | 20, 60 or 200 MW. Duties are built at 20 MW and scaled linearly |

  That gives 90 duty cells.
- **Surrogate (this is not a full optimisation for each sample).** A full solenoid optimisation takes 40–110 s, so 5,400 samples are out of reach. The method:
  1. In each cell, optimise the solenoid in full at two price corners. One is central. The other is "magnet-heavy": tape $3/m, mf 30, $600/kW, $200/MWh.
  2. For each sample, price both designs at that sample's inputs.
  3. Polish the cheaper design locally (Nelder-Mead, 150 evaluations).
  4. Evaluate the result on the 576-filament grid.

  The supercap is sized exactly for every sample. If the SMES design fails a constraint, the sample counts as a loss for SMES. The surrogate can only overstate the SMES cost, so it leans slightly against SMES.
- **Surrogate check:** 40 random samples were optimised in full.
  - The surrogate's SMES cost is a median of 1.5 % above the full optimisation, 5.7 % at the 90th percentile and 19 % at worst.
  - The winner changes in 1 of 40 samples.
  - 1 of 40 is infeasible in each method.
- **Samples:** 3,000 on the wide bands. Then 800 each with every continuous band shrunk toward its central value to 0.75, 0.5 and 0.25 of its width (in log units). The duty families stay the same.

## Results (wide bands, n = 3,000)

- **P(SMES cheaper) = 10.6 %** (judgement bands: 3.5 %). On grid-compliant duties only (5 s peak-to-peak ≤ 10 MW at the site), it is 7.3 %.
- 140 samples (4.7 %) have no feasible SMES design. They count as supercap wins.
- SMES minus supercap, 5 / 50 / 95 %: −$13M / +$25M / +$298M. As a share of the supercap cost: −15 % / +55 % / +433 %. When SMES wins, the margin is small. When it loses, it can lose by several times.

**By region (P(SMES cheaper)):**

| Factor | Values |
|---|---|
| Trace | lockstep 1 s **19 %**, lockstep 3 s 15 %, measured 8.5 %, lockstep 10 s 7.3 %, lockstep 30 s 2.7 % |
| Site | 20 MW 6 %, 60 MW 11 %, 200 MW 15 % |
| Filter | fc 0.2 Hz 15 %, fc 0.05 Hz 8.9 %, fc 0.2 Hz with ramp limit 7.7 % |
| Rack caps | off 10.3 %, on 10.9 % (no effect) |
| Supercap wear | cycle wear 11.8 %; no cycle wear 3.8 % |

| Input | Lowest third | Middle third | Highest third |
|---|---|---|---|
| Magnet factor | 22 % | 8 % | 2 % |
| Supercap price | 3 % | 7 % | 22 % |
| Tape | 18 % | 9 % | 4 % |
| k | 17 % | 9 % | 5 % |

Fast, short lockstep swings help SMES. They are shallow, high-count cycles that wear supercaps and cost SMES little stored energy. Long periods need energy, and SMES pays per joule.

**Variance shares** (first-order, given-data estimate with 20 bins, on log(SMES/supercap)):

| Input | Share |
|---|---|
| Magnet factor | **0.39** |
| Tape | 0.10 |
| Trace family | 0.08 |
| Winding factor | 0.08 |
| Supercap price | 0.06 |
| Converter price | 0.05 |
| Filter | 0.04 |
| Steel | 0.03 |
| Site size | 0.03 |
| k | 0.02 |

The first-order shares sum to 1.08. The excess over 1 is binning bias of about 0.01 per input. So the shares are roughly additive, with little interaction. On the win/lose indicator the order is: magnet factor 0.09 ≈ supercap price 0.09 > tape 0.04 > trace 0.04 ≈ k 0.035. Discount rate, horizon, electricity price and the loss inputs each have a share below 0.01.

## Where SMES wins: decision tree (depth 3, at least 40 samples per leaf)

| Rule | n | P(SMES cheaper) |
|---|---|---|
| mf ≤ 3.3, supercap > $16.3k/kWh, tape ≤ $11/m | 157 | **63 %** |
| mf > 3.3, supercap > $24.5k/kWh, k ≤ 1.13 | 49 | 41 % |
| mf ≤ 3.3, supercap > $16.3k/kWh, tape > $11/m | 158 | 30 % |
| mf ≤ 3.3, supercap ≤ $16.3k/kWh, tape ≤ $6.7/m | 221 | 24 % |
| mf > 3.3, supercap > $24.5k/kWh, k > 1.13 | 146 | 10 % |
| mf 3.3–7.1, supercap ≤ $24.5k/kWh | 614 | 7 % |
| mf ≤ 3.3, supercap ≤ $16.3k/kWh, tape > $6.7/m | 514 | 6 % |
| mf > 7.1, supercap ≤ $24.5k/kWh | 1141 | 1 % |

In plain words: SMES is favoured only when the magnet is built near materials cost (mf ≲ 3), supercaps are expensive (≳ $16k/kWh), and tape is cheap (≲ $11/m). Even then it wins only about 2 times in 3. The second route is very expensive supercaps with fast shallow-cycle wear (k ≲ 1.1). On top of that, short lockstep periods and large sites help.

## Value of information on the wide bands

- **EVPI = $2.7M** (judgement bands: $31k). The default choice is still the supercap, because mean SMES − supercap is +$71M.
- **Single-input EVPPI is zero for every input.** No input, binned on its own, moves the conditional mean of SMES − supercap below zero. The SMES losses are large, mostly at high mf and at 200 MW, and they dominate the means.
- The $2.7M comes from samples where several favourable conditions coincide: low mf, low tape price and expensive supercaps. Only learning those inputs together pays. A quote that pins down the magnet build factor and the tape price at the same time is the measurement worth the most.
- EVPI is in absolute dollars, so the 200 MW samples carry most of it.

## How sensitive the conclusions are to the band widths

| Band width (1 = wide) | P(SMES cheaper) | EVPI $M | Top first-order shares |
|---|---|---|---|
| 0.25 | 21.5 % | 1.43 | site 0.36, trace 0.30, filter 0.13 |
| 0.5 | 14.8 % | 1.37 | mf 0.20, trace 0.18, site 0.14 |
| 0.75 | 12.8 % | 1.84 | mf 0.32, trace 0.13, tape 0.13 |
| 1.0 | 10.6 % | 2.68 | mf 0.39, tape 0.10, trace 0.08 |

Narrower bands *raise* P(SMES cheaper). The reason is that the central magnet factor is 1, at the bottom of its band. Shrinking toward the centre removes the expensive-magnet tail but no cheap side. The verdict "supercap by default" holds at every width. The share that SMES wins stays at 11–22 %, and EVPI stays at $1.4–2.7M. Which input matters most does depend on the widths. With narrow price bands, the duty (site size, trace, filter) decides. With wide bands, the magnet build cost decides.

## Caveats

- These are shares of samples from chosen bands, not probabilities of the world. The lockstep traces are idealised square waves.
- The surrogate overstates SMES cost: by a median of 1.5 % and by up to 19 % in the 40-sample check, with 1 winner flip in 40. The true P(SMES cheaper) may be about 1–3 points higher.
- Duties are scaled linearly from 20 MW. The ramp limit and the grid rule scale with the site. The energy and power margins move the SMES loss table only through its stored-energy and power entries, as in `wide_band.py`.
- The magnet factor stands in for build cost. It does not model the built-magnet cost law directly.
- The variance shares are first-order only. Total-order indices were not computed.

## Integration steps (for the owner of cli.py, RESULTS.md and tests)

1. Optional: register `ws_bands` as a study in `cli.py`, outside the default rebuild because of its runtime, the same way `wide_band` is handled.
2. Add one paragraph to RESULTS.md under "Is more study worth it?". On wide bands, SMES wins in 10.6 % of samples and EVPI is $2.7M. The value is joint (mf × tape × supercap price), with no single decisive input. Give the win rule: mf ≲ 3, supercap ≳ $16k/kWh, tape ≲ $11/m.
3. Add a line to ASSUMPTIONS.md pointing to the `WIDE` band table.
4. Add a fast test that runs `price` on one cell with a dummy library. `smoke2.py` in the scratchpad shows the pattern.
