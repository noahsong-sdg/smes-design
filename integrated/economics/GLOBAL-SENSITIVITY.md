# Global sensitivity: NbTi solenoid minus supercapacitor

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Predictions (written and committed before the first run)
The prior data are the single-constant scenarios in `sensitivity.json` and the converter runs.
1. The three largest drivers of the cost difference are the magnet factor, the supercapacitor price ($/kWh) and the converter price or its split.
2. NbTi conductor price, land and steel price each have a rank coefficient less than 0.1.
3. With all ranges, the middle 90 % of the difference contains zero on the two duties.
4. SMES has the lower cost in less than 50 % of the samples on the central duty.

Before the commit, a 2-sample test run showed that the program operates. Its two central values ($17.7M against $18.3M, $19.9M against $19.4M) were visible when the predictions were written.
