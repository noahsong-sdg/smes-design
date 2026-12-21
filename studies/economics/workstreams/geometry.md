# Geometry workstream: does a different magnet shape close the gap?

**Answer: no.** The short, wide REBCO solenoid already in the cost runs is the cheapest shape. No geometry tested gets closer than about $0.07M of it, which is inside the optimiser's noise. Toroids, force-balanced coils, shielded solenoids and split solenoids all cost more, by $1.4M to $17M. Geometry cannot close the ~$1.8M gap to supercaps. The reason is simple: the whole built magnet is about $3.4M of an $18.9M 20-yr cost, and most of the rest is the converter, which does not depend on the magnet's shape.

Code: `src/smes/integrated/economics/ws_geometry.py`. Run it with `W.main(output_dir=...)`. It takes about 14 min on 4 cores and writes `geometry.json`.

## Method

- **Same as the central case:** duty, settings (`global_sensitivity.parameters(crossover.CEN)`), REBCO at 20 K, $18/m tape, mf 1, V_MAX at its default, and the `common.rollup` 20-yr cost path. Supercap cost is fixed at $17.03M (RESULTS.md).
- **Solenoids** use `archs.evaluate_solenoid` re-optimised by differential evolution (maxiter 40). Ic uses max(|B_r|, |B|/3). That is a 3x field-angle anisotropy, so the radial field at the coil ends sets the tape count.
- **Toroids** use the `model.evaluate` physics: magpylib field surrogate, worst-angle Ic (KIM fit) and Code_Aster-calibrated case stress. Current, current floor (s_min), voltage, filament count and copper are copied from the optimum solenoid, so the converter is identical. The magnet is priced with the same parts and roll-up. The fence is 0, so land costs nothing.
- **Force-balanced coil (FBC / helical, Shimada/Nomura type):** the 18-coil toroid scaled by `archs.FBC_COND` = 1.75x conductor and `FBC_STRUCT` = 0.40x structure. These two factors are a literature band (judgement), not a design.
- **Virial floor** = ρE/σ with steel at 500 MPa, all members in tension (sourced: the virial theorem). Real designs sit 3–25x above it.
- **Stray field:** solenoids use the far-field dipole on the axis. Toroids use only the unavoidable one-turn loop of a helically advancing winding, which a counter-wound return cancels.

## Results (central duty, 20-yr cost; gap = SMES minus $17.03M)

| Geometry | Tape km | B peak T | Structure t (floor) | Cryostat m² | Stray 10 m / 50 m | Magnet $M | 20-yr $M | Gap $M |
|---|---|---|---|---|---|---|---|---|
| Solenoid, free optimum (h/r1 ≈ 0.24, r 0.66–1.74 m) | 65 | 6.9 | 5.5 (1.0) | 31 | 6.7 mT / 53 µT | 3.40 | 18.95 | +1.92 |
| Solenoid h/r1 0.1 (thin disc) | 58 | 5.9 | 8.5 (0.9) | 36 | 8.4 mT / 67 µT | 3.21 | 18.96 | +1.93 |
| Solenoid h/r1 0.5 | 63 | 5.3 | 6.2 (1.0) | 37 | 8.1 mT / 65 µT | 3.38 | **18.89** | +1.86 |
| Solenoid h/r1 1 | 67 | 4.3 | 6.8 (1.1) | 48 | 8.9 mT / 71 µT | 3.28 | 19.05 | +2.02 |
| Solenoid h/r1 2 | 65 | 6.1 | 5.8 (1.0) | 38 | 6.5 mT / 52 µT | 3.10 | 18.92 | +1.89 |
| Solenoid h/r1 4 (long) | 78 | 6.3 | 5.7 (1.1) | 44 | 6.9 mT / 55 µT | 3.67 | 19.17 | +2.14 |
| Solenoid + active shield coil | 89 | 13.7 | 6.6 (1.0) | 52 | dipole cancelled | 4.62 | 20.39 | +3.36 |
| 2 small solenoids | 77 | 5.3 | 6.5 | 48 | – | 3.94 | 21.58 | +4.55 |
| 4 small solenoids | 102 | 6.5 | 5.9 | 57 | – | 4.87 | 26.78 | +9.75 |
| 8 small solenoids | 114 | 4.1 | 6.1 | 121 | – | 5.58 | 35.82 | +18.8 |
| Toroid, 12 coils (stress fit extrapolated) | 148 | 9.3 | 26.6 (1.0) | 40 | 3.8 / 0.03 µT | 7.52 | 23.81 | +6.78 |
| Toroid, 18 coils | 143 | 7.0 | 24.4 (1.0) | 48 | 6.6 / 0.05 µT | 7.35 | 23.82 | +6.79 |
| Toroid, 24 coils | 139 | 8.0 | 23.1 (1.0) | 42 | 5.7 / 0.05 µT | 7.07 | 23.76 | +6.73 |
| FBC / helical (18-coil × FBC factors) | 250 | 7.0 | 9.8 (1.0) | 48 | ≈ toroid | 11.67 | 28.43 | +11.4 |

