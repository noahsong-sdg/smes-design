# Joint uncertainty

Code: `src/smes/integrated/economics/ws_joint.py`. Output: `evidence/ws_joint.json`.

**Short answer.** With every revised input and every wear input sampled at once (3,000 Latin-hypercube samples), SMES costs **+$1.9M more at the median** (p5–p95: −$1.7M to +$6.2M) and is cheaper in **21 %** of samples. Four inputs explain 87 % of the spread: magnet cost (49 %), the SMES chopper price (15 %), the supercap cell price (12 %) and the supercap DC-DC price (11 %). Wear inputs explain under 8 %. In the cheapest tenth of magnet-cost draws, SMES wins about half the time.

## Method

- Each input is drawn between its low and high revised case values (`ws_costs.revised(0)` and `(2)`), log-uniform for prices, uniform otherwise. Markups are drawn per technology.
- `magnet_x`, a multiplier on the whole magnet cost (tape price and build overrun together), is log-uniform 0.5–2.0, centred on 1. Judgement: tape at $10/m gives about 0.7; a first-of-a-kind overrun of 2× is common.
- The five wear inputs are drawn over `ws_wear.sample`'s ranges.
- SMES keeps the central re-optimised design (re-optimising per sample moves the gap by under $0.1M; ws_headline). The supercap bank is re-chosen per sample.
- Importance: standardised rank-regression coefficients on the gap (rank R² 0.93, so the linear-in-ranks picture is adequate).

## Results

| Input | SRRC | Share of explained spread |
|---|---|---|
| magnet cost multiplier | +0.68 | 49 % |
| SMES chopper $/kVA | +0.38 | 15 % |
| supercap $/kWh | −0.34 | 12 % |
| supercap DC-DC $/kVA | −0.32 | 11 % |
| wear: calendar/cycling split w | −0.22 | 5 % |
| magnet markup | +0.18 | 3 % |
| wear: rated full cycles | +0.15 | 2 % |
| everything else | | < 3 % |

## What it means

- **The joint win rate (21 %) is higher than the one-at-a-time picture suggests,** because the bands combine: cheap magnet, expensive cells and an expensive DC-DC together. The median still favours supercaps by about $1.9M.
- **This ranks the quote requests** (RFQ.md). Magnet build cost first: nothing else comes close. Then the chopper and the supercap DC-DC: the converters on each side. Then cell price. Wear testing is worth the least.

## Caveats

- The magnet multiplier band is judgement and carries half the result. A real build cost (nbti-100mw.md) would replace it.
- Inputs are sampled independently. In reality converter prices on both sides move together, which narrows the spread.
