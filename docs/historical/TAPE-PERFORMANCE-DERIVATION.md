# REBCO tape performance: data, derivation, and the band we simulate

## 0. Does the data exist? Yes

The **Robinson Research Institute HTS wire critical current database** publishes measured Ic(B, θ, T) for every major REBCO maker. It is on figshare (collection 2861821), measured on one 1 kA rig, 20–85 K, 0–8 T, all field angles.
We downloaded the "minimum Ic" and "maximum Ic" field dependences for 7 commercial tapes into `data/robinson/`:
- "Minimum Ic" is the worst field angle.
- "Maximum Ic" is the best field angle.

So the band is **measured, not guessed**, up to 8 T. Above 8 T and below 20 K we rely on the fit below. Section 5 is the first-principles ballpark, kept as a sanity check.

## 1. Field dependence: the Kim-type law

Flux vortices in the superconductor are held by pinning sites. Current density J pushes them with the Lorentz force per volume F_L = J·B.
At the critical state, this balances the maximum pinning force density F_p(B):

  J_c(B) · B = F_p(B)

Empirically, F_p rises from zero, peaks, and then falls, with a shape set by how vortex density competes with pinning-site density.
One form fits thin REBCO films well from ~0.5 T to above 10 T. It is the generalized Kim model, which is equivalent to F_p ∝ B/(1+B/B₀)^α:

  **J_c(B) = J_c0 / (1 + B/B₀)^α**

- J_c0: the extrapolated zero-field value
- B₀: crossover field (≈ 0.1–2 T at 20 K)
- α: decay exponent (≈ 0.5–1.5)

As **I_c/w = J_c·d** for a film of thickness d, the same form holds for I_c per width. We fit (I_c0, B₀, α) to every tape at every temperature, using `scipy.optimize.curve_fit` on B ≥ 0.5 T data. The fit RMS errors at 20 K are 0.3–1.9 % (`out/tape_band.json`).

## 2. Angle dependence: Blatter anisotropic scaling

REBCO is a layered crystal. The c-axis is normal to the tape. Its effective-mass anisotropy is γ = √(m_c/m_ab) ≈ 5–7.
Blatter, Geshkenbein & Larkin showed that for a field at angle θ to the c-axis, the physics depends only on the scaled field

  B_eff = B · √(cos²θ + ε² sin²θ),  ε = 1/γ

so with B_⊥ = B cos θ (normal to the tape) and B_∥ = B sin θ (in its plane):

  **B_eff = √(B_⊥² + ε² B_∥²),  I_c(B, θ) = I_c,⊥(B_eff)**

Pinning by artificial defects (BaZrO₃ nanorods, for example) breaks pure Blatter scaling. So instead of using γ from theory, we **fit ε per tape**: we choose the ε that makes I_c,⊥(ε·B) match the measured maximum-angle I_c at 4–8 T.
Fitted ε at 20 K is 0.035–0.19. This means B in the tape plane is only 4–20 % as damaging as B normal to it.

## 3. Applying it to the coil

### 3.1 Tape orientation

The coils are pancake-wound, so the tape normal points along the coil's local radius. The toroidal field is mostly *in the tape plane*.
From the 3D magpylib field over the full winding pack (`b1_tape_band.py`):

| | Value |
|---|---|
| \|B\| max | 7.95 T |
| B_∥ max | 7.95 T |
| B_⊥ max | 5.0 T, at the pack edges where the field bends around the coil |

The edge B_⊥ sets the limit, not the 8 T peak.

### 3.2 Number of tapes per turn

At every map point, I_c,tape = w · I_c,⊥(B_eff).
The worst point sets the number of tapes in parallel per 2 kA turn:

  n = ⌈ I_op / (0.7 · min I_c,tape) ⌉

### 3.3 Load line

Every field in the coil is proportional to the current: B = s·B(I_op), where s = I/I_op.
The coil's critical current is the root of

  n · min_points I_c,tape(s·B) = s · I_op

The load-line fraction is 1/s_c. It comes out above 0.70 (0.69–0.78), because the field also grows with I.

### 3.4 Temperature margin

We repeat the calculation with fits at 25, 30, … 50 K. T_cs is the temperature at which the coil reaches its critical current at I_op.

## 4. Results across the measured band (`out/tape_band.json`, `out/tape_band_*.png`)

| Tape (20 K data) | I_c/w at 8 T ⊥ (A/cm) | ε | Tapes/turn | Load line | T_cs (K) | 4 mm tape (km) | Tape cost $M (low/mid/high) |
|---|---|---|---|---|---|---|---|
| Faraday Factory Japan | 2317 | 0.060 | 3 | 0.69 | 34.4 | 48 | 0.72 / 1.16 / 1.69 |
| SuperPower HM | 1262 | 0.121 | 4 | 0.78 | 26.9 | 64 | 0.97 / 1.54 / 2.25 |
| THEVA Pro-Line AP | 1164 | 0.194 | 5 | 0.77 | 30.6 | 81 | 1.21 / 1.93 / 2.82 |
| SuperOx YBCO | 999 | 0.045 | 6 | 0.75 | 32.3 | 97 | 1.45 / 2.32 / 3.38 |
| Fujikura FYSC | 932 | 0.059 | 6 | 0.78 | 30.8 | 97 | 1.45 / 2.32 / 3.38 |
| Shanghai SC HF-LT | 993 | 0.035 | 6 | 0.75 | 31.8 | 97 | 1.45 / 2.32 / 3.38 |
| SuperPower AP | 751 | 0.092 | 7 | 0.78 | 29.6 | 113 | 1.69 / 2.70 / 3.94 |

