# Superconducting Magnetic Energy Storage (SMES) Design: Technical Report

Language: ASD-STE100 Simplified Technical English (Issue 9).
Technical names and technical verbs that are not in the STE dictionary come from the design. They are permitted under STE Rule 1.5.

---

## 1. Scope

This report describes a design study for a 10 MJ toroidal SMES unit.
It tells you what we did, what we found, and how to do the procedure again.
It also tells you what you must do before you manufacture the unit.

## 2. Description of the unit

The SMES unit keeps energy in the magnetic field of a superconducting coil.
The unit has 18 coils. The coils make a ring (a toroid).
The toroid keeps almost all of the magnetic field inside the ring.

Each coil has a winding of REBCO superconducting tape.
The winding operates at 20 K. Cryocoolers cool the winding. The unit does not use liquid helium.

The unit has these primary parts:

| Part | Function |
|---|---|
| Winding packs | Carry the electrical current and make the magnetic field |
| Coil cases | Hold the winding packs |
| Bucking cylinder | Holds the coils against the inward magnetic force |
| Shear panels | Connect the coils together |
| Thermal shield | Decreases the heat that goes into the cold parts |
| Cryostat | Keeps a vacuum around the cold parts |
| Support legs | Hold the unit on the base |
| Current leads | Carry the current into the coils |

## 3. Tools that we used

Engineers in industry usually use commercial software for this type of magnet.
Examples are COMSOL, Opera-3d, ANSYS Maxwell and ANSYS Mechanical.
We did not have these programs. Thus, we used open-source tools that do the same tasks.

| Task | Industry tool | Tool that we used |
|---|---|---|
| CAD model | SolidWorks, NX, CATIA | CadQuery 2.8 |
| Magnetic field | Opera-3d, COMSOL, ANSYS Maxwell | magpylib 6.3 |
| Stress analysis | ANSYS Mechanical, Abaqus | scikit-fem 12.0 |
| Plots | — | matplotlib |

For a coil without iron, magpylib gives an accurate magnetic field.
Our stress analysis is two-dimensional (2D). It is less accurate than a 3D analysis.

## 4. What we did

### 4.1 Sizing

We wrote a program, `sizing.py`. It calculates the dimensions of the unit from these inputs:

- The stored energy (10 MJ)
- The maximum magnetic field on the conductor (8 T)
- The operating current (2000 A)
- The number of coils (18)

### 4.2 Change of conductor

The first design used NbTi conductor at 4.2 K. NbTi needs liquid helium.
We changed the conductor to REBCO at 20 K. This is the modern method.
The NbTi data stays in the program for comparison.

### 4.3 Magnetic field analysis

We wrote a program, `analysis.py`. It calculates the magnetic field in three dimensions (3D).
It also calculates the magnetic forces on each coil.

The first design had 12 coils. The maximum field was 10.1 T. This value was 26% too high.
Thus, we increased the number of coils to 18. The maximum field decreased to 9.0 T.
This value was 13% too high.

### 4.4 Calibration of the maximum field

The simple sizing equation gives a field that is too low.
Thus, we wrote a program, `calibrate.py`.
This program does the sizing and the 3D field analysis again and again.
It stops when the maximum field is 8 T.

The program found that the real maximum field is 1.25 times the simple value.
After calibration, the maximum field is 8.02 T.

### 4.5 Stress analysis

The program `analysis.py` calculates the stress in one coil.
It uses the magnetic forces from the 3D field analysis.

### 4.6 Cost analysis

We wrote a program, `econ.py`. It calculates the cost of the unit.
It also calculates the cost for units from 1 MJ to 1000 MJ.
All prices are estimates. They are not quotations from suppliers.

### 4.7 CAD model

The program `model.py` makes a 3D CAD model from the sizing data.
It makes a STEP file and one STL file for each part.

## 5. Results

### 5.1 Dimensions

| Item | Value |
|---|---|
| Major radius of the ring | 0.85 m |
| Radius of each coil | 0.28 m |
| Outer radius of the cryostat | 1.48 m |
| Total number of turns | 9055 |
| Length of REBCO conductor | 16.1 km |

### 5.2 Magnetic field and forces

| Item | Value | Status |
|---|---|---|
| Maximum field on conductor | 8.02 T | Satisfactory |
| Inward force on each coil | 0.48 MN | — |
| Distance to the 5 gauss line | 1.7 m | Satisfactory |

