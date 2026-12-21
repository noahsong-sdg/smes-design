# SMES vs supercaps: current results (REBCO, audit 3)

This is the single current write-up. Older NbTi and pre-audit results are in [the historical NbTi edition](history/nbti/). Every input is listed, with its basis, in [ASSUMPTIONS.md](ASSUMPTIONS.md).

**Setup:**
- The SMES is a REBCO solenoid at 20 K. Tape costs $18/m for 4 mm (see [REBCO-PRICE.md](REBCO-PRICE.md)).
- Costs are 20-year totals in $M, discounted at 5 % real, net of the value left in the equipment at the horizon.
- Both technologies use the same converter basis and replace their converters every 15 years.
- **Magnet factor (mf)** multiplies the bottom-up cost of winding, copper, structure and cryostat. Bought tape is priced separately and is not scaled, so mf 0 still pays for all the tape.
- The supercap fade exponent k is unmeasured: k = 1 means fast shallow-cycle wear, 2 means slow.

## Prior work

- **Mohammadi, Hoang, Wada, Bui and Su (U. Michigan-Dearborn), "Grid-Mode-Aware AI Data Center Power Smoothing via Bayesian-Optimized Hybrid Energy Storage System", [arXiv:2611.03436](https://arxiv.org/abs/2611.03436), Nov 2026.** A battery-plus-supercap hybrid at facility level, on a synthetic 75–160 MW load. The controller is tuned to damp a 0.5 Hz grid mode and hold a 10 MW band. It is a controls paper: there is no capex, no SMES, no single-technology or no-storage baseline, and wear is a flat cost per MWh ($5/MWh for supercaps) with no cycle-depth effect.
- **Chen, Zhang, Jiang, Gou, Zhou, Yang and Shen, "Energy reliability enhancement of a data center/wind hybrid DC network using superconducting magnetic energy storage", *Energy* 2023, [doi:10.1016/j.energy.2022.125622](https://doi.org/10.1016/j.energy.2022.125622).** SMES shared between a wind feeder and a data center on a DC network, protecting against voltage sags. It has a kW-scale prototype and a MW-scale simulation, and gives a 5.44–18.41 year payback, mostly from avoided sag losses. It does not address AI load swings or compare with supercaps. (Read from the abstract; the full text was not accessible.)

**What is new here:** SMES and supercaps each designed by an optimizer for the same AI swing duty, then compared on 20-year cost. That includes wear depending on cycle depth, a line-by-line coil build, 42 measured traces and no-storage baselines.

## Headline

On the central data-center duty (rack capacitors on, 0.2 Hz grid controller), the supercap bank costs **$17.03M** ($12k/kWh, k 1.5).

| Case | 20-yr SMES cost | Result |
|---|---|---|
| mf 0 (tape only, no build cost) | $17.19M | SMES loses by $0.16M |
| mf 1 (bottom-up) | $18.84M | SMES loses by $1.81M |
| Break-even | – | **none: tape plus converters already cost more** |

Break-even exists only where supercaps are pessimistic: mf 2.35 at $18k/kWh and k 1, mf 0.71 at $18k/kWh and k 1.5.

**With the Dec 2026 revisions together** (`ws_headline.py`: the sourced cost inputs from [costs.md](workstreams/costs.md) and the mechanism wear model from [wear.md](workstreams/wear.md); SMES design held at the central optimum, supercap bank chosen per wear sample):

| Cost inputs | SMES | Supercap (wear p5–p95) | Gap | SMES cheaper |
|---|---|---|---|---|
| Low | $10.6M | $8.6M ($8.0–9.1M) | +$2.0M (+1.5 to +2.6) | 0 % |
| **Central** | **$12.7M** | **$11.0M ($10.0–11.9M)** | **+$1.7M (+0.8 to +2.7)** | 0 % |
| High | $20.8M | $19.5M ($17.6–21.5M) | +$1.3M (−0.7 to +3.2) | 12 % |

Both totals fall by about $6–8M, mostly from bottom-up converter prices and per-technology markups. The cost inputs alone widen the gap to $2.2M; the wear model narrows it back to $1.7M, because its cycling term penalises high bank voltage and pushes the bank to a lower, larger design. At old inputs the ledger reproduces the wear model's own totals exactly. SMES is never cheaper at low or central prices; at high prices (expensive supercaps, high markups) it wins in 12 % of wear samples. With the magnet priced at its tape alone (mf 0), SMES ties at central prices (+$0.15M against the median wear-model supercap) and wins at high prices, so "SMES loses even at tape-only cost" no longer holds after the revisions. **The number to quote: SMES costs about $1.7M more over 20 years (about 15 %), with a 90 % range of +$0.8M to +$2.7M.** Re-optimising both designs under the revised prices barely moves this: the SMES optimum drops its current floor from 73 % to 68 % (the sourced chopper is cheaper), giving +$1.6M (+0.6 to +2.6) at central prices and SMES cheaper in 2 % of samples; the supercap banks do not change. (Audit note, Dec 12: an earlier version of this table reported +$2.2M because it applied the wear model's lives to the wrong bank design.)

## Where the money goes

Both totals reconcile exactly (central case, mf 1; `decomp.py`):

| $M, 20-yr PV | SMES | Supercap |
|---|---|---|
| Storage device (magnet + cryostat / cell bank + thermal) | 3.39 | 2.30 |
| Converters | 8.21 | 7.58 |
| Controls and cryocooler | 0.73 | 0.39 (controls) |
| Operating cost (power, losses, O&M) | 5.32 | 5.02 |
| Replacements | 3.95 (converters) | 4.49 (bank + converters) |
| Salvage at year 20 | −2.76 | −2.75 |
| **Total** | **18.84** | **17.03** |

**Converters are about $11–12M of each total; the storage device itself is under a fifth.** The $1.8M gap is:
- magnet vs cell bank: +$1.1M;
- larger SMES converter and controls: +$1.0M, because the chopper must carry full current at the lowest coil voltage;
- SMES running losses: +$0.3M. Of about 190 kW of SMES converter loss, only about 44 kW is the chopper conducting the coil current all the time, plus about 11 kW of cryocooler power. The rest is ordinary converter loss on energy moved, which the supercap pays too ([cost inputs](workstreams/costs.md));
- supercap bank replacement: −$0.5M.

## First-principles bounds

From `floors.py` (central duty, 20 yr, 5 %).

**Is storage needed at all?** Instead of storage, the GPUs can be held at a power floor, with dummy load filling the dips. Burned energy is cooled too (PUE 1.2) and discounted like every other cost.

| Option | 20-yr cost |
|---|---|
| Supercap bank alone | **$17.0M** |
| SMES alone (REBCO, bottom-up) | $18.8M |
| SMES alone (NbTi, bottom-up) | $16.8M |
| LFP battery alone | $35.0M |
| Flywheels alone | $56.2M |
| 50 % floor + smaller supercap | $31.8M |
| 70 % floor, no storage (the lowest floor that meets the 10 MW limit) | $43.2M |

Burning power is the most expensive option. Every MW of floor costs about $13M over 20 years, so storage is clearly worth buying. The question is only which storage.

**Magnet budget.** SMES cost is linear in magnet cost, so you can solve for the whole-magnet cost (tape, winding, copper, structure and cryostat, with contingency) at which SMES ties the supercap:

| Conductor | Bottom-up magnet | Budget to tie | Built-magnet fit, median / 5 % |
|---|---|---|---|
| REBCO 20 K | $3.29M | **$2.02M** | $18.3M / $4.8M |
| NbTi 4 K | $1.05M | **$1.21M** | $25.2M / $6.6M |

The REBCO budget is less than its tape alone ($2.08M). The NbTi budget sits just above its bottom-up cost, so an NbTi coil must be built near materials cost: about 1/20 of the fit's median and 1/5 of its best 5 %.

## Flywheels and batteries

From `alternatives.py`. Every option uses the same duty, margins, converter prices, replacement and salvage rules. (This audit also gave the dedicated LFP case the converter replacement and salvage credit the other options already had, raising it from $34.3M to $35.0M.)

| Option, central duty | 20-year cost |
|---|---|
| Supercaps ($12k/kWh, k 1.5) | **$17.0M** |
| SMES, REBCO, materials cost | $18.8M |
| LFP battery, dedicated: fast / medium / slow shallow-cycle wear | $35.0M / $23.1M / $19.9M |
| **LFP battery the site already owns:** extra wear and losses only | **$29.0M / $9.4M / $4.5M** |
| Flywheels, $600 / $1,200 / $2,400 per kW | $34.0M / $56.2M / $100.6M |

**Flywheels** are priced by power, and this duty needs 19 MW for only about 1.5 seconds of energy. The model uses short-duration UPS-class modules (333 kW, 1.5 kWh). It needs 57 of them, and their price alone is about $23M. Rotor fatigue doesn't matter: with 125,000 full-cycle design life and shallow swings, the rotors outlast 20 years for any fatigue exponent from 3 to 10. Standby loss (0.5–3 % of rating) moves the total by only $1–4M. To tie supercaps, flywheels would have to cost about $140/kW including their drive. The cheapest sourced price is $600/kW before installation.

**A battery the site already owns is a dark horse, but an unproven one.** Many AI sites will have a large battery for backup or energy trading. If it also does the smoothing, you pay only for the extra wear. The table's exponent law measures depth against the whole 40 MWh battery and extrapolates three decades past any data. The [wear workstream](workstreams/wear.md) replaces it with a per-cycle wear ratio r (a shallow cycle's wear per full-equivalent cycle, relative to a full cycle): **$4M at r = 0.05, $11M at r = 0.3, $32M at r = 1**; it ties the supercap near r = 0.5. A citation check found that the main LFP study (Naumann 2020) reports *unexpectedly large* loss from shallow mid-charge cycles, so a low r is not supported: the shared battery wins only if shallow cycles prove at least about 2× gentler than full ones. It is a lower bound: it assumes the battery's converter can follow 1-second swings and that smoothing never clashes with its other jobs.

