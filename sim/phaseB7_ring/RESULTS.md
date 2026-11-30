# Phase B7: the forged-ring case itself (Code_Aster 17.4)

**Purpose.** L11's headline (weld-free ring_rt SMES, 35.9 t, 1.46× lighter than the life-sized supercap) rested on the welded-case stress fit plus three L01 assumptions about the ring architecture:
- Kf 1.5 on the fitted p99 stress (machined fillet).
- 10 % of the case cyclic force leaking into the bolted cover seam.
- No check of the wedged legs.

This run models the ring architecture at the L11 ring_rt optimum and tests those assumptions. Blind predictions are in `design.json` (`fit_prediction`), written before the run.

**Kill criterion (fixed before the run).** If the FE local base-metal SF < 1 in the body, or the bolts fail with the FE seam load, the 35.9 t result loses support and ring_rt is re-optimised with the measured values (`integrated/levers/L11_combined_orbital/fe_update.py`).

## Model
**Geometry.** L11 ring_rt optimum with n rounded to 18:
- R 1.454 m, a 0.367 m (k = 3.97)
- Pack 64.6 × 256.0 mm, 4806 turns at 8.88 kA
- Case 39.2 mm, a/t 9.34, pr/pa 0.25

**Architecture.**
- **Channel.** U-channel (web + two walls) machined from one ring, with 10 mm fillets at the web corners.
- **Cover.** A separate cover across the open face, in three strips, overhanging 5 mm. It contacts the wall tops (the seam) and the pack.
- **Bolts.** 19 bolts per half-coil on each seam line (M23.5 at 5 d pitch, the L01 rule). Each is a steel plug bonded through the cover and into the wall, with the two halves tied across the seam plane.
- **Inner leg.** A forged nose wedged on a bucking-cylinder sector (frictionless contact).

**Pack.** The two radial pack layers are bonded, not in contact as in B3–B6. A free outer layer chattered between the web and the cover, which made the run fail to converge.

**Mesh and load.**
- Mesh: TETRA10, h 24 mm, refined to 12 mm at contacts, 4 mm at the fillets and about 9 mm at the plugs. 179k nodes.
- Model extent: the z ≥ 0 half, the full axial (y) height, and a ±5° bucking-cylinder sector.
- Contact: four frictionless zones. All contact is frictionless and elastic, so only two states are solved: I0 and 0.5 I0 (orbital_dc s_min 0.5, so force × 0.25).
- Field: B_max 9.08 T (the model predicted 9.07 T).

**Run.** RESI 1e-5, 34 Newton iterations, 1.75 h wall. It took six attempts; the model changes they forced are listed in the Log section.

Reproduce: `python mesh_b7.py 0.024 b7.msh; python lorentz3.py; python make_cases.py; ./run.sh /work/mu0.export; python post7.py mu0; python seam_nominal.py; python calib.py`

## 1. Does the welded-case stress fit hold for the ring? **Yes, in the body.**

| Region (von Mises at I0) | p99 MPa | max MPa |
|---|---|---|
| Channel + cover, excluding the bolt zones and nose end | **132.8** | 297 |
| Fit, bare / with ×1.15 margin (blind) | 137.9 / 158.6 | |
| Channel + cover + plugs, all | 208 | 713 |
| Nose / bucking cylinder | 169 / 105 | 223 / 124 |
| Pack layers | 43–48 | 90–134 |

The body comes in at 0.96 × the bare fit. The 208 MPa all-in p99 comes from the bolt plugs, which in this model act as shear pins (section 3). Max displacement is 6.1 mm.

## 2. Notch factor: the fillet is not where it fails
The local Goodman SF uses the L01 rule: the RT ANL design curve (112.7 MPa amplitude at 5e7 cycles), UTS 715 MPa, cycle I0 ↔ 0.5 I0, and no notch factor, because the FE stress is already local.

