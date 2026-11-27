# 10 MJ toroidal SMES: design, analysis, economics

Pipeline: `calibrate.py` (sizing ⇄ 3D field until peak = target), then `sizing.py` → `params.json` → `model.py` (CAD), `analysis.py` (field, forces, stress), `econ.py` (cost).
Results land in `out/`.

## Tool stack vs. what practitioners use

| Job | Industry / lab standard | Used here (open source) | Gap |
|---|---|---|---|
| CAD | SolidWorks, NX, CATIA; CadQuery/build123d for code-driven CAD | CadQuery 2.8 (OpenCASCADE kernel, STEP out) | STEP opens in any commercial CAD |
| 3D magnetostatics | Opera-3d, COMSOL AC/DC, ANSYS Maxwell; ROXIE (CERN, accelerators) | magpylib (exact analytic Biot–Savart) | Exact for air-core coils (no iron), so the gap is small at this stage |
| Structural FEA | ANSYS Mechanical/APDL, COMSOL Structural, Abaqus | scikit-fem, 2D plane stress, P2 elements | 2D only; winding pack treated as one smeared material; no contact or friction |
| HTS quench / AC loss | COMSOL T-A formulation, GetDP (CERN/TU Darmstadt) | not done yet | Next step: GetDP/Gmsh or FEniCSx |
| Conductor | REBCO coated tape at 20 K, cooled by cryocoolers with no liquid helium | REBCO 20 K is now the default; NbTi 4.2 K kept as a baseline | — |

## Field and stress (REBCO, 18 coils, calibrated to 8 T peak)

`calibrate.py` runs the sizing and the 3D field model in a loop until the *computed* peak field on the conductor is 8.0 T. It converged in 6 iterations.
- Peak factor: 1.25. The 3D peak is 25% above the ideal-toroid formula.
- Nominal ideal-toroid field: 6.4 T.

| | 12 coils | 18 coils | **18 coils, calibrated (current)** |
|---|---|---|---|
| Peak field on conductor | 10.1 T | 9.0 T | **8.02 T** |
| Ring radius / coil radius | 0.73 / 0.24 m | 0.73 / 0.24 m | 0.85 / 0.28 m |
| Conductor length | 14.9 km | 14.9 km | 16.1 km |
| Inner-leg ripple | 53% | 39% | 48% |
| Inward pull per coil | 0.66 MN | 0.55 MN | 0.48 MN |
| Bucking cylinder hoop compression | 58 MPa | 76 MPa | 58 MPa |
| Coil stress, 99th-percentile von Mises | ~250 MPa | ~250 MPa | ~255 MPa |
| Max deflection | 1.7 mm | 2.2 mm | 3.1 mm |
| 5 G line, midplane | 1.8 m | 1.5 m | 1.7 m |

- **Ripple percentage.** It rose because the coils are thinner relative to the gaps between them. The ripple only matters through the peak field, and the peak is now on target.
- **Stress.** The 99th-percentile stress is under the allowables: roughly 500 MPa for REBCO tape and 600 MPa for 316LN steel at cryogenic temperature.
  - The single highest point is about 1 GPa, at the edge of the point-like support boundary condition in the 2D model.
  - That spot needs a real contact/bearing-pad model in 3D FEA before anyone trusts or dismisses it.
- **Stray field.** A toroid's field stays almost entirely inside the ring, which is a real siting advantage.
- **NbTi baseline.** It is not calibrated yet. Run `calibrate.py` with `CONDUCTOR = "NbTi_4K"` to calibrate it.

Plots: `out/field_midplane.png`, `out/coil_stress.png`, `out/stray_field.png`

## Economics

10 MJ REBCO unit (18 coils, 8 T calibrated): **about $5.15M capex** for 2.8 kWh stored at 4 MW (2.5 s discharge).
That works out to **about $1,290/kW** but **about $1.85M/kWh**.

| Cost item, 10 MJ unit | $k |
|---|---|
| REBCO conductor | 1,678 |
| Power conversion (4 MW) | 1,000 |
| Winding and fabrication (18 coils) | 720 |
| Controls and quench protection | 250 |
| Cryostat + cryocoolers | 280 |
| Structure | 32 |
| EPC + contingency (30%) | 1,188 |

**Sensitivity to REBCO price at 10 MJ:**

| REBCO price ($/kA·m) | Capex |
|---|---|
| 20 | $3.56M |
| 50 | $4.46M |
| 73 | $5.15M |
| 150 | $8.08M |
| 300 | $14.13M |

**Takeaways**
1. **SMES cannot compete on stored energy.**
   - Its cost per kWh is about 4–5 orders of magnitude above Li-ion (about $250/kWh).
   - Conductor cost scales roughly with E^(2/3), so even a 1 GJ unit is about $240k/kWh.
   - Bulk storage and time-shifting are ruled out.
2. **It can only compete on power and response:**
   - Millisecond response
   - Unlimited cycle life
   - About 95% round-trip efficiency
   - Its ~$1,000/kW is in the same range as supercapacitors and flywheel UPS.
3. **Liquid-helium NbTi has cheaper hardware but loses on running cost.**
   - It looks cheaper on capex ($3.0M at 10 MJ).
   - It burns about 48 kW of cryocooler power continuously, about 17× its stored energy every hour, or roughly $42k a year.
   - REBCO at 20 K needs about 2 kW.
   - This is why the field moved to REBCO.
4. **Plausible markets** are short, frequent, high-power events where batteries wear out:
   - Fab and data-center ride-through
   - Pulsed loads such as accelerators, fusion-experiment power supplies, railguns and lasers
   - Grid stabilization at weak nodes
   - The main competitors are supercapacitors and flywheels; the analysis here doesn't yet show SMES clearly beating them.
5. **Cost levers, in order:**
   - REBCO price: fusion-driven volume is pushing it toward $20–50/kA·m.
   - Higher terminal voltage, so more MW for the same conductor.
   - Power electronics shared with a battery or supercapacitor in a hybrid system.

All prices are assumptions written out in `econ.py` (`COSTS`), with their basis noted. Replace them with supplier quotes before any real decision.
