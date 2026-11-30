# Phase A and B2: Code_Aster validation and 3D stress model of a coil sector

This file uses the ASD-STE100 rules. Code, file names and commands are not changed. All files are in this folder.

## 0. Code_Aster on this Mac (arm64)
`simvia/code_aster:stable` is for amd64 only. It operates with Docker Rosetta, but with one problem. The spack numpy in the image has `-march=zen2`. It stops with `Illegal instruction`, because Rosetta has no lzcnt, adx or sha.
- **Correction:** `Dockerfile.aster-rosetta` builds `smes/aster-rosetta`. It puts the generic manylinux numpy 1.26.4 wheel (same version, unzipped into `wheels/npfix`) before the spack numpy on PYTHONPATH. Code_Aster 17.4 then operates correctly.
- **Build:** `docker build --platform linux/amd64 -f Dockerfile.aster-rosetta -t smes/aster-rosetta .`
- **Run:** `./run.sh <dir>/<case>.export`. The folder is mounted at `/work`.
- **Meshing:** gmsh 4.x on the host, in the project venv (`uv pip install gmsh meshio`). The meshes are msh 2.2 with TETRA10 elements. `LIRE_MAILLAGE(FORMAT='GMSH')` reads them.

## 1. Phase A benchmark: Lamé thick cylinder (`bench/`)
- **Setup:** a = 0.1 m, b = 0.2 m, p = 100 MPa, E = 200 GPa, ν = 0.3, plane strain. The model is a quarter slab with symmetry planes and uz = 0 on the two faces: 12,096 TETRA10 elements, 20,289 nodes, `MECA_STATIQUE`.
- **Commands:** `python bench/mesh_bench.py`, then `./run.sh bench/bench.export`, then `python bench/check_bench.py`.

| quantity | FE | analytic | error |
|---|---|---|---|
| σθ at r = a | 166.70 MPa | 166.67 MPa | 0.018 % |
| u_r at r = a | 95.333 µm | 95.333 µm | 0.0002 % |
| σθ at r = b | 66.668 MPa | 66.667 MPa | 0.003 % |
| worst node, σθ / u_r | | | 0.37 % / 0.005 % |

**Result: pass. The criterion is less than 2 %** (`bench/bench_results.json`).

## 2. B2 model (`b2/`)

### Geometry
The dimensions come from `params.json` and `analysis.py`. The model is **a quarter of one coil** (y ≥ 0, z ≥ 0) and **a 10° half-sector of the bucking cylinder**. It uses these mirror planes:
- y = 0: the coil mid-plane. This is also the φ = 0 face of the cylinder.
- z = 0: the machine mid-plane.
- φ = 10°: the mirror plane between coils, with `FACE_IMPO DNOR=0`.

These mirrors are exact for 18-fold periodicity with up-down symmetry. For symmetric loads, they are equivalent to cyclic symmetry.

Parts:
- **Winding pack (PACK):** radial dimension 44.9 mm, axial dimension 89.8 mm, on minor radius a = 0.2828 m, with R = 0.8485 m.
- **Case (CASE):** 20 mm wall, 316LN.
- **Bearing nose (NOSE):** 316LN, bonded to the case. It fills the space between the curved inner leg of the case and the cylinder over ±25° of coil angle. This is the same arc as the 2D support. Its minimum thickness is 10 mm.
  - **Why it is necessary:** with the dimensions from `analysis.py`, the inner leg of the case touches the bucking cylinder at one point only (y = 0, z = 0). The 2D point support was a model of that point contact.
  - **Effect on the cylinder:** the nose changes the outer radius of the cylinder from 0.5233 m to 0.5133 m.
- **Bucking cylinder (BUCK):** 316LN, 40 mm wall, 0.59 m high. The model has the z ≥ 0 half.
- **Weak spring:** a grounded spring of 1e6 N/m in x at the outer-leg node. It prevents free rigid x-motion of the coil when the contact is open.
  - Its reaction is approximately 1 kN. The load on each quarter is approximately 120 kN.
  - The statistics do not include the nodes in 30 mm of the spring. `results.json` keeps the raw values as `*_raw`.

