# Workstream: the voltage lever

**Bottom line:** raising the coil voltage does not make the SMES cheaper. The 10 kV cap is not binding: the optimizer already picks about 7 kV. With voltage-dependent costs added, the cost-optimal coil voltage is about 5–10 kV and the current floor s is about 0.72–0.80. That is where the model already sits. It saves **$0.0M ± 0.2M** against the 10 kV baseline, so it does **not** close the $1.8M gap to supercaps.

Code: `src/smes/integrated/economics/ws_voltage.py`. Run it with `W.main(output_dir=...)`, which takes about 12 min on 6 workers.

## Why the premise does not hold

The brief assumed that the voltage cap forces s up to about 0.85. In the model it does not:

- **The power constraint is V·s·I ≥ P.** The optimizer can meet it by raising the current I (allowed range 2–60 kA) as easily as by raising V.
- **The converter cost depends only on its rating, P/s.** It does not depend on V or I separately. The storage-side chopper must block V and carry I, and V·I = P/s. A chopper rated 7 kV × 3.7 kA costs the same as one rated 2 kV × 13 kA.
- **So s is set by converter cost against coil cost.** The converter grows as 1/s. The coil's stored energy grows as 1/(1−s²). Voltage does not enter this trade-off.

At the central case (mf 1, $18/m), the optimizer picks V = 7.2 kV, s = 0.73 and I = 3.7 kA. The dump-voltage constraint still has 28 % slack. The stored energy is 63 MJ, against about 42 MJ usable (1.5× after the energy margin), not 3.5×.

## Pinned current floor s (voltage free, adders on)

| s | Stored energy (MJ) | Converter (×MULT, $M) | Magnet ($M) | 20-yr cost ($M) |
|---|---|---|---|---|
| 0.50 | 40 | 9.60 | 2.44 | 20.45 |
| 0.60 | 46 | 8.86 | 2.71 | 19.49 |
| 0.70 | 58 | 8.34 | 3.11 | 19.04 |
| 0.80 | 82 | 7.94 | 3.53 | 18.97 |
| 0.90 | 156 | 7.63 | 5.36 | 20.49 |

The curve is flat between 0.70 and 0.80, which brackets the free optimum of 0.72–0.75. Lowering s to 0.5 makes the coil 1.6× smaller but adds $1.3M of converter.

## Pinned coil voltage

These are 20-yr costs in $M. Each row is a separate optimization (differential evolution with the same settings as `global_sensitivity.one`). Run-to-run optimizer noise is about ±0.2M: the free run under a 10 kV cap gave 18.84, while the 10 kV pinned run gave 18.67.

| Coil V | I (kA) | Cryo wall-plug (kW) | Baseline model | With V adders | Adders ($M) |
|---|---|---|---|---|---|
| 1 kV | 25 | 43 | 21.06 | 21.07 | 0.01 |
| 2 kV | 13 | 28 | 19.62 | 19.64 | 0.01 |
| 5 kV | 5.4 | 16 | 19.00 | 19.03 | 0.03 |
| 10 kV | 2.8 | 9–12 | 18.67 | 19.27* | 0.46 |
| 20 kV | 2.0 (bound) | 7–10 | 18.73 | 19.67 | 1.09 |
| 40 kV | 2.0 (bound) | 7–8 | 18.67 | 20.48 | 1.76 |
| free, cap 40 kV | – | – | 18.70 (picks 38 kV) | 19.02 (picks 6.3 kV) | 0.08 |

\*The adders-on optimizer landed about 0.1M worse than the baseline optimum plus its adders. This is optimizer noise.

What the table shows:

