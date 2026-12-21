# Design changes and deep simulation

This file uses the ASD-STE100 rules. Code, file names and commands are not changed. The rules and the predictions were committed before the first run.

## Start: what the two sides share
SMES and the supercapacitor both need a converter. The table is for the duty of design A (100 MW, 3 s, 1e8 cycles), in $M for 20 years.

| | SMES A, 0.8 kW/m², option S | Supercapacitor, central | Supercapacitor, low |
|---|---|---|---|
| Converter with 2 % yearly maintenance | 59.2 | 55.4 | 55.4 |
| Conversion loss, without the dump switches | 31.7 | 33.3 | 33.3 |
| All other cost | 55.3 | 75.9 | 44.2 |
| Total | 146.2 | 164.6 | 132.9 |

The converter is almost equal, thus it cancels. The decision is in the last row: $55M against $44–76M. Earlier text gave the converter share of 65 % as the reason to study it first. That was the wrong basis.

## Common rule
A change "wins" only if, with central values, the duty is below the **low** competitor price, and the same converter rule applies to both sides. The base is option S, $146.2M (0.8 kW/m²). Values without a source are ASSUMED. A change that fails its physical limits has no cost result.

## Design changes: method and prediction

| # | Change | Method | Prediction |
|---|---|---|---|
| 1 | Converter valves interrupt, and a thyristor branch (off in operation) puts a resistor across the winding (option T). Two redundant levels in each valve. | Cost model, 100 MW, all 45 cells | Saves $2.5–4M. A stays above the low price. |
| 2 | One converter model for both sides: silicon IGBT, SiC MOSFET, and IGCT, conduction plus switching loss, device temperature cycle and wear | Time-domain device model on the duty of A and B, loss and wear for SMES and supercapacitor | The difference changes by less than $5M, and no device changes the sign. The wear needs an oversize on both sides. |
| 3 | Cable-in-conduit at 5–20 kA, strand loss with n·tau 10 / 40 / 100 ms (PF insert: 15 ms new, above 40 ms after 10,000 cycles, design limit 100 ms), supercritical helium | Optimization with its own model | More expensive than the small conductor at 40 and 100 ms. At 10 ms, within $15M of it. |
| 4 | Factory modules: 10 MW with a road width limit of 3.6 m, against one 100 MW coil. Learning 85 / 90 / 95 % on the magnet, 100 units | Cost model | 10 MW modules cost more for each MW before learning. With 85 % and 100 units they are near the 100 MW unit. |
| 5 | Larger plants: 300 MW and 1,000 MW, 45 cells each | Cost model and the same competitor model | The gap to the low price becomes smaller. At least one cell wins at 1,000 MW. |
| 6 | Reserve energy for ride-through: the energy below the normal minimum current, at reduced power, against the reserve of the supercapacitor | Closed form from both designs | The supercapacitor has less reserve than the SMES. The value is not priced. |

## Deep simulations: method and limits

| # | Simulation | Check |
|---|---|---|
| L1 | Converter time-domain with junction temperature (part of change 2) | Step halved: 1 % |
| L2 | Cable-in-conduit: 1D helium and conductor, quench, pressure and hot spot (if change 3 is at a useful cost) | Mesh and step halved: 5 % |
| L3 | Strand network with contact resistances: n·tau against strand count and contact resistance | Matches the analytic two-strand loop in 5 % |
| L4 | 3D winding of option S: full current, cool-down, and the worst dump state as body force | Mesh: 5 % on hoop values |
| L5 | Fault tree and Monte Carlo of the trip and switches: rate of case 4 | 1e6 samples against the closed form, 5 % |
| L6 | Paired uncertainty of SMES and all competitors: 4,000 samples, common values shared, probability that SMES is below each competitor | Split half: probability in 2 points |
| L7 | Site dispatch with the measured traces | Uses the sweep, when it ends |

**Prediction for L5:** with independent devices the rate of case 4 is below 1e-6 for each year. Common cause (2 %) gives 1e-4 to 1e-2 for each year, and controls it.
**Prediction for L6:** SMES A is below the lowest competitor in 15–35 % of the samples with the built-magnet uncertainty, and in 30–50 % without it.

# Results

