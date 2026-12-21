# Wide-band sweep: answers that change the conclusion

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Purpose
The requests in `studies/requests` ask for numbers that only a vendor, an author or an agency has. A simulation cannot give those numbers. This sweep shows for which answers the conclusion changes, so that the project does not have to wait for an answer.

## What changes in each sample
| Open question | Band |
|---|---|
| Magnet cost | bottom-up; and 5 % and median of the 34 built magnets |
| Supercapacitor price | $3k–40k/kWh; fade exponent 1–2; 0.3–3 million full cycles; calendar life 6–20 years |
| Converter | split, whole and DC-bus basis; $100–600/kW; grid part 0.4–0.9 |
| Loss and fatigue | AC loss × 0.1–10; fatigue cycles × 1–100; static heat × 0.3–3 |
| Power trace | the central trace and 11 synthetic variations |
| Grid rule | no rule; two filter edges; unfiltered; with a full-load trip |
| Facility size | 5, 20, 50, 100, 200 MW. The rule stays at 10 MW |

All the other constants move in their bands from `global_sensitivity.py`. The lowest-energy controller that complies is selected for each trace, rule and facility size.

## Predictions (written and committed before the first run)
1. With the bottom-up magnet cost, SMES costs less in 35–65 % of the samples.
2. With the built-magnet median, SMES costs less in less than 5 % of the samples.
3. With the built-magnet 5 % quantile, SMES costs less in 10–35 % of the samples.
4. The share in which SMES costs less increases with facility size on all three magnet costs, because magnet cost increases with E^0.66 and the bank increases with E.
5. The two largest drivers of the bottom-up ratio are the supercapacitor price and the facility size or the converter price.

After the predictions were committed, a 3-sample test showed that the 200 MW design used the 60 kA limit. The limits of current and added copper now increase with facility power above 20 MW. This change was made before the full run. The test samples (two favour the supercapacitor, and the 200 MW sample favours the bottom-up solenoid) were visible. They did not change the predictions.

## Numerical checks and their acceptance rule (written before the check run, after the sweep results were visible)
The sweep used one seed, 80 iterations, the 144-filament grid and fixed limits on the design variables. Many designs stopped at a limit, and the limit record in the rows examined 4 of the 9 variables. `wide_band_check.py` does three checks:
- **fine:** all the saved designs again on a 576-filament grid.
- **conv:** 100 random rows with 200 iterations, population 10, and another seed.
- **wide:** the same 100 rows and work with wider limits (alpha to 10, voltage to 10 kV, current from 0.2 kA and to twice the limit, radius 0.1–20 m, s_min 0.15–0.98, 1–200 sections).

**Rule.** If `conv` or `wide` changes the winner in more than 3 % of its rows on any magnet cost, or changes the median SMES cost by more than 2 %, or if `fine` makes more than 5 % of the designs infeasible, the numbers of the sweep are not reported as results. The sweep is then done again with the corrected settings.

**Result of the checks (first run).** `wide_band_check.json` has the values.

| Check | Winner changed (bottom-up / 5 % quantile / median) | Median cost change (bottom-up / built) | Infeasible (bottom-up / built) | |
|---|---|---|---|---|
| fine | 0.8 % / 0.7 % / 0 % | +0.3 % / 0.0 % | 1.2 % / **7.0 %** | **failed** |
| conv | 1 % / 0 % / 0 % | −0.4 % / −0.1 % | 0 % / 0 % | passed |
| wide | 1 % / 0 % / 0 % | −0.7 % / −0.1 % | 0 % / 0 % | passed |

Thus, the rule rejects the first run. The second run uses the wider limits, a 5 % margin on each constraint during the optimisation, 120 iterations, population 10, and reports only values from the 576-filament grid. The predictions stay the same. The results of the first run were visible before the second run.

**Second run: also failed the `fine` limit.** 63 of 600 built-cost designs (10.5 %) were infeasible on the 576-filament grid. No bottom-up design was infeasible. The cause: the built-cost law depends only on the stored energy. Thus, the optimiser selects small coils at approximately 10.3 T, where the critical current of NbTi at 4.2 K falls to almost zero. An error of a few per cent in the peak field then decides if the design is feasible. A constraint margin does not correct this. The fix: if the fine grid rejects a design, the optimiser does that row again directly on the 576-filament grid. The 537 other rows are not changed. The winners are then examined on a 2304-filament grid.

