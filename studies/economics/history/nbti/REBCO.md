# REBCO 20 K solenoid vs supercapacitor (`rebco.py`)

This is the same pipeline as CROSSOVER (differential evolution per point, central constants) with the conductor swapped from NbTi at 4.2 K to REBCO tape at 20 K. The tape price is $ per meter of 4 mm tape. The model's central price is $24/m. Today's market is roughly $20–40/m, and $6–12/m is a volume target, not a quote. The NbTi rerun reproduces $18.64M, as before.

## 20-year cost at magnet factor 1 ($M), central load (fc 0.2 Hz)

| Magnet | Bottom-up magnet | SMES TCO | vs supercap $12k, k 1.5 (18.26) |
|---|---|---|---|
| NbTi 4.2 K | 1.10 | 18.64 | +0.38 |
| REBCO 20 K, tape $24/m | 3.87 | 21.87 | +3.61 |
| REBCO, $12/m | 2.44 | 19.34 | +1.08 |
| REBCO, $6/m | 1.59 | **17.83** | **−0.43** |

## Break-even magnet factor

| Supercap case | NbTi | REBCO $24 | REBCO $12 | REBCO $6 |
|---|---|---|---|---|
| Central load, $12k, k 1.5 | never | never | never | 1.2× |
| Central load, $18k, k 1.0 (bull) | 3.9× | 1.1× | 1.9× | 3.3× |
| Compliant load (fc 0.05), $12k, k 1.5 | never | never | never | never |

- **At today's tape prices REBCO is clearly worse than NbTi**: about $3.2M more. The tape costs 3.5× more than NbTi wire for the same job, and the savings from 20 K cryogenics don't cover that.
- **REBCO beats NbTi only if tape reaches about $6–8/m.** At $6/m it is the first case in which SMES wins at central supercapacitor assumptions without anything else changing. The margin is thin ($0.4M), and it is gone by a 1.2× magnet factor.
- The 20 K cryoplant is cheaper and more reliable than 4 K. The model captures the cost but not the reliability, which is a real argument for REBCO that this table does not show.
- The bull-case break-evens are lower than NbTi at every tape price, because a REBCO magnet's bottom-up cost is larger, so each 1× of magnet factor costs more.

## What this means for Spinor
If they are building REBCO, **their economics depend on the price of tape**. That price should be the first number to get from suppliers (Faraday Factory, SuperOx, SuperPower/Furukawa, Fujikura, SuNAM, Shanghai Superconductor) at their volume. The second is whether the magnet can be built near bottom-up cost.

Caveats: the REBCO critical-current fit, the tape's copper fraction and the quench model come from model.py's central values. Quench protection for HTS at this scale is harder than the hot-spot model assumes. Tape prices are not quotes.
