# L03: tape substrate + co-wound steel as the hoop structure

**Claim.** If the REBCO tape's Hastelloy substrate and co-wound steel carry the hoop load, the welded 316LN case can shrink. The case is now 65–69 % of system mass and is held by weld fatigue.

**Kill criterion (written before any run).** The lever survives only if one condition holds for both navy_pulse and orbital_dc. With a dry-wound pack (the programme's insulated, non-impregnated winding) and a tape strain allowable of ≤ 0.25 %, it must raise system kJ/kg by ≥ 1.5× over a like-for-like re-optimised baseline. The ≤ 0.25 % limit is meant to hold up over 5e6–5e7 cycles. The bonded (impregnated) result counts only as a steelman upper bound.

## Sourced inputs
| quantity | value | source |
|---|---|---|
| Irreversible tensile strain, 77 K / 4.2 K | SuperOx (FFJ's tape lineage) 0.45–0.49 %; SuperPower 0.66–0.69 %; Fujikura 0.55–0.58 % | Barth, Mondonico, Senatore, SuST 28 045011 (2015), [arXiv:1502.06713](https://arxiv.org/abs/1502.06713) |
| Irreversible stress | 690–760 MPa at 77 K; 740–840 MPa at 4.2 K (all vendors) | same |
| Tape modulus | 149–186 GPa (SuperPower lowest, 150 used) | same |
| Fatigue | SuperPower tape (50 µm Hastelloy / 40 µm Cu), 4.2 K, 0 to 0.4 % strain: no Ic loss at 5e4 cycles, **−7 % at 2.5e5**. Edge cracks grow from slitting defects | Walsh, Radcliff, Hu et al., NHMFL highlight, [PDF](https://nationalmaglab.org/media/jr4bfult/april2020_ms_t_rebco_tapes.pdf) |
| Fatigue mechanism | 77 K strain-controlled tests up to 0.495 %; failures crack-driven | Mbaruku & Schwartz, IEEE TAS 18, 1743 (2008) |
| Substrate thickness | model tape 95 µm = 50 µm Hastelloy (**53 %**) + 40 µm Cu (SuperPower-like). FFJ fusion spec: 40 µm (38 ± 3) Hastelloy + 2 × 5 µm Cu, ~73 % substrate | Barth Tab. 1; Molodyk, [ICMC 2024](https://indico.cern.ch/event/1296489/contributions/5881530/), [FFJ iFAST slides](https://indico.cern.ch/event/1264051/contributions/5308483/attachments/2630650/4549877/2022-04%20FFJ%20iFAST.pdf) |

No source covers ≥ 1e6 cycles, so the fatigue strain allowable is **ASSUMED** and swept over 0.15, 0.25 and 0.40 %. I found no CFS paper with a published tape tensile allowable.

## Method (`ring.py`, `lever.py`, `opt_lever.py`, `ceiling.py`)
- **Coil model.** Each coil is a thin circular ring with the 1/r in-plane J×B load, reacted by a ±25° nose. A Fourier ring solution gives three parts:
  - the uniform hoop tension N0;
  - the ψ-varying tension;
  - the bending moment.
- **Load sharing.** A dry, frictionless pack can carry only uniform tension, because no shear is transferred along the tape. N0 is therefore shared with the case by axial stiffness (EA). The bending and the varying tension stay in the case.
- **Pack stiffness.** Σ tapes × 150 GPa + Cu × 80 GPa (ASSUMED) + co-wound steel × 200 GPa (`A_fill` is reinterpreted as steel, range widened to 0–400 mm²).
- **Calibration.**
  - Membrane: ×0.70, from Code_Aster B2 (pack hoop p99 22 MPa against 31 MPa from the ring model).
  - The Code_Aster-fitted σ in `model.py` is kept. Only its membrane share changes.
- **Bonded variant.** The pack joins the case as a composite beam in bending.
- **Changes from the baseline model.**
  - Case allowed down to 2 mm.
  - Structure mass = case + max(case, bucking cylinder sized for the centring force at 200 MPa, ASSUMED), replacing 2 × case.
  - New constraint: tape strain ≤ the allowable.
- **Optimisation.** DE with popsize 14 and maxiter 120. The baseline was re-run with the same settings.

## Results (cowound detection)
| app | case | mass t | kJ/kg | vs baseline | tape strain | case t mm |
|---|---|---|---|---|---|---|
| navy_pulse | baseline (same DE settings) | 9.43 | 1.060 | 1.00× | – | 31.0 |
| navy_pulse | dry pack, any allowable 0.15–0.40 % | 9.40 | 1.064 | 1.00× | 0.03 % | 32.1 |
| navy_pulse | bonded, allowable 0.25–0.40 % | 9.02 | 1.109 | 1.05× | 0.04 % | 29.9 |
| navy_pulse | dry pack, **infinite pack EA** (ceiling) | 7.63 | 1.311 | 1.24× | → 0 | 23.0 |
| orbital_dc | baseline (same DE settings) | 44.92 | 0.890 | 1.00× | – | 60.0 |
| orbital_dc | dry pack, any allowable | 43.03 | 0.930 | 1.04× | 0.02 % | 59.6 |
| orbital_dc | bonded, allowable 0.25–0.40 % | 43.74 | 0.914 | 1.03× | 0.03 % | 59.4 |
| orbital_dc | dry pack, infinite pack EA (ceiling) | 34.47 | 1.160 | 1.30× | → 0 | 43.2 |

Gains of 0–5 % are within DE noise: the full-settings `optimize.json` navy result is 8.91 t. **The tape strain constraint never binds.** The winding sits at 0.02–0.04 % strain, ten times below even the most cautious allowable. The tape's strength is not what is missing.

## Why it fails
- In a circular-section toroid coil the case is **bending-dominated**. The uniform-hoop share of the case stress is 43–53 % at the optima (B2 Code_Aster implies ~23 %).
- The 1/r² load and the nose reaction create bending that a stack of unbonded tapes cannot resist.
- Thinning the case raises bending as ~t⁻²; the membrane part rises only as ~t⁻¹. Removing all of the membrane load (infinite pack EA) is therefore worth just 1.24–1.30×.
- Bonding the pack helps little: the pack sits near the case's neutral axis, and impregnation brings back the delamination risk (FIDELITY-AUDIT item 2).

## Verdict: **KILLED**
Best case is 1.30× (orbital_dc, with an unphysical infinitely stiff pack). Realistic cases give 1.00–1.05×, against the 1.5× threshold. Either way the result stays ~6–8× below the supercapacitor packs' 7–10 kJ/kg quoted in BRIEF.md (I did not re-source that range). This lever works only together with a coil shape that removes bending (Princeton-D or force-balanced, L02). In that case the tape's ~10× strain headroom becomes the useful structure.

## To test for real
1. Run Code_Aster B4 with a co-wound steel pack at E_hoop 150–200 GPa to confirm the membrane/bending split.
2. Cycle FFJ 40 µm tape at 20 K to 0.2–0.3 % for 1e6–1e7 cycles. Existing data stops at 2.5e5.
3. Repeat the analysis on an L02 D-shaped coil, where membrane load dominates.
