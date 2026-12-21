# Optimiser robustness

Code: `src/smes/integrated/economics/ws_robust.py`. Output: `evidence/ws_robust.json`.

**Short answer.** The standard optimiser run (differential evolution, 80 iterations, one seed) overstates SMES cost by up to about $0.27M. Across 6 seeds the gap ranges +$1.40M to +$1.67M. The best design found anywhere, in 24 polished multi-starts, gives **+$1.36M**. So the fair central gap is about **+$1.4M**, not +$1.6M. The conclusion doesn't change.

## Method

The central SMES design (revised central prices, central duty) is re-optimised:
- 6 seeds at the standard settings (maxiter 80, popsize 8);
- 24 seeds at the standard settings plus a Nelder-Mead polish;
- 3 seeds at high effort (maxiter 300, popsize 20), with and without polish.

Each design is priced in the ledger against the central-wear supercap ($10.92M).

## Results

| Runs | SMES | Gap |
|---|---|---|
| Standard, 6 seeds | $12.33–12.59M | +1.40 to +1.67 (mean +1.59) |
| High effort, 3 seeds | $12.53M | +1.61 (all converge to the same 10 kV design) |
| 24 polished multi-starts, best | $12.28M | **+1.36** |

## What it means

- **There are two design basins:** coil voltage about 10 kV and about 7.2 kV. They differ by about $0.25M. High-effort runs settle in the 10 kV basin every time, but the 7.2 kV basin is better. More population doesn't fix a multi-modal problem; more independent starts do.
- **Every headline number that used one run carries this bias, against SMES, of up to about $0.27M.** It is smaller than every other uncertainty in the model (joint.md), so no ranking changes, but the stated central gap should be about +$1.4M.
- **Fix for future runs:** use multi-start (8+ seeds, keep the best) for any number that goes in front of someone.

## Caveats

- 24 starts is not proof of a global optimum. The best design is a bound: the true optimum is at most +$1.36M.
