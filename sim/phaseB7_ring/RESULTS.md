# Phase B7: the forged-ring case (Code_Aster 17.4)

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

**Purpose.** The L11 lever study gave a weld-free ring_rt SMES of 35.9 t. That result used the welded-case stress fit and three L01 assumptions about the ring architecture:
- Kf 1.5 on the fitted p99 stress (machined fillet).
- 10 % of the cyclic force of the case goes into the bolted cover seam.
- No check of the wedged legs.

This run is a model of the ring architecture at the L11 ring_rt optimum. It tests those assumptions. The blind predictions are in `design.json` (`fit_prediction`). They were written before the run.

**Stop criterion (set before the run).** If the local base-metal SF from FE is less than 1 in the body, or if the bolts fail with the FE seam load, the 35.9 t result is not supported. Then ring_rt must be optimised again with the FE values (`integrated/levers/L11_combined_orbital/fe_update.py`).

## Model
**Geometry.** L11 ring_rt optimum, with n rounded to 18:
- R 1.454 m, a 0.367 m (k = 3.97)
- Pack 64.6 × 256.0 mm, 4806 turns at 8.88 kA
- Case 39.2 mm, a/t 9.34, pr/pa 0.25

**Architecture.**
- **Channel.** A U-channel (web and two walls), machined from one ring, with 10 mm fillets at the web corners.
- **Cover.** A separate cover across the open face, in three strips, with 5 mm overhang. It touches the wall tops (the seam) and the pack.
- **Bolts.** 19 bolts per half-coil on each seam line (M23.5 at 5 d pitch, the L01 rule). Each bolt is a steel plug bonded through the cover and into the wall. The two halves are tied across the seam plane.
- **Inner leg.** A forged nose, wedged on a sector of the bucking cylinder (frictionless contact).

**Pack.** The two radial pack layers are bonded. In B3–B6 they had contact. A free outer layer moved between the web and the cover, and the run did not converge.

**Mesh and load.**
- Mesh: TETRA10, h 24 mm. Finer at contacts (12 mm), at the fillets (4 mm) and at the plugs (approximately 9 mm). 179k nodes.
- Model extent: the z ≥ 0 half, the full axial (y) height, and a ±5° sector of the bucking cylinder.
- Contact: four frictionless zones. All contact is frictionless and elastic. Thus, the model solves only two states: I0 and 0.5 I0 (orbital_dc s_min 0.5, thus force × 0.25).
- Field: B_max 9.08 T (the model predicted 9.07 T).

**Run.** RESI 1e-5, 34 Newton iterations, 1.75 h. It needed six attempts. The Log section gives the model changes.

For current reproduction commands, use [README.md](README.md): select a separate writable run for preparation and solvers, and a new analysis output directory for each postprocessor. The retained solver evidence is analysis-only.

## 1. Is the welded-case stress fit correct for the ring? **Yes, in the body.**

| Region (von Mises at I0) | p99 MPa | max MPa |
|---|---|---|
| Channel and cover, without the bolt zones and the nose end | **132.8** | 297 |
| Fit, no margin / with ×1.15 margin (blind) | 137.9 / 158.6 | |
| Channel, cover and plugs, all | 208 | 713 |
| Nose / bucking cylinder | 169 / 105 | 223 / 124 |
| Pack layers | 43–48 | 90–134 |

The body stress is 0.96 × the fit with no margin. The p99 of 208 MPa for all parts comes from the bolt plugs. In this model, they are shear pins (section 3). The maximum displacement is 6.1 mm.

## 2. Notch factor: the fillet is not the weakest point
The local Goodman SF uses the L01 rule: the RT ANL design curve (112.7 MPa amplitude at 5e7 cycles), UTS 715 MPa, cycle I0 ↔ 0.5 I0, and no notch factor. The FE stress is already local.