## What it would take to build the NbTi coil

From `wbs.py`. This replaces the magnet factor with a costed work breakdown of the central NbTi design: 103 MJ, 4.9 T, bore radius 1.48–1.66 m, 1.27 m tall, 3,390 turns at 2.3 kA, 33.5 km wound, a 10 t structure and a 40 m² cryostat. Every hour count and rate is a labelled low/likely/high guess, sampled 20,000 times. The converter, controls (including quench-detection electronics), cryoplant and land are priced elsewhere and left out.

| Line (first unit) | Median $M |
|---|---|
| Design and analysis, 2,000–12,000 engineer-hours | 1.26 |
| Winding, 40–200 crew-hours per km | 0.44 |
| Cold test campaign | 0.38 |
| Structure, $15–60/kg fabricated | 0.35 |
| Tooling | 0.33 |
| Cryostat, $3,000–15,000/m² | 0.31 |
| QA, dump resistor, DC switch, shipping and install | 0.21 + 0.19 + 0.19 + 0.19 |
| Conductor, current leads, impregnation, joints | 0.19 + 0.10 + 0.19 + 0.04 |

| Units built | Cost per unit, 5 % / median / 95 % |
|---|---|
| 1 | $3.7M / **$4.5M** / $5.6M |
| 10 | $2.4M / $2.8M / $3.3M |
| 100 | $2.0M / $2.4M / $2.9M |

