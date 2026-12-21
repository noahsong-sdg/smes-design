# Exploration: new duties, circuits and magnets

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

The predictions and the rejection rules below were written and committed before the first run. These runs do not change the ten source files of the wide-band sweep. Synthetic inputs and assumed values have the mark ASSUMED in the code.

| # | Study | Script | Prediction | Rejection rule |
|---|---|---|---|---|
| 1 | Duty map: power 1, 10, 100 MW; duration 0.01–100 s; 1e4–1e9 cycles in 20 years | `duty_map.py` | SMES (bottom-up) has the lowest cost in 1–15 % of the map, at 0.1–10 s and more than 1e7 cycles. With the 5 % quantile of built magnets: less than 2 %. With the median: 0 %. | "SMES wins" needs the lowest cost of all technologies at the central prices, and also with each competitor at its low price. A win only at central prices is "possible", not "robust". |
| 2 | Free-form coils, gradient optimizer | `freeform.py` | 5–15 % less conductor (A·m) than the best circular-coil set with the same energy, peak field and number of coils. | The optimizer is not used if it misses exact loop and coaxial-loop values by 1 % or finite-difference gradients by 1e-4. A shape is rejected if the gain is less than 15 %, or if a grid two times finer changes the gain by more than 3 points. |
| 3 | Alternating-polarity solenoid cluster | `cluster.py` | The 4-coil cluster decreases the 0.5 mT radius by 2 times or more at equal energy. It needs 30–60 % more conductor. | Rejected if land plus conductor cost is not less than the single solenoid at $50 and at $500 per m². |
| 4 | Graded hybrid, 12–20 T | `hybrid.py` | 4–8 times less volume. Higher total cost than NbTi on the AI duty, because of hysteresis loss. | Rejected for cycling if the AC loss at 20 K is more than 5 times the static heat. |
| 5 | Coil as the DC link of a current-source converter | `csc.py` | The switch rating per MW is 1.0–2.0 times the voltage-source system with a chopper. No clear gain. | Rejected if the switch volt-ampere rating or the loss is more than 1.1 times the reference at equal delivered power. |
| 6 | Full transient: magnet, converter, loss, cryogenics | `transient.py` | The coil temperature changes less than 0.5 K on the AI duty. The magnet follows the power command in 1 %. | If the temperature margin is not more than 0.5 K, or the power error is more than 1 %, the design fails. |
| 7 | Process-based magnet cost | `process_cost.py` | The built-magnet median needs a process and engineering cost of 5–30 times the material. | The model has no free parameter fitted to the 34 magnets. It is rejected for design use if more than half of the built machines are out of its band. |
| 8 | Blind test on built SMES machines | `blind.py` | Inductance in 10 %, stored energy in 10 %, peak field in 15 %. | The published dimensions are the only input. A miss stays in the table. |
| 9 | Cable above 10 kA | `cable.py` | Coupling loss and stability limit the current to less than 50 kA in the sweep designs. | A sweep winner is not supported if its cable is unstable (Stekly number more than 1 with helium wetting) or its coupling loss is more than 2 times the model loss. |
| 10 | Quench mesh study | `sim/phaseC_quench` | The hot spot changes less than 15 % from 60 to 120 elements per turn. The speed changes by more than 15 %. | The values are not design values if a change is more than 5 % between the two finest meshes. |
| 11 | 3D contact of the winding | `contact3d.py` | The 0.4 MPa compression margin of the axisymmetric model becomes tension in some part. | "No tension" is not used if the 3D or contact model shows tension of more than 1 MPa. |
| 12 | Shared-use magnet | `shared.py` | The added cost of storage is below the supercapacitor only if the host accepts a field swing of more than 5 %. | Rejected if the necessary field swing of the host is more than 1 % for a fusion coil or more than 30 % for a shield. |

**Two ideas rejected before the runs.** A persistent bias coil does not help a small ripple coil. With its flux Φ constant, E = Φ²/2L₁ + ½L₂(1−k²)I₂². A force-balanced coil already costs more in `integrated/architectures`.
