# L02: Force-balanced helical coil (FBC / virial-limit coil)

**Claim.** A helical toroidal winding (Shimada, Nomura and Tsutsui, Tokyo Tech) combines toroidal and solenoidal current so that the TF centring force cancels the solenoid hoop force. The structure then works near the virial minimum, so navy_pulse should get much lighter.

**Kill criterion (set before computing).** The lever is killed if either (a) or (b) holds:
- (a) Q_FBC ≥ 0.5 × Q_TF, with both computed by the same shell method at the navy aspect ratio (A ≈ 4).
- (b) navy_pulse usable kJ/kg is below 2.2 (2× the baseline of 1.12 kJ/kg). This must hold under the stress limit that binds the baseline (the weld-fatigue peak, 88 MPa) and with the conductor and cryostat changes charged.

**Method** (`fbc.py`, `navy.py`; about 6 min, magpylib only).
- K = 160 identical helical filaments, θ = Nφ + 2πj/K, on a torus R = A·a. The pitch is N = I_θ/I_φ. The pure-TF reference uses 960 poloidal rings.
- magpylib computes B at ±3.5 % a on each side of the sheet. The full sheet force K × B_avg is then applied to an axisymmetric membrane shell (meridional, hoop and in-plane shear resultants).
- Q = σ_allow·V_struct/U is evaluated three ways:
  - Tresca with locally tailored thickness (isotropic steel shell);
  - "uniaxial" (|σ1|+|σ2|, members along the principal directions);
  - flat (uniform thickness).
- Checks:
  - force virial ∫r·f dA vs the analytic L: 1.03–1.10;
  - membrane ∫(N_θ+N_φ)dA vs the virial: 1.02–1.06;
  - meridional closure: 1 %;
  - normalised stress integrals vs the thin-shell formulas of Tsutsui (MT18): within 0.02–0.08 (table below).
- The model is scaled to navy_pulse: E = 13.37 MJ installed and conductor peak field 10.31 T, matched to the baseline `evaluate()`. Non-structural parts of the baseline are rescaled:
  - winding mass by conductor A·m;
  - cryostat mass by surface area;
  - cryocooler and PCS unchanged (ASSUMED).

