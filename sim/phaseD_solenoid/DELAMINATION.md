# Phase D: REBCO transverse delamination mitigation

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

Source code and data: `delamination.py`, `delamination_results.json`, `tests/test_delamination.py`.
This study addresses Gap 6 of `SCOPE.md`: in Phase B2 (`sim/phaseB2_aster/RESULTS.md`), Code_Aster gave approximately 40 MPa of tape-normal tension ($\sigma_\rho$) in the epoxy-bonded REBCO winding pack during cool-down and combined load, which is inside the 10–50 MPa delamination range of REBCO tape.

## 1. Model and verification

Axisymmetric orthotropic thermo-elastic and Lorentz finite-element model (`ElementQuad2` in `scikit-fem`) on the Phase B2 winding pack geometry ($a = 0.2828\text{ m}$, $\Delta r = 44.9\text{ mm}$, $\Delta z = 89.8\text{ mm}$, $J = 250\text{ A/mm}^2$, linear $B_z(r)$ from $8.0\text{ T}$ at $r_{\text{in}}$ to $-0.8\text{ T}$ at $r_{\text{out}}$) inside a 20 mm 316LN steel four-sided box case ($E = 205\text{ GPa}$, $\nu = 0.30$, $\varepsilon_{\text{th}} = -2.9\times 10^{-3}$). Pack moduli: $E_\theta = 110\text{ GPa}$, $E_r = E_z = 35\text{ GPa}$, $G = 12\text{ GPa}$, $\nu = 0.30$.

- **Analytic check 1 (free thermal contraction):** uniform isotropic contraction gives maximum stress $4.0\times 10^{-11}\text{ MPa}$ (limit $< 10^{-8}\text{ MPa}$).
- **Analytic check 2 (two-ring Lamé shrink-fit):** bonded plane-stress thermal mismatch agrees with the exact Lamé $\sigma_r(r)$ at the Gauss point within relative error $3.18\times 10^{-5}$ ($11.7742$ vs $11.7738\text{ MPa}$, limit $< 10^{-4}$).
- **Cross-code check against 3D Code_Aster (Phase B2):**

| Case (bonded 4-sided box, $\varepsilon_r = -4.0\times 10^{-3}$) | This model $\sigma_{r,\max}$ (MPa) | Code_Aster $\sigma_{\rho,\max}$ (MPa) | This model $\sigma_{z,\max}$ (MPa) | Code_Aster $\sigma_{y,\max}$ (MPa) | Volume $> 10\text{ MPa}$ |
|---|---:|---:|---:|---:|---:|
| Cool-down only ($293 \to 20\text{ K}$) | **41.50** | 40 | **42.67** | 50 | 85.3 % |
| Lorentz only ($8\text{ T}$) | **14.54** | 20–21 | — | 7 | — |
| Combined (cool + Lorentz) | **38.50** | 39 | **47.10** | 47 | 56.2 % (~60 % nodes in B2) |

The axisymmetric box model reproduces the 3D Code_Aster combined peak radial tension within 1.3 % ($38.50$ vs $39\text{ MPa}$) and the axial tension within 0.2 % ($47.10$ vs $47\text{ MPa}$).

## 2. Mitigation A: low-CTE filled epoxy in a bonded box case

Sweeping the smeared transverse contraction $\varepsilon_r = \varepsilon_z$ from $-4.0\times 10^{-3}$ (unfilled epoxy) to $-2.8\times 10^{-3}$ (heavily alumina/silica-filled epoxy matched to 316LN steel) while keeping all four case walls bonded:

| Pack $\varepsilon_r = \varepsilon_z$ ($\times 10^{-3}$) | Cool $\sigma_{r,\max}$ (MPa) | Comb $\sigma_{r,\max}$ (MPa) | Comb $\sigma_{r,\text{p99}}$ (MPa) | Comb vol $> 10\text{ MPa}$ | Comb $\sigma_{\theta,\max}$ (MPa) |
|---:|---:|---:|---:|---:|---:|
| −4.0 (baseline) | 41.50 | 38.50 | 37.96 | 56.2 % | 108.4 |
| −3.7 | 30.48 | 29.43 | 27.61 | 43.5 % | 108.7 |
| −3.4 | 19.45 | 23.49 | 21.61 | 27.0 % | 109.1 |
| −3.2 | 12.10 | 19.67 | 17.73 | 12.0 % | 109.3 |
| −3.1 | 8.42 | 17.83 | 16.42 | 9.0 % | 109.4 |
| −3.0 | 4.75 | 16.08 | 14.92 | 6.9 % | 109.5 |
| −2.9 (steel-matched) | 1.08 | **14.42** | **13.69** | 5.2 % | 109.6 |
| −2.8 | −0.01 | **12.94** | **12.49** | 3.7 % | 109.8 |

