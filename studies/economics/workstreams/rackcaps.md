# Rack-level storage: competitor or complement to facility SMES?

Code: `src/smes/integrated/economics/ws_rackcaps.py`. Output: `ws_rackcaps.json` (run takes about 14 min on 8 workers).

## How the model treats rack capacitors today

In `ai_smoothing.make_duty(rack=True)`:

- **Size:** 65 J per GPU (NVIDIA GB300 NVL72 power shelf), 50 % usable (judgement). Across the 11,389 GPUs in the 20 MW block that is 0.37 MJ usable, about 18 J per kW of IT load.
- **What they filter:** a first-order low-pass on the whole facility load. The corner is the lowest one whose energy swing fits in 0.37 MJ. On the central trace that corner is **8.5 Hz**, so the capacitors remove only content above about 8 Hz: sub-second edges and spikes. There is no power limit on the capacitors.
- **Cost and who pays:** zero. They come with the rack, so the rack buyer pays and the storage study ignores them. They also have no wear model.
- **Effect:** small. Facility energy drops from 20.2 to 19.7 MJ and power from 17.8 to 16.9 MW. The supercap bank drops from $17.80M to $17.02M, which matches the RESULTS headline of $17.03M.
- **floors.py** always runs with rack caps on and adds a GPU power floor before them.

## What vendors ship

| Product | Energy | Power | J per kW of IT | Band removed (this model) | Price | Label |
|---|---|---|---|---|---|---|
| GB300 NVL72 power-shelf electrolytics (LITEON) | 65 J/GPU, about 4.7 kJ per rack | full rack power | ~36 (18 usable) | > ~8 Hz | bundled, $0 extra | sourced (NVIDIA blog) |
| GB300 firmware: power cap at job start, ramp-rate limits, "GPU burn" floor on ramp-down | none | – | – | slow ramps; floor fills the dips | energy burned | sourced (NVIDIA blog); the floor level is the operator's choice |
| Delta power capacitance shelf (lithium-ion capacitors, ORv3) | 300 kJ (15 s at 20 kW) | 20 kW | ~2,300 per shelf on a ~130 kW rack | > ~1.3 Hz with one shelf per rack | not public; $8k / 15k / 30k used | energy and power sourced (Delta); price is a guess |
| Flex + Musashi hybrid-supercap CESS; Eaton XLHV 1U bank; Panasonic EDLC modules | similar class | – | – | – | not public | announcements only (no ratings found) |
| ORv3 Li-ion BBU shelf (about 6 modules, minutes of hold-up) | MJ per shelf | ~15–33 kW | 10⁴+ | – | ~$600/kWh used | guess; built for backup, not cycling |

Why one shelf per rack is not enough: the rack swing is about 110 kW (85 % of about 130 kW), and one shelf supplies only 20 kW. Carrying the whole swing takes **6 shelves per rack**, which this run calls "licN".

## Results (20 MW block, 168 racks, central accounting, supercap $12k/kWh with k 1.5, REBCO at $18/m)

### 1. Facility duty left over as rack storage spreads (adoption = share of racks fitted)

Central trace:

| Tier | Adoption | Facility E (MJ) | Facility P (MW) | Load pp5 (MW) | Facility SC ($M) | Rack cost ($M, $15k shelf) |
|---|---|---|---|---|---|---|
| none | – | 20.2 | 17.8 | 19.5 | 17.80 | 0 |
| PSU caps | 100 % | 19.7 | 16.9 | 19.2 | 17.02 | 0 |
| 1 LIC shelf | 50 % / 100 % | 18.9 / 17.6 | 16.1 / 14.5 | 18.5 / 17.8 | 15.96 / 14.20 | 1.96 / 3.92 |
| 6 LIC shelves | 25 / 50 / 75 / 100 % | 12.3 / 7.9 / 4.9 / 3.8 | 13.3 / 8.9 / 4.4 / 1.0 | 15.1 / 10.7 / 6.3 / 2.9 | 13.2 / 8.9 / 4.7 / 1.4 | 5.9 / 11.8 / 17.6 / 23.5 |

The 1 s lockstep trace behaves the same way. With 6 shelves at 100 % the residual is 0.8 MJ and 0.5 MW, already within the 10 MW ERCOT limit. Fully fitted racks need no facility store at all.

### 2. All smoothing in the racks vs all at the facility

- Facility supercap only: **$17.8M** (central), **$18.6M** (1 s lockstep).
- All in racks (6 shelves × 168 racks, ×1.56 contingency and balance of plant): **$12.5M / $23.5M / $47M** at $8k / 15k / 30k per shelf, before any replacements. Break-even is about **$10.5k per shelf**.
- **Wear decides it, and it goes against the racks.** Rack shelves carrying the full swing see about 3×10⁵ full-equivalent cycles per year. Lithium-ion capacitors are rated about 10⁵–10⁶ cycles (judgement), so they need replacing every 0.3–3 years. The rack prices above leave that out, so the all-in-rack option is optimistic.
- Mixes do not help at $15k per shelf. At 50 % adoption, rack $11.8M plus facility $8.9M = $20.7M, more than the facility-only $17.8M.
- **Li-ion BBUs as smoothers fail outright.** At about 3×10⁵ cycles per year against a 1,000–3,000 cycle life, they would last days.

