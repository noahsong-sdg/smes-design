# Series production and an SMES-specific converter

Sources: `converter_smes.py` → `converter_smes.json`, `converter_smes.log` (156 s); `series.py` → `series.json`.

## Where the SMES cost sits (central NbTi optimum, 90 MJ stored, $18.8M over 20 years)

| Item | $M |
|---|---|
| Magnet at bottom-up cost (conductor 0.22, copper 0.05, structure 0.13, cryostat 0.23) × 1.56 contingency | 0.98 |
| Cryocoolers | 0.73 |
| Converter, before contingency | 5.05 |
| Capex total | 10.5 |
| Opex | 0.41 / yr (converter loss 157 kW, cryo wall power 34 kW, O&M) |

At bottom-up cost the converter is the largest item. At built-magnet cost (median ≈ 23× bottom-up for 90 MJ), the magnet is.

## E7: converter improvements (`converter_smes.py`, `converter_fair.py`)

Both technologies already share the same converter structure: a grid inverter at $175/kW plus a storage-side stage at $75/kVA on its own rating (SMES chopper on P/s_min, supercap DC-DC on P·V_high/V_low). A first run gave the improvement to SMES only. That is not a fair test: the supercap's bidirectional half-bridge DC-DC has about the same switch count as an SMES chopper leg, and better devices help both. The fair run gives the same improvement to both.

| Improvement | SMES only: gap at central SC | **Both: gap at central SC** | Both: break-even, SC $18k / k 1.0 |
|---|---|---|---|
| None | +0.38 | **+0.38** | 3.9× |
| Storage-side stage at 0.5× $/kVA | −1.47 | **+0.20** | 4.2× |
| Low loss (chopper 0.15 %, DC-DC 0.5 %) | −0.26 | **+0.26** | 4.0× |
| Both | −2.15 | **+0.04** | 4.4× |
| Current-source converter (SMES only, one stage at $250/kVA) | +1.35 | — | — |

- **Converter improvements are not an SMES advantage.** Given to both, they lower both costs by about the same amount (SMES 18.64 → 16.11, SC 18.26 → 16.08). The gap closes to +$0.04M but SMES still does not win at central supercapacitor assumptions.
- The SMES-only result (−$2.15M) holds only if an SMES chopper is genuinely cheaper per kVA than a supercap DC-DC stage. I found no basis for that. The SMES chopper also conducts the full magnet current all the time, which is a loss the supercap does not have.
- A single-stage current-source converter costs more, because its whole rating is P / s_min.

## E6: series production (learning curve on the built-magnet cost)

The first unit costs the built-magnet fit at 90 MJ:
- median: $23.1M, 23.5× bottom-up;
- 5 % quantile: $6.0M, 6.1×.

Unit N costs first × N^log2(pr). The table gives the number of identical magnets built before the unit cost reaches break-even.

| Target (break-even factor) | From 5 % quantile, pr 0.80 / 0.85 / 0.90 | From median, pr 0.80 / 0.85 / 0.90 |
|---|---|---|
| Central converter, SC $18k, k 1.0 (3.9×) | **5 / 7 / 20** | 264 / 2,110 / 134 k |
| Improved converter for both, SC $18k, k 1.0 (4.4×) | 3 / 4 / 9 | 177 / 1,214 / 57 k |
| SC $25k, k 1.5 (3.3×) | 7 / 15 / 60 | 443 / 4,301 / 402 k |
| SMES-side engineering bull (14×) | 1 | 5 / 9 / 29 |

- **The first unit decides everything.** If an in-house line can build its first magnet like the cheapest 5 % of past magnets (about $6M for 90 MJ), then 5–20 units reach break-even if supercaps cost $18k/kWh and wear fast. At central supercap assumptions, SMES does not break even at any magnet cost. If it builds like the median past magnet, it needs hundreds to millions of units.
- Typical progress ratios: 0.80–0.90 for manufactured hardware. The Green & Strauss magnets were one-off detector magnets, not series products, so the right first-unit cost for a production storage magnet is not known.

## What this means for an SMES company

1. **The converter is the largest bottom-up line but not a differentiator.** Improvements help supercaps equally. Only an SMES-specific saving would matter, and none is identified.
2. **Design the magnet for manufacture from unit one.** The first-unit cost matters more than the learning rate. In-house winding, a standard module, and a simple cryostat are aimed at that number.
3. **Get the supercapacitor wear data.** If k ≈ 1, all targets get easier.

## Limits

- The converter variants change prices and losses that are not quoted.
- The learning curve is applied to the whole magnet + cryostat cost, with a floor at bottom-up. Real learning applies mostly to labour and fabrication, not to conductor material.
- The first-unit costs come from a fit to 34 detector magnets with large scatter (sd of ln C = 0.82).
- Only one design (the 90 MJ central NbTi optimum), one trace and one facility size (20 MW).