Data: `lim_*.json`. "A" is 100 MW, 3 s, 1e8 cycles. "B" is 100 MW, 1 s, 1e8 cycles. Costs are $M for 20 years. The competitor is $132.9M (low) and $164.6M (central) for A, and $91.8M and $106.3M for B.

| # | Result | Prediction | Rule |
|---|---|---|---|
| 1 | Option T: A $143.4M, B $107.3M (0.8 kW/m²). The saving for A is $2.8M. Dump cases 1, 3, 5 and 6 pass for the four designs. Cases 2 and 4 fail, as with option S. | **correct** | not a win |
| 2 | The table in "Change 2" gives the difference for 18 cases. It moves by $5M or more in 7 cases (B silicon, A SiC, B IGCT), up to $9M against SMES (A, SiC) and $18M in favour (B, IGCT). | change below $5M: **missed**. No sign flip: correct, except B with IGCT and wear ($20M against a gap of $15.5M, ASSUMED data). Oversize on both sides: correct for silicon and IGCT, **missed** for SiC. | not a win |
| 3 | Cable-in-conduit, with an open flow channel. A: $126.5M (2 ms), **$134.5M (10 ms)**, $149.4M (40 ms), $166.4M (100 ms). B: $96.8M, $103.4M, $113.8M, $123.6M. At a lower load (0.6 of the limit): A $130.3M at 2 ms. | within $15M at 10 ms: correct, and it is **$9M below** the small conductor. Above it at 40 ms: correct for the two cells. | A wins at 2 ms only. The value of 2 ms is not shown, see "Cable". |
| 4 | Cost for each 100 MW, before learning: 100 MW 143, 10 MW 203, 5 MW 240 (3 s). After 100 units at 85 %: 116, 147, 168. Width limit 3.6 m: 206 and 148 for 10 MW. | **correct** | not a win. The learning is on SMES only, thus the comparison with the competitor is one-sided. |
| 5 | Small conductor: one of 45 cells wins at 300 MW and one at 1,000 MW (3 s, 1e8 cycles: $391M against $397M, and $1,222M against $1,324M). Cable at 10 ms: $358M against $397M, and $1,100M against $1,324M; 1 s at 1,000 MW: $849M against $913M. | at least one win at 1,000 MW: **correct** | **a win at cost, at large power.** No market value is in it. |
| 6 | Reserve for the 3 s duty: SMES 341 MJ, supercapacitor bank 2,118 MJ (3/4 of its energy below the swing). For the 1 s duty: 206 and 1,215 MJ. | **wrong**: the bank has 6 times more | SMES has no advantage in reserve |

## Change 2: what the time-domain model shows
- The cheapest supercapacitor bank is so large for the cycle life that its voltage swing is 5 % (A) and 3 % (B). Its converter is sized for P and not for 2P.
- Cost of converter loss plus oversize, SMES minus supercapacitor, $M (base model: A −2.0, B −2.4):

| Limit | A Si | A SiC | A IGCT | B Si | B SiC | B IGCT |
|---|---|---|---|---|---|---|
| Junction 125 C | −2.8 | +3.7 | −5.6 | −3.6 | −2.0 | −6.9 |
| Swing below 30 K | −4.5 | +3.7 | −4.0 | −7.5 | −2.0 | −8.9 |
| Wear model, 1e8 cycles | −4.7 | +7.4 | −1.8 | −10.9 | −2.0 | −20.3 |

- In a silicon module, the IGBT carries the loss in one direction of power and the diode in the other. Thus, each half-cycle moves the loss from one chip to the other. The swing is 40–66 K at the thermal limit. The SMES chopper, the supercapacitor converter and the inverter all have this.
- For 1e8 cycles, the wear model asks for a converter 3–6 times larger on both sides, which adds about $40M to each. The model fits have data above about 30–45 K. Below 30 K, the true life is longer. Thus, the true cost is between the 30 K value (oversize 1.25–3, +$9–13M) and this value.
- A MOSFET (SiC) conducts in the two directions in one chip. The swing is 1–12 K. No oversize for wear is necessary. The SiC price (3 times) is ASSUMED.
- Data: FZ1500R33HE3 and FMF800DC-66BEW data sheets, read from the PDF. The IGCT values are ASSUMED.
- A common correction: study 5 used a switching energy 265 times too small. See `RESULTS.md`.