**Literature Q values** (Q = Σ|σ̃_i|, normalised so that ∫Σσ dV = U).
- Thin TF shell: σ̃_θ = +2, σ̃_φ = −1, so Q = 3.
- FBC (⟨σ_φ⟩ = 0, N² = 2A²(ln 8A − 1); N = 9 at A = 4): σ̃_θ = 1, so Q = 1.
- Virial-limit coil (VLC, N² = (2/3)A² ln 8A; N = 6 at A = 4): σ̃_θ = σ̃_φ = ½. Peak averaged stress falls to 25 % of the TF value, so Q = 1 uniaxial or 0.5 biaxial.
- Triaxial theoretical floor: σ̃_i = 1/3 each.
- Sources: [Tsutsui et al., MT18 2003 poster](https://tsutsui.zc.iir.titech.ac.jp/study/MT18/smes/poster.pdf); Tsutsui, Nomura, Shimada, IEEE TASC 12(1) 800 (2002); [Tsutsui et al., IEEE TASC 26 4901704 (2016)](https://nifs-repository.repo.nii.ac.jp/record/11062/files/Trans.Appl.Superconduc.26_pp4901704.pdf). The 2016 paper notes the tension-free modulated winding is mechanically unstable (Habuchi 2011) and that edgewise strain is the REBCO issue.
- Older critique: force-reduced coils need 50–100 % more conductor ([escholarship](https://escholarship.org/content/qt0b08n8vh/qt0b08n8vh.pdf)).

**Computed Q** (magpylib + membrane; `fbc_run.log`)

| A | TF Q_tresca / Q_flat | FBC N, Q_tresca / Q_flat | VLC N, Q_tresca / Q_flat |
|---|---|---|---|
| 2 | 2.74 / 6.97 | 4: 1.58 / 5.43 | 3: 1.29 / 4.27 |
| 3 | 2.80 / 4.91 | 6: 1.20 / 2.69 | 4: 0.91 / 1.66 |
| **4** | **2.82 / 4.22** | **9: 1.18 / 2.14** | **6: 0.81 / 1.62** |
| 10 | 2.84 / 3.32 | 26: 1.02 / 1.77 | 17: 0.63 / 1.55 |

Cross-check on the baseline: its Code_Aster-calibrated case implies Q = 4.9 at 88 MPa. This is close to the flat TF shell value of 4.2, so the shell method is credible.

**navy_pulse at matched E and B_peak** (A = 4). Usable energy is 10 MJ. Each cell gives structure mass and usable system kJ/kg.

| Variant | Static 500 MPa, tailored | Weld 88 MPa, tailored | Weld, baseline × Q/Q_TF (flat) | Conductor | Dipole (B at 10 m) |
|---|---|---|---|---|---|
| Baseline toroid | 5.83 t: **1.12** | | | 1 | ~0 |
| TF shell (same method) | 0.60 t: 2.72 | 3.37 t: 1.55 | 5.83 t: 1.12 | 1 | 0 |
| FBC N=9 | 0.25 t: 3.43 | 1.40 t: **2.45** | 2.95 t: **1.78** | 0.81 | 0.74 mT |
| VLC N=6 | 0.17 t: 3.87 | 0.96 t: **2.96** | 2.24 t: **2.15** | 0.69 | 0.77 mT |

At matched peak field the helical coils are smaller (a = 0.14–0.16 m vs 0.19 m) and use less conductor A·m. I did not reproduce the 50–100 % conductor penalty. That assumes the same I_c for both, which is ASSUMED: the uniform helix is not a magnetic surface, and B_normal ≈ 27 % of the outer field shows up as B_perp on flat tape.

**Verdict: survives narrowly in the VLC form, inconclusive as engineering.**
- (a) passes for VLC (ratio 0.29–0.38) and for FBC with tailored thickness (0.42). Strict FBC with flat thickness is marginal at 0.51.
- (b) passes for VLC (2.15–2.96 kJ/kg). FBC passes only with tailored thickness (2.45); the calibrated rule gives 1.78, which fails.
- Realistic gain: 1.7–2.6× over the baseline, to about 2–3 kJ/kg usable. Even with a weld-free 500 MPa structure (overlapping L01) it is only 3.4–3.9 kJ/kg.
- The ceiling is set by the non-structural mass: cryostat, cryocooler and PCS total 2.4 t, which caps the system at 4.1 kJ/kg with zero structure.
- It stays below supercapacitor modules: 8.3 kJ/kg for the [Maxwell BMOD0063 125 V module](https://www.mouser.com/datasheet/2/257/datasheet_bmod0063_1014696-1179787.pdf) (2.3 Wh/kg, E_max) and 17–18 kJ/kg for the [Maxwell 160 V 10 F module](https://www.Maxwell.com/wp-content/uploads/2022/07/3003345.2_160V-10F-Final-DS_20220530.pdf).
- New penalty: a 3.8×10⁶ A·m² dipole, about 0.8 mT on axis at 10 m (≈15× Earth's field). That is a ship magnetic-signature problem the TF does not have.

**What it would take to test for real.**
1. Thick-winding FE of a discrete REBCO helical pack: peak field and B_perp with real tape orientation, plus bending and edgewise strain on the geodesic or modulated path.
2. A buckling and stability check of the tension-dominated winding (the known VLC instability).
3. Weld-detail fatigue on a continuous helical shell, which has fewer welds than 18 cases.
4. A stray-field compensation coil and its mass.
5. A sub-scale REBCO helical winding with strain gauges, as Nomura et al. did with NbTi (7-T FBC, TASC 18, 701, 2008).