### 3. Does facility SMES win on the residual? (mf = magnet build-cost factor)

| Trace | Rack tier, adoption | Facility SC | SMES mf 0 | SMES mf 1 |
|---|---|---|---|---|
| central | none | 17.80 | 17.86 | 19.42 |
| central | PSU 100 % | 17.02 | 17.13 | 18.82 |
| central | 1 LIC 100 % | 14.20 | 14.82 | 16.14 |
| 1 s lockstep | none | 18.63 | **16.40** | **17.39** |
| 1 s lockstep | PSU 100 % | 17.59 | **15.56** | **16.45** |
| 1 s lockstep | 1 LIC 100 % | 15.44 | **13.89** | **14.67** |

- **Central trace:** SMES never wins. Adding rack storage widens the gap: $0.06M at mf 0 with no racks, $0.62M with one LIC shelf.
- **1 s lockstep:** SMES wins at mf 1 by $1.2M, $1.1M and $0.8M. Rack storage at 1 s shrinks the facility power more than its energy, so SMES (paid by energy) keeps most of its edge.
- **6-shelf racks:** SMES was not run on these residuals, because the residual (≤ 1 MW at full adoption) is too small to matter. Any store there costs about $1M.

### 4. Doing nothing in hardware: GPU power floor (firmware)

| Floor | Central: burn MW, 20-yr $M, pp5 MW | 1 s lockstep: burn MW, $M, pp5 MW |
|---|---|---|
| 0.5 | 1.6, $21M, 13.5 (not compliant) | 2.1, $28M, 10.4 (not compliant) |
| 0.7 | 3.3, $43M, 8.3 | 3.3, $43M, 6.1 |
| 0.9 | 5.0, $65M, 3.2 | 4.5, $59M, 1.4 |

A floor high enough to meet the 10 MW ERCOT limit costs **$40–65M**, 2–4× any storage option. It only makes sense as a fallback during store outages, which is how `ai_smoothing` already uses it. Firmware ramp limits on ramp-up cost compute time rather than energy; they are not priced here.

## Findings

1. **Today's rack capacitors are nearly irrelevant to the facility duty.** They are about 18 usable J per kW, filter only above about 8 Hz, and cut the facility supercap cost by 4 %. The model's "rack on" and "rack off" cases differ mainly in peak power, not in energy.
2. **Rack storage is a complement in practice.** The likely deployment, 0–1 LIC shelf per rack, removes 0.5–2 Hz content and trims the facility store by 10–20 %. It does not replace the facility store.
3. **All-in-rack smoothing becomes a competitor only below about $10k per shelf and with cells that survive about 3×10⁵ cycles per year.** No vendor publishes either figure.
4. **SMES on the residual:** the rack layer does not change the existing verdict. It loses on the typical trace, and it wins only on deep 1 s lockstep swings, at mf ≤ 1 with $18/m tape, even with one LIC shelf per rack.

## Labels

- **Sourced:** 65 J/GPU; GB300 smoothing features (power cap, ramp management, burn); Delta shelf 15 s at 20 kW; Flex/Musashi and Eaton products exist.
- **Judgement:** 50 % / 75 % usable energy; LIC cycle life 10⁵–10⁶; BBU 1,000–3,000 cycles.
- **Guess:** shelf price $8–30k; BBU $600/kWh.
- **Inherited from ai_smoothing:** 1.8 kW per GPU; 130 kW rack (implied by 72 GPUs at 1.8 kW).

Caveats:
- The rack store is an ideal low-pass with an energy cap and a hard power clip, not a converter model. Racks are assumed in phase, so adoption blends linearly.
- Rack shelves get no O&M, no replacement and no losses, so the all-in-rack cost is a lower bound.
- The SMES runs use DE with maxiter 80. The mf 0 margins under $0.1M are within optimiser noise.
- The run takes about 14 min, over the 10 min target. Cut `MF` or the adoption grid to speed it up.

Sources: NVIDIA developer blog, "How New GB300 NVL72 Features Provide Steady Power for AI" (2025); ServeTheHome and Utility Dive coverage of the same; Delta EMEA data-center power page (power capacitance shelf, 15 s at 20 kW); IDTechEx and Data Center Knowledge on in-rack supercapacitors (Eaton XLHV, Panasonic, Flex/Musashi); Global Technology Research (BBU shelf of 6 modules).