## Acceptance rule for the third run (written before the run ended)
The third run optimises a rejected row on the 576-filament grid, and the sweep reports values from the same grid. Thus, the `fine` check at 576 filaments passes by construction and is not evidence. The check is now:
- **fine:** all 1,200 saved designs on 2304 filaments, with no optimisation.
- **conv:** 100 random rows with 200 iterations and another seed. The rejected rows get the same second optimisation.
- The `wide` check is not necessary, because the sweep now has those limits.

The limits are the same as before: 3 % of the winners, 2 % of the median cost, and 5 % infeasible designs. Infeasible designs do not count as winners. If `fine` fails for the built-cost designs, the project does not report the 5 % quantile share or the median share.

**Result of the checks (fourth run): passed.** `wide_band_check.json` has the values. The third run also passed.

| Check | Winner changed (bottom-up / 5 % quantile / median) | Median cost change (bottom-up / built) | Infeasible (bottom-up / built) | |
|---|---|---|---|---|
| fine, 600 rows | 0.2 % / 0 % / 0 % | −0.1 % / 0.0 % | 0 % / 0.7 % | passed |
| conv, 100 rows | 0 % / 0 % / 0 % | −0.1 % / 0.0 % | 0 % / 0 % | passed |

Four built-cost designs fail a constraint at 2304 filaments. None of the four changes a winner.

## Fourth run: corrections to the model (written and committed before the run)
An independent check of the code found errors in the model of the third run and in later changes to it. The fourth run uses these corrections:

| Item | Third run | Fourth run | Direction |
|---|---|---|---|
| NbTi hysteresis loss on the trace | REBCO law (small cycles give almost no loss) | Bean law for round wire: linear above penetration, cubic below. Compared with a direct critical-state calculation (exact at high field, 2 times too high near penetration) | against SMES |
| `ac_loss` factor | REBCO table only | also the NbTi table | spreads the result |
| Inverter loss, `whole` basis | no technology | the two technologies, as `CONVERTER.md` says | almost none |
| Cold joints | 36 for each design | sections + 1 | for SMES below 35 sections, against SMES above |
| NbTi current above 10.5 T | very small, not zero | zero | against SMES |
| Dump voltage | limit variable 10 kV, constraint 5 kV | 10 kV for the two | for SMES |
| Fence | 150 m | 150 m | none |

The duty cache and each row carry a code number. Rows from different code cannot mix.

**Predictions.** The results of the third run were visible.
1. Bottom-up share between 10 % and 24 %, less than the 26.2 % of the third run.
2. Built-magnet 5 % quantile share between 2 % and 6 %.
3. Built-magnet median share 0 %.
4. The AC loss factor becomes one of the five largest drivers of the bottom-up ratio.

**Rule.** The checks and limits are the same as for the third run: winner changes 3 %, median cost 2 %, infeasible designs 5 %. The results of the third run are replaced and not kept, whatever the result of this run.

## Results (fourth run, 600 samples)
The table gives the share of the samples in which the NbTi solenoid costs less than the supercapacitor. A share is not a probability. The results of the third run are replaced (bottom-up 26.2 %, 5 % quantile 5.7 %, median 0 %).

| Facility | Bottom-up | Built magnets, 5 % quantile | Built magnets, median |
|---|---|---|---|
| 5 MW | 8.3 % | 0 % | 0 % |
| 20 MW | 19.2 % | 0.8 % | 0 % |
| 50 MW | 23.3 % | 0.8 % | 0 % |
| 100 MW | 39.2 % | 4.2 % | 0 % |
| 200 MW | 38.3 % | 24.2 % | 0 % |
| **All** | **25.7 %** (154) | **6.0 %** (36) | **0 %** (0) |

A controller that complies exists in all the samples. With the built-magnet median, the lowest ratio of the NbTi cost to the supercapacitor cost is 1.21, and the median ratio is 3.14.

