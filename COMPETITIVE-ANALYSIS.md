# SMES against the alternatives: where it is actually useful

Model: `compare.py` → `out/compare.json`, `out/compare_tco.png`. Twenty-year cost of ownership (TCO) = capex + replacements + losses, standby and O&M, with electricity at $0.10/kWh.
SMES capex comes from `econ.py` (REBCO at 20 K, scaled by energy). Competitor prices are central public figures:

| | Power $/kW | Storage $/kWh | Cycle life | Standby loss | Response |
|---|---|---|---|---|---|
| Li-ion LFP | 200 | 250 | 6 k | ~0 | ~100 ms |
| Li-ion LTO | 200 | 700 | 20 k | ~0 | ~50 ms |
| Supercapacitor | 150 | 10,000 | 1 M | 1 %/h | ~ms |
| Flywheel | 300 | 6,000 | 2 M | 3 %/h | ~10 ms |
| SMES (this design) | ~1,290 total ($/kW) | ~1.85 M | unlimited | cryocooler ~ tens of kW | ~ms |

## Results (20-yr TCO, $M)

| Application | Size | Winner | SMES | Notes |
|---|---|---|---|---|
| Fab voltage-sag ride-through (SEMI F47) | 5 MW, 1 s, 30 events/yr | Supercap 1.1 | 6.9 | Supercaps win by about 6×. Flywheel UPS (~2.5) is the incumbent. |
| AI training load smoothing | 20 MW, 2 s, ~5 M cycles/yr | **SMES 29** | 29 | Supercap 37, flywheel 38. Batteries wear out. **Fragile result:** see below. |
| Pulsed power (fusion, accelerators) | 100 MW, 1 s, 200 k pulses/yr | Supercap 24 | 72 | Flywheel motor-generator sets are the incumbent. |
| Grid fast frequency response | 20 MW, 10 s, 2 k/yr | Supercap 5.3 | 50 | Batteries and supercaps own this market. |

## What this means

1. **SMES loses wherever events are rare.** Its cost is mostly fixed (coil, cryostat, cryocooler power), so a fab that sees 30 sags a year should buy supercaps or a flywheel UPS. This is why the AMSC D-SMES units (Wisconsin, TVA, 2000–01) and the Chubu voltage-dip SMES never scaled commercially.
2. **SMES only wins where cycling is relentless.** It has no wear mechanism, so millions of cycles a year cost nothing extra. AI training clusters are the one current market shaped like this: synchronized GPU power swings at 0.1–20 Hz (Microsoft/NVIDIA/OpenAI, arXiv 2508.14318).
3. **The AI result is fragile.** It counts every swing as a full-depth cycle. Real swings are partial, and supercap life at shallow depth is several times longer. With 3× the supercap life, supercaps win again. Rack-level storage is already being shipped as well (GB300 NVL72 has about 65 J per GPU). So SMES has a niche only if:
   - tape falls toward $15/m (see TAPE-PERFORMANCE-DERIVATION.md), and
   - the site needs tens of MW of buffering at the substation, with ripple above what rack caps absorb.
4. **Pulsed power is the honest second niche.** SMES is not the cheapest there, but it is compact: 37 kWh installed against 139–278 kWh, with no rotating mass and no wear. That helps at accelerators and fusion sites, where floor space is tight and the cryogenics already exist (CERN is studying HTS SMES demonstrators). When the cryoplant is shared, the SMES opex drops and the gap shrinks.
5. **Grid services: no.** Long durations and low prices favour batteries. Bulk SMES has been uneconomic since the 1980s studies, and nothing here changes that.

**Product recommendation.** Do not position this as a generic UPS or grid product. The two defensible entry points are:
- a **substation-level ripple buffer for AI training campuses**, and
- a **compact pulsed-power buffer for sites that already have cryogenics**.

Both depend on tape price, and the coil design here would need re-optimization for power rather than energy: fewer MJ, more kA.

## Limits of this model
- Prices are central estimates with about ±50 % bands. Flywheel and supercap $/kWh vary widely by vendor.
- Cycle life is counted as full-depth cycles. No rainflow counting.
- Power electronics cost is the same per kW for every technology. In practice, SMES needs a current-source or chopper PCS.
- No value is counted for avoided outages. A fab sag costs about $0.5–2 M per event (EPRI), which pays for any of these options within a year.

## Sources
- Supercap and storage costs: DOE Energy Storage Grand Challenge cost report (PNNL, 2024); Thunder Said Energy supercapacitor cost notes
- Flywheel UPS: VYCON and Piller product data (10–30 s ride-through, ~0.4 MW per unit)
- D-SMES: AMSC deployments at WPS and TVA; Chubu Electric Bi-2223 voltage-dip SMES (2007)
- Fab sag cost and SEMI F47 ride-through curve: EPRI; SEMI F47
- AI training power swings: arXiv 2508.14318; storage layering review arXiv 2603.00415
- Pulsed HTS SMES: CERN Indico 2025 HTS SMES talks; 10 MJ hybrid HTS module (Beijing Jiaotong Univ. with Guangdong Power Grid, 2024)
