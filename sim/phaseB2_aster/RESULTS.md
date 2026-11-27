# Phase A + B2: Code_Aster validation and 3D coil-sector stress model

All files are in this folder. Nothing here was committed.

## 0. Running Code_Aster on this Mac (arm64)
`simvia/code_aster:stable` is amd64-only. It runs under Docker's Rosetta, with one problem: the image's spack numpy is built with `-march=zen2` and crashes with `Illegal instruction`, because Rosetta has no lzcnt, adx or sha.
- **Fix:** `Dockerfile.aster-rosetta` builds `smes/aster-rosetta`. It overlays the generic manylinux numpy 1.26.4 wheel (same version, unzipped into `wheels/npfix`) ahead of the spack numpy on PYTHONPATH. Code_Aster 17.4 then runs normally.
- **Build:** `docker build --platform linux/amd64 -f Dockerfile.aster-rosetta -t smes/aster-rosetta .`
- **Run:** `./run.sh <dir>/<case>.export`. The folder is mounted at `/work`.
- **Meshing:** gmsh 4.x on the host, installed into the project venv with `uv pip install gmsh meshio`. Meshes are written as msh 2.2 with TETRA10 elements and read with `LIRE_MAILLAGE(FORMAT='GMSH')`.

## 1. Phase A benchmark: Lamé thick cylinder (`bench/`)
- **Setup:** a = 0.1 m, b = 0.2 m, p = 100 MPa, E = 200 GPa, ν = 0.3, plane strain. The model is a quarter slab with symmetry planes and uz = 0 on both faces: 12,096 TETRA10 elements, 20,289 nodes, `MECA_STATIQUE`.
- **Commands:** `python bench/mesh_bench.py`, then `./run.sh bench/bench.export`, then `python bench/check_bench.py`.

| quantity | FE | analytic | error |
|---|---|---|---|
| σθ at r = a | 166.70 MPa | 166.67 MPa | 0.018 % |
| u_r at r = a | 95.333 µm | 95.333 µm | 0.0002 % |
| σθ at r = b | 66.668 MPa | 66.667 MPa | 0.003 % |
| worst node, σθ / u_r | | | 0.37 % / 0.005 % |

**Result: passes the <2 % criterion** (`bench/bench_results.json`).

## 2. B2 model (`b2/`)

### Geometry
Taken from `params.json` and the `analysis.py` definitions. The model is a **quarter of one coil** (y ≥ 0, z ≥ 0) plus a **10° half-sector of the bucking cylinder**. It uses mirror planes:
- y = 0: the coil mid-plane, which is also the cylinder's φ = 0 face.
- z = 0: the machine mid-plane.
- φ = 10°: the mirror plane between coils, set with `FACE_IMPO DNOR=0`.

These mirrors are exact for 18-fold periodicity plus up-down symmetry. They are equivalent to cyclic symmetry for symmetric loads.

Parts:
- **Winding pack (PACK):** pack radial size is 44.9 mm and axial size is 89.8 mm, on minor radius a = 0.2828 m, with R = 0.8485 m.
- **Case (CASE):** 20 mm wall, 316LN.
- **Bearing nose (NOSE):** 316LN, bonded to the case. It fills the space between the case's curved inner leg and the cylinder over ±25° of coil angle (the same arc as the 2D support), with a minimum thickness of 10 mm.
  - **Why it is needed:** with the dimensions from `analysis.py`, the case inner leg touches the bucking cylinder at a single point, at y = 0 and z = 0. The 2D point support was modelling that point contact.
  - **Effect on the cylinder:** the nose moves the cylinder's outer radius from 0.5233 m to 0.5133 m.
- **Bucking cylinder (BUCK):** 316LN, 40 mm wall, 0.59 m tall (z ≥ 0 half modelled).
- **Weak spring:** a 1e6 N/m grounded spring in x at the outer-leg node. It removes the coil's free rigid x-motion when the contact is open.
  - Its reaction is about 1 kN, against about 120 kN of load per quarter.
  - Nodes within 30 mm of the spring are excluded from the statistics. Raw values are kept in `results.json` as `*_raw`.

### Mesh and commands
- **Mesh:** h = 10 mm, with 5 mm near the contact faces. 59,618 TETRA10 elements and 93,145 nodes, about 280k DOF.
- **Refinement check:** h = 6/3 mm, with 253,075 TETRA10 elements and 372,202 nodes (`b2_fine.msh`).
- **Commands:** `python mesh_b2.py 0.010`, then `python lorentz.py`, then `python make_cases.py` (generates `<case>.comm` and `.export` from `template.comm`), then `./run.sh b2/<case>.export`, then `python post.py`. The last step writes `results.json` and `plot_*.png`.

### Materials

| | E (GPa) | ν | integrated strain from 293 K to 20 K |
|---|---|---|---|
| 316LN (case, nose, cylinder) | 205 | 0.3 | −2.9e-3 |
| winding pack (`ELAS_ORTH`, cylindrical frame about the coil axis) | hoop 110; radial and axial 35; G = 12 | 0.3 (major) | hoop −3.0e-3; radial and axial −4.0e-3 |

- **Sources for the strain values:** the 316 value is from NIST cryogenic material data, where ΔL/L(293→20 K) ≈ −2.9e-3. The winding-pack values are the brief's assumed smeared values: the Hastelloy and Cu dominated tape direction is close to the steel, and the epoxy/insulation transverse direction contracts more (Ekin, *Experimental Techniques*, App. 6).
- **How they are applied:** as a secant α with `AFFE_VARC TEMP`, a reference of 293 K and a temperature of 20 K.
- **Orientation check:** a one-α test (`cool_bonded_orient`) confirmed that, with `ANGL_AXE=(90,0)`, local L is the coil axis, T is the coil radial direction and N is the hoop direction.

