# Global sensitivity: NbTi solenoid minus supercapacitor

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Predictions (written and committed before the first run)
The prior data are the single-constant scenarios in `sensitivity.json` and the converter runs.
1. The three largest drivers of the cost difference are the magnet factor, the supercapacitor price ($/kWh) and the converter price or its split.
2. NbTi conductor price, land and steel price each have a rank coefficient less than 0.1.
3. With all ranges, the middle 90 % of the difference contains zero on the two duties.
4. SMES has the lower cost in less than 50 % of the samples on the central duty.

Before the commit, a 2-sample test run showed that the program operates. Its two central values ($17.7M against $18.3M, $19.9M against $19.4M) were visible when the predictions were written.

## Results (200 samples, 27 constants, 2 duties; run time 89 min on 4 workers)
The difference is SMES minus supercapacitor, in $M of 20-year cost on the split basis. A negative value means that SMES costs less. No sample was infeasible.

| Quantity | Central duty | Compliant duty |
|---|---|---|
| Difference at the central constants | −0.6 (17.7 against 18.3) | +0.5 (19.9 against 19.4) |
| Difference, 5 % / median / 95 % of the samples | −2.0 / +4.9 / +15.2 | −0.2 / +9.1 / +27.6 |
| Samples in which SMES costs less | 16.5 % | 5.5 % |
| Same, magnet factor below 2 (52 samples) | 44 % | 19 % |
| R² of the rank regression | 0.94 | 0.96 |

Largest rank coefficients. A positive value makes SMES relatively more expensive.

| Constant | Central | Compliant |
|---|---|---|
| Magnet factor (1–15) | 0.86 | 0.90 |
| Supercapacitor price | −0.25 | −0.18 |
| NbTi price | 0.18 | 0.19 |
| Supercapacitor fade exponent | 0.14 | 0.09 |
| Cryostat price | 0.13 | 0.13 |
| Cryocooler price | 0.11 | 0.09 |
| Converter price | 0.07 | 0.05 |

## Comparison with the predictions
1. **Missed.** The magnet factor and the supercapacitor price are in the three largest. The third is the NbTi price. The converter price and its split are weak (0.07 and −0.01 on the central duty).
2. **Missed.** Land (0.02, 0.03) and steel (0.04, 0.06) are below 0.1. The NbTi price is 0.18 and 0.19. I did not expect it because it is multiplied by the magnet factor.
3. **Correct.** The middle 90 % contains zero on both duties. On the compliant duty, the lower end is only −$0.2M.
4. **Correct.** 16.5 % on the central duty.

## Limits
- The magnet factor has a band of 1 to 15 and dominates the result. The median of built magnets is approximately 20 times the bottom-up cost. Thus, the band is favourable to SMES.
- A share of the samples is not a probability. The ranges are judgement.
- The converter basis is fixed (split). `WIDE-BAND.md` changes the basis, the trace, the rule and the facility size.