## Cable: what decides it
- The loss at 10 ms: hysteresis 106 W, coupling 255 W, jacket 10 W at A. The coupling-loss time n·tau decides the result, and it is an input.
- The strand network (L3) gives the same result as the analytic two-strand loop. A 240-strand cable has n·tau = 2 ms with 0.6 µΩ·m, 10 ms with 0.12 µΩ·m (long pitches); with short pitches 0.14 and 0.03 µΩ·m. A last stage of 4 petals on a 400 mm pitch needs 14 and 2.9 µΩ·m, thus petal barriers.
- The sources I read: the PF insert (45 kA class) had 15 ms, then more than 40 ms after 10,000 cycles. POLO (NbTi, pulsed) had local rates of 240 T/s with no quench, but the report has no n·tau value. The 2 ms value is ASSUMED.
- The temperature margin at the load limit of the project (0.7) is 0.2–0.5 K after the helium rise. A usual margin is 1 K or more (my judgement, no source). At load 0.6, A costs $130.3M at 2 ms and $137.8M at 10 ms.
- Fine grid: field −3 % (2 and 10 ms) and −10 % (40 ms, conservative). Quench (no helium flow, no heat loss to the jacket wall): 58–73 K, changes by less than 2 % with the mesh. Bound of the helium pressure: 16–20 MPa. No 1D flow simulation was made. Thus, **L2 is not complete**.
- The model gives a magnet of $9.7M for 1,063 MJ (10 ms). The fit of built magnets gives a much higher cost, see L6.
- The A winner has one winding at 18–20 kA. A failed dump is a loss of the full protection, with no other winding to help. Redundancy for this is not in the cost.

## Deep simulations
- **L1**: step halved changes loss and temperature by less than 0.1 %. Passes.
- **L3**: passes (2e-16).
- **L4**: 3D winding of option T: copper 108 MPa (model 200), range 24 MPa. The last mesh step changes hoop values by less than 1 %, passes. The small axial edge stress (0.2 MPa) is not converged. The reason for the difference: the model uses the largest local force, and the true winding shares it. A higher model limit (350 MPa, 3D 165 MPa) gives A $137.1M and B $104.2M. This test was added after L4, and the dump check was not repeated for it.
- **L5**: rate of case 4, with a half-year test: 1.9e-3 each year with independent failures, **1,900 times the prediction (1e-6)**. The cause is the 2-of-3 trip link (1 % failures per channel-year), not the switches. With 2 % common cause: 5.8e-3 (prediction 1e-4 to 1e-2: correct). With monthly tests: 7e-4. Check at 10 times the rate: closed form 0.0987, 1e6 samples 0.0991. Thus, common cause does not control it alone.
- **L6**: probability that SMES is below the lowest competitor, 4,000 samples. A small conductor: **43 %** with cost built from parts (prediction 30–50: correct), **5 %** with the built-magnet cost (prediction 15–35: wrong). Cable at 10 ms: 62 % and 4 %. B: 8 % and 0.8 % (small), 15 % and 0.3 % (cable). The half-samples differ by 2 points or less. Largest drivers for A: the supercapacitor price, the winding cost, converter loss, the auxiliary cost, the cryostat cost. The bands are ASSUMED, and the fit of built magnets is for mostly one-of-a-kind machines of research programmes.
- **L7**: waits for the sweep.

## Market test (change 5, not done)
The duty is equal full-power cycles at 100–1,000 MW for 1e8 cycles. I have no record of a customer with this duty. Microsoft and others report that power swings of 0.1–20 Hz matter. That makes the duty possible, but it does not show the cycle count or the price. The test needs real load traces at the 100 MW scale and a price for the swing.

## Conclusion
1. The user's correction is right. The converter is on both sides, thus it does not select the winner. The winding, the loss and the bank price do.
2. The best lever is the cable with low coupling loss. At 10 ms it removes $9M from A, and at 2 ms A goes below the low competitor price.
3. The second lever is power. At 300–1,000 MW and 3 s, A-class plants go below the low price.
4. Uncertainty of the magnet price is larger than all levers. With the cost of built magnets, SMES loses in 95 % of the samples. A bid for the winding is worth more than another simulation.
5. The supercapacitor life at 1e8 cycles is an extrapolation. No test near it was found.