- **Low voltage, high current, low inductance (the opposite lever) is worse.** At 2 kV the current is 13 kA. Current leads, at 0.6 W/kA at 20 K and 42 W/kA at 60 K per lead, plus the I² joint loss, push cryo wall-plug from about 11 kW to 28 kW. That costs **+$0.8M**. At 1 kV the penalty is +$2.2M. Doubling lead heat (`leads2x`) adds a further $0.8M at 2 kV but only about $0.6M at 40 kV. So uncertainty in lead heat also favors staying at 5 kV or above.
- **Above about 5 kV, the baseline model has nothing that falls with voltage.** The current reaches the 2 kA lower bound, the leads are already small, and the copper cost is about $0.04M. A faster dump at high voltage therefore saves almost nothing. The hot-spot limit (150 K) is not what sizes the copper.
- **Above about 6 kV, the costs it omits rise.** The main one is the converter premium for series-stacked devices or MMC cells. Ground insulation is small, at most $0.06M. At 40 kV the adders cost $1.8M, which is as large as the whole gap to supercaps.

## Voltage-dependent physics and costs added

| Item | Model | Label |
|---|---|---|
| Ground insulation thickness | Test voltage 2U + 1 kV, divided by 10 kV/mm design stress. Minimum 1 mm. | judgement (common hipot rule; epoxy-glass and polyimide are 30–50 kV/mm intrinsic at cryogenic temperature, derated 3–5×) |
| Ground insulation cost | $300 per m² per mm over the winding surface, above the 1 mm minimum | guess |
| Converter premium | +15 % storage-stage $/kVA per doubling of voltage above 6 kV. Applied with replacements and salvage. | knee: judgement (3.3–4.5 kV devices at about 1.8–2.8 kV DC each, so series stacks or MMC cells above about 6 kV); slope: guess |
| HV feedthroughs and lead insulation | $5k per kV of rating | guess |
| Turn-to-turn voltage | V divided by turns per section. Reported only. | computed: 2–10 V per turn at every point |
| Paschen minimum in helium | About 156 V | sourced (textbook Paschen curve for He) |
| Current leads, joints, hot spot, dump time | Already in the model and unchanged | existing |

Notes on these items:

- **Paschen.** Turn-to-turn voltage stays far below the Paschen minimum, so turn insulation is never the limit. Ground and terminal voltage are the risk. When a quench or vacuum leak lets helium gas back into the cryostat, its pressure passes through the Paschen minimum. Any exposed conductor above about 150 V can then arc. A practical design must fully encapsulate the windings, joints and leads in solid insulation, and must not rely on vacuum as an insulator. Large fusion magnets follow this practice, with dump voltages of a few kV and qualification hipots well above them. I recalled this rather than checking it against a document, so verify it before quoting.
- **Dump voltage and hot spot.** The dump voltage is I·R_dump. With n sections, each section can take the full rated voltage. The model's dump time is τ = 2E/(n·V·I). Raising V shortens τ, but the optimum already has hot-spot slack or trades it against the number of sections. This lever is worth under $0.05M.

## Recommendation and integration

- **Keep V_MAX at 10 kV (`SMES_VMAX_KV`).** The optimum is 5–10 kV, which is where the model already sits. Do not raise it to 20–40 kV. In the baseline model that looks free (18.67–18.73) only because the model has no costs that rise with voltage. With them, 40 kV costs about $1.8M more.
- **Optional model fix (for the owners of cli.py, model.py and ASSUMPTIONS.md).** Add the converter knee (`CONV_KNEE_V`, `CONV_PREM_PER_DOUBLING`) to `pcs_usd`, so that future sweeps cannot drift to high voltage for free. Add the insulation and feedthrough adders from `ws_voltage.adders` to `rollup` parts. The expected central-case change is +$0.1–0.2M.
- **Pass this to ws-costs.** The real lever behind s is the cost per kVA of the chopper's storage stage. Each 10 % off that stage is worth about $0.3M and lets s fall. Voltage itself is not the lever.
- **Gap to supercaps.** The gap stays at about $1.8M. Voltage cannot close it.

Caveats:
- Every optimizer point carries about ±0.2M noise (one seed, maxiter 80). Differences smaller than that are not meaningful.
- At 20 kV and above, the current hit the 2 kA lower bound. A lower bound would let the leads shrink further, but the leads are already under $0.1M at that point.
- The converter premium slope is a guess. At a zero premium, the cost from 5 to 40 kV is flat, so the conclusion "no saving" still holds.
- The fusion-magnet insulation practice and the 2U + 1 kV rule were recalled, not checked against a document. Verify them before quoting.