| Zone | SF min | SF 1st pct |
|---|---|---|
| Fillets (10 mm) | 1.74 | 1.96 |
| Walls / web / cover body | **1.34** | 1.80 |
| Seam lines, gross section (> 1.5 d from holes) | 1.40 | 1.79 |
| Bolt holes (plug bearing) | **0.37** | 0.79 |
| Nose | 1.39 | 1.77 |
| Bucking cylinder | 1.99 | 2.62 |
| **L01 design basis** (fit × 1.15, Kf 1.5) | **1.00** | |

The weakest point of the body is at mid-height on the inner wall, where the nose supports it. It is not the fillet. With the fit with no margin, the effective Kf in the body is **1.29** (`calib.json`). The L01 basis used 1.15 × 1.5 = 1.73. Thus, the L01 rating of the body was conservative.

## 3. The cover seam is the real problem
**Axial load into the bolts.** The FE result agrees with the L01 assumption:
- The worst bolt axial range is 19.6 kN. The mean is 7.9 kN. L01 assumed 19.0 kN. Thus, the load into the seam is **10.3 %**. The assumption was 10 %.
- Bolt SF is 1.40 (model 1.66). This passes.

**Longitudinal shear. L01 did not include it.** The cover is the flange of a box beam. Thus, the seam must carry a shear flow.
- The peak shear flow is **q = 866 kN/m = 0.160 · σ_fit · t**.
- For each bolt at 5 d pitch, this is 102 kN at I0, with a range of 72 kN in each cycle. The total is 1.2 MN per half-coil.
- Friction at μ 0.2 with 0.7 Rp02 preload holds 49 kN. Thus, the L01 seam slips in each cycle.
- In this frictionless run, the cover slides 40 µm in each cycle on the wall tops. At 5e7 cycles, this is the usual fretting-fatigue regime.

**If the bolts carry the shear in bearing** (as in this model), the local SF at the holes is 0.37 min and 0.79 at the 1st percentile. This fails. The plugs here are bonded with no clearance. Thus, this result is optimistic for real fitted bolts.

**If the seam is slip-critical** (μ·(1 − 15 % cold preload loss)·Fp ≥ 1.25 V):
- At μ 0.3, the bolt rows need approximately 2.5 times the L01 bolt density.
- With KJ 1.43 on the gross section, the seam SF is **0.98**. The seam then sets the design, at an effective Kf of **1.77** on the fit with no margin.
- KJ = 1.43 is ASSUMED. It is the EN 1993-1-9 ratio of plain rolled plate (detail 160) to a preloaded slip-resistant joint (detail 112). The study applies it to forged 316LN.

## 4. Wedged leg: fretting risk, not calculated (the full-coil friction run was stopped, section 5)
- **Slip.** The nose slides on the bucking cylinder by a maximum of 81 µm in each cycle (67 µm p95). The local opening at I0 is up to 54 µm. These are frictionless upper limits.
- **Fatigue.** The nose has a compressive mean stress. Its local SF is 1.39 before a fretting decrease.
- **Not tested here.** For steels at long life, fretting usually decreases fatigue strength by a factor of approximately 2. If this applies to the nose, the nose becomes critical. A friction run (μ 0.2–0.3, some load cycles) can give the real slip. A fretting test is also necessary.

## 5. Friction run: the slip-critical seam holds at μ 0.3 with less margin than the rule says, and slips at μ 0.2
**The run.** A global-local strip of the `fe_update` slip-critical joint, at the B7 geometry:
- 2 bolt rows across a 117.7 mm flange/lip, pitch 115.8 mm (4.92 d), 3 pitches. The study examines the centre pitch.
- M23.5 Inconel 718 at 0.7 Rp02, minus 15 % cold loss: 208.9 kN per bolt. Clearance holes (no bearing).
- Loads from B7 at the worst bolt: shear flow 866 / 255 kN/m and prying 219 / 53 kN/m at I0 / 0.5 I0.
- Periodic in x. Friction is active from the first preload increment.
- Load sequence: preload, then load to I0, then 3 cycles I0 → 0.5 I0 → I0.
- The blind prediction and the stop rule are in `design.json` (`seam_submodel_prediction`). They were written before the strip was built.