The budget to tie is $1.21M, or $0.78M once the model's own contingency and balance of plant are taken out. No sample reaches either, even at 100 units. The cheapest 5 % of 100-unit builds costs $2.0M, so NbTi SMES does not tie the supercap at any plausible build cost. The first unit's $4.5M also sits below the built-magnet fit's best 5 % ($6.6M), so the breakdown is not pessimistic.

## Is more study worth it?

Over much wider bands (see [bands.md](workstreams/bands.md)), the value of perfect information rises to **$2.7M**, and none of it comes from any single input alone.

From `voi.py`, on the 200 global-sensitivity samples (REBCO). Perfect information on every input before choosing is worth **$31k** on the central duty and **$3k** on the compliant one. No single input, binned on its own, changes the choice. On today's ranges, nothing is worth measuring to settle SMES vs supercaps. Further work only pays if it widens a range, for example a tape-price or magnet-build quote far outside what was sampled.

## Ride-through and site size

From `ridethrough.py`, prompted by the two papers above.

**Ride-through.** Chen et al. value SMES mostly by avoided sag losses. Both technologies can ride through a sag, so that value is the same for both and cancels out. What differs is the cost of the reserve: each store must also carry the whole site (21.7 MW) for T seconds from the bottom of its swing.

| Ride-through | SMES | Supercap | SMES − supercap |
|---|---|---|---|
| none | 18.84 | 17.03 | +1.80 |
| 0.2 s | 21.01 | 18.71 | +2.31 |
| 0.5 s | 21.26 | 18.79 | +2.48 |
| 1 s | 21.93 | 18.93 | +3.00 |
| 2 s | 23.03 | 19.17 | +3.86 |

