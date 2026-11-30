# Sources of the constants

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

Classes: **S** = a source gives the value or a value near it. **D** = derived or fitted in this project. **A** = ASSUMED, no source. The range is the range in `economics/global_sensitivity.py`. A range from an assumption is also an assumption.

| Constant | Value | Class | Range | Basis and comparison |
|---|---|---|---|---|
| Converter price | $250/kW | A | 150–400 | No quote. NREL ATB 2021 gives $61/kW for a central battery inverter, ex-factory, without transformer, installation and margin (read from a search summary only). |
| Grid inverter part | 0.70 | A | 0.5–0.85 | Split of the price above. |
| Chopper loss | 0.33 % of rating | A | 0.15–0.5 % | 2 × 3 V / 1.8 kV, 3.3 kV IGBT class. |
| DC-DC loss | 1.0 % for each pass | A | 0.5–2 % | – |
| Inverter loss | 1.5 % for each pass | A | 1.0–2.5 % | – |
| Electricity | $0.10/kWh | A | 0.05–0.15 | Industrial power, not site specific. |
| Contingency × BOP | 1.56 | A | 1.2–1.9 | The same for all the options. |
| NbTi wire | $1.5 per m·mm² | S | 0.8–3.0 | With J_e(6 T, 4.2 K) of the model, 814 A/mm², this is $1.84/kA·m. arXiv 2205.04441 uses $1.7/kA·m at 6 T and 4.2 K (2021). Agreement 8 %. |
| REBCO tape | $24/m (4 mm) | S | 12–48 | Reported price of $15–30/m (2025 news summary only, not a quote). arXiv 2205.04441: approximately $80/kA·m at 6 T, 4.2 K. |
| MgB2 wire | $3 per m·mm² | A | 1.5–6.0 | – |
| Cryocooler | $3,000/W at 20 K, exponent 0.7, × Carnot ratio | S (form), A (value) | 1,500–6,000 | At 2 W, 4.2 K the model gives approximately $64k. Green 2008 (LBNL, equation 2): 37·R^0.38 = $48k in 2007 $, approximately $75k in 2026 $ (CPI 1.56 ASSUMED). Agreement 15 %. The exponent is different: the check is at 2 W only. |
| Cryostat | $6,000/m² | A | 3,000–15,000 | – |
| Cryostat heat | `STATIC_W_M2` | D | ×0.5–2 | `thermal_network.py`. |
| Current-lead heat | 0.6 and 42 W/kA | A | ×0.8–1.5 | – |
| Welded structure | $40/kg | A | 8–40 | Strip of the solenoid: $15/kg. |
| Winding and fabrication | +35 % of the conductor | A | 20–150 % | – |
| Axial pack limit | 120 MPa | A | 80–150 | – |
| Operating fraction of Ic | 0.70 | A | 0.5–0.8 | – |
| Detection time | 0.10 s (co-wound), 0.47 s (plain) | D | 0.05–0.5 | Plain: FiQuS run V14. Co-wound: A. |
| Ic derate | 0.88 | A | – | Winding strain, Ic scatter, joints. |
| Ic(B) fit | Kim fit | S | – | FFJ data, Robinson database, worst angle, 20 K. |
| Weld class | FAT 90 | S | – | IIW recommendation for a full-penetration ground butt weld. Class at 4–20 K: A. |
| Stress margin | 1.15 | D | – | Leave-one-out error of the 5-anchor fit, 17 % worst. |
| Coupling time constant | 3 ms | A | bracketed | Phase C. A published stack of 50 tapes: approximately 2.5 ms (search summary only). |
| Controls | $250k | A | 150k–1M | – |
| Land | $50/m² | A | 20–500 | – |
| Energy and power margins | 1.5 and 1.12 | A | 1.2–2.0; 1.05–1.25 | The same for all the options. |
| Supercapacitor price | $12k/kWh | S (range) | 6k–25k | DOE SI-2030 supercapacitor assessment: storage block $19.2k/kWh for a 1 MW, 45 s system (2025). Commercial analyses: approximately $10k/kWh (search summary). |
| Supercapacitor life | 1 M cycles, 10 yr | S | 0.5–2 M; 7–15 yr | Module datasheet values. The exponent k is A. A 2026 press article reports a life near 1 year for general-purpose cells in AI duty (search summary). Not used. |
| Supercapacitor ESR | 3.4 mΩ | S | ×0.7–1.4 | Module datasheet. |
| LFP battery | $200/kWh | A | – | Pack price $81/kWh (BNEF 2025) plus integration. |
| PUE, GPU power, rack capacitors | 1.2, 1.8 kW, 65 J/GPU | A, A, S | – | 65 J/GPU: NVIDIA GB300 blog. |
| Magnet cost factor | 1.0 | A | 1–15 | Multiplier on the bottom-up magnet. 34 built magnets give approximately 10–20: see `magnet_cost/`. |

**Count:** most of the cost constants are class A. The price of the converter and the price of the magnet are the two constants with the largest effect and no quote. The global sensitivity (`economics/GLOBAL-SENSITIVITY.md`) tests this.
