# Lever 10: new topologies (screen)

**Claim tested.** A different topology (modular toroids, the DC bus itself, a large tension loop in orbit, or a solenoid with a composite overwrap) beats the welded-steel toroid baseline on kJ/kg and $/kJ.

**Kill criteria, set before computing.** A topology is killed if (i) it does not beat the baseline (orbital_dc, 0.93 kJ/kg, $517/kJ usable capex) by at least 1.5x on kJ/kg or $/kJ, or (ii) it fails a hard non-mass check: the stray field, the dipole torque in LEO, or strain compatibility with REBCO. "Competitive" means it reaches the supercapacitor band.

**Supercapacitor reference.** A Maxwell BCAP3000 cell stores 3.04 Wh in 510 g, about 6.0 Wh/kg or 22 kJ/kg ([K2 datasheet](https://mikrocontroller.net/attachment/581753/k2series_ds_10153704.pdf)). Newer 3000 F cells reach 6.4–7.2 Wh/kg ([Maxwell 2021 datasheet](https://maxwell.com/wp-content/uploads/2021/09/3003279.2_Final-DS_New-2.7V-3000F-Cell_20210406.pdf)). The brief's 7–10 kJ/kg for a system is consistent with about 1/3 of cell level once packaging and balancing are added. That 1/3 is ASSUMED, not sourced.

## Method (`l10_screen.py`, `l10_modular.py`; outputs in `screen.json`, `modular.log`)

- **Energy and constants.** Every topology stores the same 53.4 MJ (40 MJ usable, swing s = 0.5) at the same 11.7 kA lead current. All costs and masses use `model.py` constants (read-only), with the space rules for orbit. The shared accounting reproduces the baseline toroid from its parts: **43.2 t vs 43.2 t**.
- **Structure.** Structure mass is the virial bound times a realisation factor: M = X·ρ·(T/σ_t + C/σ_c), with T − C = W. T and C come from how L depends on each dimension (homogeneity of L).
  - Ideal toroid at k = 4: Q_T = 2.03 and Q_C = 1.03, i.e. Q = 3.06, matching Moon's result.
  - The Code_Aster-fitted baseline case implies **X = 1.53**. That factor is reused for every topology, which is generous to composites.
- **Strain cap.** The structure strains together with the REBCO tape. Its allowable stress is therefore capped at E·0.3 % (ASSUMED; REBCO's irreversible strain is roughly 0.45–0.7 %).
  - CFRP (T700S UD, about 135 GPa, 2.5 GPa strength): **400 MPa**, which binds before the 800 MPa fatigue value.
  - Zylon (5.8 GPa, 1.56 g/cc, about 270 GPa; [Wikipedia](https://en.wikipedia.org/wiki/Zylon), [Avient](https://avient.com/es/node/19725)): **810 MPa**.
  - Compression members: 300 MPa (ASSUMED).
  - Welded 316LN: 65 MPa peak (IIW FAT90 at 5e7 cycles), which is what binds the baseline.
- **magpylib checks.**
  - Loop external inductance from the flux integral is within 0.8 % of μ0R(ln 8R/a − 2).
  - The bundle surface field matches its target to 0.1 %.
  - The far field matches a dipole to 1.5 %.
  - Solenoid B_peak and B_perp come from 200 filaments. The 0.5 mT distance was checked at exactly 0.50 mT.

## Results (orbital_dc, 40 MJ usable)

| topology | mass t | kJ/kg | $/kJ capex | binding issue | verdict |
|---|---|---|---|---|---|
| baseline welded toroid | 43.2 | 0.93 | 517 | weld fatigue (structure 70 %) | reference |
| (a) N modular toroids, each re-optimised (DE) | 43.0 (N=2), 61.7 (N=16), 104 (N=64) | 0.93 → 0.65 → 0.38 | capex $20.6M → 54.7M (N=16); still $41M with 20 % learning; ground TCO +15 % (N=2), +34 % (N=4) | per-module leads, cryostat, controls; virial mass is size-independent | **killed** |
| (b) superconducting DC bus | – | – | – | 0.35–10 J/m (coax, 3.75–20 kA); 7–200 J/m (separated go/return) | **killed: tiny** |
| (c) orbital tension loop, R = 3 m | 12.4 | 3.2 | 359 | balance-of-plant floor; 2 kN·m LEO torque | survives (but it is not "large") |
| (c) same, R = 100 m / 1 km | 17.4 / 52.5 | 2.3 / 0.8 | 633 / 1546 | cryostat area; 290 kN·m / 7.8 MN·m dipole torque | large is **worse** |
| (d) solenoid + CFRP overwrap, 4–8 T, L/D 0.5–2 | 12.7–13.3 | 3.0–3.15 | 341–364 | stray field: 0.5 mT at 17–23 m | survives in orbit; killed on ships; fenced on the ground |
| (d) actively shielded solenoid (R2 = 1.6 R1) | ~13.5 | ~3.0 | ~490 (estimate) | keeps only 0.61x energy, needs 2.7x tape | ≈ CFRP toroid |
| control: same toroid with a CFRP case | 13.9 | 2.9 | 472 | – | the real lever |

**Findings**

1. **What a topology change buys.** Every topology that moves the structure into strain-capped fibre lands at **2.9–3.2 kJ/kg (about 3.4x baseline) and $340–470/kJ**. The ranking among them is within ±10 %, which is inside the screen's resolution.
2. **Most of the gain is the material, not the shape.**
   - Fibre structure falls from 30 t to 0.2–1 t.
   - The remaining ~12 t floor is shared by every topology: PCS 4.0 t, cryocoolers 3.9 t (driven by the 11.7 kA leads, ~985 W at 60 K), and Cu stabiliser 3.3 t.
   - **No topology reaches the 7–10 kJ/kg supercapacitor band.** The next levers are the leads, the stabiliser and the PCS, not the geometry.
3. **(b) DC bus storage is tiny.** VEIR's STAR cable carries >3 MW at ≤800 V ([BusinessWire, 2025-11-12](https://www.businesswire.com/news/home/20251112197135/en/VEIR-Successfully-Demonstrates-3-Megawatt-Superconducting-Power-Delivery-for-AI-Data-Centers-Eliminating-Critical-Growth-Bottleneck)), i.e. about 3.75 kA (our arithmetic; no published kA rating). With a low-inductance coaxial build (0.05 µH/m, ASSUMED), it stores **0.35 J/m**.
   - 40 MJ would need 150,000 km of cable.
   - Even at 20 kA with separated conductors, it is 200 J/m, or 267 km.
   - As a bonus it gives about 0.09 ms of ride-through per km at 3 MW. It is worth nothing as storage.
4. **(c) Minimum compression for a tension loop.** The virial theorem sets C = W/Λ, with Λ = ln(8R/a) − 1.75.
   - That is **8–26 % of W**, carried entirely as the self-pinch of the conductor bundle at 3–13 MPa transverse, which REBCO tolerates easily. No separate compression strut is needed.
   - **"Large and low-field" is the wrong direction.** At fixed energy, larger R lowers the field but grows the cryostat area and dipole moment roughly as R.
   - At R ≥ 30 m the LEO torque (m × 30 µT) exceeds 50 kN·m. An anti-parallel coplanar pair at 3R spacing cancels the dipole for only a 0.5 % energy loss (mutual inductance), so a pair is the required form.
   - Zylon also needs UV shading (about 35 % strength retained after 6 months in daylight).
5. **(d) Solenoid vs toroid.**
   - The solenoid has lower Q (Q_T 1.5–1.8 vs 2.0) and uses **less than half the tape** (63–79 km vs 150 km), which is the source of its $/kJ edge.
   - Its dipole (~10^7 A·m²) puts the 0.5 mT implant-safety line (ICNIRP 2009) at about 20 m. That is unacceptable on a ship (magnetic signature) and means a fenced pad at a data centre. The toroid's residual dipole is 8e4 A·m².
   - Active shielding wipes out most of the solenoid's cost edge.
6. **(a) Modular toroids lose.**
   - The virial structure mass per joule does not depend on size.
   - Splitting into N modules multiplies leads, cryostat area (∝ N^1/3) and controls.
   - Wright learning at 10–20 % does not recover the capex. Fault tolerance (N+1 spares) is the only benefit, and N = 2–4 gets it for +20–50 % capex.

**Verdict.** (a) killed, (b) killed (tiny), (c) survives only as a *compact* fibre loop or anti-parallel pair (3.2 kJ/kg, $359/kJ), (d) survives for orbit (3.1 kJ/kg, $341/kJ) but fails the stray-field check on ships. As **topologies**, none clears the 1.5x bar on its own once the same fibre case is given to the toroid (2.9 kJ/kg, $472/kJ). The material change is the real lever, and even with it SMES stays 2–3x short of supercapacitors on mass.

**To test for real.**
1. A CFRP-overwrapped REBCO test coil with strain gauges, cycled 1e6–1e7 times at 0.3 % to confirm Ic is retained under the shared strain.
2. FE of composite load introduction to replace X = 1.53.
3. HTS current leads or a persistent switch to remove the ~4 t lead-driven cryocooler mass.
4. For orbit, an anti-parallel pair attitude-dynamics study.
