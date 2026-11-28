# L08 Multi-use magnet: shield + magnetorquer + grid services

**Claim.** If the same toroid also shields the electronics from radiation, works as a magnetorquer and (on the ground) limits fault current or protects power quality, the credited mass or cost could close the gap to supercapacitors.

**Kill criteria (set before computing).**
- Orbital: the credit must lift orbital_dc to ≥7 kJ/kg, which means ≥39 t of avoided mass out of 44.8 t. Below 4.5 t (10 %), the lever is killed.
- Ground: the credible value net of any extra cost must be ≥10 % of ai_smoothing TCO, which is ≥$6.7/kW-yr (base $67/kW-yr). Otherwise killed.

**Method.** `multiuse.py` → `multiuse.json` (`run.log`). It re-evaluates the optimize.json optima through `model.evaluate`, which is not modified.
- Field: magpylib filament loops (n=18, NI per coil from the model) for the bending power, the field in the hole and the net dipole.
- Shielding: ideal-toroid ray tracing from the hole centre gives the fraction of the sky where ∫B·dl clears a proton rigidity. The cutoff is R_c = 0.30·∫B dr [GV], exact for in-plane rays by A_z conservation.
- Ground: small differential-evolution reruns of ai_smoothing (cowound) with 10 or 20 MJ extra usable energy price a guaranteed 0.5 s or 1 s ride-through at 20 MW.

## (a) Active shielding in orbit (orbital_dc cowound: a 0.37 m, R 1.47 m, B_id 7.8 T)
| quantity | value | reference |
|---|---|---|
| radial ∫B dl, full / bottom of swing (s=0.5) | **4.4 / 2.2 T·m** (filaments between coils: 4.0) | ESA toroid studies 4–4.9 T·m: ~25 % habitat-dose cut for a **47 t** magnet ([Ambroglini, Battiston, Burger 2016](https://www.frontiersin.org/journals/oncology/articles/10.3389/fonc.2016.00097/pdf), Table 2). SR2S: ~50 t for "a factor two" ([CORDIS SR2S](https://cordis.europa.eu/project/id/313224/reporting)) |
| proton cutoff, full / bottom | 1.31 / 0.66 GV (≈ 0.66 / 0.20 GeV) | GCR peak ~1 GeV (1.7 GV): **0 % of sky** |
| sky fraction protected, full charge | SPE ≤200 MeV: 22 %; trapped ≤400 MeV: 17 % | the tube subtends only a/R = **25 %** of 4π; the axial ±z cones are open |
| same, bottom of swing | 5 % / 0 % | shielding swings with the 0.5 Hz load and vanishes on a dump |
| passive material already on those rays | **131 g/cm²** (case + pack) | so the protected rays are already shielded by the structure. Crediting the field as well double-counts |
| field-free hole | r 0.86 m, B mean 4 mT, max 94 mT at the cryostat wall, 0 on axis | **usable**, but 1.7 m³ ≈ **1 rack, ~120 kW of 20 MW (0.6 %)** (rack size ASSUMED, press-reported NVL72 class) |

Avoided passive mass for the in-hole volume:
- 0.03 t at 100 mil Al (the [NASA reference level](https://ntrs.nasa.gov/api/citations/20160011221/downloads/20160011221.pdf); most LEO craft fly none beyond the structure)
- 0.4 t at a generous 10 g/cm² (ASSUMED)

Physically impossible ceiling: if the magnet replaced a 10 g/cm² box around all 20 MW of compute, the credit is 25.9 t → **2.1 kJ/kg**, still 3.3x short of 7 kJ/kg. The SR2S final report also warns that toroids' secondary neutrons are not deflected by the field.

## (b) Magnetorquer
The net dipole of the 18 loops is 3e-9 A·m², zero by symmetry. Honest answer: **a toroid is not a magnetorquer**.
- The only dipole is the one-turn term from the helical advance or interconnect: I·πR² = **1.0e5 A·m²** → about **3 N·m** at 30 µT (B_LEO ASSUMED).
- Its sign is fixed and it swings with the load at 0.5 Hz, so it is a **disturbance torque to cancel** (return lead, zero cost), not a control actuator.
- Credit for avoided torquer rods: ~0.1 t (Lusospace MTQ400: 400 A·m², <7 kg; 15 rods ASSUMED).

**Orbital result: credit ≈ 0.5 t → 0.90 kJ/kg (baseline 0.89). Killed** by its own criterion: it needs 39 t and gets 1 %.

## (c) Ground value stacking (ai_smoothing, base TCO $27.0M = $67/kW-yr)
- **Frequency regulation, FFR, capacity: $0.** 40 MJ is 11 kWh, or 2 s at 20 MW. Paid fast services require minute-scale sustain (ERCOT FFR proposals: ≥10 min; [ERCOT NPRR 667 filings](https://www.ercot.com/files/docs/2016/01/26/667NPRR_24_Apex_Comments_012516.doc)). The magnet is also busy smoothing.
- **Fault-current limiting, ~$0–5/kW-yr (ASSUMED; no published $/kVA benefit found).**
  - The VSC already caps the fault contribution, and a battery would do the same.
  - The magnet-as-limiter route ([SMES-FCL](https://strathprints.strath.ac.uk/65232)) quenches part of the coil, which interrupts smoothing and fights our hot-spot design.
- **Sag ride-through, $5–20/kW-yr (ASSUMED).**
  - Guaranteed ride-through at 20 MW costs extra stored energy: 0.5 s → TCO +$3.1M (**$7.8/kW-yr**); 1 s → +$5.4M ($13.6/kW-yr), from the DE reruns.
  - Without extra energy, the swing headroom gives a free but phase-dependent 0–2 s.

Net TCO after the credit, using the free phase-dependent reserve:
- low end: roughly 0 to -7 % ($0–5 FCL only)
- high end: -15 to -37 % if the ASSUMED $10–25/kW-yr really existed

With paid guaranteed reserve: +4 % at $5/kW-yr, up to -26 % at $25/kW-yr.

**Verdict.** **Orbital (a)+(b): killed** (0.89 → 0.90 kJ/kg; even the impossible ceiling only reaches 2.1). **Ground (c): inconclusive.**
- Grid-market stacking is zero. Every dollar left in (c) comes from ASSUMED, site-specific sag or FCL value.
- It passes the 10 % bar only if a site values sub-second sag mitigation above ~$7/kW-yr and accepts phase-dependent reserve.
- It does not change the conclusion that SMES loses on mass.

**What it would take to test for real.**
- (a) Geant4 run of the 0.37 m / 1.47 m toroid with its 131 g/cm² case: dose in the hole with the field on versus off. I expect the field adds <10 % over passive.
- (c) A data-centre operator's measured sag statistics and the cost per event of ride-through failures (sub-2 s events per year × $/event), plus a utility fault-duty study at the point of interconnection. These replace the ASSUMED $/kW-yr bands.
