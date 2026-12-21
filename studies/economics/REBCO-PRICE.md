# REBCO tape price used in the model (Dec 2026)

The price is for 4 mm tape with 2 × 20 µm copper, per meter, before the +15 % striation premium and +35 % winding fabrication.

| Case | Central | Low | High |
|---|---|---|---|
| Today, 10–100 km order | **$18/m** (model default, `SMES_TAPE`) | $12/m | $30/m |
| 2030 volume | **$10/m** | $6/m | $16/m |

- **Today.** Mass-produced PLD tape sells for about $15–30/m (Faraday Factory review, 2025), and 4 mm tape is slit from 12 mm, so it costs about 0.35–0.45× the 12 mm price. The previous model value of $24/m was fair to slightly high.
- **2030.** Faraday Factory reports that the price halves with every 10× increase in volume. Fusion demand (CFS took most of the 2021–23 world output for SPARC) points to roughly 2× lower prices by 2030. The $10–20/kA·m targets are aspirations, not quotes.
- **Price per kA·m.** At 20 K and 5 T, $18/m comes to about $17/kA·m with the model's Ic fit (about 1,040 A for 4 mm tape at the worst field angle, after a 0.88 derate). That fit matches top-grade Faraday Factory tape. Average commercial tape scatters ±30 %. A second-source buy should take about 20 % off Ic, which is roughly the same as pricing at the high end.

**Gaps:**
- No vendor publishes prices, and the CFS contract price is undisclosed.
- I found no public $/m for SuperOx, Fujikura, SuNAM, Shanghai Superconductor or SuperNode.
- Getting quotes is the first sourcing task.

**Sources:**
- [Molodyk et al. review](https://www.utupub.fi/items/96bc78a0-c271-48f0-9dd4-f14ec5f06bd3/full)
- [SpaceDaily on PLD REBCO](https://www.spacedaily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html)
- [Faraday Factory, CERN 2024](https://indico.cern.ch/event/1296489/contributions/5881530/attachments/2902968/5091645/Molodyk-Wed-Or12.pdf)
- [SuperPower, CCA 2025](https://indico.cern.ch/event/1347361/contributions/6308479/attachments/3029135/5346980/2025%20CCA%20presentation_SuperPower_yz.pdf)
- [NextBigFuture 2023](https://www.nextbigfuture.com/2023/09/markets-and-future-costs-of-superconducting-magnets-and-superconducting-wire.html)
