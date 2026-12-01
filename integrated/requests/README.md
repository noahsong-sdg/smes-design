# Quote and data requests (drafts, not sent)

This file uses the ASD-STE100 rules. Nobody has sent these drafts. The owner of the project selects the recipients, adds a name and sends them.

The project does not wait for answers. `integrated/economics/WIDE-BAND.md` calculates the result for a wide band of answers. A real answer makes that band smaller.

## What the answers change

| Request | Model input that it replaces | Present basis | Effect on the result |
|---|---|---|---|
| 1 Magnet | `magnet_cost` fit | 34 built solenoids (Green and Strauss, 2007) | Can keep or stop SMES. The page gives the break-even cost for each duty |
| 2 Supercapacitor | $/kWh, fade factor, resistance | $12k/kWh, ASSUMED | Moves the reference that SMES must be less than |
| 3 Converter | 175 + 75 $/kW split | ASSUMED | Changes the size of the difference. In the calculated cases, it does not change the sign |
| 4 Solenoid loss and fatigue | AC loss model, weld class | Coupon data from other conductors | Can make the magnet not practical |
| 5 Raw power traces | Synthetic trace | Published 8-GPU node only | Can change energy and power ratings |
| 6 Grid rule filter | Two readings of the text | Draft text | Usable energy 39 to 138 MJ, with no trip |

Do not add project names or confidential data to a request. Send each request to a different person at each organisation, not to a list.

## Duty (give this block to each vendor)

Quote the price for each row. The energy depends on the filter that the grid rule uses, and that text is not final.

| Grid-rule case | Swing of the trace | Usable energy (swing × 1.5) | Peak power (× 1.12) |
|---|---|---|---|
| No 10 MW rule, 0.2 Hz controller | 19.7 MJ | 29.6 MJ | 18.9 MW |
| 10 MW rule, band edge 0.1 Hz | 26.1 MJ | 39.2 MJ | 18.8 MW |
| 10 MW rule, band edge 0.05 Hz | 36.2 MJ | 54.2 MJ | 19.6 MW |
| 10 MW rule, band edge 0.05 Hz, with a full-load trip | 42.7 MJ | 64.1 MJ | 19.7 MW |
| 10 MW rule, no filter | 91.9 MJ | 137.9 MJ | 20.0 MW |
| 10 MW rule, no filter, with a full-load trip | 120.9 MJ | 181.4 MJ | 20.9 MW |

The factors 1.5 and 1.12 are design margins of the buyer. Do not add a second margin. All values are from a synthetic 20 MW trace. The store cycles at 0.1–5 Hz, with a slower base movement. The fatigue effect is 1.55 million full swings in 20 years (first row, exponent 3). Life: 20 years. Site: industrial, indoor or outdoor.

## 1. Superconducting magnet and cryostat

> Subject: Budget price for a 30–180 MJ pulsed-duty superconducting solenoid
>
> We examine a solenoid that smooths the power of an industrial load. Please give a budget price (±30 %) and the basis of the price for:
> 1. One magnet with cryostat, supports, current leads and factory test: 30 MJ usable.
> 2. The same for 54 and 138 MJ usable.
> 3. The price of the second, fifth and tenth unit.
>
> Please state the conductor, the operating temperature, the peak field, the stored energy and the lowest current that you assume. Please give the heat load at 4.2 K during the cycles. If the duty is not possible, please say which item makes it not possible.
>
> Can you share the price or an approximate price of any solenoid of 10–130 MJ that you built? Only an order of magnitude is necessary.

## 2. Supercapacitor system

> Subject: Budget price and life data for a 20 MW power-smoothing supercapacitor
>
> Please give a budget price ($/kWh usable and $/kW) for the duty above, with racks, cooling and monitoring. Please give:
> 1. The voltage window for the price.
> 2. The equivalent series resistance at the start and at the end of life, at 25 and 45 °C.
> 3. Capacity-fade data at high cycle counts and continuous power, with the test temperature and voltage.
> 4. Warranty terms for the duty above.
> 5. The replacement interval and price, and the age at which you replace the modules.

## 3. Power converter

> Subject: Budget price for a 20 MW bidirectional converter, magnet and capacitor versions
>
> Please give a budget price ($/kW) for a bidirectional converter. Show the transformer separately. These values are our assumptions, and you can change each one: 34.5 kV grid, ±5 kV magnet voltage, lowest current 0.5 I₀, 2:1 capacitor voltage window. Please quote:
> 1. A current-source or chopper converter for a superconducting magnet.
> 2. A DC-DC and inverter for a capacitor with the voltage window above.
> 3. The DC-DC stage only, for an 800 V DC bus.
>
> Please give the loss at 25, 50 and 100 % power, and at zero power with full current in the magnet.

## 4. Conductor loss and fatigue data

> Subject: AC loss and cyclic data on NbTi or REBCO conductors at small ripple
>
> We calculate the loss of a solenoid with a duty that has the fatigue effect of 1.55 million full swings in 20 years. Most real cycles are small and more numerous. Can you share:
> 1. Loss data for your conductor at 0.05–5 Hz, at 4–6 T, for a small ripple on a large DC field.
> 2. Critical-current data after 10⁶ cycles or more.
> 3. The weld class and the fatigue data of the structural steel at 4 K, with the number of cycles.

## 5. Raw facility power traces

> Subject: Request for a de-identified facility power trace
>
> Your publication, [title and DOI], shows a power trace. We examine storage for grid ripple. Can you share the raw trace of one training job, or a part of it?
> 1. 1 Hz or faster; 10 ms if you have it.
> 2. Scale and time labels only. No site identity, user identity or model name is necessary.
> 3. Please say if the rights permit us to publish a figure and the summary statistics.

## 6. Grid rule clarification (to the rule author)

> Subject: Question on the filter in the draft 10 MW per 5 s power-variation text
>
> 1. Does the 0.1–55 Hz filter remove components below 0.1 Hz before the 10 MW limit applies?
> 2. Does a full-load trip and restart count as an infrequent event outside the limit?
> 3. Is the limit for each site or for each point of interconnection, and which load size does it start at?

## 7. Public-records request (draft)

> To: the records officer of [the agency]. Please provide the contract value, line items and cost summary of [the solenoid or magnet procurement]. Specify a date range, and ask for redaction of trade secrets. Public contract totals are sufficient.

## After an answer

Write the answer in `integrated/magnet_cost/data.csv` or a new file with the source, the date, the price basis and the price year. A private quote stays private: do not commit the vendor name unless the vendor permits it. Use the ratio of the quote to the model, not the price only.
