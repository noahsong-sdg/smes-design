# SMES beyond load smoothing: shielding, faults and history

The economics page, `integrated/economics/smes_economics.html`, gives the cost result for AI load smoothing. This memo gives the other results of the project. The memo uses the 10 MJ concept toroid in the renders: 18 REBCO coils at 20 K.

## SMES as a radiation shield (`shield.py`, `out/shield.png`)

The model traces protons of 50 MeV–2 GeV through the 3D field of the toroid. The protected volume is the central hole, r < 0.35 m. The model has no material interactions. Thus, the result is transmission, not dose.

| Proton energy | Transmission to the volume, all directions | Equatorial (through the windings) | Polar (through the open hole) |
|---|---|---|---|
| 50–100 MeV (solar particle events) | 60–63 % | 46 % | 90–95 % |
| 500 MeV | 69 % | 58 % | 93 % |
| 1–2 GeV (cosmic-ray peak) | 80–88 % | 76–86 % | 93 % |
| 50–100 MeV at **50 % current** | 58–68 % | 46–56 % | 91 % |

$`\int B\,dl = 3.1`$ T·m. The analytic cutoff is approximately 110 MeV. This coil is a weak shield, for four reasons:
- the protected hole is only 0.7 m in diameter;
- the poles are open;
- cosmic rays need more than 10 T·m;
- when the coil supplies energy, the shield becomes weaker. A solar storm can occur at the same time.

**The better configuration is the opposite: a shield that also holds energy.** A toroidal shield for a habitat (ESA SR2S class, more than 10 T·m) holds gigajoules. If its current decreases by 15 %, it releases 28 % of its energy and keeps 85 % of its bending power:

```math
\frac{\Delta E}{E} = 1 - 0.85^2 = 0.28
```

This gives hundreds of MJ of pulsed storage from a magnet that is already necessary. A model of this needs a much larger coil design. This project does not have that model.

## A single-coil quench (`mujoco_sim.py`, `out/mujoco.json`)

**Model.** The cold mass is on 12 G10 bipod struts. Each of its 18 coils is on radial and vertical spring keys. The stiffness values come from Code_Aster. At full current, a force of 0.48 MN pulls each coil toward the axis. The forces cancel. One 20 s run includes:
- Lorentz cycling (0.7–1.0 I₀ at 0.5 Hz);
- a 0.3 g / 0.2 g earthquake;
- a quench of coil 0 when its dump switch does not operate. This is the worst credible fault. The per-coil currents come from the coupled circuit model (`quench_circuit.py`).

The forces come from an 18 × 18 Biot–Savart matrix (`out/quench_force_matrix.json`). The force of a toroid on itself is an internal force. Thus, its sum is zero at all currents, also when one coil has a different current. An external force on the cold mass comes only from the earthquake. The quench changes the forces between the coils.

| Result | Value |
|---|---|
| Natural frequencies | cold mass 13 Hz lateral, 34 Hz vertical; coil on its keys 348 Hz |
| Earthquake | 0.74 mm cold-mass motion. 13 Hz is much higher than the ground spectrum (approximately 2.5 Hz). |
| **Quench, dump switch does not operate** | calculated net force on the cold mass: zero. Toroidal force between coil 0 and each adjacent coil: **0.21 MN**. With the varistor only: 0.24 MN |
| Strut set, maximum lateral force | 22 kN, from the earthquake |
| Strut capacity | buckling 1.38 MN, compression 2.0 MN per strut |

The earthquake sets the strut loads, not the quench. The structure between adjacent coils must hold the toroidal force. This model does not calculate the stress from that force.

This is a spring-and-mass model. It is not a test. The stiffness values are from finite-element runs, not from measurements.

## SMES units that companies built

- **Grid power quality:** AMSC built and operated D-SMES units (2000–01). Chubu Electric built and operated a Bi-2223 SMES for voltage dips (2007). Neither went into volume production.
- **Pulsed power:** CERN does studies of HTS SMES demonstrators for sites that already have a cryoplant (Indico, 2025). Beijing Jiaotong University reported a 10 MJ hybrid HTS module in 2024.
- **Space:** no NASA document gives a requirement for SMES. The nearest items are:
  - studies of HTS SMES for eclipse power on the Space Station (approximately 1990). The studies selected batteries;
  - an AFIT thesis on lunar SMES (DTIC AD1213225);
  - superconducting aircraft programmes (CHEETA). These programmes are for motors and cables.

## Sources

- Shielding: ESA SR2S project; [NASA NTRS 2024 HTS review](https://ntrs.nasa.gov/api/citations/20240008976/downloads/2024%20Navy%20HTS%20Review%20-%20Scheidler.pdf)
- Built SMES: AMSC D-SMES (WPS, TVA); Chubu Bi-2223 SMES (2007); CERN Indico 2025 HTS SMES talks; 10 MJ hybrid HTS module (Beijing Jiaotong Univ., 2024)
- Space: [NASA NTRS 2025 superconducting machines](https://ntrs.nasa.gov/api/citations/20260002357/downloads/2025%20Navy%20Review%20-%20Superconducting%20Machines%202.pdf) · [Space Power 1990](https://ssi.org/wp-content/fbs/ssisp_v09n02n03_1990/93) · [Lunar SMES thesis (DTIC)](https://apps.dtic.mil/sti/html/trecms/AD1213225/index.html) · [SMES-FCL in aircraft (IEEE)](https://ieeexplore.ieee.org/abstract/document/8668791)