Run-to-run noise: the free solenoid gives $18.95M here (maxiter 40) and $18.84M in RESULTS.md (maxiter 80). Differences under about $0.15M are noise, so the whole solenoid aspect band from h/r1 0.1 to 2 is flat.

## Why each alternative loses

- **Aspect ratio.** The cost is flat from thin disc to h/r1 2. Squat coils need less tape but more hoop steel. Long coils (h/r1 4) need more tape and a bigger cryostat.
- **Toroid.** It needs about 2.2x the tape and 4.5x the structure of the solenoid. A toroid keeps all its field inside the bore, so for the same stored energy it needs more ampere-metres. Its inner legs also see high perpendicular field, which the worst-angle Ic penalises everywhere. The coil count barely matters (12–24 coils are within $0.06M). Caveat: the toroid uses worst-angle Ic everywhere, while the solenoid uses a 3x anisotropy. This favours the solenoid somewhat, but closing a $4.8M difference would need roughly half the tape, which is not plausible.
- **Force-balanced coil.** It cuts structure from 24 t to 10 t, but steel is cheap (about $15/kg) and tape is not. 1.75x tape costs far more than 14 t of steel saves. A virial-limit design only pays when structure dominates the cost, as in NbTi or very large units. Here the solenoid's structure is about $0.1M.
- **Active shield.** The counter-coil fights the main field. It needs 36 % more tape and pushes peak field to 13.7 T. It costs $1.4M more to save land that costs $0.06M.
- **Distributed (n units).** Magnet material grows (square-cube law: smaller coils store less energy per ampere-metre). The roll-up also charges controls, leads, joints and cryocoolers per unit, which are fixed overheads. This is the worst option.

## Stray-field cost (solenoid)

- The existing 0.5 mT fence is at 19–24 m. Land at $50/m² costs **$0.06M**, which is already in the baseline.
- **Bracket (guess):** an exclusion zone out to 0.1 mT has a 32 m radius. Land priced at $500/m² (dense urban) would cost **$2.5M** with markups. Even in that worst case, the shielded solenoid ($1.4M extra) is the cheaper fix, and it is still cheaper than a toroid ($4.8M extra).
- At 50 m the solenoid gives about 50–70 µT, roughly the Earth's field. Within about 15 m it exceeds the 0.5 mT pacemaker limit, so siting matters but the cost is small on a data-centre campus.

## Bottom line

- **Cheapest geometry:** a squat REBCO solenoid, h/r1 0.24–0.5, at **$18.9M**. Every alternative is $1.4M (shield) to $17M (8 units) worse.
- **Gap to supercaps:** still about $1.9M. Geometry cannot close it. The most any geometry could save is a few hundred $k of the $3.4M magnet, while the gap is set mostly by converters and running losses (RESULTS.md, "Where the money goes"). The levers worth chasing are elsewhere: converter voltage and rating, tape price and stored-energy margin.
- **Toroid's only real advantage** is near-zero stray field. That is worth at most about $2.5M at urban land prices, and a shield coil buys the same benefit for $1.4M.

## Inputs and their status

- Sourced: virial theorem; REBCO KIM fit (`out/tape_band.json`); Code_Aster toroid stress fit; supercap $17.03M (RESULTS.md).
- Judgement: FBC 1.75x conductor and 0.40x structure (`archs.FBC_COND`, `archs.FBC_STRUCT`); 3x Ic anisotropy for solenoids; dipole far-field stray estimate.
- Guess: $500/m² urban land; 0.1 mT exclusion radius; toroid at 12 coils (outside the stress-fit range of 17–24 coils).

## Integration steps

1. Optional: add a `geometry` entry in `cli.py` that calls `ws_geometry.main(output_dir=...)`. The owner of `cli.py` should do this.
2. In RESULTS.md, add one line under "First-principles bounds": "Geometry: squat solenoid is optimal; toroid +$4.8M, FBC +$9.5M, shield +$1.4M, split units +$2.6M or more; the gap is not a geometry problem."
3. If tighter numbers are needed, raise MAXITER to 80 (doubles the run time), or run each case in its own process.