| Zone | SF min | SF 1st pct |
|---|---|---|
| Fillets (10 mm) | 1.74 | 1.96 |
| Walls / web / cover body | **1.34** | 1.80 |
| Seam lines, gross section (> 1.5 d from holes) | 1.40 | 1.79 |
| Bolt holes (plug bearing) | **0.37** | 0.79 |
| Nose | 1.39 | 1.77 |
| Bucking cylinder | 1.99 | 2.62 |
| **L01 design basis** (fit × 1.15, Kf 1.5) | **1.00** | |

The body's worst point is mid-height on the inner wall, backed by the nose. It is not the fillet. On the bare fit, the effective Kf is **1.29** in the body (`calib.json`). The L01 basis applied 1.15 × 1.5 = 1.73, so the body was conservatively rated.

## 3. The cover seam is the real problem
**Axial load into the bolts.** The FE confirms the L01 assumption:
- Bolt axial range is 19.6 kN at worst, 7.9 kN mean. L01 assumed 19.0 kN, so the implied leak is **10.3 %** against the assumed 10 %.
- Bolt SF is 1.40 (model 1.66). This passes.

**Longitudinal shear, which L01 did not model.** The cover acts as the flange of a box beam, so the seam must carry shear flow.
- The peak shear flow is **q = 866 kN/m = 0.160 · σ_fit · t**.
- Per bolt at 5 d pitch, that is 102 kN at I0, with a 72 kN range per cycle. In total, 1.2 MN per half-coil.
- Friction at μ 0.2 under 0.7 Rp02 preload holds 49 kN. The L01 seam would therefore slip every cycle.
- In this frictionless run the cover slides 40 µm per cycle against the wall tops. At 5e7 cycles that is the classic fretting-fatigue regime.

**If the bolts carry the shear in bearing** (what this model does), local SF at the holes is 0.37 min and 0.79 at the 1st percentile. That fails. The plugs here are bonded with no clearance, which makes this optimistic for real fitted bolts.

**If the seam is made slip-critical** (μ·(1 − 15 % cold preload loss)·Fp ≥ 1.25 V):
- At μ 0.3 the bolt rows need about 2.5× the L01 bolt density.
- With KJ 1.43 on the gross section, the seam SF is **0.98**. The seam then governs, at an effective Kf of **1.77** on the bare fit.
- KJ = 1.43 is ASSUMED: it is the EN 1993-1-9 ratio of plain rolled plate (detail 160) to a preloaded slip-resistant joint (detail 112), transferred to forged 316LN.

## 4. Wedged leg: fretting risk, unquantified (still: the full-coil friction run was stopped, section 5)
- **Slip.** The nose slides on the bucking cylinder by 81 µm per cycle at most (67 µm p95), with up to 54 µm of local opening at I0. These are frictionless upper bounds.
- **Fatigue.** The nose is in compressive mean stress, with local SF 1.39 before any fretting knockdown.
- **Not tested here.** Fretting-fatigue knockdowns of about 2 at long life are typical for steels. Applied to the nose, that would make it critical. This needs a friction run (μ 0.2–0.3, several load cycles) to get the real slip, and a fretting test.

## 5. Friction run: the slip-critical seam holds at μ 0.3, with less margin than the rule says, and fails at μ 0.2
**What was run.** A global-local strip of the actual `fe_update` slip-critical joint at the B7 geometry:
- 2 bolt rows across a 117.7 mm flange/lip, pitch 115.8 mm (4.92 d), 3 pitches, centre pitch evaluated.
- M23.5 Inconel 718 at 0.7 Rp02 less 15 % cold loss, 208.9 kN per bolt, clearance holes (no bearing).
- Loads from B7 at the worst bolt: shear flow 866 / 255 kN/m and prying 219 / 53 kN/m at I0 / 0.5 I0.
- Periodic in x. Friction is active from the first preload increment.
- Load path: preload, then load to I0, then 3 cycles I0 → 0.5 I0 → I0.
- The blind prediction and kill rule are in `design.json` (`seam_submodel_prediction`), written before the strip was built.

