# Cost inputs workstream: making the unsourced numbers better

Code: `src/smes/integrated/economics/ws_costs.py`. Output: `ws_costs.json` (run with `main(output_dir=...)`).

## Method

The model evaluates the two central designs once: REBCO mf 1 and supercap at $12k/kWh, k 1.5. `ledger()` then rebuilds each 20-year cost line by line. At the old inputs it gives the model's totals exactly: SMES $18.84M, supercap $17.03M, gap +$1.80M.

Each revised input is applied by itself and then all together. The designs stay fixed (first order). If the optimiser ran again, each total could only go down, so the gap might move a little.

Labels: **Sourced** (cited), **Judgement** (reasoned, no direct source), **Guess**. Desk research only. I contacted no vendors, and no number here is a quote.

## Finding before any input changes: the "190 kW chopper loss" is mostly not the chopper

With the model's own numbers, the chopper's conduction loss is **44 kW**: 4 device drops × 3.5 V × 3.17 kA rms. The other ~146 kW is the 1 % + 1.5 % per-pass converter loss on throughput, and the supercap carries that loss too. So the SMES-only running penalty is about 44 kW of conduction plus 11 kW of cryocooler power, not 190 kW. RESULTS.md should be worded this way.

## Revised inputs

| Input | Old | Best estimate (range) | Basis |
|---|---|---|---|
| Grid inverter, including MV transformer and switchgear | $175/kW | **$110/kW** (80–175) | Judgement, anchored on PNNL 2022 storage cost report (Viswanathan et al., PNNL-33283) BESS power-conversion lines and NREL PV/storage cost benchmarks (Ramasamy et al. 2023, NREL/TP-7A40-87303). Exact figures need checking against the tables |
| SMES chopper, bottom-up | $75/kVA | **$52/kVA** (31–93) | Built from parts: 3.3 kV/1.5 kA IGBT modules at about $1,800 each (1,200–2,800; judgement from distributor listings, to verify), derated to 0.55 V and 0.8 I; 2 switches + 2 diodes; 1.5× parallel devices to cut voltage drop; gate drivers, film DC-link capacitors, cooling, DC switchgear and cabinet; then ×1.3 assembly and ×1.4–1.9 vendor margin. No inductor: the coil is the inductor |
| Supercap DC-DC, bottom-up | $75/kVA | **$60/kVA** (37–107) | Same parts method. Half-bridge buck-boost into a DC link at 1.25 × V_high, plus a filter inductor |
| SMES quench dump resistor and DC vacuum breaker (missing from the model) | $0 | **$0.25M** (0.1–0.6) | Judgement: 63 MJ, about 3.6 kA, 7 kV |
| Contingency × balance of plant (BOP) | 1.56 for everything | converter 1.27, magnet **1.75**, cryocooler 1.27, supercap bank 1.38, controls 1.56 | Judgement within the AACE 18R-97 class-4 contingency bands. First-of-a-kind magnet at the top of the band; BOP covers foundations for coil forces, vacuum and the fence. Supercap BOP covers HVAC, containers and NFPA 855 fire suppression |
| Electricity | $0.10/kWh | **$0.08** (0.06–0.12) | Sourced: EIA Electric Power Monthly, Table 5.6.A, US industrial average about 8 c/kWh in 2024 |
| Converter life | 15 yr | **20 yr + 10 % refurbishment at year 10** (12–25) | Judgement: BESS power converters are designed for 20 years, with fan and capacitor replacement |
| Chopper device drop | 3.5 V | **2.6 V** (1.8–3.5) | Judgement from IGBT output curves at about 2/3 rated current with 1.5× devices. The cost of the extra devices is already in the $52/kVA |
| Cryocooler | model, about $0.20M and 5 %/yr | **$0.14M + $16k/yr** (0.10–0.25M, $10–30k/yr) | Judgement: two GM coolers of about 25 W at 20 K with compressors (N+1, about 10 W of load), and cold-head and adsorber service |
| Supercap installed $/kWh | $12k | **$12k** (8–20k) | 48 V modules (Maxwell BMOD0165, Skeleton SkelMod) list at about $19–26k/kWh singly; volume roughly halves that. Judgement from distributor listings; unchanged |
| REBCO tape | $18/m | unchanged | Already sourced in [REBCO-PRICE.md](../REBCO-PRICE.md) |

