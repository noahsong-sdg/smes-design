# 10 MJ toroidal SMES: design study

This report uses the ASD-STE100 rules. Technical names and technical verbs that are not in the STE dictionary come from the design. A person did not check each word against the STE dictionary.

## 1. Scope

This report describes the first design study of a 10 MJ toroidal SMES unit. It tells you what the study did, what it found, and how to do the procedure again. It also gives the tasks that are necessary before manufacture.

The 20-year cost study is in `integrated/economics/smes_economics.html`. The depth and the limits of all the physics are in `SCOPE.md`. This report does not include cost results.

## 2. Description of the unit

The SMES unit keeps energy in the magnetic field of a superconducting coil. The unit has 18 coils. The coils make a ring (a toroid). The toroid keeps almost all of the magnetic field in the ring.

Each coil has a winding of REBCO superconducting tape. The winding operates at 20 K. Cryocoolers cool the winding. The unit does not use liquid helium.

| Part | Function |
|---|---|
| Winding packs | Carry the current and make the magnetic field |
| Coil cases | Hold the winding packs |
| Bucking cylinder | Holds the coils against the inward magnetic force |
| Shear panels | Connect the coils |
| Thermal shield | Decreases the heat that goes into the cold parts |
| Cryostat | Keeps a vacuum around the cold parts |
| Support legs | Hold the unit on the base |
| Current leads | Carry the current into the coils |

## 3. Tools

Engineers in industry usually use commercial software for this type of magnet. The study used open-source tools that do the same tasks.

| Task | Industry tool | Tool in this study | Difference |
|---|---|---|---|
| CAD model | SolidWorks, NX, CATIA | CadQuery 2.8 (STEP output) | Commercial CAD can open the STEP file. |
| Magnetic field | Opera-3d, COMSOL, ANSYS Maxwell, ROXIE | magpylib 6.3 (analytic Biot–Savart) | Exact for a coil with no iron. |
| Stress analysis | ANSYS Mechanical, Abaqus | scikit-fem 12.0, 2D plane stress. Later: Code_Aster 3D (phase B2). | The 2D model has no contact. |
| Quench and AC loss | COMSOL, GetDP | Later: FiQuS and GetDP (phases A and C) | — |

## 4. Procedure of the study

### 4.1 Sizing

`sizing.py` calculates the dimensions of the unit from these inputs:
- the stored energy (10 MJ);
- the maximum field on the conductor (8 T);
- the operating current (2000 A);
- the number of coils (18).

### 4.2 Conductor

The first design used NbTi at 4.2 K. NbTi needs liquid helium. The study changed the conductor to REBCO at 20 K. The NbTi data stays in the program for comparison. The NbTi design is not calibrated.

### 4.3 Magnetic field

`analysis.py` calculates the 3D magnetic field and the forces on each coil.

The first design had 12 coils. Its maximum field was 10.1 T, 26 % too high. With 18 coils, the maximum field decreased to 9.0 T, 13 % too high.

### 4.4 Calibration of the maximum field

The simple sizing equation gives a field that is too low. Thus, `calibrate.py` does the sizing and the 3D field analysis in a loop. It stops when the calculated maximum field is 8 T. It converged in 6 iterations.

The real maximum field is 1.25 times the ideal-toroid value (6.4 T). After calibration, the maximum field is 8.02 T.

### 4.5 Stress

`analysis.py` calculates the stress in one coil in 2D. It uses the magnetic forces from the 3D field analysis.

### 4.6 CAD model

`model.py` makes a 3D CAD model from the sizing data. It makes a STEP file and one STL file for each part.

## 5. Results

### 5.1 Dimensions and field

| Item | 12 coils | 18 coils | **18 coils, calibrated** |
|---|---|---|---|
| Maximum field on conductor | 10.1 T | 9.0 T | **8.02 T** |
| Ring radius / coil radius | 0.73 / 0.24 m | 0.73 / 0.24 m | 0.85 / 0.28 m |
| Conductor length | 14.9 km | 14.9 km | 16.1 km |
| Inner-leg ripple | 53 % | 39 % | 48 % |
| Inward force on each coil | 0.66 MN | 0.55 MN | 0.48 MN |
| Bucking cylinder hoop compression | 58 MPa | 76 MPa | 58 MPa |
| Coil stress, 99th-percentile von Mises (2D) | approximately 250 MPa | approximately 250 MPa | approximately 255 MPa |
| Maximum deflection | 1.7 mm | 2.2 mm | 3.1 mm |
| 5 G line, midplane | 1.8 m | 1.5 m | 1.7 m |

The calibrated design has 9055 turns. The outer radius of the cryostat is 1.48 m.

- **Ripple.** The ripple increased because the coils are thinner than the gaps between them. The ripple is important only through the maximum field. The maximum field is now correct.
- **Stray field.** The field of a toroid stays almost fully in the ring. This is an advantage for the site.

