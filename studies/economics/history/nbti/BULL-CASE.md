# Bull case: what has to be true for SMES to win

Sources: `bull.py` → `bull.json`, `bull.log` (323 s); `bull_split.py` → `bull_split.json`. The design is the NbTi solenoid against the supercapacitor, using the synthetic central trace, split converter basis and a 20 MW facility. Each point re-optimizes the solenoid. "Break-even" is the magnet factor (× bottom-up magnet + cryostat cost) at which the two costs are equal. Built magnets have a median of about 20×.

## E1: which single assumption matters most (central gap: SMES +$0.38M)

The table moves one constant to the end of its band that favors SMES and reports how much SMES gains on the supercapacitor.

| Constant | End | Gain ($M) | Who controls it |
|---|---|---|---|
| Supercap price | $25k/kWh | 3.26 | market |
| Supercap fade exponent k | 1.0 | 1.47 | physics, unmeasured |
| Cryocooler price | $1.5k/W | 1.08 | supplier / volume |
| DC-DC converter loss | 2 % | 1.02 | hurts supercap more |
| Supercap ESR | ×1.4 | 0.73 | market |
| Chopper loss | 0.15 % | 0.63 | SMES design |
| Supercap cycle life | 0.5 M | 0.35 | market |
| Cryostat, NbTi, power margin, calendar life | — | 0.26 each | mixed |

The top three are all on the supercapacitor side or depend on cryocooler volume pricing.

## E2: stacking (break-even magnet factor)

| Stack | SMES / SC at factor 1 ($M) | Break-even |
|---|---|---|
| Central | 18.6 / 18.3 | never |
| Top 5 levers only | 17.6 / 27.1 | 9.9× |
| SMES-side engineering only (cheap cryo, cryostat, NbTi, winding, PCS, low contingency, low heat leak; supercap central) | 11.5 / 16.6 | **14×** |
| Supercap-side only (price, k, life, ESR, calendar life all bad) | 18.6 / 32.7 | 14.5× |
| Everything | 11.5 / 28.5 | > 50× |

The "SMES-side" stack also lowers the bottom-up cost itself (cheaper NbTi, winding and cryostat), so 14× is relative to a cheaper base and is not directly comparable to the ~20× built median.

## E3: ride-through credit (extra stored energy for both technologies)

| Extra energy | SMES / SC at factor 1 ($M) |
|---|---|
| 0 | 18.6 / 18.3 |
| 20 MJ | 19.3 / 18.4 |
| 100 MJ | 21.1 / 19.1 |
| 300 MJ | 24.4 / 21.0 |

**This doesn't help.** Adding stored energy costs SMES more than it costs a supercapacitor, so ride-through is not a SMES-specific edge. Selling it as a UPS replacement only works if the supercap would *not* also be sized for it.

## E4: faster duty (less energy, more cycles)

| Controller corner | SMES / SC at factor 1 ($M) |
|---|---|
| 0.2 Hz | 18.6 / 18.3 |
| 0.5 Hz | 21.0 / 20.9 |
| 1.0 Hz | 23.7 / 23.1 |

Both get more expensive, and the gap shrinks to $0.1–0.6M but never closes. A faster controller corner raises the peak power the converter must handle, and converters are shared cost.

## E5: facility size (already run, `WIDE-BAND.md`)

In the wide-band sweep, the share of samples where SMES wins rises with size: at the built-magnet 5 % quantile it goes from 0.8 % at 20 MW to 24 % at 200 MW. Magnet cost scales about as E^0.66 while the supercap bank scales as E. **Size is the strongest lever SMES itself controls**, with caveats: above 2.6 GJ there is no built-magnet data, currents exceed 10 kA, and the fringe-field fence radius is about 70 m.

## The bull case in one paragraph

SMES wins if (1) it is built at 100–200 MW scale, where magnet cost grows more slowly than supercap cost; (2) magnet build cost falls to roughly 10–14× bottom-up (versus about 20× for past built magnets) through repeat manufacture, cheap cryocoolers and cryostats; and (3) supercaps turn out to fade faster under shallow cycling (k ≈ 1) or stay above about $15k/kWh. Ride-through credits and faster smoothing duties do not help.

## Experiments that would test it

1. **Supercap shallow-cycle cell test** (k): about 2 months, cheap. This is the single largest unknown, and the test could settle it.
2. **A magnet-cost learning model:** cost of the Nth unit of a standard 50–200 MJ NbTi module. This needs quotes, not simulation.
3. **A 100–200 MW design study:** conductor at more than 10 kA, joints, and fringe field.
4. **Cryocooler pricing at volume** (more than 100 units).

## Limits

Each band end is engineering judgement (`global_sensitivity.PAR`), not a forecast. The stacks combine many optimistic ends at once, so they are corners, not likely outcomes. Only one trace, one design family (NbTi solenoid) and the split converter basis were tested.