# Reference class of industrial magnets (written before the fit)

**Question:** is the built-magnet fit (34 magnets, mostly one-of-a-kind research and detector magnets) the correct reference class for a series storage magnet?

**Data:** `industrial.csv`: LHC dipole (1,232 units), ITER TF coil (19), ITER PF2–5 (4, NbTi cable-in-conduit), D-SMES (6 units in one order, whole system). Each row has a band, the sources, and the parts with the mark ASSUMED. Exchange rates and price indices are ASSUMED (CHF 2003 → USD 0.74; EUR → USD 1.3; USD index to 2026: 2000 1.88, 2003 1.75, 2012 1.40, 2015 1.36).

**Method:**
1. Each industrial point, against the median of the built-magnet fit at the same energy: ratio and band.
2. A refit with the slope of the built-magnet fit and the industrial level (median of the log ratios); the spread is the spread of the four points plus the band.
3. L6 again, with this cost in place of the built-magnet fit.
4. Reverse test: the largest magnet cost at which A (option T and cable at 10 ms) reaches the low and the central competitor price. Convert it to $ for each kA·m of conductor and compare with the ITER prices for conductor and winding for each kA·m.

**Predictions:**
- The four industrial points are at 0.15–0.5 times the median of the built-magnet fit.
- With the industrial level, L6 for A rises from 5 % to 15–35 %. B stays below 10 %.
- Reverse test: the break-even is below the ITER price for each kA·m by a factor of 2–10. Thus, ITER-class manufacture is too expensive, and a simpler NbTi process at a lower field is necessary.

**Rule:** if fewer than three points have a source for both cost and energy, the result is "not decided by data". The D-SMES row is an upper bound for its magnet, because the price includes the converter and the cooler.

## Results (`ref_class.py`, `ref_l6.py`; data in `ref_class.json`, `ref_l6.json`)

**Ratio to the median of the built-magnet fit** (2026 USD, rates ASSUMED as above):

| Point | Energy | Cost | Fit median | Ratio (band) |
|---|---|---|---|---|
| LHC dipole | 7 MJ | $1.50M | $4.33M | 0.35 (0.34–0.35) |
| ITER TF coil | 2,280 MJ | $104M | $191M | 0.54 (0.42–0.70) |
| ITER PF2–5 (4 coils) | 2,530 MJ | $411M | $205M | 2.0 (1.3–3.0) |
| D-SMES (whole system, upper bound) | 2 MJ | $1.36M | $1.73M | 0.78 (0.49–1.24) |

**Industrial level:** the median of the three magnet points is 0.54. The spread is 0.93 in ln, from the three points and their bands. Three points have a source for cost and energy. Thus, the rule permits a result, but the result has a large uncertainty. The PF point is high. Its price includes tooling and a first-of-a-kind NbTi cable-in-conduit process.

**Change to the method:** the first script used the mean of the log ratios. The method above says the median. The results use the median. The mean (0.72) and the level without the PF point (0.43) are sensitivity cases.

**L6 again: probability that SMES costs less than the lowest competitor** (4,000 paired samples, the same samples as L6):

| Cell | Design | Model cost | Built fit (L6) | Industrial, median 0.54 | Mean 0.72 | Without PF 0.43, spread 0.33 |
|---|---|---|---|---|---|---|
| A | option T | 43 % | 5 % | **18 %** | 12 % | 12 % |
| A | cable 10 ms | 62 % | 4 % | **14 %** | 9 % | 6 % |
| B | option T | 8 % | 0.8 % | **5 %** | 3 % | 0.7 % |
| B | cable 10 ms | 15 % | 0.3 % | **3 %** | 2 % | 0.2 % |

**Reverse test, cell A** (d TCO / d magnet cost = 2.18):

| Design | Model magnet cost | Break-even, low / central competitor | $ for each kA·m at break-even | Industrial median | Industrial median / central break-even |
|---|---|---|---|---|---|
| option T (364,000 kA·m) | $12.8M | $8.0M / $22.5M | 22 / 62 | $50M | 2.2 |
| cable 10 ms (447,000 kA·m) | $9.7M | $9.0M / $23.5M | 20 / 53 | $63M | 2.7 |

