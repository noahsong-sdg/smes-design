# Quote requests (drafts, not sent)

Four inputs decide the model's answer, and quotes beat simulation for each. These are drafts for you to send; fill in the bracketed parts. Ask for budgetary (±30 %) prices; that is enough to move the model.

## 1. Isolated DC-DC, 20 MW, 1 kV ↔ 10 kV

**Why:** sets whether a medium-voltage DC link favours SMES (dc.md). The model brackets it at 0.25–2× a grid inverter.
**Who:** SST makers (Siemens/Reinhausen, Eaton, Sungrow, Vertiv, DG Matrix); MV drive makers (ABB, SMA, Ingeteam).
**Ask:** budgetary $/kW for a bidirectional, galvanically isolated DC-DC: 20 MW; low side 800–1,000 V; high side 6–10 kV; continuous cycling at 0.1–10 Hz; efficiency at 25/50/100 % load; footprint; lead time. Also the same unit without isolation (non-isolated, 800 V ↔ 1 kV) for comparison.

## 2. Supercapacitor modules, ~20–60 kWh usable, cycling duty

**Why:** the supercap bank price and its learning rate are the swing inputs over time (time.md). The model uses $12,000/kWh of cells.
**Who:** Skeleton, Eaton, Maxwell/UCAP Power, LS Materials, Nippon Chemi-Con.
**Ask:** price per module and per kWh at 500 and 5,000 modules; rated life under a duty of ~10⁸ shallow cycles a year at 1–5 % depth plus a few hundred deep cycles; recommended voltage derating and cooling; price history since 2016 if they will share it.

## 3. SMES chopper (DC-DC for a superconducting coil)

**Why:** the SMES converter is the largest SMES cost line and is priced bottom-up from parts.
**Who:** the vendor of item 1, and pulsed-power / magnet supply makers (Danfysik, OCEM, Jema).
**Ask:** budgetary price for a 4-quadrant chopper: 20 MW peak, coil current 3–4 kA DC, coil voltage ±7–10 kV, current ripple target, continuous DC conduction; plus a 32 kA, ±0.8 kV variant (an 800 V bus).

## 4. NbTi conductor, ~420 MJ coil

**Why:** the 100 MW opening rests on a NbTi coil built under ~3× materials cost (nbti-100mw.md).
**Who:** Bruker EAS, Furukawa, JASTEC, Western Superconducting.
**Ask:** $/kA·m at 5 T, 4.2 K for a cable-in-conduit or Rutherford conductor at [length from nbti-100mw.md] km; lead time; and, if they will, the cost of the winding and structure for a coil of that size relative to conductor.