**How it was solved: not in Code_Aster.** The Code_Aster friction attempts all failed (Log). The bodies still come from Code_Aster:
- `ss_mat.comm` exports K (114,480 DOF, bottom fixed, periodic ties) and the three load vectors.
- `ss_dual.py` condenses K exactly onto the 3,213 seam slave nodes: H = B K⁻¹ Bᵀ, with B built from isoparametric TRIA6 interpolation.
- It then solves Signorini + incremental Coulomb per load step with an Alart–Curnier semismooth Newton method (dense exact Jacobian, line search).
- Every step converged to a max nodal residual < 1 N (max 77 iterations).

**Validation at μ 0.** The same model solved frictionless in Code_Aster and in `ss_dual.py` gives:
- total contact force 1,252,962 vs 1,253,369 N;
- 2,524 closed nodes in common (70 Code_Aster-only, 226 dual-only);
- nodal force correlation 0.965;
- penetration ~1e-16 m (exact Signorini; Code_Aster is penalised).

**Results** (`results_ss_dual_mu03.json`, `results_ss_dual_mu02.json`; centre pitch, area-weighted, counted only where in contact at both states):

| | Predicted (μ 0.3) | **μ 0.3** | μ 0.2 (same 2-row joint) |
|---|---|---|---|
| Gross slip? | no | **no**: seam carries 296 kN against μΣP = 353 kN (utilisation 0.84) | **yes**: friction caps at 235 kN; 0 nodes stick at I0 |
| Slip range per cycle, p95 / max triangle / max node, µm | < 5 / < 15 | **0.65 / 1.53 / 2.28** | 6.7 / 7.8 / 9.4 (spring-governed, see below) |
| Area with range > 10 µm (kill at 5 %) | < 5 % | **0 %** | 0 % (meaningless; see below) |
| Stick area at I0 | > 70 % | **8.6 %** ✗ | 0 % |
| Ratchet, cycle 2 → 3 at I0, p95 / max node | | 0.04 / 0.16 µm | 5.4 µm per cycle, uniform |
| First load 0 → I0 (one-time bedding), p95 / max node | | 11.5 / 19.6 µm (9.6 % of area > 10 µm) | 20.5 mm |
| Contact area preload → I0; mean pressure at I0 | | 86 % → 72 %; 43 MPa | same |
| Max fretting product τ·δ (cycle 3) | | 6.9 MPa·µm | 122 MPa·µm |

**Reading it.**
- **Kill criterion (μ 0.3): not triggered.** The cyclic slip range is sub-micron over 95 % of the faying area and 2.3 µm at the worst node. The amplitude is half of that.
- **Not stuck, but not sliding either.** The stick-area prediction is falsified. At I0, 91 % of the faying area is at the Coulomb limit, yet the cyclic slip is tiny. Most of the interface slips once on first load (one-time bedding, up to ~20 µm) and then cycles elastically inside a shaken-down slip field. The cycle-1, 2 and 3 ranges are the same (2.30 → 2.28 → 2.28 µm max) and the ratchet is 0.04 µm p95.
- **The rule's margin is smaller than it looks.** Prying lifts 14 % of the contact area and takes 6 % off the clamp: 1,253 → 1,175 kN at I0. The slip-critical rule (capacity / V = 1.25) does not count prying. The FE's real margin is 0.3 × 1,175 / 296 = **1.19**. The friction coefficient needed to avoid gross slip is **μ ≥ 0.252**.
- **μ 0.2 on the μ 0.3 design: gross slip.** This is exactly what the hand rule predicts (0.2 × 1,175 = 235 kN < 296 kN), so the FE confirms the rule's arithmetic rather than finding something new.
  - The submodel has clearance holes and no bolt bearing. Once friction saturates, only the three weak stabilising springs resist, so the 20 mm first-load slide and the μ 0.2 cycle ranges are set by the springs and are not physical.
  - A real joint would slide through its hole clearance (~1–2 mm) and go into bearing. That is the case section 3 showed fails at the holes (SF 0.37 min, 0.79 1st pct).
