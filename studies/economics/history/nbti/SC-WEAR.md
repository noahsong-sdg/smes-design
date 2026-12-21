# Supercapacitor wear on the datacenter duty (`sc_wear.py`)

## What the literature says
- Most EDLC lifetime models treat **voltage and temperature** (calendar aging) as the main drivers and cycling as minor: roughly life halves per +10 °C and per +0.1 V/cell (Würth Elektronik; RWTH Aachen thesis; Maxwell/Skeleton datasheets).
- Some studies find cycling adds damage beyond calendar aging (Sedlakova et al.; RWTH cyclic tests), possibly from Joule heating. Floating at voltage can age faster per hour than cycling.
- No study found isolates **shallow-cycle depth** as the variable; the closest (CapXX, 75 % vs 100 % energy swing, 8×10⁵ cycles) shows the deeper swing fading much faster. So the depth exponent k is still not measured.

## What the model gives (Skeleton 51 V module, $12k/kWh, 20 years)

| Duty (grid corner) | Law | Bank oversize | Top voltage | Calendar share | SC TCO ($M) |
|---|---|---|---|---|---|
| 0.2 Hz (central) | calendar only | 6.4× | 100 % | 100 % | 17.65 |
| | k = 2 | 6.8× | 100 % | 65 % | 17.66 |
| | k = 1.5 | 8.3× | 93 % | 47 % | 18.26 |
| | k = 1 | 9.4× | 80 % | 40 % | 19.73 |
| 0.05 Hz | calendar only → k = 1 | 2.8 → 3.6× | | | 18.79 → 20.68 |
| 0.02 Hz | calendar only → k = 1 | 1.7× | | | 20.42 → 22.24 |

- **Wear never shows up as replacements.** The optimizer always oversizes and derates the bank until it lasts 20 years. Wear is paid up front as extra capacitors and lower voltage.
- **The bank is mostly sized by power, not wear.** It is already 6.4× oversized under calendar aging alone because of current limits and ESR heat. Harsher cycling adds 30–50 % more.
- **If calendar aging dominates (the mainstream view), the supercapacitor costs $17.65M and SMES at 1× magnet ($18.64M) loses by ~$1.0M**, not $0.38M. The central case (k = 1.5) was already moderately pessimistic for supercaps.
- Cells run at 29–37 °C; the temperature acceleration is modest at this duty.

## Bottom line
The literature leans against the SMES bull case: shallow, warm-but-not-hot cycling near rated voltage is the regime supercaps are good at. Only fast shallow-cycle fade (k ≈ 1, unmeasured) helps SMES. A bench test is the only way to settle it: a few Skeleton/Maxwell cells cycled with the real rack trace at 0.5–5 % depth, against floating controls at the same voltage and temperature, for 3–6 months.

Sources: [Würth Elektronik / Power Systems Design](https://www.powersystemsdesign.com/articles/reliably-predicting-supercapacitor-service-life/22/23890); [RWTH Aachen thesis](https://publications.rwth-aachen.de/record/722144/export/hr?ln=en); [Sedlakova et al.](https://epci.eu/wp-content/uploads/2019/09/3.4-Paper-PCNS-2019-Sedlakova-final.pdf); [Torregrossa & Paolone](https://infoscience.epfl.ch/record/214841/files/2016%20-%20Torregrossa%20and%20Paolone%20-%20Modeling%20of%20SC%20ageing%20part%20I.pdf); [CapXX 75 %/100 % cycling](https://www.researchgate.net/publication/224134607_Study_of_Accelerated_Aging_of_Supercapacitors_for_Transport_Applications); [Many Deaths of Supercapacitors](https://www.researchgate.net/publication/371643238_The_Many_Deaths_of_Supercapacitors_Degradation_Aging_and_Performance_Fading).