**Solver: not Code_Aster.** All Code_Aster friction attempts failed (Log). The bodies still come from Code_Aster:
- `ss_mat.comm` exports K (114,480 DOF, bottom fixed, periodic ties) and the three load vectors.
- `ss_dual.py` condenses K exactly onto the 3,213 seam slave nodes: H = B K⁻¹ Bᵀ. B comes from isoparametric TRIA6 interpolation.
- Then it solves Signorini and incremental Coulomb for each load step with an Alart–Curnier semismooth Newton method (dense exact Jacobian, line search).
- Each step converged to a maximum nodal residual of less than 1 N (maximum 77 iterations).

**Validation at μ 0.** The same model, solved frictionless in Code_Aster and in `ss_dual.py`, gives:
- total contact force 1,252,962 against 1,253,369 N;
- 2,524 closed nodes in common (70 only in Code_Aster, 226 only in the dual solve);
- nodal force correlation 0.965;
- penetration approximately 1e-16 m (exact Signorini; Code_Aster uses a penalty).

**Results** (`results_ss_dual_mu03.json`, `results_ss_dual_mu02.json`; centre pitch, area-weighted, only where in contact at the two states):

| | Predicted (μ 0.3) | **μ 0.3** | μ 0.2 (same 2-row joint) |
|---|---|---|---|
| Gross slip? | no | **no**: the seam carries 296 kN against μΣP = 353 kN (utilisation 0.84) | **yes**: friction limit 235 kN; 0 nodes stick at I0 |
| Slip range in each cycle, p95 / max triangle / max node, µm | < 5 / < 15 | **0.65 / 1.53 / 2.28** | 6.7 / 7.8 / 9.4 (set by the springs, see below) |
| Area with range > 10 µm (stop at 5 %) | < 5 % | **0 %** | 0 % (no meaning; see below) |
| Stick area at I0 | > 70 % | **8.6 %** ✗ | 0 % |
| Ratchet, cycle 2 → 3 at I0, p95 / max node | | 0.04 / 0.16 µm | 5.4 µm in each cycle, uniform |
| First load 0 → I0 (one-time bedding), p95 / max node | | 11.5 / 19.6 µm (9.6 % of area > 10 µm) | 20.5 mm |
| Contact area preload → I0; mean pressure at I0 | | 86 % → 72 %; 43 MPa | same |
| Max fretting product τ·δ (cycle 3) | | 6.9 MPa·µm | 122 MPa·µm |

**Meaning of the results.**
- **Stop criterion (μ 0.3): not triggered.** The cyclic slip range is less than 1 µm over 95 % of the faying area, and 2.3 µm at the worst node. The amplitude is half of that.
- **Not stuck, but also not sliding.** The stick-area prediction is wrong. At I0, 91 % of the faying area is at the Coulomb limit, but the cyclic slip is very small. Most of the interface slips one time at the first load (one-time bedding, up to approximately 20 µm). Then it cycles elastically in a shaken-down slip field. The ranges of cycles 1, 2 and 3 are the same (2.30 → 2.28 → 2.28 µm max). The ratchet is 0.04 µm p95.
- **The margin of the rule is smaller than it looks.** Prying lifts 14 % of the contact area and decreases the clamp force by 6 %: 1,253 → 1,175 kN at I0. The slip-critical rule (capacity / V = 1.25) does not include prying. The real FE margin is 0.3 × 1,175 / 296 = **1.19**. To prevent gross slip, the friction coefficient must be **μ ≥ 0.252**.
- **μ 0.2 on the μ 0.3 design: gross slip.** The hand rule gives the same result (0.2 × 1,175 = 235 kN < 296 kN). Thus, the FE confirms the arithmetic of the rule. It does not find a new effect.
  - The submodel has clearance holes and no bolt bearing. When friction is at its limit, only the three weak stabilising springs resist. Thus, the springs set the 20 mm first-load slide and the μ 0.2 cycle ranges. These values are not physical.
  - A real joint slides through its hole clearance (approximately 1–2 mm) and then goes into bearing. Section 3 shows that the holes then fail (SF 0.37 min, 0.79 1st pct).