A reserve widens the gap. SMES pays for stored energy, while a supercap bank is already oversized for heat and wear, so it holds the reserve almost for free.

**Site size.** The same model at about 100 MW, two ways:

| Case | Design energy | SMES (materials cost) | SMES (tape only) | Supercap | Magnet budget |
|---|---|---|---|---|---|
| 20 MW central | 30 MJ | 18.84 | 17.19 | 17.03 | none |
| 100 MW, ramp limit grows with the site | 148 MJ | **82.79** | 77.47 | 83.22 | $10.4M (materials $9.6M) |
| 100 MW, same absolute 10 MW/s ramp limit | 949 MJ | 137.54 | 122.85 | 122.48 | none |

If the grid allowed a 100 MW site five times the ramp, SMES would win by $0.4M at materials cost, because magnet cost grows more slowly than energy. Grid rules cap ramp and swing in absolute MW, though, so a bigger site needs far more storage. On that duty, SMES loses even with a free magnet. Even then, the 0.2 Hz controller leaves 42 MW of peak-to-peak swing on the grid, so a compliant 100 MW design would need still more storage. Optimizer noise is about ±$1M on the 100 MW rows (the 1 s and 2 s tape-only values are out of order).

## Deeper checks (Dec 2026)

Eight independent workstreams questioned the model's assumptions from first principles. Each has its own module (`src/smes/integrated/economics/ws_*.py`) and write-up in [workstreams/](workstreams/). None changes the verdict at 20 MW; one finds a conditional opening at 100 MW.