### Mesh and commands
- **Mesh:** h = 10 mm, and 5 mm near the contact faces. 59,618 TETRA10 elements and 93,145 nodes, approximately 280k DOF.
- **Refinement check:** h = 6/3 mm, with 253,075 TETRA10 elements and 372,202 nodes (`b2_fine.msh`).
- **Commands:** `python mesh_b2.py 0.010`, then `python lorentz.py`, then `python make_cases.py` (this makes `<case>.comm` and `.export` from `template.comm`), then `./run.sh b2/<case>.export`, then `python post.py`. The last step writes `results.json` and `plot_*.png`.

### Materials

| | E (GPa) | ν | integrated strain from 293 K to 20 K |
|---|---|---|---|
| 316LN (case, nose, cylinder) | 205 | 0.3 | −2.9e-3 |
| winding pack (`ELAS_ORTH`, cylindrical frame about the coil axis) | hoop 110; radial and axial 35; G = 12 | 0.3 (major) | hoop −3.0e-3; radial and axial −4.0e-3 |

- **Sources of the strain values:** the 316 value comes from NIST cryogenic material data: ΔL/L(293→20 K) ≈ −2.9e-3. The winding-pack values are assumed smeared values. In the tape direction, Hastelloy and Cu control the contraction, so it is near the steel value. In the transverse direction, the epoxy and insulation contract more (Ekin, *Experimental Techniques*, App. 6).
- **Application:** a secant α with `AFFE_VARC TEMP`, a reference of 293 K and a temperature of 20 K.
- **Orientation check:** a test with one α (`cool_bonded_orient`) showed that, with `ANGL_AXE=(90,0)`, local L is the coil axis, T is the coil radial direction and N is the hoop direction.

### Loads

| case | content |
|---|---|
| cool | uniform cool-down from 293 K to 20 K |
| lorentz | f = J × B in the pack. J = 250 A/mm², hoop direction. B comes from magpylib on all 18 coils: own coil 24×48 filaments, other coils 4×4. The grid of B samples is staggered (ψ, ρ, y), 91×25×25 points. Thus, no sample is on a filament. `FORMULE` interpolates B trilinearly at the Gauss points. |
| comb | the two loads together |

**Lorentz load check:** the net inward force on each coil is **0.488 MN**. `analysis.py` gives 0.478 MN. The peak |B| in the pack is 8.56 T. The finer self-field resolution shows more of the local peak than the 4×4 filaments (8.0 T).

### Contact
Frictionless contact between NOSE and BUCK uses `DEFI_CONTACT` with `FORMULATION='CONTINUE'` and `FROTTEMENT='SANS'`. `STAT_NON_LINE` solves it in 4 load increments.
- **The Lagrange method failed:** the pure-Lagrange (Newton) contact algorithm stopped because of zero LAGS_C pivots.
- **The penalty method operates:** with `ALGO_CONT='PENALISATION'` and `COEF_PENA_CONT=1e14` N/m³, all contact cases converged. The penetration is 2e-7 m or less.
- **Bonded comparison:** the same model with NOSE and BUCK tied by `LIAISON_MAIL`.
- **Pack/case interface:** bonded in all cases. This is a model of an epoxy-impregnated pack.

## 3. Results
Quarter model. The stresses are nodal values from `SIGM_NOEU` for each part. p99 is the 99th percentile over the nodes. The values are in MPa.

| case | max \|u\| (mm) | case vM p99 / max | nose vM p99 / max | cylinder vM p99 / max | pack vM p99 / max | pack hoop p99 | **pack σ_ρ (tape-normal) max tension** | pack σ_y max |
|---|---|---|---|---|---|---|---|---|
| cool, contact | 2.03 | 107 / 135 | 27 / 55 | 0 / 0 (gap opens) | 48 / 55 | 52 | **40** | 50 |
| cool, bonded | 3.42 | 107 / 134 | 28 / 62 | 11 / 19 | 48 / 56 | 52 | **40** | 50 |
| lorentz, contact | 0.46 | 176 / 199 | 162 / 238 | 117 / 146 | 33 / 41 | 22 | **21** | 7 |
| lorentz, bonded | 0.44 | 173 / 196 | 186 / **634** | 117 / 234 | 36 / 45 | 22 | **20** | 7 |
| lorentz, bonded, fine mesh | 0.44 | 171 / 196 | 151 / **868** | 113 / 295 | 36 / 45 | 21 | 17 | – |
| **comb, contact** | 3.80 | **181 / 224** | 156 / 227 | **113 / 141** | **71 / 82** | 72 | **39** | 47 |
| comb, bonded | 3.76 | 176 / 210 | 177 / 573 | 111 / 219 | 72 / 82 | 72 | 39 | 47 |

