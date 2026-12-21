# L04: high field (15–20 T REBCO at 20 K, SPARC TFMC class) for navy_pulse

**Claim tested.** Raising B shrinks volume (∝1/B² at fixed E) while structural mass stays virial-bound, so a 15–20 T SMES could match supercaps on kJ/L.

**Kill criterion (written to this file before any run).** KILLED if no feasible design reaches **≥ 5.4 kJ/L usable** within 10 % of baseline mass (8.9 t), using sourced high-field Ic and conservative stress extrapolation. INCONCLUSIVE if it gets there only with Ic or stress extrapolated beyond the data or anchors.

**Competitor, sourced.** The Maxwell BMOD0063 P125 module stores 140 Wh in 61 kg and 619×425×265 mm (69.7 L), i.e. 8.3 kJ/kg and 7.2 kJ/L ([datasheet](https://www.mouser.com/datasheet/2/257/125V_Module_datasheet-1889913.pdf)). Usable to half voltage (×0.75, the same s_min as SMES) that is **6.2 kJ/kg and 5.4 kJ/L**. The bare BCAP3000 cell gives about 35 kJ/L: 3.9 Wh in a 60.7×138 mm can ([Maxwell](https://maxwell.com/wp-content/uploads/2021/09/3003279.2_Final-DS_New-2.7V-3000F-Cell_20210406.pdf)). That is an upper bound with no packaging.

**Method.** `highfield.py` wraps `model.evaluate` and does not modify it.
- **Field bound.** B_nom raised to 20 T (t_case bound to 120 mm). DE was seeded from the baseline optimum; budget was small (popsize 10, maxiter 60) because the machine was at load ~70.
- **Ic above 8 T.** The Kim fit's data stops at 8.0 T: Robinson DB, FFJ, 20 K, min angle (`data/robinson/23536374`). Above 8 T the "shape" variant follows Jc ∝ B^-0.6 to 15 T, then B^-1 (pinning force flat). Both numbers are from [Molodyk et al. 2021, Sci Rep 11:2084](https://doi.org/10.1038/s41598-021-81559-z): α ≈ 0.6 at 20 K, and F_p saturates near 15 T.
- **Ic level factors** (calibrated at 20 K, 20 T, 4 mm × 56 µm wire), applied at all fields:
  - 1.0: the Robinson FFJ sample, which is the model default.
  - 0.70: FFJ Mirai, Je 1500 A/mm² ([ISS2025 WB2-03](https://pub.confit.atlas.jp/en/event/iss2025/presentation/WB2-03)).
  - 0.376: FFJ Hermes mid-production, 800 A/mm² (range 600–1000).
- **Stress.** "fit" is the model's σ = C·p·(a/t)^1.589 used as-is. "membrane" (ASSUMED, conservative) continues below the anchors' a/t = 14.1 with exponent 1, i.e. ordinary thin-shell membrane scaling.
- **Checks on every design.** A virial check (E/M_struct ≤ σ_case/ρ) and anchor-envelope flags.
- **Runs.**
  - Mass + w·volume at w = 0, 2, 8, 32 t/m³ for 4 Ic/stress variants (`results.json`).
  - Fixed-B_nom sweep from 8 to 16 T (`results_sweep.json`).
  - Larger-budget confirmation of the infeasible high-field points (`confirm.py`, `results_confirm.json`).

**Ic check (A per 4 mm, 20 K, worst angle, before the 0.88 derate).**

| B (T) | Kim (model) | shape-corrected | Mirai level | Hermes level | sourced |
|---|---|---|---|---|---|
| 8 | 927 | 927 | 653 | 348 | Robinson FFJ 911 |
| 15 | 665 | 636 | 448 | 239 | – |
| 20 | 570 | 477 | 336 | 179 | measured 220–270 (Molodyk); Mirai ≤ 336; Hermes 134–224 |

- At 20 T the Kim fit is **1.7–3× above** sourced production tape. Most of that is the absolute level: the Robinson sample is about 2× production, which already affects the baseline. Only about 20 % comes from the extrapolated shape.
- In the feasible designs B_perp stays at 7–10 T, so the shape error is ≤ 3 %. The level factor changes tape cost (tape km 64 → 154, capex $7.4M → $13.7M at Hermes level), not mass.

**Volume/mass Pareto (10 MJ usable, cowound detection, feasible designs only).**

| case | B_peak T | mass t | vol m³ | kJ/kg | kJ/L | stress a/t, p (anchors 14–48, ≤ 30 MPa) |
|---|---|---|---|---|---|---|
| baseline (model, w = 2) | 10.3 | 8.91 | 4.67 | 1.12 | 2.14 | 7.2, 42 MPa (already extrapolated) |
| model as-is, w = 8 | 13.9 | 9.15 | 3.46 | 1.09 | 2.89 | 4.9, 76 MPa |
| model as-is, fixed B_nom 12 T | 16.3 | 9.28 | 2.77 | 1.08 | **3.61** | 4.0, 106 MPa |
| model as-is, B_nom 14 / 16 T | 17.2 | 7.1–8.3 | 1.8–2.3 | – | 4.4–5.5 | **infeasible**: inner leg overfull by 17–51 % |
| membrane stress + Robinson Ic, best w | 10.9 | 15.2 | 5.12 | 0.66 | 1.95 | 4.2 |
| membrane stress + Mirai Ic, best w | 10.4–12.6 | 15.7–18.8 | 5.4–5.5 | 0.53–0.64 | 1.82–1.84 | 3.1–4.7 |
| membrane stress, B_nom ≥ 10 T | – | – | – | – | – | **infeasible**: weld fatigue and inner-leg fit (confirmed with larger DE) |
| supercap module, usable | – | – | – | 6.2 | 5.4 | – |

**Why volume does not fall as 1/B².**
- **Inner leg overfull.** At fixed weld Δσ the case must thicken as p ∝ B² (t = 32 → 46 mm from 10 to 16 T peak) while a and the inner-leg chord shrink. The case plus pack then stops fitting between coils at the inner leg, which is the binding constraint at B_nom ≥ 14 T.
- **Fixed cryostat clearance.** The model's 0.15 m clearance (ASSUMED in model.py) is 36–38 % of the cryostat minor radius r_c, and it does not shrink with B.
- **Mass stays flat** at about 9 t, as the virial argument predicts: structure is 55–65 %, Q_eff ≈ 4–5, with no virial violations anywhere.

**Stress honesty flag.**
- Every high-field point is extrapolated in both a/t (4 vs 14–48) and pressure (76–106 MPa vs ≤ 30 MPa). The baseline navy optimum is too (a/t 7.2, 42 MPa).
- Under the membrane continuation the baseline itself becomes 12.9 t at 1.47 kJ/L. The fit's β = 1.59 > 1 is what makes small a/t look cheap, so this is the largest single uncertainty, larger than Ic.
- Scaling linearly in p overstates stress at high p, because the anchors' cool-down share does not scale with p. That makes the "fit" result mildly conservative in p, but not in a/t.

**Verdict: KILLED for the kJ/L claim.**
- The best feasible point is 3.6 kJ/L at 9.3 t, and only with the model's own extrapolated stress fit. That is 0.67× the usable supercap module and about 10× below the cell.
- With conservative stress it is 1.95 kJ/L at 15 t.
- Supercaps keep a 5–6× advantage on kJ/kg at every point.
- High field buys at most about 1.7× in volume, at constant mass, and it moves the design further outside the stress anchors.

**What it would take to test for real.**
1. Code_Aster runs at a/t ≈ 4–7 and p = 40–110 MPa: about three anchors spanning the navy and high-field optima. Run them before trusting any navy number, baseline included.
2. A wedged or bucked inner-leg structure, as in the TFMC (see L02), to lift the fits_inner_leg limit. Re-run this sweep with it.
3. Vendor Ic(B, θ) at 20 K, 10–20 T on purchased production tape, to replace the Robinson champion-sample level.
4. A real cryostat and cold-mass packaging study to replace the 0.15 m clearance and the bounding-cylinder volume. That volume excludes cryocooler and PCS volume; the supercap module figure excludes the PCS too.