- **Fretting.** At μ 0.3, the slip amplitude is 1.2 µm or less. In published data, fretting-fatigue damage in steels usually starts at some µm to tens of µm of amplitude. This range was not checked for 316LN at 20 K. Thus, this joint is below the fretting regime if it always keeps its clamp force. τ·δ is for reference only. This study sets no limit for it.

**Effect on the design basis.** The 42.6 t basis (2 rows at μ 0.3) is correct only if the faying surface is **certified at μ ≥ 0.3, cold**. This includes the 0.25 minimum and some margin.
- An as-machined 316LN surface (μ approximately 0.2) does not meet that. The seam needs a specified surface treatment (grit-blasted or coated, slip class A/B in EN 1090). The transfer of these classes to 316LN at 20 K is ASSUMED. A slip-factor test at temperature is necessary.
- If only μ 0.2 can be certified, the `fe_update` μ 0.2 variant applies (more bolt rows, 42.9 t). This adds 0.3 t.
- **Add to the test list:** the slip factor of the selected 316LN faying surface at 20 K, and its stability during 5e7 cycles of less than 1 µm.

**Idealisations.**
- The seam shear is a body force in the cover. The prying is a cantilever pressure. There is no other strain mismatch along the seam.
- The strip has one temperature. Fp includes the cold loss.
- There is no bolt bearing. The preload is nominal (no scatter).
- The strip is 3 pitches with periodic ends.
- Each load step is one increment of incremental Coulomb. Thus, the model does not resolve the path in a step. With 4 steps per ramp and converged ranges, this is probably not important.

**Not resolved: the wedged leg.**
- The full-coil Code_Aster friction run (`f_mu03`) was stopped. After four setups that diverged, the fifth setup completed approximately 6 % of its first stage at approximately 1.8 h per increment. Thus, the first stage alone would need more than one day.
- Thus, the nose / bucking-cylinder slip with friction is **not known**. The frictionless upper limit of 81 µm and the fretting risk of section 4 stay open.
- The same condensed dual method was then tried on the nose contact zone (`leg_mat`, 5,691 unit solves). **It has no result.**
  - The first run stopped because the MUMPS relative residual was 1.0108e-6. The limit is 1e-6. The limit was not increased.
  - The second run used forced iterative refinement. It stopped between columns 200 and 400 with a residual of 1.03192e-6. The rate was 27 s for each solve. Thus, a full run needs approximately 42 h.
  - The next step is a solve that calculates its own residual and refines it below the limit, with a saved restart point.

For current seam-model execution and content-identified cache locations, see [README.md](README.md). Run preparation and any explicitly authorized solve in a separate writable run; use distinct fresh destinations for each analysis. Historical timing: the H matrix takes approximately 9 min (SuperLU); the μ 0.3 and μ 0.2 solves take approximately 20 min each.

## Stop criterion: **partly triggered**
- **Body: passes.** SF 1.34 against the assumed 1.00.
- **Bolts in tension: pass.** SF 1.40.
- **Seam friction (section 5): the slip-critical replacement holds at μ 0.3** (cyclic slip 2.3 µm or less, no gross slip, utilisation 0.84). It needs a certified cold slip factor of 0.3 or more (the minimum is 0.252). At μ 0.2, the 2-row joint has gross slip.
- **Seam: fails in the L01 layout.** At 5 d pitch with μ 0.2, it slips in each cycle. In bearing, the holes fail (SF 0.37). Thus, the 35.9 t result is not supported in this form. ring_rt was optimised again with:
  - a slip-critical seam
  - Kf_eff 1.77 (seam)
  - the FE shear flow

  Result: **42.6 t** (before: 35.9 t). The supercapacitor bank has 1.23 times this mass. With fitted bolts in bearing, the SMES mass is 47.1 t and the ratio is 1.11. In the adverse corner (fitted bolts, margin 1.30, production Ic), the mass is 51.3 t and the ratio is 1.02. The stop criterion needs more than 1 with central values and in half of the draws. The adverse corner fails the second condition. `integrated/levers/L11_combined_orbital/RESULTS.md` (FE update section) gives the details.