- **Fretting.** At μ 0.3 the slip amplitude is ≤ 1.2 µm. The commonly cited onset of fretting-fatigue damage in steels is several µm to tens of µm of amplitude (literature range, not checked against 316LN at 20 K). So this joint sits below the fretting regime, provided it never loses its clamp. τ·δ is reported for reference only; no threshold is fixed for it here.

**Consequence for the design basis.** The 42.6 t basis (2 rows at μ 0.3) holds, but only if the faying surface is **certified at μ ≥ 0.3, cold**, which already includes the 0.25 floor plus some margin.
- An as-machined 316LN surface (μ ~0.2 class) would not meet that. The seam needs a specified surface treatment (grit-blasted or coated, slip class A/B in EN 1090 terms, ASSUMED to transfer to 316LN at 20 K) and a slip-factor test at temperature.
- If only μ 0.2 can be certified, the `fe_update` μ 0.2 variant (more bolt rows, 42.9 t) applies. That costs +0.3 t, so the mass verdict is unchanged.
- **Add to the test list:** the slip factor of the chosen 316LN faying surface at 20 K, and its stability under 5e7 sub-micron cycles.

**Idealisations.**
- Seam shear is applied as a body force in the cover, and prying as a cantilever pressure. There is no global seam-direction strain mismatch beyond that.
- The strip is isothermal; the cold loss is carried in Fp.
- There is no bolt bearing, and preload is nominal (no scatter).
- The strip is 3 pitches with periodic ends.
- Each load step is one increment of incremental Coulomb, so the path within a step is not resolved. With 4 steps per ramp and converged ranges, this is not expected to matter.

**Still open: the wedged leg.**
- The full-coil Code_Aster friction run (`f_mu03`) was stopped. After four divergent setups, the fifth advanced about 6 % through its first stage at ~1.8 h per increment, which projects to more than a day for the first stage alone.
- The nose / bucking-cylinder slip under friction is therefore **not measured**. Section 4's frictionless 81 µm upper bound and its unpriced fretting risk stand.
- The same condensed dual method (`ss_dual.py`) applied to the nose contact zone is the obvious next step.

Reproduce: `python ss_mesh.py; ./run.sh /work/ss_mat.export; python ss_dual.py 0 0.3 0.2; python ss_dual_post.py 03; python ss_dual_post.py 02`. The H matrix takes ~9 min (SuperLU), and the μ 0.3 and μ 0.2 solves take ~20 min each.

## Kill criterion: **partly triggered**
- **Body: passes.** SF 1.34 against the 1.00 assumed. The body survives.
- **Bolts in tension: pass.** SF 1.40.
- **Seam friction (section 5): the slip-critical replacement holds at μ 0.3** (cyclic slip ≤ 2.3 µm, no gross slip, utilisation 0.84). It needs a certified cold slip factor ≥ 0.3 (0.252 is the floor). At μ 0.2 the 2-row joint slips grossly.
- **Seam: fails as L01 laid it out.** At 5 d pitch with μ 0.2 it slips every cycle, and in bearing the holes fail (SF 0.37). The 35.9 t result loses support in this form, so ring_rt is re-optimised with:
  - a slip-critical seam
  - Kf_eff 1.77 (seam)
  - the FE shear flow

  Result: **42.6 t, supercap/SMES 1.23×, P(win) 97 %** (was 35.9 t, 1.46×). Fitted bolts in bearing give 1.11×. The adverse corner gives 1.02× (P 39 %). See `integrated/levers/L11_combined_orbital/RESULTS.md` (FE update section).

