# L05: Projected cost curves (ai_smoothing, 20-yr TCO)

**Claim tested.** Sourced cost forecasts (REBCO driven by fusion demand, cryocoolers, SiC converters) let SMES beat the best competitor on 20-year TCO for ai_smoothing by 2035. The duty is 40 MJ usable, 20 MW, 5e6 full swings/yr, with competitor replacements included.

**Kill criterion (set before computing).** The lever is **killed** if the central 2035 tape forecast stays above the crossover tape price against the best central competitor. It is **inconclusive** if only the optimistic tape path reaches the crossover. It **survives** if the central path reaches it.

**Method** (`costcurves.py` → `costcurves.json`, `costcurves.log`)
- **SMES.** Integrated `model.evaluate`, re-optimised with differential evolution (DE, seeded from the baseline optimum) for every scenario. Tape, cryo $/W, cryo efficiency, PCS $/kW, contingency and BOP are monkeypatched.
- **Converter loss.** The model omits converter loss, so I added a 3 % round-trip loss (ASSUMED) to every technology, worth $3.3 M over 20 yr.
- **Supercap.** `aging.py` life model; the swing depth is chosen to minimise TCO.
- **LFP ESS and LTO power battery.** Equivalent-full-cycle life EFC = N_full·D^(1−k); the energy installed is chosen to minimise TCO.
- **Replacements.** Priced at the projected price in the year they happen, undiscounted (the model's convention).
- **Bands.** lo / mid / hi are corner cases: all inputs cheap, all central, or all expensive for that technology.

| Input (2026 → trend) | lo / mid / hi | Basis |
|---|---|---|
| REBCO 4 mm $/m | 10 / 18 / 30 (model 24) | T1–T4, T7 |
| Tape learning rate per doubling × years per doubling | 25 %×1.7 / 19 %×2.6 / 12 %×5 | T5, T6 |
| Tape price, 2030 · 2035 ($/m) | 5.1 / 13.0 / 27.1 · 2.2 / 8.7 / 23.8 | derived |
| Cryocooler installed $/W at 25 W, 20 K | 2000 / 3000 / 4000; −3 / −1.5 / 0 %/yr; efficiency +2 / +1 / 0 %/yr | C1, C2; trend ASSUMED |
| SiC PCS $/kW (AFE + DC-DC) | 120 / 250 / 350; −6 / −3 / −1 %/yr | P1–P3; Li-ion pays 0.7× (ASSUMED, no DC-DC stage) |
| Supercap $/kWh installed | 8k / 15k / 27k; 15 / 10 / 5 % per doubling | S1–S3 |
| Supercap N_full and depth exponent k | 1.5 / 1.0 / 0.5 M cycles; k 2 / 1.5 / 1 | S1, S4 |
| LFP $/kWh; EFC | 110 / 180 / 260; 10k / 6k / 4k | B1, B2, B5 |
| LTO $/kWh; EFC | 400 / 650 / 1000; 30k / 20k / 15k | B3 |
| Li-ion cost trend | −8 / −5 / −2 %/yr | B4 |
| Li-ion shallow-cycle exponent k | 1.3 / 1.13 / 1.0 | B6: 0.5 % DoD gives ~2× EFC → k ≈ 1.13 |

**Results: 20-yr TCO, $M, lo / mid / hi**

| | SMES (re-optimised, + converter loss) | Supercap | LFP | LTO | Crossover tape price vs best mid competitor |
|---|---|---|---|---|---|
| 2026 | 16.1 / **27.9** / 41.6 | 12.0 / **23.0** / 91 | 14.1 / 25.5 / 80 | 12.0 / 25.6 / 79 | **$5.4/m** (~$27/kA·m, 77 K sf) |
| 2030 | 13.5 / **24.6** / 39.6 | 10.9 / **21.2** / 88 | 12.5 / 22.7 / 75 | 10.7 / 22.6 / 73 | **$4.4/m** (~$22/kA·m) |
| 2035 | 11.5 / **21.5** / 37.4 | 9.8 / **19.3** / 85 | 11.1 / 19.8 / 69 | 9.5 / 19.4 / 67 | **$3.3/m** (~$16/kA·m) |

- **Baseline.** The model alone gives $27.0 M at $24/m. At the mid case of $18/m it gives $24.6 M before the converter-loss line.
- **SMES floor.** Even at free tape, SMES costs $20.8 M (2026), $19.5 M (2030) and $18.0 M (2035). Tape is only 14–21 % of SMES TCO. The PCS dominates: $5 M bare, ×1.56 after contingency and BOP.
- **Against the optimistic competitor band,** no tape price ≥ $0 wins in any year.
- **Against the pessimistic competitor band,** SMES wins at any current price (crossover ≥ $30/m). That corner needs supercap k = 1 and Li-ion life limited by throughput.
- **The three competitors are within ~10 % of each other at mid.** Several mature chemistries all sit near $19–23 M, so the comparison does not rest on one competitor's assumptions.

**Do the forecasts reach the crossover?**
- **Central forecast: no.** It gives $13.0/m in 2030 and $8.7/m in 2035, against crossovers of $4.4/m and $3.3/m. That is 2.6–3× short.
- **Optimistic forecast: yes, around 2032.** It is $3.6/m in 2032 against a crossover of ~$4.0/m, and $2.2/m in 2035.
- **Context.** The crossover of ~$16–27/kA·m at 77 K self-field sits at the long-term industry target of $10–20/kA·m (T2). Today's price is $50–100/kA·m.
- **Manufacturing cost is already close.** Shanghai Superconductor's reported 2025 unit cost is RMB 74/m (T3). On the 12 mm basis it reports in, that is about $3.5/m for 4 mm, at a 73 % gross margin. The crossover therefore needs price to fall to today's manufacturing cost; it does not need new physics.

**Verdict: inconclusive by the pre-set rule, and killed on central forecasts.** Only the most aggressive tape path, with 25 % learning and +50 %/yr output, gets there (~2032), and only against central competitors.

Caveats:
1. **The duty flatters SMES.** It counts 5e6 full swings/yr. On the real trace (FIDELITY-AUDIT D4: 34 k fatigue-equivalent swings), competitor wear largely disappears.
2. **Downtime is excluded.** The reliability model gives SMES more downtime, so leaving it out also flatters SMES.
3. **The pessimistic competitor corner is not physical.** The 2026 hi band, about $80–90 M, combines every bad competitor input at once.

**What would test this for real**
1. Get a binding volume quote (>100 km, 4 mm, Ic(20 K, 3 T) spec) from Shanghai Superconductor, Faraday Factory and Fujikura at 2027–28 capacity. The lever needs ≤ $5/m.
2. Get an MV SiC current-source PCS quote. The PCS is now the largest SMES line, and the NOAK contingency on it is worth ~$4 M.
3. Run shallow-cycle tests: supercap k, and Li-ion EFC at <0.5 % DoD at 0.5 Hz. These set the competitor band, which is wider than the whole tape effect.

**Sources**
- T1 2025 international price $50–100/kA·m (77 K sf); fusion-grade ~$300/kA·m at 20 K; targets $50 → $10–20/kA·m; CICC: RMB 167 → 21/kA·m (2023 → 2028): [China HTS 2026 market report](https://faxiangongchang.com/en/reports/china-high-temperature-superconductor-industry-2026-market-report)
- T2 Short-term target $50/kA·m, long-term $10–20/kA·m (PLD REBCO review, *Superconductivity* 2025): [EurekAlert](https://www.eurekalert.org/news-releases/1101339)
- T3 Shanghai Superconductor ASP RMB 279/m, unit cost RMB 74/m, 73 % gross margin (2025); capacity 2,829 km (12 mm) in 2025, plan 15,000 km/yr; Chinese tender prices RMB 100–180/m: T1 report
- T4 2023 volume price $150–200/kA·m (historical): [NextBigFuture](https://www.nextbigfuture.com/2023/09/markets-and-future-costs-of-superconducting-magnets-and-superconducting-wire.html)
- T5 "HTS price halves with every 10-fold volume increase" (= 19 %/doubling): [Molodyk, Faraday Factory, CERN 2024](https://indico.cern.ch/event/1296489/contributions/5881530/attachments/2902968/5091645/Molodyk-Wed-Or12.pdf)
- T6 Output growth: 2024 global output 3,100 km vs demand 3,400 km (12 mm); Eastern Superconductor 6,000 km/yr (4 mm), doubling in 2026; Fujikura 3–4× by FY2027; CFS–Fujikura >10,000 km for ARC; Proxima ~5,000 km/yr by 2030 (T1; [OilPrice](https://oilprice.com/Alternative-Energy/Nuclear-Power/Fusions-Next-Race-Is-Over-Superconducting-Tape-Not-Plasma.html)); CCID market forecast 13× from 2024 to 2030
- T7 4 mm Ic at 77 K sf of 204–280 A (NIMS datasets), so 0.20 kA is used for the $/kA·m conversion: [NIMS MDR](https://mdr.nims.go.jp/filesets/c6b7766d-f6ca-44af-805c-efac829235bd/download)
- C1 Cooler capital cost at 20 K, C(k$) = 9.3·R^0.41 (about $1.4 k/W at 25 W, cooler only, 2015 $): [Green, CEC 2015, doi:10.1088/1757-899X/101/1/012001](https://indico.cern.ch/event/344330/contributions/806613/attachments/677812/931257/C1OrA-01_Slides.pdf). C2: the efficiency correlation is the model's existing Strobridge-type curve; no improvement trend data was found.
- P1 Chinese BESS PCS spot price $7–12/kW (Si, grid-tie only, Dec 2025): [SMM](https://www.metal.com/en/markets/38). P2 SiC substrate price −25 to −30 % in 2024: [TrendForce via DIGITIMES](https://digitimes.com/news/a20241021PD216/sic-capacity-substrate-2024-government.html). P3 the model's $250/kW is kept as central for a MW current-source chopper plus AFE (ASSUMED; no MV SiC $/kW benchmark was found).
- S1 EDLC (1 MW, 45 s; 2025 estimate): storage block $19.2 k/kWh, BOP $7.6 k/kWh, 1 M cycles, 23–26 % LCOS reduction path: [DOE SI-2030 Supercapacitor TSA](https://www.energy.gov/sites/default/files/2024-02/10_Technology%20Strategy%20Assessment%20-%20%2310%20Supercapacitors_508_rev.pdf). S2 $10 k/kWh system, $40/kW: [Thunder Said Energy](https://thundersaidenergy.com/?p=71119). S3 market +30 %/yr CAGR 2021–30 (S1); the learning band is the repo's (`uncertainty.py`). S4 `aging.py`.
- B1 2025 stationary pack price $70/kWh, LFP pack $81/kWh: [BNEF 2025](https://about.bnef.com/insights/clean-transport/lithium-ion-battery-pack-prices-fall-to-108-per-kilowatt-hour-despite-rising-metal-prices-bloombergnef/). B2 2024 system price $165/kWh global, $236/kWh US: [Energy-Storage.news](https://www.energy-storage.news/battery-storage-system-prices-continue-to-fall-sharply-bnef-and-ember-reports-find/). B3 SCiB ≥20 k cycles; LTO priced at ~3× LFP per kWh: [Toshiba](https://asia.toshiba.com/scib/), [EEPower](https://eepower.com/technical-articles/lto-batteries-for-peak-shaving-in-mobile-and-stationary-applications/). B4 NREL 2023 update, 2030 at $245 / $326 / $403 per kWh (4 h): [NREL](https://research-hub.nrel.gov/en/publications/cost-projections-for-utility-scale-battery-storage-2023-update/). B5 3–10 k cycles for LFP (S2). B6 micro-cycles at 0.5 % DoD gave ~3,000 vs ≤1,500 EFC: [Soto et al., J. Energy Storage 2022](https://academica-e.unavarra.es/handle/2454/44003)
