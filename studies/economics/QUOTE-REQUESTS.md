# Quote requests (drafts, not sent)

Three requests that the analysis says are worth the most. Each asks for a **budgetary** price (±30 %), not a firm bid. None of this has been sent. Fill in the bracketed fields, choose vendors and decide who sends it.

Why these three: in the wide-band runs ([bands.md](workstreams/bands.md)) the magnet build factor and tape price together carry about half the variance, and perfect information is only worth anything ($2.7M) when they are learned together with the supercap price. In the cost-input study ([costs.md](workstreams/costs.md)) the ratio of the two storage converters is the largest single swing ($2.4–2.6M).

---

## 1. REBCO magnet: build price and tape price

**To:** a magnet manufacturer that builds HTS or large LTS coils, plus their tape supplier (or one integrator quoting both).

> Subject: Budgetary price request: 63 MJ REBCO energy-storage solenoid, conduction-cooled at 20 K
>
> We are comparing superconducting magnetic energy storage against supercapacitors for smoothing the power drawn by AI data centers, and need a budgetary price (±30 %) for the magnet below. This is a study, not a procurement; we are happy to share the comparison.
>
> - Stored energy at full current: 63 MJ. Operating current about 3.9 kA; it cycles between 73 % and 100 % of full current continuously (about 10⁶–10⁷ shallow cycles per year, period 1–30 s).
> - Short, wide solenoid: inner radius about 0.5 m, height/radius about 0.76, peak field about 6.9 T. About 65 km of 4 mm REBCO tape (or equivalent in your preferred width), in about 30 parallel strands, with copper stabilizer about 21 mm² per conductor.
> - Conduction-cooled at 20 K with cryocoolers; vacuum cryostat about 31 m² of surface. Structure about 5.5 t.
> - Terminal voltage up to about 7 kV during discharge; quench protection by external dump resistor.
>
> Please give, separately:
> 1. Tape price per metre (4 mm equivalent) for 65 km, delivered 2027–2028, and at 10× that volume.
> 2. Winding, joints, impregnation and test, per coil.
> 3. Cryostat, structure and current leads.
> 4. The same for a 10-unit order.
> 5. Lead time, and which items you consider highest risk.

**What we'll use it for:** our bottom-up whole-magnet cost is $3.29M; the budget at which SMES ties supercaps is $2.02M. The 34 built magnets in our fit suggest a first unit nearer $18M.

---

## 2. SMES chopper and supercap DC-DC converter, same vendor

**To:** one medium-voltage power-electronics vendor (the same vendor for both items, so their margin cancels out of the comparison).

> Subject: Budgetary price request: two DC-DC storage converters for a 20 MW comparison
>
> We are comparing two storage technologies for a 20 MW AI data-center site and want both storage-side converters priced by the same vendor on the same basis (±30 %, excluding the shared grid inverter and transformer).
>
> **A. Two-quadrant chopper for a superconducting coil**
> - Coil side: DC current 2.8–3.9 kA, unidirectional; coil voltage ±7 kV (both polarities, to charge and discharge).
> - Rating about 26 MVA (7 kV × 3.7 kA). Conducts the full coil current continuously, 24/7.
> - Please state the conduction loss at 3.9 kA, cooling method, and the device count you would use.
>
> **B. Bidirectional DC-DC for a supercapacitor bank**
> - Bank side: about 0.5–1 kV, current to match 20 MVA; idle most of the time, full power for 1–10 s bursts.
> - Rating about 20 MVA.
>
> For each: price, efficiency at 25 % and 100 % load, expected life and mid-life refurbishment, and lead time.

**What we'll use it for:** the model prices both at $75/kVA; our bottom-up estimate is about $100–130/kVA for the chopper and somewhat less for the DC-DC. The ratio matters more than the level.

---

## 3. Supercapacitor modules at volume

**To:** two or three EDLC module makers (48–51 V class).

> Subject: Volume price request: 48–51 V supercapacitor modules, about 20 MWh rated
>
> Budgetary price (±30 %) for:
> - About 20 MWh of rated energy in 48–51 V modules (for example about 188 F, 51 V class), delivered racked, with cell balancing and module BMS, for a stationary site.
> - Duty: continuous shallow cycling (0.5–5 % of rated energy per swing, millions of swings a year) at 60–75 % of rated voltage, forced-air cooled.
>
> Please also send, if you have them: capacitance fade and ESR rise under **continuous shallow cycling** compared with **float at the same voltage and temperature**. This is the measurement our whole comparison hinges on, and we have not found it published.

**What we'll use it for:** the model uses $12k/kWh installed; single modules list at about $19–26k/kWh. The fade question is the same one the [pilot cell test](PILOT-CELL-TEST.md) answers; a vendor may already have the data.

---

## Also cheap to ask

- **Quench dump resistor and DC vacuum breaker** for 63 MJ, 3.9 kA, 7 kV: our judgement is $0.1–0.6M, and it is missing from the main parts list.