**Key result:** Low-CTE filler alone eliminates cool-down tension ($\sigma_{r,\max}$ drops from $41.5\text{ MPa}$ to $1.1\text{ MPa}$ at $\varepsilon_r = -2.9\times 10^{-3}$), **but it does not eliminate delamination risk under Lorentz load when the inner wall stays bonded.** As the Lorentz force pushes the pack radially outward, the bonded inner steel wall pulls back on the inner turns and produces **$14.4\text{ MPa}$** peak radial tension ($13.7\text{ MPa}$ p99), which stays inside the 10–50 MPa REBCO delamination band.

## 3. Mitigation B: case-wall release ablation

Releasing individual case walls from the pack bond (PTFE/Kapton slip liner or paraffin-wax/dry-wound release):

| Configuration (combined load, $\varepsilon_r = -4.0\times 10^{-3}$) | $\sigma_{r,\max}$ (MPa) | $\sigma_{r,\min}$ (MPa) | $\sigma_{\theta,\max}$ (MPa) | $\sigma_{z,\max}$ (MPa) |
|---|---:|---:|---:|---:|
| Bonded 4-sided box (baseline) | +38.50 | −4.11 | 108.4 | +47.10 |
| Axial slip only (inner + outer walls still bonded) | +37.14 | −37.25 | 144.4 | +37.09 |
| Inner + axial slip (outer wall still bonded) | +16.10 | −28.33 | 187.8 | +27.53 |
| Full release / dry-wound (unbonded, no outer band) | **−0.30** | −10.72 | 278.2 | +2.51 |

Partial wall release is not sufficient: axial slip alone leaves $+37.1\text{ MPa}$, and bonding only the outer wall still pulls $+16.1\text{ MPa}$ during cool-down. Only a full release interface removes the case-driven radial tension completely ($\sigma_{r,\max} = -0.30\text{ MPa}$, strictly compressive everywhere).

## 4. Mitigation C: dry/slip pack with external overband and winding preload

With the pack unbonded from the inner and axial case walls and reacted radially by an external overband ($t = 20\text{ mm}$, 316LN steel or filament-wound T800 CFRP) with winding hoop preload $\sigma_{\text{pre}}$ ($p_{\text{pre}} = \sigma_{\text{pre}} t / R_{\text{out}}$):

| Overband ($t = 20\text{ mm}$) | $\sigma_{\text{pre}}$ (MPa) | $p_{\text{pre}}$ (MPa) | Pack $\sigma_{r,\max}$ (MPa) | Pack $\sigma_{r,\min}$ (MPa) | Pack $\sigma_{\theta,\max}$ (MPa) | Band $\sigma_{\theta,\text{total}}$ (MPa) |
|---|---:|---:|---:|---:|---:|---:|
| None (free dry pack) | 0 | 0.00 | −0.30 | −10.72 | 278.2 | — |
| 316LN steel | 0 | 0.00 | **−0.43** | −20.90 | 169.2 | 240.4 |
| 316LN steel | 100 | 6.55 | **−0.47** | −23.92 | 140.3 | 294.2 |
| 316LN steel | 200 | 13.10 | **−0.50** | −27.09 | 111.4 | 347.9 |
| T800 CFRP | 0 | 0.00 | **−0.41** | −18.29 | 189.7 | 196.9 |
| T800 CFRP | 100 | 6.55 | **−0.45** | −21.86 | 157.9 | 259.1 |
| T800 CFRP | 200 | 13.10 | **−0.49** | −27.93 | 126.2 | 321.3 |

**Decision:** An unbonded (dry-wound, wax-impregnated, or PTFE/Kapton slip-lined) REBCO winding reacted by a 20 mm 316LN steel or CFRP external overband eliminates transverse delamination tension across the full pack ($\sigma_r \le -0.41\text{ MPa}$ everywhere under full 8 T Lorentz load) and cuts peak pack hoop stress by 39 %–60 % (from $278\text{ MPa}$ down to $111$–$190\text{ MPa}$), while keeping the 316LN overband at $240$–$348\text{ MPa}$ (below the $600\text{ MPa}$ 20 K allowable).

## 5. Limits

- The winding is a homogenized orthotropic continuum; turn-by-turn peeling at copper/Hastelloy/REBCO interfaces, solder joints, and coil lead exits are not resolved.
- Unbonded dry-wound or slip-lined packs trade delamination risk for micro-slip / friction heating and fretting under $5\times 10^7$ cycles; a pancake coupon test with cyclic load is still required before fabrication.
- The axisymmetric cylinder omits toroidal $1/R$ bending around the minor-radius circumference (which caused the 3D Lorentz peak of $20$–$21\text{ MPa}$ near the inner leg $\psi \approx 173^\circ$ in Phase B2 vs $14.5\text{ MPa}$ here).
