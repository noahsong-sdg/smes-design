# Architecture competition: results

Source data: `compete.json` (run `compete.py`, then `compete.py --check`). Wall time: 46 min on 8 cores.

## Method

Each architecture has its own physics model (`archs.py`); all share the accounting in `common.py`.

**Same as the integrated toroid model:**
- Converter $/kW, controls, contingency × BOP.
- Cryostat $/m² and cryocooler cost.
- Opex.
- Hot-spot law.
- Rainflow-normalised AC duty.

**Optimiser:** the same differential-evolution budget for every architecture: 150 generations, population 15 per variable, 2 seeds.

**Duties** (rack capacitors on, 10 MW/s ramp limit):

| Duty | Corner | Usable energy | Power | Grid ripple, pp over 5 s (proposed ERCOT limit 10 MW) |
|---|---|---|---|---|
| Central | 0.2 Hz | 29.6 MJ | 18.9 MW | 14.8 MW |
| ERCOT-compliant | 0.05 Hz | 77.0 MJ | 19.9 MW | 7.7 MW |

**Filament engine checks** (`axisym.py`):
- Thick-solenoid centre field matches analytic to 7e-5.
- Short-coil inductance matches Nagaoka to −0.12 %.
- On a thin tall coil at 144 filaments, stored energy converges to −0.4 % and winding peak field to −13 %. Peak quantities are therefore Richardson-extrapolated from 144 and 36 filaments; on that coil this reads about 6 % high, which is conservative.
- Every winner was re-evaluated at 576 filaments. Its TCO moved by less than 0.7 %.

### First run withdrawn

The first run used a fixed 6×6 filament grid per coil. The optimiser drove every solenoid to a very thin, very tall winding, where each "filament" stood for a cell 20 mm wide and 0.76 m tall. That overstated the energy per ampere-turn and under-sampled the field. All of that run's winners failed pack fill (2–200×) and axial compression (5–24×) when re-evaluated on a fine grid. Those numbers ($13.8M NbTi, and others) are void.

The engine now uses near-square adaptive cells. It also fixes the self-inductance constant (−2, the rectangular-section GMD form, in place of −1.75).

## Result (20-year TCO, $M)

Each cell is the best design that is feasible at 144 filaments **and** at the 576-filament re-check. Some optima pass at 144 but overshoot an active constraint by 0.05–2.4 % at 576. That is a resolution effect at the constraint boundary, worth under $0.1M. Those optima are listed separately, not used as winners.

| # | Architecture | Central | Compliant | B peak | Notes |
|---|---|---|---|---|---|
| A | REBCO toroid 20 K, welded case (calibrated) | 21.72 | 30.10 | 6.2 / 7.7 T | baseline |
| B | **NbTi solenoid 4.2 K, unshielded**, co-wound steel (central) / CFRP band (compliant) | **14.27** | **15.47** | 6.4 / 6.5 T | 0.5 mT fence ≈ 15–21 m |
| B | same, CFRP band on the central duty | 14.08* | | 6.3 T | *axial limit exceeded by 0.7 % at 576 filaments |
| B | MgB2 10 K solenoid | 15.55 | 18.82 | 1.9 T | |
| B | REBCO 20 K solenoid | 16.52 | 20.44 | 5.8 / 4.6 T | |
| B | MgB2 20 K solenoid | 17.58 | 22.88 | 1.3 T | |
| B | REBCO 65 K solenoid | 82.6 | 145.7 | 0.7 T | conductor ~20× $/kA·m |
| C | NbTi shielded pair | 14.77 | 16.26 | 6.3 T | fence 5–8 m |
| C | REBCO 20 K shielded pair | 17.94 | 23.18 | 12 / 10 T | |
| D | NbTi shielded, 2 / 4 / 8 modules | 15.35 / 16.7 / 21.0 | 17.3 / 18.8 / 23.4 | | learning curve 0.85 |
| E | iron gap, NbTi coil (2,600 / 6,700 t iron) | 31.2 | 59.6 | gap 2.2 T (at bound) | iron is 7.8 / 20 M$ |
| E′ | iron gap, warm copper coil | 84.7 | 167.0 | | |
| F | force-balanced (toroid × 1.75 conductor, × 0.4 structure) | 25.4 | 35.5 | | |
| — | Substation supercap (reference) | 15.5 | 16.1 | | |
| — | Supercap on the 800 V DC bus | ~9.6 | | | |

**Seed spread:** the two seeds agree within $0.01M for the winners. The steel and CFRP variants differ by about $0.2M.

### Price brackets on the winning solenoid (re-optimised)

| Bracket | Central | Compliant |
|---|---|---|
| NbTi $0.8–3.0 per m·mm² | 13.9–14.4 | 15.2–16.0 |