ITER TF (Nb3Sn, 11.8 T): conductor, winding pack and insertion together cost approximately $254 for each kA·m (2026 USD). This is 4.1 to 4.8 times the central break-even and 12 to 13 times the low break-even. The ITER conductor is Nb3Sn at a high field. Thus, this comparison is an upper bound for NbTi at 2.8 T.

**Against the predictions:**
- Points at 0.15–0.5 times the fit median: **not correct.** LHC is in the range (0.35). ITER TF is just above it (0.54). ITER PF is at 2.0.
- L6 for A from 5 % to 15–35 %: **correct for option T (18 %)**. **Just below the range for the cable (14 %).** In the two sensitivity cases, it is 6–12 %, below the range.
- B below 10 %: **correct** in all cases (0.2–5 %).
- Break-even below ITER by a factor of 2–10: **correct for the central competitor (4.1–4.8). Not correct for the low competitor (12–13).**

**What this changes:**
- Series manufacture is a better reference class than one-of-a-kind magnets. It lowers the magnet cost by a factor of approximately 2 (0.43–0.72). It does not remove the gap. At the industrial median, the magnet costs 2.2–2.7 times the central break-even.
- A is still a minority case: 14–18 % with the pre-written method, 6–12 % in the sensitivity cases. B stays below 5 %.
- To make SMES the expected lower-cost option in A, the magnet must cost $53–62 for each kA·m, all included, or less. The model gives $22–35. The industrial median gives approximately $140. ITER gives $254. Thus, the result depends on one question: can a series NbTi storage magnet at 2.8 T cost less than 0.2–0.25 times ITER for each kA·m? A real quote, or a built series, answers it. This study does not.
- Data limits: three points, one of them PF with a different process. The case of the ITER TF coil has no public price (ASSUMED €0–30M). The exchange rates and price indices are ASSUMED.

# Should-cost factory model (written before the model)

**Question:** what does a factory need to build the SMES magnet as a series of modules, step by step? The result is a price without contingency. Unlike the cost fits, it shows which step sets the cost.

**Steps and drivers** (`should_cost.py`; each rate has a band, sampled log-uniform; ASSUMED where no source is given):
1. Superconductor: kA·m at the critical current / load fraction × $ for each kA·m. NbTi at 4–5 T, 4.2 K: approximately $1 for each kA·m (2022 review; MRI paper). Band $0.8–3.
2. Copper: kg × (metal $9–13 + process $4–15).
3. Cable or jacket work: $ for each m. Wire in channel: $1–4. Cable-in-conduit 20 kA: $100–400.
4. Labour, for each module: H = k × (L / v + α · M^0.7). L is the conductor length of the module (m). v is the winding speed, 60 m/h × (10 mm² / conductor section)^0.5, between 3 and 400 m/h. M is the cold mass of the module (t). α = 100 h for each t^0.7. Learning: 85–90 % for each doubling of the units on one line.
5. Labour rate: EU-19 manufacturing, €32.20/h (2016), plus support staff (16 %, EuroCirCol method), plus indirect costs (25 % on labour and tooling, EuroCirCol). SMES: $55–110/h with all included.
6. Structure: steel kg × $15–40 for each kg, fabricated. Cryostat: m² × $3,000–8,000.
7. Tooling and factory: lines × $4–15M. The number of lines is the number that builds the order in 2 years. All of the cost goes to this one order.
8. Engineering and qualification, with a prototype module: $3–15M for each new design.
9. Cold test of each module: $40–150k.
10. Margin and G&A: 10–20 %.

**Calibration:** k is set on the LHC dipole. EuroCirCol scaled the FCC-hh target from LHC: parts 420 k€ = LHC + 30 %, and coil and assembly 600 k€ = LHC × 1.2–2.2. Thus, at the LHC, labour and tooling cost 270–500 k€ (2016) for each dipole. LHC dipole: 4.7 km of cable (ASSUMED from 80 turns for each aperture), section 22 mm², cold mass 27.5 t, 1,232 units on 3 lines.

**Test, outside the calibration:** the ITER TF winding pack. Contract: €156M for 10 (labour, tooling, engineering; no conductor). Inputs: 4.63 km of conductor, section 1,500 mm², 110 t, 10 units, 1 line.

