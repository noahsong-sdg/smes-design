# Exploration: results

This file uses the ASD-STE100 rules. Code, file names and commands are not changed. The predictions and rules are in `README.md`, from before the runs.

**Status: study 10 is not complete.** The quench mesh run with 120 elements runs now. The sweep of the main model also runs. No value below uses the sweep, except the count in study 9.

| # | Study | Result | Rule |
|---|---|---|---|
| 1 | Duty map | With strand stability, strand loss and cooling layers: SMES has the lowest central cost in 10 of 135 cells (bottom-up) and 5 of 135 (5 % quantile of built magnets). With the median built cost: 0. With low competitor prices: 5, 0 and 0. | "Robust" for 5 cells, bottom-up only. Two of these win by less than 2 %. Prediction for the 5 % quantile (less than 2 %) **missed**: 3.7 %. |
| 2 | Free-form coils | No stray limit, grid of 192 points: the best free shape equals the best circles (N = 1 and 2: 72.6 MA·m, N = 4: 70.8 with a constraint error of 0.01–0.02, N = 6: 70.4 with 0.07). Zero dipole: free 89.5 (constraint error 0.02), circles 90.6. The earlier values below these (82.4, 74.9) came from the coarse grid. | **rejected**: the gain is not more than 2 %, and the prediction (5–15 %) **missed** |
| 3 | Alternating cluster | 0.5 mT distance 2.0 times less with 4 coils. Conductor +52 %. Total cost +15 % (100 MW) and +32 % (AI). Force between coils: up to 11 MN. | **rejected**: magnet plus land is lower at $500/m² only |
| 4 | Graded hybrid | 20 T, 4.2 K: volume 1.5 times less than the 6 T design (prediction 4–8: **missed**), $19.8M against $18.0M, AC loss 13 times the static heat. REBCO at 20 K, 20 T: 9 times. | **rejected** for cycling |
| 5 | Current-source converter | Switch rating 0.93 (window 0.84) and 1.18 (0.6) times the reference. Loss: 1.6–1.8 times with reverse-blocking devices, 2.1–2.3 with IGBT and diode (switching energy from a data sheet). Harmonic distortion at 1,080 Hz: 22–33 % at full power. At 3,240 Hz: 6–8 %. The damping resistor uses 2–6 MW, which the loss above does not include. The simulation does not control the power, and it is 4–9 % too high. | **rejected**: no filter and frequency in these runs give the rating, loss and distortion together |
| 6 | Transient | Independent loss: hysteresis 19.1 W (model 17.6 W). Strand coupling at 5 ms adds 5.8 W, which the model neglects. Temperature rise with two cooled faces: 1.75 K, 0.73 K and 0.19 K for pack conductivity 0.02, 0.05 and 0.2 W/m/K. | The margin must be 0.5 K. **Fails** in 5 of 6 cases. Only two cooled faces with 0.2 W/m/K pass (0.85 K). Cooling layers are necessary. |
| 7 | Process cost | 32 of 34 machines are in the band, but the band is wide (19 times from low to high at 100 MJ). Median built / central: 1.6. | not rejected, but the band is too wide for a decision |
| 8 | Blind test | BPA 30 MJ: 2.513 H (published 2.5 H), 30.2 MJ (30), 2.83 T (2.8). Chubu 1 MVA: 7.81 H (7.87 H). Grenoble: 5.4 T (5.2 T). | passes. Only BPA was blind, and its published values are design values. D-SMES has no published geometry that I could find. |
| 9 | Cable | 14 of 14 duty-map winners have a Stekly number above 1 (4–33), thus no cryostable strand. Loss with 100 µΩ strands is more than 2 times the model in 5 of 14. 27 of 60 sweep wins have more than 10 kA. | **not supported** without more copper, coated strands and cooling. Study 1 includes these. |
| 10 | Quench mesh | 30 elements per turn does not mesh. 120 runs now. | open |
| 11 | 3D contact | Bonded to the bobbin: radial tension 4 MPa (99 %), 15–24 MPa at edges, not converged with the mesh. Not bonded: the winding separates, and the bulk is in compression (99 % radial −0.5 MPa). Edge tension 1.1–1.6 MPa, also not converged. | "No tension" is **not used** |
| 12 | Shared use | A magnet that exists already makes $14.0M against $18.3M for the supercapacitor, at a swing of 0.04–0.7 % (fusion coil, detector) and 8 % (space shield). | not rejected on field swing. The cost is only the converter and cooling, and excludes the host. |

## What changed
- **The two best designs fail as drawn, and the repaired A is withdrawn when winding work is in the cost.** See `BEST-TWO.md`. Solid stabilizer copper loses 54–73 kW at 4 K. With the missing losses and the central winding cost, no cell of the 45 at 100 MW is below the low competitor price under the rule (5 before). A is $139.7M against $132.9M. Without protection, three cells are below the central price. The dump of one winding alone fails, unless all converters trip together in milliseconds and each winding has at least 12 series switches. With that protection in the cost, A is $146.2M, and one cell is below the central price (A). Varistors cannot replace the resistors: one lost section makes the winding current increase.
- **The large-power duty is the best candidate.** The next values are from the fast model before the repair. The cells are 100 MW, 0.1–3 s, 1e8–1e9 cycles, and 30 s at 1e7. At 3 s and 1e8 cycles: SMES $115.5M, best competitor $164.6M (low prices $132.9M). With the 5 % quantile of built magnets: $133.6M. With the median: $204M.
- **The competitor prices with the mark ASSUMED decide the map.** Film capacitor, flywheel and LTO prices have no source. The first version gave the competitors a converter loss of 1 % and SMES 0.33 %. The map above gives them the same chopper loss. This changes the cells that win with low competitor prices from 9 to 7, before the cable limits.
- **The AI design has a thermal problem that the main model does not see.** With the corrected loss, it needs two cooled faces and, for a pack with low conductivity, 3 or 4 cooling layers.
- **SMES is not the lowest-cost option on the central AI duty in this low-budget optimisation:** $18.43M against $18.26M. The `compete` stage of the sweep gives the value to use.

- **The six design changes and the deep simulations are in `LIMITS.md`.** The best lever is a cable-in-conduit with a low coupling loss: A at $134.5M (10 ms) and $126.5M (2 ms). With the built-magnet cost, SMES is below the lowest competitor in 5 % of the samples.

## Limits
- The duty map uses equal full-power cycles. Real duties are not equal cycles.
- The fast model (`solfast.py`) agrees with the main model within 9 % on peak field and structure, and within 2 % on conductor.
- The transient assumes ideal power control, so the 1 % power error rule is not tested.
- Study 12 does not test the host: plasma control, eddy currents in the vessel, and quench are excluded.
- The strand, cooling, conductivity and process values have the mark ASSUMED.