## Model limits
- **Pack layers bonded.** This makes the pack a little stiffer than in the B-series anchors. The case stress can change by some per cent.
- **No preload.** The bolts are bonded plugs with no preload, and the contact is frictionless. Thus, all the seam shear goes through the plugs. This is correct for the bearing case and an upper limit for slip.
- **Two states only.** Two load states, RESI 1e-5. The model applies cool-down to 20 K (as in B3–B6). But the plugs are 316LN in the model. Thus, there is no differential contraction between real Inconel 718 bolts and the case. The slip-critical rule includes this with a 15 % cold preload loss.
- **Mesh.** h 24 mm gives approximately 2 elements through the 39 mm wall in the body. B6 used 14 mm. Thus, the body p99 is probably some per cent too low. The hole edges are almost singular (re-entrant plug corners). Thus, the minimum SF at the holes depends on the mesh. Use the 1st-percentile column there.
- **Lip.** The model does not include the seam lip. The 23.5 mm bolts are in the 39 mm wall top, with 8 mm of ligament. The L01 mass rule includes a 2.5 d lip that carries them. Thus, the hole stresses here are pessimistic.

## Log
- Attempts 1–5 failed. The failures and the corrections:
  - Seam pairing holes at the plugs: the plug disks were added to the master surface.
  - Rigid y drift: DY = 0 at two points.
  - Seam-edge pairing: 5 mm cover overhang.
  - Pack movement: pack layers bonded.
  - Tie and symmetry on the same DOF: those nodes were removed from the tie.
- `smoke_test.mess` stays in the folder. The log of the failed first attempt is in the git history.
- The duplicate-element alarms in `mu0.mess` come from the plug disks, which are in two physical groups, and from the spring points. They cause no problem.
- **Friction run (section 5): the failures, in sequence.**
  - **Full coil.** The Code_Aster friction run (`f_smoke`, `f_mu03`, `f_leg`) diverged in four setups. The fifth setup was stopped because it was too slow (more than one day for stage 1).
  - **Strip in Code_Aster.** On the seam strip, CONTINUE friction failed with penalty 1e13–1e14, CONTACT_INIT OUI or INTERPENETRE, and μ 0.2 / 0.3 / 10 (stick). It diverged or became singular at the friction stage (`ss_mu03*`, `ss_mu02`, `ss_stick`).
    - DISCRETE frictionless preload stopped at residual 4e-3.
    - STANDARD failed in preload.
    - The first DISCRETE attempt was singular because the two stabilising springs were collinear. Thus, a free rigid rotation stayed. A third spring point, not collinear, corrected this.
  - **Manual primal active set** (`ss_as*`): it oscillated and did not converge (`out_ss_as_v1_unconverged.npz`). The study stopped this method.
  - **Linearised check** (`ss_lin*`): contact preload, then the closed set bonded, then the shear and pry cases. Coulomb was violated over 42 % of the faying area at I0. Thus, a real friction solve was necessary.
    - Its first version had free strip ends. This gave a shear transfer that is not physical: 7 kN at the ends against 36 kN at the centre. The centre pitch carried 140 kN against q·P = 100 kN. Periodic ties corrected this (`ss_lin_freeends.*` stays).
    - Its post-processor also had an incorrect sign on the pressure reference. This is corrected.
  - **Dual solve, first version.** It used straight-sided barycentric interpolation on the curved TRIA6 seam elements. The error was up to 0.38 mm. Isoparametric Newton inversion replaced it (node positions correct to 2e-16 m).
- **Earlier error, disclosed.** In the full-coil friction setup, the friction penalty (COEF_PENA_FROT) was decreased from 1e14 to 1e12 Pa/m to remove a singularity. The claim at that time was that this added only approximately 0.1 µm of stick compliance. That claim was wrong: τ/k at 30 MPa is approximately 30 µm, three times the 10 µm stop limit. The error was found and reported at that time, and the value 1e14 was put back. This is one of the reasons why the study stopped the penalty method in Code_Aster and used an exact (no penalty) interface solve.