How to read the table:
- **Displacement:** in the cool-down cases, most of the displacement is rigid shrinkage. The Lorentz load alone causes 0.46 mm.
- **Case and nose together, comb with contact:** p99 179 MPa, max 227 MPa.
- **Contact against bonded (comb):**
  - The p99 values agree in 3 %: case 181 against 176, cylinder 113 against 111, pack 71 against 72.
  - The pack stresses and the displacement agree in 1 %.
  - The only large difference is the point maximum at the bonded edge. Section 4 gives the explanation.

The plots are `b2/plot_<case>.png`. Each plot shows pack σ_ρ against coil angle ψ, pack hoop stress against ψ, and structural von Mises against z.

## 4. Result for the 1 GPa hot spot
**The hot spot is not real. The boundary condition causes it.**

1. **With a real bearing and frictionless contact,** the highest structural von Mises stress is 224 MPa in the case and 227 MPa in the nose (comb case). The cylinder has 141 MPa. The case p99 is approximately 180 MPa. This is less than the 2D value (approximately 255 MPa). All these values are much less than the allowable stress of 316LN at 20 K (approximately 600 MPa).
2. **With a bonded bearing,** a peak occurs at the end corner of the nose (z = z_n, outer y edge). It increases when the mesh becomes finer: from 634 to 868 MPa when h changes from 10 to 6 mm. With the same refinement, the p99 stays the same or decreases (186 to 151 MPa). This shows a stress singularity at a re-entrant bonded edge. The 2D model had the same type of error at the edge of a fixed support.
3. **The real engineering requirement:** the inner leg needs a conforming bearing (nose, wedge or shim) with an interface that can slide. A sharp bonded edge or a point contact must not carry the load. The contact pressure stays moderate: the p99 von Mises of the cylinder is approximately 115 MPa.
4. **In the cool-down case with contact, the nose moves away from the cylinder.** No force pushes the coil inward, and the weak spring holds the outer leg. Thus, the cylinder shrinks away from the nose. The anchor sets the size of this gap, not the real structure. In the real magnet, the structure between the coils sets the coil positions. Thus, the real gap depends on that support. In each case, the bearing needs preload or shims for the warm-to-cold mismatch. When the magnet is energized, the Lorentz load closes the contact again.

## 5. The real risk: transverse tension in the winding pack
The **tape-normal stress σ_ρ of the pack is approximately 40 MPa in tension** in the cool-down and combined cases. It is more than 10 MPa at approximately 60 % of the pack nodes.
- **Cause:** the cool-down. The bonded pack contracts by −4e-3 transversely. The steel case contracts by −2.9e-3. Thus, the case holds the pack in triaxial tension (σ_y is also approximately 47 MPa).
- **Lorentz load alone:** it adds only approximately 20 MPa near the inner leg (ψ ≈ 173°).
- **Comparison with the limit:** 40 MPa is in the delamination range of REBCO (10–50 MPa). This is **a real risk.**
- **Design options:**
  - a non-bonded or partially insulated pack, for example dry-wound tape or a release layer;
  - an insulation or filler with lower contraction, to make the transverse strain near −3e-3;
  - pre-compression of the pack in the case.
- **The result depends on the assumed contraction of the pack.** With a transverse strain of −3.0e-3, the mismatch and most of this stress do not occur. A measurement of the pack contraction is necessary.

## 6. Limits
- The material properties are smeared assumptions, not measured values.
- The thermal model is linear-elastic with a secant α. The cool-down is uniform. The model has no thermal gradient and no plasticity.
- The model does not include the shear panels and the structure between the coils. With mirror symmetry, the net out-of-plane load is zero. But real fault cases are not symmetric, for example a quench of one coil.
- The nose is an assumed design feature. Its 10 mm minimum thickness changes the cylinder radius by 10 mm.
- The percentiles are over nodes. They are not weighted by volume. At interface nodes, the value is the mean in each part.
- The study did not extract the contact pressure, because the penalty method keeps no LAGS_C.
- The contact cases used only the h = 10 mm mesh. The fine mesh was used only for the check of the bonded singularity.
- The Lorentz field has approximately 0.2 T of filament ripple at grid scale.
