# Magnet cost: built magnets against the bottom-up model

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

## Data
`data.csv` has the stored energy and cost of 34 solenoid magnets, read from Figure 2 of M. A. Green and B. P. Strauss (2007), digital.library.unt.edu/ark:/67531/metadc893044. The costs are million 2007 USD. The scope is the magnet and the cryostat. Refrigeration is not included for most magnets. The raw costs are reliable to 15–20 % (the paper). The reading error is approximately 2 %. Two markers overlap, and one marker can be missing near 125 MJ.

## Fit
`fit.py` fits ln C = a + b ln E. The least-squares result is 0.775·E^0.655 (E in MJ, 2007 $). A factor of 1.56 (US consumer prices, 2007 to 2026, ASSUMED) converts to 2026 $. A robust fit (Theil-Sen) gives 0.988·E^0.657, 28–29 % higher. The scatter is large: the standard deviation of ln C is 0.82. The 90 % interval covers 94 % of the magnets in a leave-one-out check.

| Stored energy | 5 % / median / 95 %, million 2026 $ |
|---|---|
| 20 MJ | 2.1 / 8.6 / 35 |
| 40 MJ | 3.3 / 13.5 / 55 |
| 94 MJ | 5.8 / 23.7 / 97 |
| 144 MJ | 7.6 / 31.4 / 129 |

One of the 24 magnets between 10 and 130 MJ costs less than $1.5M (2026 $).

## Break-even
`apply.py` calculates the magnet cost at which SMES and the supercapacitor (k 1.5, $12k/kWh) have the same 20-year cost, on each duty and converter basis. `integrated/architectures/RESULTS.md` has the table. The break-even is $0.79M–1.14M. This is below the bottom-up cost of the design itself in each row. The median of built magnets is 31 to 52 times the break-even. In each row, the break-even is much below the 5 % quantile.

## Limits
- Almost all the magnets are single detector magnets. They were not made in series for a price. A production magnet can cost less. The data cannot show how much less.
- A detector magnet has a large bore and a low field. A storage magnet is compact and cycles. These are different objects, and the fit does not know this.
- The price index is one factor. Helium, conductor and labour prices did not change at the same rate.
- The energy of an SMES design increases with `s_min`. Thus, a design that is optimised with the bottom-up cost stores more energy than one optimised with the built cost. `integrated/economics/WIDE-BAND.md` optimises both.
- The comparison treats the fit as an installed cost. If the fit excludes the installation, the real cost is higher.
- No quote or contract cost was obtained.
