# Pilot cell test: does trace cycling wear supercaps faster than float?

A 4-week, about $30k test that bounds the one wear input the SMES-vs-supercap answer depends on: the throughput share **w** (how much of a cell's rated cycle wear comes from charge moved). The full 9–12 month, $150–250k test is in [wear.md §4](workstreams/wear.md#4-decisive-experiment-lab-ready); this is its first slice.

## What it decides

| Result after 4 weeks at 60 °C | Meaning | Action |
|---|---|---|
| Trace cells fade within 20 % of float cells | w is small: shallow cycling is nearly free | Supercaps confirmed. Stop. |
| Trace cells fade 1.2–1.5× float | w is moderate | Supercaps still cheaper (+$1–2M for SMES). Run the full test only if the decision is close for other reasons. |
| Trace cells fade more than 1.5× faster than the datasheet's full-cycle rating implies | Shallow cycling is worse than the model allows | Run the full test. This is the only result that could favor SMES. |

The pilot resolves the trace-to-float fade ratio to about ±0.3 in w. That is enough to rule out the SMES-favoring corner or flag it.

## Materials

- 16 cells, 3,000 F class (2.7–3.0 V), one production lot from the intended bank vendor. About $1k.
- 16 channels of a bipolar cycler, ±300 A, ≥1 kHz control. Rent time at a battery lab: about $20k for 4 weeks.
- One environmental chamber at 60 °C.
- Thermocouples bonded to each cell can.
- The trace file: the central supercap current from `ai_smoothing.make_duty`, scaled to one cell (export with `ws_wear` helpers).

## Procedure

1. Measure capacitance (C) and ESR of each cell at 25 °C by the datasheet method. Record EIS at 50 % charge.
2. Reject cells more than 2 % from the lot median C. Assign the rest at random to two groups of 8.
3. Put all cells in the chamber at 60 °C. Wait until the can temperature is stable.
4. **Group 1 (trace):** run the scaled trace current in a loop. Keep the pauses in the trace. Do not raise the voltage.
5. **Group 2 (float twins):** hold each cell at the trace's calendar-equivalent voltage (the time average of V^p_cal over the trace). Heat each cell to the same can temperature as the group 1 cells.
6. Log voltage, current and can temperature continuously.
7. Each week, cool the cells to 25 °C and measure C and ESR. Return them to the chamber.
8. After 4 weeks, repeat step 1 on all cells.

## Analysis

1. For each cell, fit the fade rate of C and of ESR over the 4 weeks.
2. Compute the ratio of the group 1 mean fade rate to the group 2 mean fade rate, with a 95 % interval (n = 8 each).
3. Convert the excess fade (group 1 minus group 2) to w with `ws_wear.cycle_excess_N` and the trace's charge depth distribution.
4. Rerun `smes study run ws_headline` with w fixed at the measured value, and report the new gap.

## Cost

| Item | $ |
|---|---|
| Cells | 1k |
| Cycler and chamber time, 4 weeks | 20k |
| Analysis | 5–10k |
| **Total** | **about 30k** |

## Caveats

- Four weeks at 60 °C is about 1.3 service-years of calendar aging. A small cycling excess may not yet stand out from the 2–3 % cell scatter, so a null result bounds w only from above.
- One temperature cannot check that the 60 °C acceleration keeps the same aging mechanism; the full test adds 45 °C for that.
- Vendor data could make the pilot unnecessary: the [quote request](QUOTE-REQUESTS.md) for modules asks for shallow-cycle vs float fade data.