**Predictions:**
- The model gives 0.4–1.0 times the ITER winding-pack price. It is low, because it does not have the Nb3Sn heat treatment or the radial-plate work.
- Option T (39 modules): $25–45M at the median. Cable at 10 ms: $20–40M. Both are above the central break-even ($22.5M and $23.5M).
- The probability that the should-cost is below the central break-even is 10–30 % for each design.
- L6 for A with the should-cost in place of the fit: 10–25 %.
- The largest steps are labour and NRE for option T (long thin conductor), and cable work and structure for the cable design.

**Rule:** if the model is not in a factor of 0.33–3 of the ITER winding-pack price, the result for SMES is "model not validated". The result is then given only as a lower bound.

## Results (`should_cost.py`; data in `should_cost.json`; variant `should_cost.py --post`, `should_cost_post.json`)

**Calibration:** at the LHC, labour is 5,700–10,000 h for each dipole (90 % interval). The calibrated k is 12–24. Thus, the LHC needed 12–24 times the hours of the simple formula.

**Test on the ITER TF winding pack: the model fails.** The model gives 0.17–0.29 times the contract price (41,000–68,000 h for each pack). The rule needs 0.33–3. Thus, the result for SMES is "model not validated".

**Defect found after the run:** one constant k multiplies the winding term and the assembly term. The LHC assembly work (collars, yoke, shell) is heavy. Thus, k also makes the winding of the thin option-T wire 17 times slower (approximately 4 m/h). The variant `--post` (made after the run, not a pre-written method) uses k only on the assembly term and a crew of 2 for winding. It also fails the ITER test (0.15–0.26).

**Price of the magnet without contingency, cell A** (median, 90 % interval):

| Design | Model in TCO | Should-cost, as written | Variant `--post` | Central break-even | $ for each kA·m (as written) |
|---|---|---|---|---|---|
| option T | $12.8M | $118M (78–182) | $68M (49–97) | $22.5M | 323 (214–499) |
| cable 10 ms | $9.7M | $56M (40–81) | $50M (37–67) | $23.5M | 125 (89–182) |

No sample is below the central break-even in either version. The largest parts are tooling and factory (3–6 lines at $4–15M each, all on one order) and labour. These two have no source. The tooling band is the largest driver (correlation 0.7–0.8).

**Result that does not need the factory model:** materials, from the model and the same bands, are $9.3M (option T) and $9.8M (cable). The central break-even leaves this much for the labour and tooling of all 39 modules:
- Central NRE, test and margin: $0.6M (option T) and $1.0M (cable). This is approximately 200–300 h for each module, with no tooling.
- Low NRE ($3M), test ($40k for each module) and margin (10 %): $6.6M and $7.0M. This is approximately 2,100–2,200 h for each module at $80/h, with no tooling.

At the LHC, each 27.5 t dipole needed 5,700–10,000 h. An SMES module has 1.7–3.5 t of cold mass. Thus, 2,100 h for each module is possible for a small module. But there is then no money for tooling or a factory. This is the requirement: **the order must use an existing magnet factory and its tooling, with low NRE.** The ITER test shows that heavy, one-of-a-kind work costs more than the LHC scale, not less.

**Against the predictions:**
- 0.4–1.0 times the ITER winding-pack price: **not correct** (0.17–0.29).
- Option T $25–45M and cable $20–40M: **not correct** ($118M and $56M; variant $68M and $50M).
- 10–30 % below the central break-even: **not correct** (0 %).
- L6 again: **not done.** The rule says that a model that is not validated gives only a bound.
- Largest steps (labour and NRE for option T; cable work and structure for the cable): **not correct.** Tooling and labour are the largest for both designs.

**What this changes:**
- The factory model does not give a usable price. It fails its test, and its largest part has no source.
- In the direction of the error, the model under-predicts the ITER work by a factor of 3.5–6. If that error also applies to SMES, the real cost is higher still. It does not move SMES nearer to break-even.
- The one firm result is the requirement above: at most approximately $7M for all labour and tooling, or approximately 2,100 h for each module with no new factory. A magnet manufacturer can say yes or no to this with one question. A simulation cannot.

## Scenario scan (written before the run)