### Comparison with the fourth-run predictions
1. Bottom-up share 10–24 %: **missed.** It is 25.7 %. The corrections changed the share by less than I predicted.
2. Built-magnet 5 % quantile share 2–6 %: **correct.** It is 6.0 %.
3. Built-magnet median share 0 %: **correct.**
4. AC loss factor in the five largest drivers of the bottom-up ratio: **correct.** It is the fourth (rank coefficient +0.20).

The largest drivers of the bottom-up ratio are the supercapacitor price (−0.67), the facility size (−0.28), the cryocooler price (+0.22), the AC loss factor (+0.20) and the converter price (−0.17).

### Answers that change the conclusion
- **Magnet cost decides the result.** At the median of built magnets, no answer in the bands to all the other questions makes NbTi cost less.
- **Supercapacitor price.** NbTi costs less only above $5.0k/kWh (bottom-up) or $15.3k/kWh (5 % quantile). These are the lowest prices in the samples that NbTi wins.
- **Facility size.** 34 of the 36 wins at the 5 % quantile are at 100 or 200 MW.

### Limits
- **Extrapolation.** 27 of the 36 wins at the 5 % quantile, and 53 % of the bottom-up wins, store more than 2,600 MJ. This is the largest magnet in the data. In the samples where the built-cost design is in the data range, NbTi wins 1.9 % at the 5 % quantile.
- **Conductor.** 58 % of the bottom-up wins and 94 % of the 5 % quantile wins have a current of more than 10 kA. The largest currents are 63 kA (bottom-up) and 100 kA (5 % quantile). The model has no joint, cable-loss or stability data for these currents.
- **Fringe field.** The fence radius of the bottom-up wins is 22 / 68 / 133 m (10 % / median / 90 %).
- **Limits of the search.** 257 rows have a design at a limit of a variable, almost always the number of sections (200).
- **One design for two costs.** The 5 % quantile uses the design that is optimised for the median cost. A design optimised for the quantile could cost less.
- **Structure.** All designs use steel. On the central duty, CFRP costs approximately $0.2M less.

## Current execution and retained reporting

The saved fourth-run JSON/JSONL files above are historical evidence. They are not
an append target for a new sample count or changed producer. A Latin-hypercube
sample's integer index changes meaning when its total sample count changes;
matching `k` and a code tag alone is insufficient for resuming work.

New execution requires an explicit edition directory outside the source and
retained campaigns. The sweep and its checks use separate fresh directories:

```sh
.venv/bin/python -m smes.integrated.economics.wide_band 600 --run-dir /absolute/work/sweep
.venv/bin/python -m smes.integrated.economics.wide_band_check \
  --rows /absolute/work/sweep/wide_band.jsonl --run-dir /absolute/work/checks
```

The sweep edition binds the sample count, exact sampled parameters and producer
identity. The producer includes the model's `optimize.json` and field-surrogate
inputs and numerical library versions; a changed model input invalidates duty
cache reuse. Checks additionally bind the exact base JSONL bytes. Every reused
row must match its sampled parameters, code and edition. An interrupted partial
edition can resume only the missing matching rows. Duplicate, stale or unbound
rows are rejected before worker/cache construction. A directory-wide kernel lock
excludes concurrent sweep/check writers; an unowned pre-existing pickle is never
adopted or deserialized. Existing historical rows are never relabeled or replaced.

Reporting is a separate read-only path that prints JSON to stdout. It neither
starts workers nor opens/builds the duty cache or runs an optimizer:

```sh
.venv/bin/python -m smes.integrated.economics.wide_band 600 \
  --summarize-only studies/economics/evidence/wide_band.jsonl
.venv/bin/python -m smes.integrated.economics.wide_band_check \
  --rows studies/economics/evidence/wide_band.jsonl \
  --summarize-only studies/economics/evidence/wide_band_check.jsonl
```

New-edition reports require their edition sidecars; a check report validates its
exact base-result digest even if indices and parameters still match. The explicit
legacy compatibility path accepts only the retained fourth-run base/check byte
identities, and reproduces their saved summaries without rewriting artifacts.
This is reproducible reporting, not independent scientific qualification or
approval of a newly executed campaign. Solver/optimizer work was not required to
validate these ownership changes.