| Question | Answer | Detail |
|---|---|---|
| Do realistic **facility traces** help SMES? | No. In 8 bottom-up scenarios SMES loses by $0.5–2.5M (mf 1). The swing is set by the largest synchronized job, not the GPU count; realistic duties are 5–14 MJ, smaller than the central 19.7 MJ, which hurts SMES because its converter and cryogenics don't shrink. | [traces.md](workstreams/traces.md) |
| Does any **grid rule** favor SMES? | At 20 MW no: within ±$1.5M on every usable rule. At 100 MW, NbTi wins on every filter, notch and swing rule, but only if the coil costs under **1.6–3.2× its materials**; a built coil is about 4× ([wbs](#what-it-would-take-to-build-the-nbti-coil)). REBCO loses (reproduces ride-through's +$15M). | [gridrules.md](workstreams/gridrules.md) |
| What do **rack capacitors** do? | Today's 65 J/GPU removes only content above about 8 Hz ($0.8M off the supercap). In-rack supercap shelves could shrink the facility store to 3.8 MJ, but all-in-rack costs $12.5–47M (break-even about $10.5k per shelf). On 1 s lockstep SMES still wins on the residual; on the typical load it never does. | [rackcaps.md](workstreams/rackcaps.md) |
| Would another **magnet shape** help? | No. The squat solenoid is optimal. Toroid +$4.8M (2.2× tape, 4.5× steel), force-balanced coil +$9.5M, shield coil +$1.4M, split units +$2.6M or more. The whole magnet is only about $3.4M of the total. | [geometry.md](workstreams/geometry.md) |
| Is the **10 kV cap** a lever? | No. It doesn't bind (the optimizer picks about 7 kV, current floor s ≈ 0.73). The coil stores about 1.5× its usable energy, not 3.5×. Converter $/kVA sets s, not voltage. Higher voltage adds $1–1.8M once insulation and series devices are priced. | [voltage.md](workstreams/voltage.md) |
| Are the **cost inputs** right? | Bottom-up converters and per-technology markups cut both totals by about $6M: SMES $12.7M, supercap $10.5M, gap **+$2.2M**. A same-vendor quote for the SMES chopper and supercap DC-DC matters most. | [costs.md](workstreams/costs.md) |
| Is **shallow-cycle wear** right? | The D<sup>−k</sup> law is the wrong form: any throughput-driven wear gives k ≈ 1 at 0.5–5 % depth. Mechanism model: supercap $17.6M (p5–p95 $16.5–18.6M), gap **+$1.2M** (+$0.2 to +$2.4M), SMES cheaper in 5 % of samples. A $150–250k, 9–12 month cell test settles it; a $30k pilot bounds it. | [wear.md](workstreams/wear.md) |
| Over **very wide bands**? | 3,000 samples over wide bands: SMES is cheaper in **10.6 %** (7.3 % on grid-compliant duties). The magnet build factor explains 39 % of the variance, tape 10 %, trace 8 %. SMES wins about 2 times in 3 only when the magnet costs under 3.3× materials, supercaps cost over $16k/kWh and tape is under $11/m. Perfect information is worth $2.7M, but only for learning magnet factor, tape and supercap price together: a magnet-build quote is the measurement worth most. | [bands.md](workstreams/bands.md) |

**The one opening:** a large site (about 100 MW) under absolute grid limits, with an NbTi coil built for under about 2–3× materials. Scaling the work breakdown to those coil sizes ([nbti-100mw.md](workstreams/nbti-100mw.md)) leaves only the 0.1 Hz low-pass rule: a ~420 MJ coil at 2.0–2.8× materials for a tenth unit, saving about $1.2–3.6M of $86M (1–4 %). The specific ask for a magnet company: a ~420 MJ NbTi solenoid under about $7M first unit, $5M at ten.

## Questioning the framing (Dec 2026)

The checks above take the problem as given: an AC site, a pure technology, today's prices. Four more studies question that framing. Prices are the revised central inputs, SMES is re-optimised, and the supercap comes from the wear model.

| Question | Answer | Detail |
|---|---|---|
| Does an **800 V DC** data center change it? | Yes, against SMES. DC itself is neutral; voltage matching decides. Whichever store needs an extra conversion stage loses about $4M. At 800 V the coil is mismatched: **+$3.2M** (coil straight on the bus at 32 kA) or +$5.6M (with a step-up stage). Only a 10 kV DC bus with an unstackable supercap flips it (−$2.4M; a tie, +$0.25M, if isolated stages cost what volume EV-charger modules do), and nobody is building one. The isolated-stage price is bracketed at 0.5–2× an inverter from published sources. | [dc.md](workstreams/dc.md) |
| What if **GPUs and racks smooth first**? | It shrinks the site market, and SMES's share faster. At 10 % of today's swing the supercap costs $1.5M; SMES still loses by $1.3M (1.9×), because the cryoplant and controls don't shrink. If upstream layers remove the fastest content first, as they do, the gap grows to +$1.8–2.7M: they take what SMES is good at. A 90 % GPU power floor costs $18.3M over 20 years and rack storage $11–32M, against $10.9M for site supercaps. | [source.md](workstreams/source.md) |
| Does SMES win **one band inside a hybrid**? | No. Every split, 0.03–3 Hz, either pairing, costs $2.0–5.6M more than a pure supercap: both parts still peak near full power, so the converters nearly double. | [hybrid.md](workstreams/hybrid.md) |
| Does **time** close the gap? | At 20 MW, only if supercap prices stop falling: crossover 2029–2032 on central-to-fast tape. At the historical supercap rate (−3 %/yr real, from 2006 and 2026 cell prices) the gap shrinks to +$0.2M by 2040 without crossing. At 100 MW (materials cost) SMES leads now; NbTi's lead falls from $11.1M to $6.2M by 2040 ($2.6M at DOE's funded-innovation rate). | [time.md](workstreams/time.md) |

**What changes:** the 20 MW conclusion holds and hardens. Every reframing either leaves the gap near +$1.6M or widens it. Two things are new:
- **The 100 MW opening narrows with time.** It is best for a coil built soon, while supercaps are still expensive, though at historical rates about half the materials-cost lead survives to 2040.
- **Voltage matching is a design rule.** In an 800 V data center, a coil belongs where the voltage is medium. The likeliest such place is inside the solid-state transformer, an untested idea worth putting to Spinor.

## Rigor checks (Dec 2026)

| Check | Result | Detail |
|---|---|---|
| **Joint uncertainty**, 3,000 samples, all inputs at once | Gap median **+$1.9M** (p5–p95 −1.7 to +6.2); SMES cheaper in **21 %**. Magnet cost explains 49 % of the spread, then SMES chopper 15 %, cell price 12 %, supercap DC-DC 11 %; wear under 8 %. | [joint.md](workstreams/joint.md) |
| **Optimiser robustness**, 6 seeds, 24 polished multi-starts | One run overstates SMES by up to $0.27M (two design basins). Best design found: **+$1.36M**. The fair central gap is about +$1.4M. | [robust.md](workstreams/robust.md) |
| **Ideal hybrid controller** | Even with peak powers that never add, every hybrid costs $1.5–3.9M more than pure supercaps. | [hybrid.md](workstreams/hybrid.md) |
| **Coil physics** (virial, specific energy, quench) | Both coils pass: steel ~6× the static virial floor (fatigue-sized), 10–11 kJ/kg against a ~12.5 kJ/kg benchmark, hot spots 84 K and 150 K. | [physics.md](workstreams/physics.md) |
| **Real-trace scenarios** at revised prices | SMES loses all 8 by $1.1–2.9M, in 0 % of wear samples. | [validate.md](workstreams/validate.md) |
| **Quotes** | Drafted, ranked by the joint run: magnet build, chopper, supercap DC-DC, cells. | [RFQ.md](RFQ.md) |

**Net:** the central gap is about **+$1.4M** (best optimiser result), not +$1.6M. Four checks confirm the direction; the joint run shows it is less certain than one-at-a-time bands suggest (21 % of joint draws favour SMES), and that the magnet build cost is the number to buy.

## What each audit fix did

Fixes added one at a time on the central duty (`ablate.log`). The first row reproduces the earlier headline exactly.

| Model | SMES mf 0 | SMES mf 1 | Supercap |
|---|---|---|---|
| Before audit 3 | 16.43 | 21.68 | 18.98 |
| + REBCO quench detection 0.5 s | 16.40 | 21.88 | 18.98 |
| + 10 kV voltage cap | 16.14 | 21.59 | 18.98 |
| + salvage value | 14.17 | 18.84 | 17.03 |
| + tape removed from the magnet factor | 17.19 | 18.84 | 17.03 |

- The physics fixes are small and offset each other: +$0.20M and −$0.29M.
- **Salvage helps both:** SMES −$2.75M, supercap −$1.95M. On the old factor scale break-even moves from 0.49× to 0.61×.
- **The factor redefinition changes no cost at mf 1.** It only changes what "mf 0" means. On the old scale break-even is 0.61×; on the new scale there is none.

## How far real magnets are from break-even

The built-magnet fit (34 magnets, cost against stored energy) puts a first unit of the central 63 MJ design at:
- **median $18.3M:** 5.6× the REBCO bottom-up magnet ($3.3M), or mf 13 on the new scale;
- **5th percentile $4.8M:** mf 2.2.

The earlier "built magnets cost about 20×" was measured against the NbTi bottom-up. REBCO tape is far dearer, so the same fit sits much closer to REBCO's bottom-up.

With a Wright learning curve on everything except tape (`series.log`), units needed before break-even:

| Target | mf | Median first unit, pr 0.80 / 0.85 | 5th-percentile first unit, pr 0.80–0.90 |
|---|---|---|---|
| Central, $18k k1 | 2.35 | 222 / 1659 | 1 |
| 1 s lockstep, k1.5 $12k | 2.74 | 138 / 862 | 1 |
| 3 s lockstep, k1.5 $12k | 1.63 | 690 / 7895 | 3–8 |
| Central, $12k k1.5 | none | never | never |

A typical builder needs hundreds of units. A best-in-class builder breaks even at once, but only on loads or supercap assumptions that favor SMES.

## REBCO tape price

At mf 1, central duty:

| Tape | 20-yr SMES cost | vs supercap $17.03M |
|---|---|---|
| $30/m | $20.28M | +3.25 |
| $18/m | $18.84M | +1.81 |
| $10/m | $17.40M | +0.37 |
| $6/m | $16.57M | **−0.46** |

Only at about $6/m, the low end of 2030 forecasts, does SMES win the central case at bottom-up cost.

## Magnet layout and conductor

The layout comparison (`architectures/compete.log`, rerun after audit 3) optimizes every layout and conductor on the central duty. It uses the same converter layout as the main runs, with mf 1.

| Layout | NbTi 4 K | MgB2 10 K | REBCO 20 K |
|---|---|---|---|
| Plain solenoid (B) | **$16.61M** | $18.79M | $19.33M |
| Shielded solenoid (C) | $17.39M | $20.42M | $20.91M |
| 2 modules (D) | $18.64M | – | – |
| Toroid (A) | – | – | $27.54M |

- **The plain solenoid is the cheapest layout for every conductor**, so the main runs' choice holds.
- `compete.py` puts the REBCO solenoid $0.5M above the main runs ($19.33M vs $18.84M). It uses its own structure options and optimizer settings.
- **NbTi at 4 K beats supercaps at bottom-up cost.** Its break-even magnet factor is **1.32×** on the central case ($12k/kWh, k 1.5) and 3.3× at $18k/kWh (`crossover_nbti.log`).
- But NbTi materials are cheap ($1.05M bottom-up at 103 MJ), so the same built-magnet fit puts a first NbTi unit at mf 31 (median) or 7.9 (5th percentile). In dollars, NbTi must be built for about **$1.3M**, against a fit median of $25M.
- Rows in `compete.log` also include whole-site and DC-bus converter layouts. Those aren't comparable unless the supercap gets the same layout, and the log doesn't label them; `compete.json` records the layout in `basis`.

## Discount rate and horizon

| Case | Central ($12k, k 1.5) | Best case ($18k, k 1) |
|---|---|---|
| 20 yr, 3 % | 0.01 | 2.77 |
| 20 yr, 5 % | none | 2.35 |
| 20 yr, 7 % | none | 2.05 |
| 20 yr, 10 % | none | 1.65 |
| 30 yr, 5 % | none | 2.45 |
| 40 yr, 5 % | 0.04 | 2.64 |

A low discount rate and a long horizon help SMES a little, because the supercap's replacements weigh more.

## Loads built to favor SMES

Lockstep training with no rack capacitors. Break-even mf at $18/m tape ($10/m in brackets):

| Load | Cycles per year | k 1.5, $12k, 20 yr | $18k k1, 40 yr |
|---|---|---|---|
| No rack caps, central | 4.2×10⁶ | none (0.70) | 2.67 (4.89) |
| 1 s square wave | 1.9×10⁷ | **2.74 (4.95)** | >5 |
| 3 s | 9.2×10⁶ | 1.63 (3.30) | >5 |
| 10 s | 3.0×10⁶ | 0.06 (0.81) | 1.95 (3.67) |
| 30 s | 1.0×10⁶ | none (none) | none (0.65) |

Deep, fast 1–3 s swings are the only loads with room for SMES. That is below the median built magnet (mf 13) but within reach of the best builders.

## Real traces

The 42 node traces from Elsayed et al. 2026 (H100/B200, 20 ms resolution), with rack capacitors on and off, give 84 cases per row. Compared against the supercap at k 1.5, $12k/kWh.

| How nodes add up | SMES wins at mf 0 | at mf 1 | SMES − SC at mf 1 |
|---|---|---|---|
| Lockstep, 20 yr | 2 / 84 | 0 / 84 | +$0.8–3.4M |
| Lockstep, 40 yr | 4 / 84 | 0 / 84 | +$0.9–4.3M |
| 32 groups ±50 ms, 20 yr | 3 / 84 | 0 / 84 | +$0.8–3.4M |
| Independent phases, 20 yr | 0 / 84 | 0 / 84 | +$0.7–1.2M |

Under the old factor definition, where mf 0 also made the tape free, SMES wins all 84 lockstep cases at mf 0 and none at mf 1 (`traces_20_oldmf.log`). So the earlier "84/84 at mf 0" was free tape, not a better model.

Measured traces are milder than the synthetic iteration loads. Timing jitter between nodes barely matters; fully independent phases make SMES lose everywhere.

## Hybrid

(Earlier hybrid run, old inputs; the revised study is in [hybrid.md](workstreams/hybrid.md).) SMES takes the fast part of the swing (crossover 0.5–10 Hz) and supercaps the slow part. It costs **$5.4–13.3M more** than supercaps alone in all 48 cases: two converters, two devices, and a small fast part.

## Converter fairness

| Converters | Central ($12k, k 1.5) | Supercap-pessimistic ($18k, k 1) |
|---|---|---|
| Base | SMES +$1.80M | SMES −$1.60M, break-even mf 2.35 |
| Cheap for both | SMES +$1.19M | SMES −$2.22M, break-even mf 3.06 |

Cheaper converters help SMES slightly, because its converter is the larger one.

## Supercap wear

Central duty, $12k/kWh:

| Wear model | Life | Replacements | Bank oversize | 20-yr cost |
|---|---|---|---|---|
| Voltage and temperature only | 34.6 yr | 0 | 7.3× | $16.22M |
| k 2 | 26.2 yr | 0 | 7.8× | $16.40M |
| k 1.5 | 19.5 yr | 1 | 7.3× | $17.03M |
| k 1 | 17.6 yr | 1 | 8.3× | $18.34M |

k is worth $2.1M across its range, more than the whole SMES gap.

## What would have to be true for SMES

1. REBCO at about $6/m, **or**
2. a magnet built within about 2× bottom-up (only the best 5 % of past builds; the NbTi work breakdown says even 100 units cost about 2.3× bottom-up), **and** either deep, fast (1–3 s) lockstep swings with no rack capacitors, or supercaps at ≥$18k/kWh that wear fast (k ≈ 1).

Caveats:
- **Converters dominate both totals**, so converter $/kW and the SMES chopper rating matter more than any magnet input. Both are judgement, not quotes.
- **The built-magnet fit comes mostly from low-temperature magnets.** Using it for REBCO assumes build overhead tracks stored energy, not conductor.
- **k is unmeasured** at data-center swing depths. It is the largest single uncertainty.
- **Prices are assumptions, not quotes**: tape, supercap $/kWh and converter $/kW.
- **Flywheel prices are 2019 figures** (PNNL/DOE, Mongird et al.: $600–2,400/kW), and the rotor fatigue exponent is a guess. Neither moves flywheels near the supercaps.
- **A shared battery's other jobs are not modeled.** Backup reserve and energy trading may conflict with continuous smoothing.
- **Workstream numbers are not yet folded into the headline.** Each was run against the central model and is reported relative to it; the revised cost inputs and the mechanism wear model are not yet the defaults.
- **`evidence/sensitivity.json` is superseded.** It prices SMES with the older `ai_smoothing.smes_opt` ($27.5M on the central duty), not the `global_sensitivity.one` model used everywhere here ($18.84M). Use it only as the historical prior that GLOBAL-SENSITIVITY.md cites; never quote its SMES numbers.
- **The ΔP²/2R ramp formula understates storage energy by 1.3–6×** on real traces (the grid follows the uneven square wave unevenly); use the trace numbers.
- **Grid oscillation damping is modeled only as a notch rule** (no content in 0.3–0.7 Hz): about 6 MJ at 20 MW, where supercaps win by $0.6M ([gridrules.md](workstreams/gridrules.md)). Closed-loop damping of a real grid mode is not simulated.
- **Sag-protection value is assumed equal for both** technologies, and so cancels. Only the cost of holding the reserve is compared.
- **The power floor is the only no-storage option costed.** Shifting or staggering jobs, which lose compute rather than burn power, are not.
- **Learning curves** appear only in `series.py` and `wbs.py`, not in the main runs.
- **The work breakdown's hours and rates are judgement**, not quotes. Engineering hours drive most of its spread.
- **The value of information is only as wide as the sampled ranges.** It cannot price a surprise outside them.