### Loads

| case | content |
|---|---|
| cool | uniform cool-down from 293 K to 20 K |
| lorentz | f = J × B in the pack. J = 250 A/mm², hoop direction. B is from magpylib on the full 18-coil set: own coil 24×48 filaments, other coils 4×4. B is sampled on a staggered (ψ, ρ, y) grid of 91×25×25 points, so no sample lies on a filament, and trilinearly interpolated at the Gauss points by `FORMULE`. |
| comb | both together |

**Lorentz load check:** the net inward force per coil is **0.488 MN**, against 0.478 MN in `analysis.py`. The peak |B| in the pack is 8.56 T; the finer self-field resolution captures more of the local peak than the 4×4 filaments (8.0 T).

### Contact
Frictionless contact between NOSE and BUCK uses `DEFI_CONTACT` with `FORMULATION='CONTINUE'` and `FROTTEMENT='SANS'`, solved with `STAT_NON_LINE` in 4 load increments.
- **Lagrange version failed:** the pure-Lagrange (Newton) contact algorithm stopped on zero LAGS_C pivots.
- **Penalty version works:** with `ALGO_CONT='PENALISATION'` and `COEF_PENA_CONT=1e14` N/m³, every contact case converged. Penetration is ≤ 2e-7 m.
- **Bonded comparison:** the same model with NOSE and BUCK tied by `LIAISON_MAIL`.
- **Pack/case interface:** bonded in every case. This represents an epoxy-impregnated pack.

## 3. Results
Quarter model. Stresses are nodal values from `SIGM_NOEU` per part. p99 is the 99th percentile over nodes. Values are in MPa.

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
- **Displacement** in the cool-down cases is mostly rigid shrinkage. The displacement from the Lorentz load alone is 0.46 mm.
- **Case + nose combined, comb with contact:** p99 179 MPa, max 227 MPa.
- **Contact versus bonded (comb):**
  - The p99 values agree within 3 %: case 181 vs 176, cylinder 113 vs 111, pack 71 vs 72.
  - Pack stresses and displacement agree within 1 %.
  - The only large difference is the point maximum at the bonded edge, discussed in the verdict below.

Plots are `b2/plot_<case>.png`. Each shows pack σ_ρ against coil angle ψ, pack hoop stress against ψ, and structural von Mises against z.

## 4. Verdict on the ~1 GPa hotspot
**The hotspot is not real. It is an artefact of the boundary condition.**

1. **With a real bearing and frictionless contact,** the highest structural von Mises anywhere is 224 MPa in the case and 227 MPa in the nose (comb case). The cylinder reaches 141 MPa. The case p99 is about 180 MPa, below the 2D value of about 255 MPa. All of these are well under the roughly 600 MPa allowable for 316LN at 20 K.
2. **With the bearing bonded instead,** a peak appears at the nose's end corner (z = z_n, outer y edge). It grows with mesh refinement, from 634 to 868 MPa as h goes from 10 to 6 mm. Over the same refinement the p99 is stable or falls (186 to 151 MPa). That is the signature of a stress singularity at a re-entrant, bonded edge. It is the same kind of artefact as the 2D model's edge of a fixed support.
3. **The real engineering requirement:** the inner leg needs a conforming bearing (nose, wedge or shim) with a sliding interface. A sharp bonded edge or a point contact must not carry the load. Contact pressure stays modest: the cylinder's p99 von Mises is about 115 MPa.
4. **In the cool-down-only contact case, the nose separates from the cylinder.** Nothing pushes the coil inward, and the weak spring holds the outer leg, so the cylinder shrinks away from it. The size of this gap is set by the anchor, not by the real structure. In the real magnet, the inter-coil structure positions the coils, so the real gap depends on that support. Either way, the bearing needs preload or shims for the warm-to-cold mismatch, and the Lorentz load closes the contact again when the magnet is energized.

## 5. The real risk: transverse tension in the winding pack
The pack's **tape-normal stress σ_ρ reaches about 40 MPa in tension** in the cool-down and combined cases, and is above 10 MPa at about 60 % of pack nodes.
- **Cause:** the cool-down itself. The bonded pack contracts by −4e-3 transversely, while the steel case contracts by −2.9e-3. The case therefore holds the pack in triaxial tension (σ_y is also about 47 MPa).
- **Lorentz load alone:** it adds only about 20 MPa near the inner leg (ψ ≈ 173°).
- **Comparison with the limit:** 40 MPa sits inside REBCO's 10–50 MPa delamination band. That is **a real risk.**
- **Design options:**
  - a non-bonded or partially insulated pack, such as dry-wound tape or a release layer;
  - a lower-CTE insulation or filler, to bring the transverse strain close to −3e-3;
  - pre-compression of the pack inside the case.
- **The result depends on the assumed pack CTE.** With a transverse strain of −3.0e-3 the mismatch, and most of this stress, would disappear.

## 6. Limitations
- The material properties are smeared assumptions, not measured values.
- The thermal model is linear-elastic with a secant α, and the cool-down is uniform. There is no thermal gradient and no plasticity.
- Shear panels and inter-coil structure are omitted. With mirror symmetry the net out-of-plane load is zero, but real fault cases, such as one coil quenched, are asymmetric.
- The nose is an assumed design feature, and its 10 mm minimum thickness moves the cylinder radius by 10 mm.
- Percentiles are over nodes, not volume-weighted. At interface nodes the value is averaged within each part.
- Contact pressure was not extracted, because the penalty method stores no LAGS_C.
- Only the h = 10 mm mesh was used for the contact cases. The fine mesh was used only for the bonded singularity check.
- The Lorentz field has about 0.2 T of filament ripple at grid scale.