## How much each change moves the gap (SMES − supercap, old gap +$1.80M)

| Change (alone, central value) | New gap | Moves |
|---|---|---|
| Bottom-up SMES chopper | +0.41 | **−1.40** |
| Bottom-up supercap DC-DC | +2.51 | **+0.71** |
| Technology-specific contingency × BOP | +2.36 | +0.55 |
| Quench dump and breaker added | +2.22 | +0.41 |
| Chopper drop 2.6 V | +1.68 | −0.12 |
| Converter life 20 yr | +1.70 | −0.11 |
| Electricity $0.08 | +1.85 | +0.05 |
| Grid inverter $110/kW | +1.80 | 0.00 (both pay the same, so it shifts both totals by about $2.8M) |
| Cryocooler | +1.80 | 0.00 |

**All changes together:** SMES **$12.70M**, supercap **$10.50M**, gap **+$2.21M**. With every input at its low end the gap is +$2.33M; at its high end, +$2.20M.

Both totals fall by about $6M, mainly from cheaper converters. **So the absolute costs were overstated, but the ranking does not change.** The gap is +$2.2M, compared with +$1.8M before.

Extreme corners, with every input set for or against SMES: the gap runs from **−$3.5M** to **+$7.9M**. Inside its current ranges, SMES can win only if several favourable things happen together.

## Where a real quote would matter most (gap swing across each input's range)

1. **Storage-side converter prices, SMES chopper and supercap DC-DC: $2.6M and $2.4M.** What matters is their ratio, not their level. Ask one vendor to quote both, for example a 26 MVA, 7 kV, 3.6 kA two-quadrant chopper and a 20 MVA, about 1 kV bidirectional DC-DC. That cancels the vendor's margin out of the comparison.
2. **Supercap installed $/kWh: $2.4M.** Get a volume quote for about 20 MWh-rated of 48–51 V modules, racked and with BMS.
3. **Quench dump plus DC breaker: $0.9M**, and **magnet contingency: $0.85M.** A dump-resistor and DC-breaker quote is cheap to get. The grid inverter does not matter for the gap.

## Caveats

- The designs are not re-optimised. Cheaper storage-side kVA should lower the SMES current window `s_min` (currently 0.73), so the bottom-up chopper may help SMES slightly more than shown.
- The device and module prices come from my reading of typical distributor listings, not from prices fetched today. Verify them before citing them as sourced. The same applies to the exact table values in the PNNL and NREL reports.
- The SMES chopper runs at about 7 kV DC. Its grid inverter may need an MV topology costing more per kW than an LV BESS inverter. That would widen the gap and is not costed here.
- The contingency bands are judgement. Putting the magnet at the top of the band is deliberate, because no storage magnet of this kind has been built.

## Integration steps (for the owner of `parameters.py`, `model.py`, `ai_smoothing.py`)

1. Add separate storage-stage prices for the chopper and the DC-DC, replacing the shared $75/kVA, and set the grid inverter to $110/kW.
2. Replace the single `MULT` with multipliers per cost class: converter, magnet, cryo, supercap bank, controls.
3. Add the dump resistor and breaker to the SMES parts list.
4. Set ELEC to 0.08, PCS_LIFE to 20 with a 10 % refurbishment at year 10, and DEV_DROP to 2.6.
5. Add the cryocooler service cost per unit.
6. Reword the "190 kW" line in RESULTS.md (about 44 kW is the chopper).
7. Re-run `decomp`, `crossover` and `global_sensitivity`.
