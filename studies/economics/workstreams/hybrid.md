# Hybrid storage split by frequency

Code: `src/smes/integrated/economics/ws_hybrid.py`. Output: `evidence/ws_hybrid.json`.

**Short answer.** No. Every split costs $2.0–5.6M more than a pure supercap, and no band exists where SMES wins inside a hybrid. Each part of a split still has to carry most of the peak power, so the converters, which are already the largest cost, nearly double.

## Method

- **Split:** the central storage power is split at f_split by a first-order filter into a slow and a fast part. Each part becomes its own duty: energy swing, peak power, throughput and rainflow cycles.
- **Pricing:** SMES re-optimised on its part. The supercap comes from the wear model at the centre of its sampled inputs. Revised central prices.
- **Shared parts:** both stores sit on one DC link, so the hybrid is credited the duplicated grid-inverter rating (P_fast + P_slow − P_total) and one controls package.
- **Two pairings:** SMES fast with supercap slow, and the reverse.

## Results (central prices; pure SMES $12.56M, pure supercap $10.92M)

| Split | Slow part | Fast part | SMES fast + SC slow | SMES slow + SC fast |
|---|---|---|---|---|
| 0.03 Hz | 7.0 MJ / 1.8 MW | 17.1 MJ / 16.7 MW | $12.90M (+1.98) | $13.69M (+2.77) |
| 0.1 Hz | 12.6 / 4.7 | 13.2 / 16.3 | $13.30M (+2.37) | $15.22M (+4.29) |
| 0.3 Hz | 16.8 / 9.2 | 8.4 / 15.2 | $13.92M (+2.99) | $16.23M (+5.31) |
| 1 Hz | 19.2 / 13.8 | 3.7 / 13.0 | $14.58M (+3.65) | $16.54M (+5.61) |
| 3 Hz | 19.6 / 15.9 | 1.4 / 10.1 | $14.31M (+3.38) | $15.41M (+4.48) |

(Brackets: cost minus the pure supercap.)

### Ideal-controller bound

A smarter controller could coordinate the two stores so their peak powers never add. The bound: scale each part's peak power so the two sum exactly to the total, with no duplicated converter at all (only one controls package credited).

| Split | SMES fast + SC slow, ideal | SMES slow + SC fast, ideal |
|---|---|---|
| 0.03 Hz | +1.68 | +2.49 |
| 0.1 Hz | +1.54 | +3.56 |
| 0.3 Hz | +1.54 | +3.88 |
| 1 Hz | +1.88 | +3.72 |
| 3 Hz | +1.83 | +2.68 |

(Cost minus the pure supercap, $M.) Even a perfect controller leaves every hybrid more expensive than pure supercaps, and no cheaper than pure SMES (+$1.6M). Doubled converters were only part of the penalty; the rest is paying for two sets of fixed costs.

## What it means

- **This duty is power-dominated** (E/P is about 1 s). Splitting it by frequency doesn't split the power: both parts peak near the full 17 MW, so you pay for two converters.
- **Hybrids pay off when one technology's energy is much cheaper and the slow part is energy-heavy:** a battery for minutes, plus a supercap for seconds. That is the Mohammadi et al. design, and it's a different question from SMES vs supercaps.
- **Of the two pairings, SMES on the fast part comes closest,** which matches its no-wear strength. Even so, it loses by $2M.

## Caveats

- The split is a fixed first-order filter. An optimised, coordinated controller could trim each part's peak, but not by the 2× needed.
- The supercap part is priced at the centre of the wear inputs, not over their range.
