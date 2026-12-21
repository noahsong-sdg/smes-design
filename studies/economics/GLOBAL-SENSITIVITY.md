# Global sensitivity: NbTi solenoid minus supercapacitor

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Predictions (written and committed before the first run)
The prior data are the single-constant scenarios in `sensitivity.json` and the converter runs.
1. The three largest drivers of the cost difference are the magnet factor, the supercapacitor price ($/kWh) and the converter price or its split.
2. NbTi conductor price, land and steel price each have a rank coefficient less than 0.1.
3. With all ranges, the middle 90 % of the difference contains zero on the two duties.
4. SMES has the lower cost in less than 50 % of the samples on the central duty.

Before the commit, a 2-sample test run showed that the program operates. Its two central values ($17.7M against $18.3M, $19.9M against $19.4M) were visible when the predictions were written.

## Results (200 samples, 27 constants, 2 duties; run time 22 min)
These values are from the run after the audit corrections (NbTi loss factor, converter loss symmetry, joints, exact coil forces). They replace the first run. The predictions were written for the first run.

The difference is SMES minus supercapacitor, in $M of 20-year cost on the split basis. A negative value means that SMES costs less. No sample was infeasible.

| Quantity | Central duty | Compliant duty |
|---|---|---|
| Difference at the central constants | +0.4 (18.6 against 18.3) | +1.4 (20.8 against 19.4) |
| Difference, 5 % / median / 95 % of the samples | −1.2 / +6.2 / +16.6 | +0.6 / +10.3 / +28.3 |
| Samples in which SMES costs less | 9.5 % | 4.0 % |
| Same, magnet factor below 2 (52 samples) | 31 % | 15 % |
| R² of the rank regression | 0.94 | 0.96 |

Largest rank coefficients. A positive value makes SMES relatively more expensive.

| Constant | Central | Compliant |
|---|---|---|
| Magnet factor (1–15) | 0.85 | 0.89 |
| Supercapacitor price | −0.24 | −0.18 |
| Cryocooler price | 0.17 | 0.12 |
| NbTi price | 0.17 | 0.18 |
| Cryostat price | 0.15 | 0.14 |
| Supercapacitor fade exponent | 0.13 | 0.09 |
| Converter price | 0.06 | 0.05 |

## Comparison with the predictions
1. **Missed.** The magnet factor and the supercapacitor price are in the three largest. The third is the cryocooler price (central) and the NbTi price (compliant). The converter price is weak (0.06 and 0.05).
2. **Missed.** Land (0.04, 0.03) and steel (0.04, 0.06) are below 0.1. The NbTi price is 0.17 and 0.18. I did not expect it because it is multiplied by the magnet factor.
3. **Missed on the compliant duty.** The middle 90 % contains zero on the central duty. On the compliant duty, the lower end is +$0.6M. (In the first run, the prediction was correct on the two duties.)
4. **Correct.** 9.5 % on the central duty.

## Limits
- The magnet factor has a band of 1 to 15 and dominates the result. The median of built magnets is approximately 20 times the bottom-up cost. Thus, the band is favourable to SMES.
- A share of the samples is not a probability. The ranges are judgement.
- The converter basis is fixed (split). `WIDE-BAND.md` changes the basis, the trace, the rule and the facility size.
