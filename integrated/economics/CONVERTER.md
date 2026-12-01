# Converter model

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Why this model is necessary
The earlier model charged the same converter cost to SMES and to the supercapacitor, on delivered power. That is not correct. The converter stage on the storage side must carry the largest current and hold the largest voltage, and these do not occur together. Its rating is larger than the delivered power.

A fixed lowest current of 0.5 I0 is also not correct. A lower swing needs a larger magnet, but a smaller converter. The supercapacitor model selects its own voltage window. Thus, the SMES model must also select its own current window (`s_min`).

## Topology and rating
P is the design power. All costs are in $ for each kW or kVA, before contingency and balance of plant.

| Option | Grid inverter (rated on P) | Storage-side stage (rated on voltage × current) |
|---|---|---|
| SMES | $175/kW | chopper, P / s_min at $75/kVA |
| Supercapacitor | $175/kW | DC-DC, P × V_high / V_low at $75/kVA. V_high and V_low are the limits of the design energy swing. |
| LFP battery | $175/kW | none |
| 800 V DC bus (SMES or supercapacitor) | none | same stage as above |

The split 175 + 75 uses the project constants: $250/kW in total, and 70 % for a grid-tie inverter only. Both are ASSUMED. The second basis (`whole`) charges $250/kVA on the storage-side rating. A current-source converter that connects the magnet directly to the AC side has this property.

## Losses
- SMES: the magnet current flows in the chopper at all times. The loss is 2 × (device voltage drop / working voltage) × rating. The central value is 2 × 3 V / 1.8 kV = 0.33 % of P / s_min, continuous, multiplied by the mean current fraction. ASSUMED device class: 3.3 kV IGBT. Range: 0.15 % (IGCT) to 0.5 %.
- Supercapacitor: 1.0 % of the energy for each pass through the DC-DC stage. ASSUMED. Range: 0.5 % to 2 %.
- Grid inverter: 1.5 % of the energy for each pass, SMES and supercapacitor. ASSUMED. The LFP round-trip efficiency (95 %) already includes its inverter.

## Predictions (written and committed before the first run)
Central duty, split basis:

| Quantity | Prediction |
|---|---|
| REBCO toroid | $23.5–25.5M, s_min 0.55–0.70 |
| NbTi solenoid | $15.8–17.0M, s_min 0.70–0.85 |
| Supercapacitor (k 1.5, $12k/kWh) | $16.0–17.0M |
| NbTi minus supercapacitor | between −$1.0M and +$1.0M: too near to call before the run |

On the `whole` basis, I predict that the supercapacitor has the lowest cost by $1M to $4M.

**Decision rule.** The project keeps the statement "NbTi costs less than the supercapacitor in the bottom-up model" only if NbTi has the lower cost on the two bases and on the two duties. If the sign changes with the basis, the statement becomes "the difference is less than the converter uncertainty".

## Results (DE, 2 seeds, feasible at 576 filaments)
| Quantity | Prediction | Result | |
|---|---|---|---|
| REBCO toroid, central, split | $23.5–25.5M, s_min 0.55–0.70 | $27.27M, s_min 0.59 | cost **missed**; current window correct |
| NbTi solenoid, central, split | $15.8–17.0M, s_min 0.70–0.85 | $17.48M, s_min 0.84 | cost **missed** by $0.5M; current window correct |
| Supercapacitor, central, split | $16.0–17.0M | $18.26M | **missed** |
| NbTi minus supercapacitor, central, split | −$1.0M to +$1.0M | −$0.8M | correct |
| `whole`, central: supercapacitor lower by $1M–4M | | NbTi lower by $0.3M | **missed** |

Exploratory runs with a fixed current window were visible when the predictions were written. Thus, "correct" is not a strong result.

On the compliant duty, the supercapacitor costs less: by $0.1M on the split basis and $0.4M on the whole basis.

**Decision rule.** The sign changes with the duty. The statement "NbTi costs less than the supercapacitor in the bottom-up model" is withdrawn. The second part of the rule does not apply, because the sign does not change with the basis. Thus, the project does not use the replacement statement of the rule. The statement becomes "NbTi costs less on the central duty and more on the compliant duty, by not more than $0.8M".