Brackets are run on the CFRP variant. A few bracket optima overshoot an active constraint by ≤ 2.4 % at 576 filaments, the same boundary effect as above.
| Land $500/m² (vs $50) | 14.75 | 16.72 |
| Steel $40/kg, CFRP $80/kg | ≤ 14.16 | ≤ 15.66 |

### Why the solenoid wins inside this model

Look at the cost breakdown of the winner, NbTi unshielded on the central duty, before contingency and BOP (structure: $0.04M for CFRP, $0.12M for steel):

| Item | $M |
|---|---|
| Converter | 4.74 |
| Cryocoolers | 0.60 |
| Controls | 0.27 |
| Conductor | 0.15 |
| Structure | 0.04–0.12 |
| Cryostat | 0.11 |
| Land | 0.04 |

- The magnet hardware has become a rounding error next to the converter.
- A compact ~6 T NbTi coil (r ≈ 0.8–1.0 m, 0.8–1.0 m tall) needs very little conductor at $1–2/kA·m.
- The hoop load is small at this size, and there are no welds.
- The 4.2 K refrigeration penalty (28 kW wall-plug) is real but small.

## Empirical magnet-cost check (decides the survivor question)

Bottom-up material models leave out engineering, tooling, cold-mass supports, test and assembly. I checked every winner against the Green & St. Lorant (LBL-35002, 1993) scaling for superconducting solenoids, magnet plus cryostat, escalated by CPI ×2.2. Two forms:
- C = 0.5·E^0.662 M$ (E in MJ).
- C = 0.4·(B·V_bore)^0.635 M$.

For calibration, on CMS the energy form gives $93M and the B·V form $41M, against about $55M as built.

| Design | Bottom-up magnet (installed) | Green E-form → TCO | Green BV-form → TCO |
|---|---|---|---|
| A toroid, central | 6.6 | 12.5 → 30.1 | — |
| B NbTi, central | 0.61 | 12.5 → 31.0 | 3.91 → 18.9 |
| C NbTi shielded, central | 0.93 | 12.5 → 31.0 | 3.50 → 18.4 |
| B NbTi, compliant | 0.94 | 23.6 → 47.2 | 7.42 → 24.5 |

**Break-even magnet cost** against the substation supercap is about $1.5M installed for 39 MJ, or about $1.4M for 103 MJ (compliant). That is:
- 2–8× below either empirical scaling;
- below an MRI-volume extrapolation (~$0.5M for a ~4 MJ MRI magnet, scaled by E^0.66 to ~$2.3M at 39 MJ; ASSUMED).

The same check says the calibrated toroid's magnet is also about 2× under-costed bottom-up. So the project's SMES numbers have been optimistic throughout, not just this one.

## Scored against the pre-registered predictions (README)

| Prediction | Outcome |
|---|---|
| B REBCO solenoid $17–19M | **$16.5M**, slightly better than predicted |
| C shielded $19–22M | REBCO $17.9M; NbTi $14.8M. Better than predicted |
| D worse than C for N > 4 | worse than C for **every** N ≥ 2 |
| E iron gap $18–30M | **$31.2M**, worse than predicted, even with the gap field at its 2.2 T bound |
| E′ copper > $40M | $84.7M ✓ |
| F worse than A | $25.4M vs $21.7M ✓ |
| NbTi/MgB2 beat REBCO by $1–3M | NbTi by $2.4M ✓; MgB2 10 K by $1.0M ✓; MgB2 20 K is *worse* than REBCO ✗ |
| Best architecture $16–18.5M, not below the substation supercap | **Wrong on bottom-up costs:** $14.3M, below the supercap on both duties |

**Kill criterion as written:** an architecture beats the substation supercap on both duties under central prices, so NbTi solenoids are flagged as a survivor. The criterion requires an FE check before any claim. The empirical cost check above comes first, though, because it removes the margin at any magnet cost within 2× of the published scalings. Status: **survivor on paper only.** The case rests on a ~$1M installed 40 MJ magnet, which nobody has demonstrated. The DC-bus supercap at about $9.6M is out of reach for any SMES whatever the magnet costs: the converter plus controls alone come to about $10.6M over 20 years.

## Fidelity and what would change the answer

- **Not modelled:**
  - FE of the solenoid structure;
  - quench propagation in NbTi under cycling;
  - conductor training and degradation over about 1.6 billion cycles;
  - cold-mass supports;
  - eddy currents in the cryostat;
  - fringe-field effects on adjacent equipment beyond the fence.
- **One thing would revive the case:** a quoted 40 MJ NbTi magnet plus cryostat at ≤ $1.5M installed. If someone wants to pursue this, the next step is a vendor quote (MRI-magnet manufacturers), not more simulation.
- **One thing would kill the paper survivor outright:** a magnet cost anywhere near the empirical scalings.