## Modelling caveats
- **Pack layers bonded.** This stiffens the pack slightly compared with the B-series anchors, which may shift case stress by a few per cent.
- **No preload.** Bolts are bonded plugs with no preload, and contact is frictionless. Seam shear therefore goes entirely through the plugs. That is right for the bearing case and an upper bound on slip.
- **Two states only.** Two load states, RESI 1e-5. Cool-down to 20 K is applied (as in B3–B6), but the plugs are modelled as 316LN, so there is no differential contraction between real Inconel 718 bolts and the case. The slip-critical rule covers this with a 15 % cold preload loss.
- **Mesh.** h 24 mm gives about 2 elements through the 39 mm wall in the body. B6 used 14 mm, so the body p99 is likely a few per cent low. The hole edges are singular-ish (re-entrant plug corners), so the min SF at the holes is mesh-dependent. Read the 1st-percentile column there.
- **Lip.** The seam lip is not modelled: the 23.5 mm bolts sit in the 39 mm wall top, leaving 8 mm of ligament. The L01 mass rule includes a 2.5 d lip that would carry them. That makes the hole stresses here pessimistic.

## Log
- Attempts 1–5 failed. Each failure and fix:
  - Seam pairing holes at the plugs: added the plug disks to the master surface.
  - Rigid y drift: DY = 0 at two points.
  - Seam-edge pairing: 5 mm cover overhang.
  - Pack chatter: pack layers bonded.
  - Tie and symmetry on the same DOF: excluded those nodes from the tie.
- `mu0_attempt1.mess` and `smoke_test.mess` are kept. The full sequence is in the session log.
- The duplicate-element alarms in `mu0.mess` come from the plug disks appearing in two physical groups, and from the spring points. They are harmless.
- **Friction run (section 5): what failed, in order.**
  - **Full coil.** The Code_Aster friction run (`f_smoke`, `f_mu03`, `f_leg`) diverged in four setups. The fifth was stopped as too slow (> 1 day projected for stage 1).
  - **Strip in Code_Aster.** On the seam strip, CONTINUE friction failed with penalty 1e13–1e14, CONTACT_INIT OUI or INTERPENETRE, and μ 0.2 / 0.3 / 10 (stick). It diverged or went singular at the friction stage (`ss_mu03*`, `ss_mu02`, `ss_stick`).
    - DISCRETE frictionless preload stalled at residual 4e-3.
    - STANDARD failed in preload.
    - The first DISCRETE attempt was singular because the two stabilising springs were collinear, leaving a free rigid rotation. A third non-collinear spring point fixed that.
  - **Manual primal active set** (`ss_as*`): it oscillated and never converged (`out_ss_as_v1_unconverged.npz`). Abandoned.
  - **Linearised check** (`ss_lin*`): contact preload, then the closed set bonded, then the shear and pry cases. Coulomb was violated over 42 % of the faying area at I0, so a real friction solve was required.
    - Its first version had free strip ends. That gave a nonphysical parabolic shear transfer: 7 kN at the ends against 36 kN in the centre, and the centre pitch carried 140 kN against q·P = 100 kN. Fixed with periodic ties (`ss_lin_freeends.*` kept).
    - Its post-processor also had an inverted sign on the pressure reference. Fixed.
  - **Dual solve, first version.** It used straight-sided barycentric interpolation on the curved TRIA6 seam elements, which was off by up to 0.38 mm. Replaced by isoparametric Newton inversion (reproduces node positions to 2e-16 m).
- **Earlier mistake, disclosed.** In the full-coil friction setup I cut the friction penalty (COEF_PENA_FROT) from 1e14 to 1e12 Pa/m to cure a singularity, and claimed it added only ~0.1 µm of stick compliance. That was wrong: τ/k at 30 MPa is ~30 µm, three times the 10 µm kill threshold. I caught it, said so at the time, and restored 1e14. That is part of why the penalised Code_Aster route was dropped for an exact (non-penalised) interface solve.
