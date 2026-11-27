# Validation of every model so far (`validate.py` → `out/validation.json`)

| # | Check | Result | Verdict |
|---|---|---|---|
| A1 | FiQuS 2D tape AC loss against the analytic Norris strip (phase A) | +5.8 / +3.2 / −1.9 / −11.3 % over the current range | **Pass.** The −11 % at the highest current is a mesh-limited case. |
| A2 | dolfinx coax field against the analytic solution (phase A) | relative L2 error 1.6×10⁻³, convergence rate ≈ 2 | **Pass** |
| V1 | Inductance: analytic `sizing.py` against flux linkage in the 3D magpylib model | 6.09 H in the coil plane, 3.97 H mid-gap, mean **5.03 H** against 5.00 H | **Pass (≈1 %).** The ±20 % swing between coil plane and gap is the 18-coil ripple. A direct ∫B²/2μ₀ integral gave +31 %. That bias comes from the singular field next to filament line currents, so it is not a design error. |
| V1b | Bore field against the ideal toroid μ₀NI/2πr | within 2 % at r = R ± a/2 | **Pass** |
| V2 | Kim fit extrapolation: fit at B ≤ 5 T, predict 5–8 T | 6 of 7 tapes within 2–7 %. SuperPower HM is **over-predicted by 15–18 %** | **Pass with a caveat.** Above 8 T, treat Kim extrapolations as up to 15–20 % optimistic. |
| V3 | `compare.py` TCO reproduced by hand (supercap, fab case) | identical to the dollar | **Pass** |
| V4 | Quench hot spot: closed-form MIITs against an explicit time-stepped heat balance | 150.0 K against 150.02 K | **Pass** |
| V5 | 3D Code_Aster stress against analytic estimates | magnetic pressure 16 MPa; hoop estimate 51 MPa; Aster pack 56–82 MPa, case 134–210 MPa (singular corner 650–700 MPa) | **Pass on order of magnitude.** The Aster numbers changed between reads because the agent was still re-running cases. They are below the ~1 GPa yield of 316LN at 20 K. The contact (sliding) case **did not converge**, so it is still open. |
| V6 | AC-loss formula: slab form in `power_design.py` against the Brandt–Indenbom thin-strip result | at x = B_m/B_d ≈ 1 the slab form is **9.6× higher** than Brandt | **Conservative.** Hysteresis loss is overestimated by up to 10×. *But* coupling loss between the 40 filaments (through the copper) is **not modelled**, and it can cancel the gain from striation unless the cable is twisted or transposed. The net effect is unknown and needs a measurement. |
| V7 | Monte Carlo convergence: seed 1 with N = 2000 against seed 7 with N = 4000 | P(SMES cheapest) 4.1 % in both; P50 within 0.2 % | **Pass** |
| V8 | Bug found and fixed: `econ.cost()` silently reset the peak field to 8 T inside `power_design.py` | cryostat and cryo were priced on the 8 T geometry | **Fixed.** The 3 T design rose from $22.1 M to $23.9 M, and 3 T is now the clear optimum. |

**Not yet validated**
- **FiQuS 3D quench (phase C):** three cases are still running in Docker, with no results yet.
- **Code_Aster contact case:** did not converge.
- **Cost inputs:** these are public central estimates, not quotes. The Monte Carlo bands cover them, but vendor quotes for tape, cryocoolers and supercaps would narrow them most.
- **Radiation shield tracing (`shield.py`):**
  - The only built-in check is that with the field off, every particle reaches the protected volume.
  - It has no material interactions, no secondary particles and no real space spectra. The results are transmission fractions, not dose.
