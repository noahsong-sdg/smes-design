# SMES beyond load smoothing: shielding, faults and history

The cost question for AI load smoothing is answered in `integrated/economics/smes_economics.html`. This note covers what the project simulated apart from cost, using the 10 MJ concept toroid in the renders: 18 REBCO coils at 20 K.

## SMES as a radiation shield (`shield.py`, `out/shield.png`)

Protons of 50 MeV–2 GeV were traced through the 3D field of the toroid. The protected volume is the central hole, r < 0.35 m.

| Proton energy | Reaching the volume, all directions | Equatorial (through the windings) | Polar (through the open hole) |
|---|---|---|---|
| 50–100 MeV (solar particle events) | 60–63 % | 46 % | 90–95 % |
| 500 MeV | 69 % | 58 % | 93 % |
| 1–2 GeV (cosmic-ray peak) | 80–88 % | 76–86 % | 93 % |
| 50–100 MeV at **50 % current** | 58–68 % | 46–56 % | 91 % |

$`\int B\,dl = 3.1`$ T·m, an analytic cutoff of ~110 MeV. This coil is a weak shield, for four reasons:
- the protected hole is only 0.7 m across;
- the poles are open;
- cosmic rays need > 10 T·m;
- discharging it weakens the shield just when storms hit.

**The version that works runs the other way: a shield that also stores energy.** A habitat-scale toroidal shield (ESA SR2S class, > 10 T·m) stores gigajoules anyway. Drawing its current down by 15 % releases 28 % of its energy and keeps 85 % of its bending power:

```math
\frac{\Delta E}{E} = 1 - 0.85^2 = 0.28
```

That is hundreds of MJ of pulsed storage from a magnet that is already there. Modelling it needs a much larger coil design.

## A single-coil quench (`mujoco_sim.py`, `out/mujoco.json`)

**Model.** The cold mass sits on 12 G10 bipod struts. Each of its 18 coils sits on radial and vertical spring keys, with stiffness from Code_Aster. At full current every coil is pulled toward the axis by 0.48 MN, and the pulls cancel. One 20 s run covers:
- Lorentz cycling (0.7–1.0 I₀ at 0.5 Hz);
- a 0.3 g / 0.2 g earthquake;
- a quench of coil 0 with its dump switch failed, the worst credible fault, with per-coil currents from the coupled circuit model (`quench_circuit.py`).

When one coil loses current its pull no longer cancels, so the cold mass is pushed toward it.

| Result | Value |
|---|---|
| Natural frequencies | cold mass 13 Hz lateral, 34 Hz vertical; coil on its keys 348 Hz |
| Earthquake | 0.74 mm cold-mass motion; 13 Hz sits well above the ~2.5 Hz ground spectrum |
| **Quench, failed dump switch** | cold mass moves **4.4 mm**; the strut set carries **132 kN** laterally |
| Strut capacity | buckling 1.38 MN, compression 2.0 MN per strut |

The quench, not the earthquake, sizes the supports, and the struts hold it with a wide margin. Leads and cryocooler links must still flex by several millimetres.

## Where SMES has been built

- **Grid power quality:** AMSC's D-SMES units (2000–01) and Chubu Electric's Bi-2223 voltage-dip SMES (2007) were built and run, and did not go into volume production.
- **Pulsed power:** CERN is studying HTS SMES demonstrators for sites that already run a cryoplant (Indico, 2025). A 10 MJ hybrid HTS module was reported by Beijing Jiaotong University in 2024.
- **Space:** no NASA document requires SMES. The closest items are ~1990 Space Station studies of HTS SMES for eclipse cover, where batteries were chosen; an AFIT thesis on lunar SMES (DTIC AD1213225); and superconducting aircraft programmes (CHEETA), which target motors and cables.

## Sources

- Shielding: ESA SR2S project; [NASA NTRS 2024 HTS review](https://ntrs.nasa.gov/api/citations/20240008976/downloads/2024%20Navy%20HTS%20Review%20-%20Scheidler.pdf)
- Built SMES: AMSC D-SMES (WPS, TVA); Chubu Bi-2223 SMES (2007); CERN Indico 2025 HTS SMES talks; 10 MJ hybrid HTS module (Beijing Jiaotong Univ., 2024)
- Space: [NASA NTRS 2025 superconducting machines](https://ntrs.nasa.gov/api/citations/20260002357/downloads/2025%20Navy%20Review%20-%20Superconducting%20Machines%202.pdf) · [Space Power 1990](https://ssi.org/wp-content/fbs/ssisp_v09n02n03_1990/93) · [Lunar SMES thesis (DTIC)](https://apps.dtic.mil/sti/html/trecms/AD1213225/index.html) · [SMES-FCL in aircraft (IEEE)](https://ieeexplore.ieee.org/abstract/document/8668791)
