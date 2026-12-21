# Magnet architecture competition (AI training load smoothing)

The integrated model (`src/smes/integrated/model.py`) optimises one architecture: an insulated REBCO toroid at 20 K with a welded steel case. Differential evolution then tunes 11 continuous variables inside that architecture. This study instead competes architectures that differ in kind: geometry, conductor, operating temperature, where the structure lives, and whether the energy sits in a superconducting winding or an iron-bounded air gap. Each architecture gets its own physics model and the same optimiser budget, and every one is scored on the same duty with the same accounting as `src/smes/integrated/economics/ai_smoothing.py`.

## Predictions and kill criteria (written before any run)

**Duties.** Central (0.2 Hz controller, ~20 MJ swing, 17 MW peak) and ERCOT-compliant (0.05 Hz, ~51 MJ). The rack caps are on.

The costs in this file are the values at the time of the predictions. They use an earlier converter model. `RESULTS.md` gives the present values.

**Reference to beat.** Substation supercap: $15.5M (central) and $16.1M (compliant). Supercap on the 800 V DC bus: ~$9.6M.

| # | Architecture | Prediction (20-yr TCO, central duty) | Why |
|---|---|---|---|
| A | REBCO toroid, 20 K, welded case (baseline) | $21.7M (known) | — |
| B | Solenoid family, unshielded (loop … Brooks … long), fenced 0.5 mT zone | REBCO $17–19M | L10: about half the tape of a toroid; land for the 0.5 mT fence is cheap at a data-centre site |
| C | Actively shielded solenoid pair | $19–22M | L10: keeps ~0.6× the energy per unit of tape |
| D | N factory-built shielded modules with learning | worse than C for N > 4 | L10: modular toroids lost; per-module leads, cryostats, controls |
| E | Iron-bounded air gap with a superconducting coil (warm laminated iron) | $18–30M | iron is cheap per kg but the gap energy density is low (≤ 1.6 MJ/m³ at 2 T), so hundreds of tonnes |
| E′ | Same with a warm copper coil, no cryogenics | > $40M | I²R loss of MW scale |
| F | Force-balanced helical coil | worse than A | structure × ~0.4 but conductor × 1.5–2 (L02, literature), and structure is only ~$1.8M of A |
| conductor | each of B–E with REBCO 20 K, MgB2 20 K, MgB2 10 K, NbTi 4.2 K | NbTi or MgB2 at low field beats REBCO by $1–3M | conductor $/kA·m 10–50× lower; offset by colder refrigeration and more A·m at low field |

**Overall prediction.** The best architecture lowers SMES from $21.7M to $16–18.5M on the central duty. That is about the supercap at the substation, not below it, and still far above the DC-bus supercap. The power converter (~$11M) is a floor no magnet can remove.

**Kill criteria.**
- SMES stays dead for AI smoothing if no architecture beats the central substation supercap on both duties under central prices.
- If an architecture beats it on either duty, it is flagged as a survivor. It must then pass an FE check of its structure and field before anything is claimed, because only architecture A is calibrated against Code_Aster. The others are analytic or filament models with the same 1.15 stress margin.
- An architecture is reported as infeasible rather than scored if it violates a hard limit: conductor I_c, winding transverse stress, hot spot, dump voltage, or a 0.5 mT stray-field line outside the fenced area.

## Model fidelity

| Architecture | Field and inductance | Structure | Calibrated? |
|---|---|---|---|
| A toroid | magpylib surrogate | Code_Aster fit (5 anchors) × 1.15 | yes |
| B, C, D axisymmetric | coaxial filament loops (elliptic integrals), checked against analytic solenoid L and centre field | per-block hoop tension carried by co-wound steel strip; axial compression limit on the pack | no |
| E iron gap | analytic gap + fringing, iron at 1.6 T | pole attraction in the yoke | no |
| F force-balanced | toroid model with L02 structure factor and literature conductor factor | scaled | no |
