# Real-trace check at revised prices

Code: `src/smes/integrated/economics/ws_validate.py`. Output: `evidence/ws_validate.json`.

**Short answer.** On all eight facility scenarios built from the measured B200 node trace (traces.md), the current pipeline gives the same answer as the synthetic headline: SMES costs **$1.1–2.9M more**, and is cheaper in **0 %** of wear samples in every scenario. The synthetic central trace (+$1.6M) is not unusually hard on SMES; realistic traces are a little worse for it.

## Method

Same as the headline: rack capacitors on, 0.2 Hz filter, SMES re-optimised at revised central prices, supercap bank re-chosen per wear sample (n = 40). traces.md priced these scenarios at the original inputs; this reruns them on the current model. Raw trace data stays outside the repo (CC BY-NC-ND).

## Results

| Scenario | E / P | SMES | Supercap | Gap (p5–p95) |
|---|---|---|---|---|
| S1 one big sync job | 9.5 MJ / 6.2 MW | $6.29M | $4.40M | +1.89 (+1.61 to +2.24) |
| S2 + failure and restart | 13.8 / 12.8 | $9.34M | $6.48M | +2.87 (+2.64 to +3.20) |
| S3 fast 1.2 s iteration | 8.6 / 7.5 | $6.55M | $4.44M | +2.11 |
| S4 four jobs | 7.0 / 3.4 | $4.47M | $2.61M | +1.86 |
| S5 checkpoint storm | 9.2 / 8.1 | $6.81M | $4.46M | +2.36 |
| S6 32 small jobs | 4.7 / 3.1 | $3.80M | $1.99M | +1.81 |
| S7 training + inference | 5.8 / 3.6 | $4.53M | $2.78M | +1.74 |
| S8 inference only | 0.3 / 0.1 | $1.64M | $0.57M | +1.08 |

## What it means

- **Realistic facility loads are smaller than the synthetic trace,** and smaller duties hurt SMES (source.md): its fixed costs don't shrink.
- **The failure-and-restart case (S2) is the worst for SMES,** not the best: a 3-minute outage and restart is a deep, slow swing that supercaps store cheaply.

## Caveats

- The scenarios are built bottom-up from one measured node trace. A measured facility-level trace from a large training site would be the real test; none is public.
- Each scenario uses a single optimiser run, so the SMES numbers may be up to ~$0.27M high (robust.md).
