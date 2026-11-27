# Simulation roadmap: replacing COMSOL with open-source tools

Goal: simulate the 10 MJ REBCO SMES as well as a magnet lab would, using only open-source tools.

## 1. Physics we need, and what covers each

| # | Physics | Why it matters | Best open-source tool | Backup | Status here |
|---|---|---|---|---|---|
| 1 | **3D magnetostatics + critical-current margin** | Peak field and field angle on every turn decide how close the tape runs to its limit | magpylib (no iron, so it is exact) + a Jc(B, θ, T) fit | GetDP / Gmsh | Field done. Margin map not done |
| 2 | **HTS electrodynamics**: screening currents, AC loss in charge/discharge | AC loss is the heat load during cycling. Screening currents distort the field and add stress | **GetDP + Gmsh** (H-φ / thin-shell formulations from the Geuzaine group) | Sparselizard (H-φ), custom FEniCSx T-A | Not started |
| 3 | **Quench + protection**: normal-zone propagation, hot spot, energy extraction | The highest-consequence failure mode: 10 MJ released in under 1 s | **FiQuS** (CERN STEAM, GetDP-based, `pip install fiqus`). Pancake3D module for HTS coils | Custom GetDP or FEniCSx magneto-thermal model coupled to a circuit | Not started |
| 4 | **Protection circuit + power electronics** | Dump resistor, switch timing, terminal voltage, coupling to the grid inverter | ngspice via PySpice | OpenModelica | Not started |
| 5 | **3D structural**: cool-down 300→20 K, Lorentz load, bolted/sliding contact, orthotropic winding pack, transverse tension (delamination) | Settles the ~1 GPa support hotspot from the 2D model. REBCO delaminates at only ~10–50 MPa transverse tension | **Code_Aster** (contact, thermo-mechanics; runs in Docker) | CalculiX, FEniCSx, MOOSE | 2D only |
| 6 | **Cryogenic thermal**: conduction cooling, radiation, current leads, cool-down time | Sizes the cryocoolers and checks temperature margin under AC loss | FEniCSx or Elmer, plus simple network models in Python | Code_Aster thermal | Rough guess only |
| 7 | **Fatigue + cycle life** | The product sells on unlimited cycles, so the structure must survive them | Code_Aster fatigue post-processing | Python on FE stress output | Not started |
| 8 | **Optimization + uncertainty** | Jc spread, tape price and tolerances. Find designs that are robust, not just optimal | Python orchestration with OpenTURNS / SALib | Optuna | Not started |

## 2. What is actually installable on this Mac (arm64, Docker running)

| Tool | How | Checked |
|---|---|---|
| Gmsh | `pip install gmsh` | Resolves |
| FiQuS | `pip install fiqus` (2026.11.0) | Resolves. It also needs **CernGetDP**, a CERN build of the GetDP solver. Its macOS arm64 support is unknown, so plan on Linux in Docker |
| GetDP / ONELAB | Official binaries or Docker | Not tried |
| FEniCSx (dolfinx) | Not on PyPI for this setup. Use the `dolfinx/dolfinx` Docker image | Not tried |
| Code_Aster | Docker image | Not tried |
| Elmer, MOOSE | Docker | Not tried |
| Sparselizard | Build from source | Not on PyPI |

## 3. Things a commercial license does not give you either

- **Material data is the real limit.** You need:
  - Jc(B, θ, T) for the specific tape you will buy. Get it from supplier data or your own measurements.
  - Cryogenic material properties. Start with NIST.
  - Transverse strength of the winding.
  
  A perfect solver with guessed Jc gives a precise wrong answer.
- **Validate before trusting.** Run each solver on the HTS Modelling Workgroup benchmarks (htsmodelling.com) and on FiQuS's published reference cases. Do this before running our coil.
- **The prototype coil test still decides it.** The simulations narrow the design. They don't replace the test.

## 4. Proposed order (parallel where independent)

| Phase | Work | Runs in parallel with |
|---|---|---|
| A | Docker toolchain: FiQuS + CernGetDP, Code_Aster, dolfinx. Reproduce one published benchmark in each | — |
| B1 | Jc(B, θ, T) fit from published REBCO data, plus a critical-current margin map on the magpylib field | B2, B3 |
| B2 | Code_Aster 3D model of one coil sector (1/18 symmetry): cool-down, then energize, with contact | B1, B3 |
| B3 | Protection circuit in ngspice. Dump resistor sizing for a ≤2 kV terminal voltage | B1, B2 |
| C | FiQuS / GetDP quench model of one coil, using B1's Jc and B3's circuit | after B1, B3 |
| D | AC loss over a charge/discharge cycle (GetDP H-φ), feeding the thermal model and cryocooler sizing | after B1 |
| E | Couple everything into one design loop, then run optimization and uncertainty passes | after A–D |

Each of B1, B2 and B3 is a self-contained workstream that an agent can run on its own branch.
