# DC power architecture

Code: `src/smes/integrated/economics/ws_dc.py`. Output: `evidence/ws_dc.json`.

**Short answer.** DC itself doesn't favour either technology; voltage matching does. Whichever store needs an extra conversion stage to reach the bus loses about $4M. On the 800 V DC buses the industry is building, supercaps match and the coil doesn't, so the gap roughly doubles to +$3.2M. Only a 10 kV DC bus with a supercap that can't be stacked to 10 kV flips the result (−$2.4M), and no one plans such a bus.

## Where the industry is going (sources)

- **The architecture:** medium-voltage AC → solid-state transformer (SST) → 800 V DC to the racks. Sources:
  - the [OCP SST design specification v0.3](https://www.opencompute.org/documents/ocp-sst-design-specification-v0-3-final-pdf/) (Google, Microsoft, NVIDIA, June 2026);
  - [NVIDIA 800 VDC architecture](https://blogs.nvidia.com/blog/800-vdc-power-architecture-ai-factory);
  - SSTs announced by [Siemens with Reinhausen](https://theregister.com/on-prem/2026/08/17/siemens-and-reinhausen-turn-up-the-voltage-for-hungry-ai-racks/5288565), Eaton, Sungrow and Vertiv.
- **Supercap partnerships:** Skeleton is partnered with DG Matrix on 800 V DC.
- **No source plans a medium-voltage DC campus bus.**
- **Medium-voltage supercaps already exist** as modular multilevel converters with supercaps in each submodule (E-STATCOM; Hitachi Energy's hybrid E-STATCOM). That is how a supercap reaches medium voltage without an isolated stage.

## Layouts priced

| Layout | SMES | Supercap |
|---|---|---|
| ac (today) | grid inverter + chopper, coil ≤ 10 kV | grid inverter + DC-DC |
| dc800_direct | chopper straight on 800 V: coil ≤ 0.8 kV, ~32 kA | DC-DC to the bus, no inverter |
| dc800_iso | isolated step-up DC-DC (priced like the inverter, 1 % loss) to a ~10 kV link | DC-DC to the bus |
| mvdc | chopper straight on a 10 kV DC bus | ~1 kV bank behind an isolated stage (priced like the inverter, 1 % loss) |
| mvdc_sc_stacked | chopper straight on 10 kV | bank stacked to ~10 kV (or MMC submodules), non-isolated |

SMES is re-optimised per layout. Each supercap bank is re-chosen per wear sample (n = 60).

**Isolated-stage price (swept, not assumed).** Two sources bracket an isolated DC-DC stage against a grid converter of the same rating:
- about 2× a modular multilevel converter for HVDC-class isolated DC-DC (non-isolated 1.1–1.3×): [DC-DC Converters for DC Transmission Grids, Springer](https://link.springer.com/rwe/10.1007/978-3-030-71619-6_52-1);
- about 0.5×: dual active bridge €150–250/kW against an AC-DC front end at €300–450/kW, in an [offshore-hydrogen review](https://www.theseus.fi/server/api/core/bitstreams/b951c265-7a85-498e-a4f9-76f2d85ce08f/content).

For scale, whole solid-state transformers sell for about $0.30–1.00/W today, 3–5× a conventional transformer ([Latitude Media](https://www.latitudemedia.com/news/does-the-market-finally-have-an-opening-for-solid-state-transformers/), [Thunder Said Energy](https://thundersaidenergy.com/downloads/solid-state-transformers-the-architects-dream/)). A third, closer-to-product anchor: volume EV fast-charger power modules (power-factor correction plus an isolated SiC DC-DC, 15–40 kW, about 97.5 % efficient) sell for about $20–29/kW at module level ([market data via OpenPR](https://www.openpr.com/news/4183597/global-40kw-ev-charging-module-for-dc-charger-market-to-reach-usd)), 0.2–0.26× the model's $110/kW inverter. They are ~1 kV units; a 10 kV stage would stack them in series. The study runs 0.25×, 0.5×, 1× and 2× the grid-inverter $/kW.

## Results: SMES − supercap ($M, median and p5–p95)

| Layout | Low prices | Central | High |
|---|---|---|---|
| ac | +1.84 | **+1.63** (+0.74 to +2.54) | +1.42 |
| dc800_direct | +2.51 | **+3.16** (+2.26 to +4.07) | +3.61 |
| dc800_iso | +5.42 | +5.59 | +8.33 |
| mvdc | −1.74 | **−2.35** (−3.24 to −1.43) | −5.49 |
| mvdc_sc_stacked | +1.84 | **+1.62** (+0.73 to +2.54) | +1.42 |

Isolated-stage price sweep, central prices (gap, P(SMES cheaper)):

| Isolated stage at | dc800_iso | mvdc |
|---|---|---|
| 0.25× (EV-module price) | +2.99 (0 %) | +0.25 (32 %) |
| 0.5× inverter | +3.85 (0 %) | −0.62 (87 %) |
| 1× | +5.59 (0 %) | −2.35 (100 %) |
| 2× | +8.86 (0 %) | −5.80 (100 %) |

The 800 V result holds at any stage price. The 10 kV DC win does not survive cheap isolated stages: at EV-module prices it is a tie (+$0.25M, SMES cheaper in 32 %). So the only DC case that favoured SMES depends on isolated converters staying expensive, which volume SiC is undoing.

At central prices: SMES $12.56M (ac), $9.86M (800 V, 32 kA coil), $8.33M (10 kV DC); supercap $10.93M (ac), $6.71M (any bus it matches).

## What it means

- **The extra stage is the whole effect.** Remove the inverter from both and the gap is unchanged (mvdc_sc_stacked = ac). Add a stage to one side and that side loses $4–7M.
- **At 800 V the coil is mismatched.** Directly on the bus, it needs about 32 kA, so its leads and chopper conduction losses grow. With a step-up stage it pays for a second converter. Either way SMES loses by more than on AC.
- **The one SMES-shaped opening is inside the SST.** An SST has internal medium-voltage stages. A coil connected there, rather than on the 800 V output, would be voltage-matched. This is a hypothesis to put to Spinor, not something modelled.

## Caveats

- **Isolated-stage price is bracketed, not quoted.** The HVDC and offshore-hydrogen sources are not data-center products; the EV-module price excludes cabinets, cooling and the series-stacking insulation a 10 kV stage needs, so 0.25× is a floor. A vendor quote for a 20 MW, 1 kV ↔ 10 kV isolated DC-DC would settle it.
- **Optimistic for supercaps:** the stacked-supercap case adds nothing for string insulation or balancing.
- **The 32 kA coil is priced by the same model as the 3 kA one.** Its lead heat and conduction losses scale with current, but high-current lead design is not checked.
