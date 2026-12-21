# The one opening: can a 100 MW NbTi coil be built cheaply enough?

**Short answer:** only on one rule, and only by a few percent. At 100 MW under a **0.1 Hz low-pass** grid rule, a roughly 420 MJ NbTi coil beats supercaps if it costs under 3.2× its materials. Scaling the line-by-line build estimate to that size gives 3.1–4.6× for a first unit and 2.0–2.8× for the tenth. That saves about $1.5–3.7M on an $86M, 20-year cost (2–4 %), and only from a short series. On the other three rules (ERCOT 10 MW swing, the 0.3–0.7 Hz notch, ride-through) the built coil loses, except in the most optimistic scaling.

This is a rough scaling estimate, not a new optimization. It reuses designs and costs that were already run.

## Method

1. **Break-even magnet factor** for each 100 MW rule: from the NbTi rows of [gridrules.md §5](gridrules.md#5-reconcile-with-ridethroughs-15m-smes-loss-100-mw), the magnet factor at which SMES ties the supercap (1.62–3.19).
2. **Bottom-up cost M of the parts the magnet factor scales** (winding, copper, structure, cryostat; not the NbTi conductor, which `global_sensitivity.one` prices separately): the 20-year cost rises about linearly with magnet factor, so M = (cost at mf 2 − cost at mf 1) / 1.656. The 1.656 is the 20-year cost of $1 of magnet capex: 1.56 markup × (1 − 0.188 salvage at a 40-year magnet life + 2 % O&M × 12.46 annuity). This gives M from $0.8M to $9.5M. The conductor C is taken as 22 % of M (its share in the central NbTi breakdown, $0.19M of $0.86M).
3. **Built cost** from the NbTi work breakdown in RESULTS.md (`wbs.py`, 103 MJ coil), split in two:
   - Items that don't scale with materials (design, tooling, cold test, QA, dump, switch, shipping, leads): **F = $2.85M** at 103 MJ. Assume F grows as (stored energy / 103 MJ)^a, with **a = 0, 0.3 or 0.5** (guess: bigger coils need more analysis and longer tests, but not proportionally more).
   - Items that scale with materials (winding, structure, cryostat, conductor, impregnation, joints): **1.45× materials**.
   - At 10 units, design and tooling are shared across units and winding labor learns (85 % curve).
4. **Effective magnet factor** = (built cost − conductor C) / M, on the same basis as the break-even factor. It wins if it is below break-even.

## Results

Effective magnet factor of the built coil (first unit / tenth unit) against break-even:

| Rule at 100 MW | Stored energy | Materials M | a = 0 | a = 0.3 | a = 0.5 | Break-even |
|---|---|---|---|---|---|---|
| **Low-pass 0.1 Hz** (optimizer at 300 iterations) | 420 MJ | $1.8M | **3.2 / 2.1** | 4.0 / **2.5** | 4.8 / **2.9** | **3.30** |
| ERCOT 10 MW per 5 s | 6.4 GJ | $9.5M | 1.8 / **1.4** | 2.6 / 1.8 | 3.9 / 2.5 | 1.62 |
| Ride-through duty | 2.0 GJ | $4.5M | 2.2 / **1.6** | 3.1 / 2.0 | 4.3 / 2.7 | 1.67 |
| Notch 0.3–0.7 Hz | 93 MJ | $0.8M | 4.9 / 3.0 | 4.8 / 2.9 | 4.7 / 2.9 | 2.05 |

Bold means SMES is cheaper.

**Reading:**
- **Low-pass 0.1 Hz** is the only rule where the built coil wins robustly. It needs a short series or fixed costs that stay flat with size. Margin at the middle case (a = 0.3, ten units): (3.30 − 2.5) × $1.8M × 1.656 ≈ **$2.4M** (range $1.2–3.6M), on a supercap cost of $86M. A first unit wins only if fixed costs stay flat with size (3.15 vs 3.30, about $0.4M). The 0.1 Hz row was rerun at 300 optimizer iterations instead of 50: SMES costs fell $0.3–0.5M and break-even moved from 3.19 to 3.30, so optimizer noise is about $0.5M here, not the ±$1M feared.
- **ERCOT and ride-through** need huge coils (2–6 GJ). They win only if a multi-GJ coil needs no more design and testing than a 100 MJ one (a = 0) *and* ten are built. That is not credible for a first-of-a-kind GJ magnet.
- **The notch** needs a small coil, where fixed costs dominate. It loses at any scale.

## What a magnet company would need to say

For the 0.1 Hz case to be real, a vendor would have to quote a ~420 MJ, NbTi, 4 K solenoid (about 100 MW) for under about **$7M first unit or $5M at ten units**, including design, test and installation, but excluding converter, cryoplant and controls. That is the specific question to ask; it can go with [quote request 1](../QUOTE-REQUESTS.md).

## Caveats

- **Scaling, not design.** The 100 MW coils were optimized in gridrules, but their work breakdowns were not; the fixed/scaled split comes from the 103 MJ coil. A 6 GJ coil may need new structure concepts (and the virial floor grows with energy), so its scaled items could exceed 1.45×.
- **The exponent a is a guess.** It decides most of the table.
- **Break-even factors carry about ±$1M optimizer noise** (gridrules.md), which is a third of the 0.1 Hz margin.
- **Grid rules are hypothetical.** No utility currently imposes a 0.1 Hz low-pass on a data-center load.
- **The 4 K cryoplant** for a 420 MJ NbTi coil is priced by the main model, but its availability and service costs at this size were not checked.
- **Audit (Dec 12):** the first version used a 0.87 salvage-only factor and counted the conductor inside M; both are corrected above. The conclusion did not change.
