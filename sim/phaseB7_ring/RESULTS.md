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

## 4. Wedged leg: fretting risk, unquantified
- **Slip.** The nose slides on the bucking cylinder by 81 µm per cycle at most (67 µm p95), with up to 54 µm of local opening at I0. These are frictionless upper bounds.
- **Fatigue.** The nose is in compressive mean stress, with local SF 1.39 before any fretting knockdown.
- **Not tested here.** Fretting-fatigue knockdowns of about 2 at long life are typical for steels. Applied to the nose, that would make it critical. This needs a friction run (μ 0.2–0.3, several load cycles) to get the real slip, and a fretting test.

## Kill criterion: **partly triggered**
- **Body: passes.** SF 1.34 against the 1.00 assumed. The body survives.
- **Bolts in tension: pass.** SF 1.40.
- **Seam: fails as L01 laid it out.** At 5 d pitch with μ 0.2 it slips every cycle, and in bearing the holes fail (SF 0.37). The 35.9 t result loses support in this form, so ring_rt is re-optimised with:
  - a slip-critical seam
  - Kf_eff 1.77 (seam)
  - the FE shear flow

  Result: **42.6 t, supercap/SMES 1.23×, P(win) 97 %** (was 35.9 t, 1.46×). Fitted bolts in bearing give 1.11×. The adverse corner gives 1.02× (P 39 %). See `integrated/levers/L11_combined_orbital/RESULTS.md` (FE update section).

## Modelling caveats
- **Pack layers bonded.** This stiffens the pack slightly compared with the B-series anchors, which may shift case stress by a few per cent.
- **No preload.** Bolts are bonded plugs with no preload, and contact is frictionless. Seam shear therefore goes entirely through the plugs. That is right for the bearing case and an upper bound on slip.
- **Two states only.** Two load states, RESI 1e-5. There is no cool-down thermal load (as in B3–B6), so there is no differential contraction between the Inconel bolts and the 316LN.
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
