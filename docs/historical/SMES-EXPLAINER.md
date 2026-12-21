# What an SMES is, how it works, and what it is good for

## In one line
A superconducting magnetic energy storage (SMES) system stores energy in the magnetic field of a coil whose wire has zero resistance. You charge it by ramping the current up. The current then circulates with no loss for as long as the coil stays cold. You discharge it by letting the current ramp down into a load.

## How it works
1. **Energy in a field.** Any inductor stores E = ½·L·I². In an ordinary copper coil, the resistance turns that energy into heat within milliseconds to seconds. In a superconductor, the resistance is zero below a critical temperature, field and current, so the current persists.
   - Our 10 MJ design: L = 5 H, I = 2 kA, giving E = ½·5·2000² = 10 MJ (2.8 kWh).
2. **The superconductor.** Our design uses REBCO (rare-earth barium copper oxide) tape.
   - The tape is a 1–3 µm ceramic film on a 50 µm metal substrate, with copper on top.
   - At 20 K it carries over 1,000 A per cm of tape width at 8 T. Copper would melt at that current density.
   - The older choice is NbTi wire at 4.2 K in liquid helium. That is cheaper wire, but the cryogenics are about 100× more expensive.
3. **The coil shape.** A **toroid** (a doughnut of 18 coils) keeps the field inside the doughnut. That means almost no stray field and good field confinement. A solenoid is simpler but leaks field everywhere.
4. **Keeping it cold.** The coil sits in a vacuum vessel with radiation shields and multilayer insulation. Cryocoolers remove the 25 W or so that leaks in, at a cost of about 1 kW of electricity.
5. **Getting power in and out.** A power converter (an IGBT chopper plus a grid inverter) connects the coil to the grid.
   - The coil is a current source, so the voltage across it sets the power: P = V·I.
   - The converter can swing from full charge to full discharge in milliseconds.
6. **Forces.** The field pushes on its own current. The magnetic pressure is B²/2μ₀, which is 16 MPa at 6.4 T. Each coil is pulled toward the centre of the doughnut, so a steel bucking cylinder holds them apart.
   - The virial theorem sets a hard floor on structure mass: M ≥ ρ·E/σ.
   - So SMES can never be lighter, per joule, than its structure allows. A flywheel has the same limit.
7. **Safety: quench.** If any spot goes normal (resistive), the stored energy must be dumped quickly, or that spot burns out. Detection, dump resistors and copper stabilizer are therefore mandatory (see TAPE-PERFORMANCE-DERIVATION.md).

## Benefits
- **Speed.** It responds in milliseconds, at full power in either direction.
- **Efficiency.** Round-trip efficiency is over 95 %. The only losses are in the converter and the standby cryo power.
- **No wear.** There is no chemistry and nothing that moves, so cycle life is effectively unlimited, from millions to billions of cycles.
- **Power density.** It delivers very high power for its size.
- **No degradation with depth of discharge.** It can swing 0–100 % all day.

## Drawbacks (why it is rare)
- **Cost per kWh.** It is very expensive per unit of energy: about $1.85 M/kWh for our 10 MJ design, against about $250/kWh for Li-ion. That makes it a seconds-scale device, not an hours-scale one.
- **Standby loss.** Cryogenic power runs all the time, about 1 kW for our design. That empties a full charge in hours, so it is not for long-term storage.
- **Complexity.** It needs quench protection, cryogenics and large magnetic forces.

## Where it has been used
- **Grid voltage support:**
  - American Superconductor D-SMES units on the Wisconsin and TVA grids (2000–01).
  - Chubu Electric voltage-dip SMES in Japan (2007).
- **Pulsed power and research:** e.g. a 10 MJ hybrid HTS module from Beijing Jiaotong University with Guangdong Power Grid (2024).
- **Studies:** NASA-related studies (about 1990) for space-station eclipse power, and lunar ISRU studies.
- **Fit:** SMES fits jobs with *short, frequent, high-power* events: fast cycling, power-quality support and pulsed loads (see integrated/economics/smes_economics.html for how it fares against supercaps).

## Further reading
- Y. Iwasa, *Case Studies in Superconducting Magnets*, 2nd ed. (Springer, 2009): the standard text on design, protection and stability
- M. N. Wilson, *Superconducting Magnets* (Oxford, 1983): the physics of stability, AC loss and quench
- Robinson Research Institute HTS wire database: measured tape performance (used in this repo)