### 5.3 Stress

| Item | Value | Limit | Status |
|---|---|---|---|
| Coil stress (99% of the coil) | 255 MPa | 500 MPa (REBCO) | Satisfactory |
| Bucking cylinder stress | 58 MPa | 600 MPa (316LN steel) | Satisfactory |
| Maximum stress at one point | 1000 MPa | 500 MPa | Not known. Do a 3D analysis. |

The maximum stress occurs at the edge of the support in the 2D model.
This value is possibly an error of the model. A 3D analysis is necessary to find the real value.

### 5.4 Cost

| Item | Value |
|---|---|
| Total cost of a 10 MJ unit | $5.15 million |
| Cost for each kW of power | $1,290 |
| Cost for each kWh of energy | $1.85 million |
| Cost of a lithium-ion battery, for comparison | $250 for each kWh |

The cost for each kWh is very high. Thus, SMES is not satisfactory for bulk energy storage.
The cost for each kW is almost equal to supercapacitors and flywheels.
Thus, SMES can possibly compete where a short, fast and high power output is necessary.

The REBCO price has the largest effect on the cost.
At $20 for each kA·m, the unit costs $3.56 million.
At $300 for each kA·m, the unit costs $14.13 million.

## 6. Procedure to do the analysis again

1. Open a terminal in the folder `explorations/smes-design`.
2. Make sure that the folder `.venv` is installed.
3. If necessary, change the inputs in `sizing.py`.
4. Run this command: `.venv/bin/python calibrate.py`.
5. Run this command: `.venv/bin/python analysis.py`.
6. Run this command: `.venv/bin/python econ.py`.
7. Run this command: `.venv/bin/python model.py`.
8. Examine the results in the folder `out`.

NOTE: If you change the number of coils or the conductor, do step 4 again.

## 7. Limits of this study

- The stress analysis is 2D. It does not include the contact between the coils and the supports.
- The study does not include a quench analysis. A quench occurs when the conductor stops being superconducting.
- The NbTi design is not calibrated.
- All costs are estimates.

## 8. Tasks that are necessary before manufacture

You must do these tasks before you can know if manufacture is possible.

### 8.1 Engineering analysis

1. Do a 3D stress analysis of the full unit. Include the contact surfaces and the bolts.
2. Do a quench analysis. Make sure that the protection system can remove 10 MJ safely.
3. Do a thermal analysis. Calculate all heat loads at 20 K and at 80 K.
4. Calculate the AC losses during charge and discharge.
5. Do a fatigue analysis for the expected number of cycles.
6. Do an analysis of the electrical insulation at the maximum voltage.

WARNING: A quench can release 10 MJ of energy in less than one second. This can cause fire, explosion of the cryostat, and death. Do a quench analysis before you energize a coil.

### 8.2 Conductor tests

1. Get REBCO samples from two or more suppliers.
2. Measure the critical current at 20 K and at 8 T.
3. Measure the critical current at different angles of the magnetic field.
4. Do tensile tests on the tape at 20 K.
5. Get price quotations for 16 km of tape and for the delivery dates.

### 8.3 Prototype coils

1. Wind one small test coil. Use the same tape and the same winding method.
2. Cool the test coil and energize it.
3. Measure the critical current, the joint resistance, and the strain.
4. Make the coil quench intentionally. Make sure that the protection system operates correctly.
5. Wind one full-size coil.
6. Test the full-size coil in the magnetic field of other coils, if possible.

CAUTION: REBCO tape can delaminate if the stress across the tape is too high. Do not use a winding method that has not been tested.

### 8.4 Manufacturing process

1. Find suppliers that can make the coil cases and the cryostat.
2. Get quotations for the cryocoolers and the power conversion system.
3. Make the winding procedure and the inspection procedure.
4. Make the procedure for the joints between the tape lengths.
5. Make the assembly procedure for the 18 coils.
6. Calculate the cost of manufacture from the quotations. Replace the estimates in `econ.py`.

### 8.5 Market and regulations

1. Speak with possible customers, for example semiconductor factories and data centers.
2. Find the cost of a power failure for each customer.
3. Compare the SMES with supercapacitors and flywheels for each customer.
4. Find the applicable standards for pressure vessels, cryogenic equipment, and grid connection.
5. Find the safety limits for magnetic fields near persons with pacemakers.
