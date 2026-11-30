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