Plots: `out/field_midplane.png`, `out/coil_stress.png`, `out/stray_field.png`.

### 5.2 Stress

| Item | Value | Limit | Status |
|---|---|---|---|
| Coil stress, 99 % of the coil (2D) | 255 MPa | 500 MPa (REBCO) | Satisfactory |
| Bucking cylinder stress | 58 MPa | 600 MPa (316LN) | Satisfactory |
| Maximum stress at one point (2D) | 1000 MPa | 500 MPa | Not real. See below. |

The 2D model shows 1 GPa at the edge of the support. The later 3D Code_Aster model (phase B2) shows that this is a singularity of the model. With contact, the case p99 is 181 MPa. The 3D model found a different risk: approximately 40 MPa transverse tension in the winding pack. This is in the delamination range of REBCO. `VALIDATION.md` (V9) gives the details.

### 5.3 Cooling power of the two conductors

At 10 MJ, the NbTi design at 4.2 K has the lower hardware cost. But its cryocoolers use approximately 48 kW continuously, or $42,000 each year. The REBCO design at 20 K needs approximately 2 kW. This was the first study. The later architecture study calculates approximately 28 kW of wall power for an NbTi coil at 39 MJ in its bottom-up model. That value has no measurement.

## 6. Procedure to do the analysis again

1. Open a terminal in the folder `explorations/smes-design`.
2. Make sure that the folder `.venv` is installed.
3. If necessary, change the inputs in `sizing.py`.
4. Run this command: `.venv/bin/python calibrate.py`.
5. Run this command: `.venv/bin/python analysis.py`.
6. Run this command: `.venv/bin/python model.py`.
7. Examine the results in the folder `out`.

NOTE: If you change the number of coils or the conductor, do step 4 again.

## 7. Limits of this study, and the later work

| Limit of this study | Later work |
|---|---|
| 2D stress, no contact | Code_Aster 3D contact model (phase B2). See `VALIDATION.md` V9. |
| No quench analysis | Closed-form MIITs (B3) and a reduced FiQuS quench (phase C). See V4 and V10. |
| No AC loss | FiQuS 2D AC loss (phase A) and the Brandt–Indenbom model. See A1 and V6. |
| NbTi design not calibrated | Not done. The architecture study (`integrated/architectures/`) uses a separate NbTi solenoid model. |

## 8. Tasks that are necessary before manufacture

You must do these tasks before you can know if manufacture is possible.

### 8.1 Engineering analysis

1. Do a 3D stress analysis of the full unit. Include the contact surfaces and the bolts.
2. Do a full-size quench analysis. Make sure that the protection system can remove 10 MJ safely.
3. Do a thermal analysis. Calculate all heat loads at 20 K and at 80 K.
4. Measure the AC losses during charge and discharge, including coupling loss.
5. Do a fatigue analysis for the expected number of cycles.
6. Do an analysis of the electrical insulation at the maximum voltage.

WARNING: A QUENCH CAN RELEASE 10 MJ OF ENERGY IN LESS THAN ONE SECOND. THIS CAN CAUSE FIRE, EXPLOSION OF THE CRYOSTAT, AND DEATH. DO A QUENCH ANALYSIS BEFORE YOU ENERGIZE A COIL.

### 8.2 Conductor tests

1. Get REBCO samples from two or more suppliers.
2. Measure the critical current at 20 K and at 8 T.
3. Measure the critical current at different angles of the magnetic field.
4. Do tensile tests and transverse-tension tests on the tape at 20 K.
5. Get price quotations and delivery dates for 16 km of tape.

### 8.3 Prototype coils

1. Wind one small test coil. Use the same tape and the same winding method.
2. Cool the test coil and energize it.
3. Measure the critical current, the joint resistance and the strain.
4. Make the coil quench intentionally. Make sure that the protection system operates correctly.
5. Wind one full-size coil.
6. If possible, test the full-size coil in the magnetic field of other coils.

CAUTION: REBCO TAPE CAN DELAMINATE IF THE STRESS ACROSS THE TAPE IS TOO HIGH. DO NOT USE A WINDING METHOD THAT YOU DID NOT TEST.

### 8.4 Manufacturing process

1. Find suppliers that can make the coil cases and the cryostat.
2. Get quotations for the cryocoolers and the power conversion system.
3. Write the winding procedure and the inspection procedure.
4. Write the procedure for the joints between the tape lengths.
5. Write the assembly procedure for the 18 coils.

### 8.5 Market and regulations

1. Speak with possible customers, for example semiconductor factories and data centres.
2. Find the cost of a power failure for each customer.
3. Compare SMES with supercapacitors and flywheels for each customer.
4. Find the applicable standards for pressure vessels, cryogenic equipment and grid connection.
5. Find the safety limits for magnetic fields near persons with pacemakers.