Prices: $15 / $24 / $35 per metre of 4 mm tape, taken from 2025–26 market reports.

**Takeaways**
- The band is about 2.3× in tape length (48 → 113 km).
- Cost is $0.7–3.9 M, against the $1.68 M that `econ.py` assumed. So the earlier estimate sits inside the band.
- Every tape has **7–14 K of temperature margin** above 20 K. That is healthy.
- The tapes differ more in field performance than in self-field I_c. Choose a supplier from data at 20 K and 5–8 T, not from 77 K data.

## 5. First-principles ballpark (without the database)

1. Film J_c at 20 K, self-field: ~30–60 MA/cm² for modern pinned REBCO.
2. Film thickness d ≈ 1.5–3 µm.
3. Combining 1 and 2: I_c/w = J_c·d ≈ (3–6×10¹¹ A/m²)(1.5–3×10⁻⁶ m) ≈ 4,500–18,000 A/cm.
4. Field reduction at 5–8 T ⊥ from the Kim law with B₀ ≈ 0.5 T and α ≈ 0.8: (1 + 16)^-0.8 ≈ 0.10–0.2.
5. Result: about **500–3,000 A/cm at 8 T ⊥.**

The measured values are 4,300–12,200 A/cm self-field (extrapolated) and 750–2,300 A/cm at 8 T. They fall inside the ballpark, so the order-of-magnitude reasoning holds. The database narrows the range by about 3×.

## 6. What the band does not cover

- **Piece-to-piece and along-length variation.** Production tape varies ±10–20 % along its length. Apply a minimum-Ic derating, or ask for the vendor's QA minimum.
- **Degradation in the winding.** Bending, transverse stress, cyclic fatigue and thermal cycling all reduce I_c. The Code_Aster model (phase B2) gives the stresses to check this.
- **Above 8 T or below 20 K.** These are extrapolations from the fit.
- **Delamination.** The transverse tensile strength of the tape (~10–50 MPa) is a separate limit, and the I_c data does not cover it.

---

# Quench protection: derivation (B3, `b3_protection.py`)

## Energy extraction

At t = t_d, the switch opens and the current flows into dump resistors. With k sections, each limited to V_max:

  R = k·V_max/I₀, τ = L/R, I(t) = I₀ e^-(t - t_d)/τ

For this design, L = 5.0 H and I₀ = 2 kA, so E = 10 MJ.

## Hot spot (adiabatic, all current in copper)

In the normal-state turn, the heat balance per unit volume is ρ_e J² = γ c_p dT/dt. Separating variables gives:

  ∫₀^∞ I² dt = A_cu² ∫_{T₀}^{T_max} γ c_p(T)/ρ_e(T) dT ≡ A_cu² Z(T_max)

The current integral (MIITs) is I₀²(t_d + τ/2).

- Copper c_p(T) and ρ_e(T) use the NIST OFHC copper fits.
- RRR is 50, chosen low to stand in for magnetoresistance at 5–8 T.
- Z(150 K) = 9.1×10¹⁶ A²s/m⁴.

## Results (`out/protection.json`, `out/protection_transient.png`)

| Extraction | t_d | τ | MIITs (A²s) | Cu needed per turn for 150 K |
|---|---|---|---|---|
| 1 dump, 2 kV | 0.1 s | 5.0 s | 1.0×10⁷ | **10.7 mm²** |
| 1 dump, 5 kV | 0.1 s | 2.0 s | 4.4×10⁶ | 7.0 mm² |
| 18 dumps, 2 kV each | 0.1 s | 0.28 s | 9.6×10⁵ | **3.2 mm²** |
| 18 dumps, 2 kV each | 0.5 s | 0.28 s | 2.6×10⁶ | 5.3 mm² |
| 18 dumps, 5 kV each | 0.02 s | 0.11 s | 3.0×10⁵ | 1.8 mm² |

The tapes themselves carry only **0.5–1.1 mm²** of copper per turn: 3–7 tapes × 4 mm × 40 µm. Under every scenario, a tapes-only winding **burns out**, with the hot spot above 400 K.

**Design changes this forces**
1. **Split the extraction into 18 sections**, one dump resistor and one switch per coil. This cuts the MIITs by 10×.
2. **Add a copper stabilizer of about 3–5 mm² per turn.** For example, solder the tapes onto a copper strip, or use a copper-cored cable. The winding pack budget is 8 mm² per turn at J_eng = 250 A/mm². Bare tapes need 1.1–2.7 mm², so 3.2 mm² of copper plus insulation still fits.
3. **Detect the quench in ≤100 ms.** This is the hard part for HTS: normal zones spread at only cm/s, so the voltage builds slowly. Options: fibre-optic (Rayleigh) sensing, co-wound voltage taps, or acoustic detection.
4. **No-insulation winding protects itself, but it is a poor fit for SMES.** Current shunts through the turn-to-turn contacts, so a no-insulation coil survives a quench. But that same shunting slows charge and discharge and adds loss on every fast cycle, and fast cycling is the whole point of SMES. A partial-insulation or metal-insulation winding is the compromise. FiQuS Pancake3D models exactly this, and it is the right next simulation (phase C).