**Question:** the table above gives quantiles of 4,000 random samples. Random samples seldom put all inputs at their favourable ends together. Is there any combination in the bands that reaches the break-even? Which combinations?

**Method** (`should_cost.py --wide`):
1. 1,000,000 samples. The same bands, plus model choices that were fixed before: assembly constant α 30–300 h for each t^0.7; winding crew 1–3; learning 80–95 %; 4–12 people for each line; 1–3 shifts; delivery in 2–5 years; the share of the tooling cost that the order pays, 0.05–1 (0.05 = an existing factory); the form of the labour formula (as written, or the variant).
2. Corners: each input at the end that gives the lower SMES price. First with the bands as written, then with the wide model choices.
3. ITER filter: keep only the samples in which the model is in 0.33–3 times the ITER winding-pack price.
4. For each design: the share below the low and central break-even, all samples and filtered samples. Which inputs are at their favourable end in the samples below the break-even.

**Predictions:**
- Corner with the bands as written: option T stays above the central break-even (the line rule adds tooling). The cable goes below it (approximately $19M).
- Corner with the wide choices: both designs go below the central break-even (approximately $16M and $15M).
- With all 1,000,000 samples: 0.5–5 % below the central break-even for each design. 0 % below the low break-even.
- With the ITER filter: below 0.5 %, because the samples that pass the filter have high labour.
- In the samples below the break-even, the tooling share is low (below 0.3) in more than 80 %.

### Results (`should_cost.py --wide`; data in `should_cost_wide.json`; run time 1 s)

The code now has one function for the random samples and the corners. The default run and `--post` give the same values as before.

| | option T | cable 10 ms |
|---|---|---|
| All 1,000,000 samples: 5 / 50 / 95 % | $33M / $51M / $126M | $26M / $36M / $54M |
| Lowest sample | $19.6M | $17.0M |
| Below the central break-even | 0.005 % (49 samples) | 1.3 % |
| Below the low break-even | 0 % | 0 % |
| Corner, bands as written | $39.2M | $23.0M |
| Corner, wide model choices | $15.8M | $13.5M |
| Samples that pass the ITER filter (4.0 %): 5 / 50 / 95 % | $59M / $129M / $246M | $37M / $51M / $76M |
| ITER filter: lowest sample, share below the central break-even | $33.4M, 0 % | $25.2M, 0 % |

**The samples below the central break-even** (option T, then the cable):
- The order pays a small share of the tooling: below 0.3 in 98 % and 93 % of these samples (median 0.07 and 0.10). Thus, the factory exists.
- Low engineering ($3.3M and $3.7M, median), low cold test, low margin, low labour rate ($58/h and $66/h).
- The LHC calibration is at its low end ($290k and $315k for each dipole).
- Option T: all use the variant form of the labour formula. Thus, none uses the form as written.
- **In these samples, the model gives only 0.10–0.21 times the ITER winding-pack price.** The corners give 0.09–0.10. The scenarios in which SMES reaches the break-even are the scenarios that the ITER test rejects most strongly.

**Against the predictions:**
- Corner as written: option T above the central break-even (**correct**, $39.2M). Cable below it (**correct**, $23.0M, but only $0.5M below; the prediction was approximately $19M).
- Wide corner: both below (**correct**, $15.8M and $13.5M; predicted approximately $16M and $15M).
- 0.5–5 % below the central break-even with all samples: **correct for the cable (1.3 %). Not correct for option T (0.005 %).** 0 % below the low break-even: **correct**.
- With the ITER filter: below 0.5 % (**correct**, 0 % for both).
- Tooling share below 0.3 in more than 80 % of the samples below the break-even: **correct** (98 % and 93 %).

**What this changes:**
- Each input in the bands can reach the break-even only when all of them are at the favourable end together, and the order uses an existing factory. The cable design is nearer: 1.3 % of all samples.
- No sample that passes the ITER test reaches the break-even. The lowest such samples are $33M (option T) and $25M (cable). The central break-even is $22.5M and $23.5M.
- Thus, the scan does not remove the gap. It shows the conditions that a real offer must meet: an existing factory (tooling share below approximately 0.1), engineering below approximately $4M, labour below approximately $65/h, and assembly hours at the low end of the LHC experience. The ITER data say that this combination is not what large superconducting magnets have cost so far.
