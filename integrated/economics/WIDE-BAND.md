# Wide-band sweep: answers that change the conclusion

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Purpose
The requests in `integrated/requests` ask for numbers that only a vendor, an author or an agency has. A simulation cannot give those numbers. This sweep shows for which answers the conclusion changes, so that the project does not have to wait for an answer.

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
