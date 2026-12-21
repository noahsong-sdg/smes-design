# L01 Weld-free cyclic load path

**Claim.** IIW FAT90 weld fatigue holds the navy and orbital cases at 64–88 MPa against a 500 MPa static allowable. Weld-free structure (forged or rolled ring cases, bolted or shrink-fit joints, composite overbands) would let the case run at a much higher stress and cut structural mass.

**Kill criterion (set before computing).** The lever is killed if, using the conservative S-N curve (room-temperature data with no cryogenic credit) and after the joint-mass penalty, usable kJ/kg improves by less than 25 % on both navy_pulse and orbital_dc.

## Method (`weldfree.py`, wraps `model.py` read-only, same DE settings and objective as `optimize.py`, cowound)
- The weld check is removed. Base-metal 316LN fatigue is checked at local stress = Kf × p99 von Mises. Kf = 1.5 is ASSUMED: a machined fillet with Peterson Kt ≈ 1.6 and q ≈ 0.9. The cycle runs from s²σ to σ (R = 0.25), with a Goodman mean-stress correction.
  - **S-N curve:** ANL mean air curve for austenitic SS, ln N = 6.891 − 1.920 ln(ε_a − 0.112) ([NUREG/CR-6909](https://www.nrc.gov/reading-rm/doc-collections/nuregs/contract/cr6909/r1); equation as quoted by [AREVA/NRC ML15331A171](https://www.nrc.gov/docs/ML1533/ML15331A171.pdf)). E = 195 GPa.
  - **Design factors:** 2 on stress or 20 on life, whichever governs. This is CICC magnet practice ([Toplosky, Walsh, Han, NHMFL](https://nationalmaglab.Org/media/3nrehrvh/s-n-fatigue.pdf)).
  - **`ring_rt`:** room-temperature curve, UTS 715 MPa, no cryogenic credit.
  - **`ring_cryo`:** stress scaled by the 316LN 4 K/293 K UTS ratio, 1690/715 = 2.36. Source: [Tobler, Nishimura, Yamamoto, NIFS-430](https://www.osti.gov/etdeweb/servlets/purl/405110), Table 3. Their §12.1 says cryogenic high-cycle S-N curves shift up roughly in proportion to yield strength, which would be ×3.06; I used the smaller UTS ratio. The ratio itself is an ASSUMED transfer, because I found no direct 10⁷-cycle 4 K S-N data for 316LN.
  - **Resulting design amplitudes (R = −1):** 121 / 285 MPa at 5×10⁶ cycles (navy) and 113 / 266 MPa at 5×10⁷ (orbital), for RT / cryo respectively. The weld limit was a 66 / 49 MPa *range*.
- **Ring architecture.** Each coil case is a channel machined from a seamless rolled ring (a ≈ 0.23–0.37 m, well inside ring-mill sizes). Its cover sits on the face that carries no in-plane Lorentz load and is bolted. Inner legs are wedged in compression on a forged bucking cylinder, and the outer shear panels are bolted.
  - **Mass penalty:** cover lips (2 × 2.5d × t along both seams), through-bolts at 5d pitch, and +10 % on the intercoil half of the structure (ASSUMED).
  - **Cover-bolt fatigue:** 10 % of the case force leaks into the seam, with ×2 peaking and joint load factor Φ = 0.25 (ASSUMED, within the VDI 2230 range of 0.1–0.3). Allowable: [EN 1993-1-9](https://eurocodes.jrc.ec.europa.eu/EN-Eurocodes/eurocode-3-design-steel-structures) detail 50 (bolts in tension), m = 3 then 5, γ_Mf = 1.15, no cryogenic credit. Preload: Inconel 718 at 0.7 × 1034 MPa (AMS 5662 minimum).
- **`segmented`.** Each coil is two half-rings joined by preloaded M24 flanges that carry the full hoop force. The design is sized by bolt fatigue and by a no-separation preload check, then penalised for flange and bolt mass.
- **CFRP overband (`composite_bound.py`).** This is a bound only, not an optimisation. Half the structure (the tension part) is swapped for UD carbon/epoxy at a design stress of 600 MPa and density 1550 kg/m³. All CFRP values are ASSUMED; I did not source cryogenic composite S-N data.

## Results (usable energy / total system mass; DE reproduces both baselines exactly)
| app | design | mass t | **kJ/kg** | vs base | struct t (joints) | σ p99 MPa | binds |
|---|---|---|---|---|---|---|---|
| navy | baseline (welded) | 8.91 | **1.12** | – | 5.83 | 88 | weld fatigue |
| navy | ring, RT S-N | 7.11 | **1.41** | +26 % | 4.01 (0.48) | 167 | base fatigue |
| navy | ring, cryo S-N | 4.91 | **2.04** | +82 % | 2.16 (0.21) | 388 | surrogate edge, B_nom = 8 T bound |
| navy | segmented bolted | 8.78 | 1.14 | +2 % | 5.87 (3.95) | 384 | bolt fatigue |
| orbital | baseline (welded) | 44.8 | **0.89** | – | 30.9 | 64 | weld fatigue / fit |
| orbital | ring, RT S-N | 26.1 | **1.53** | +72 % | 16.1 (1.93) | 159 | base fatigue |
| orbital | ring, cryo S-N | 19.2 | **2.08** | +133 % | 9.9 (1.18) | 365 | power (B_peak 11.2 T) |
| orbital | segmented bolted | 32.6 | 1.23 | +38 % | 23.1 (15.3) | 365 | bolt fatigue |

- **Kf sensitivity, ring design:**

  | app | ring, RT S-N (Kf 1.0 / 2.0) | ring, cryo S-N (Kf 1.0 / 2.0) |
  |---|---|---|
  | navy | 1.66 / 1.22 kJ/kg | 2.07 / 1.79 kJ/kg |
  | orbital | 1.77 / 1.28 kJ/kg | 2.23 / 1.95 kJ/kg |

- **Capex** barely moves: navy $7.7M → $6.9–7.5M, orbital $20.6M → $20.0–20.8M.
- **CFRP overband bound** on the cryo ring designs: navy 2.5 kJ/kg, orbital 2.7 kJ/kg.
- **Zero-structure ceiling** at those optima: navy 3.6 kJ/kg (2.75 t of non-structural mass: winding, PCS at 5 kW/kg, cryostat, cryocoolers) and orbital 4.3 kJ/kg (9.4 t).
- **Competitor.** A Maxwell BMOD0063 125 V module is 2.3 Wh/kg = 8.3 kJ/kg stored, or about 6.2 kJ/kg usable from V to V/2 ([datasheet](https://mouser.com/datasheet/2/257/datasheet_bmod0063_1014696-1179787.pdf)). That figure is the module only, with no converter.

## Verdict: **survives, as a ~1.3–2.3× mass lever. It does not close the gap to supercapacitors.**
- **Survives the kill criterion.** With the conservative RT curve, navy is +26 % (just clears the bar) and orbital is +72 %. With cryogenic credit, the cases reach about 2.0–2.1 kJ/kg, and static stress or other limits bind instead of fatigue.
- **Segmented bolted cases are killed.** Bolt fatigue allowables (20–32 MPa range) are worse than FAT90 welds, and the flanges add 4–15 t. Bolts have to stay out of the hoop load path; monolithic rings are the version that works.
- **Not enough to compete on mass.** Even with no structure at all, these designs top out at 3.6–4.3 kJ/kg against about 6 kJ/kg usable for supercapacitor modules. Mass-priced cases still have to be won on cycle life, power or radiation tolerance.
- **Caveats.**
  - The optima push past the Code_Aster stress fit: B_peak 9–11 T, a/t up to about 20, and the k = 4, B_nom = 8 T bounds.
  - Kf, the joint load leak and the cryogenic scaling are all ASSUMED.

## What it would take to test for real
1. Run 4 K (or 20 K) load-controlled S-N tests at R = 0.25 to 10⁷–10⁸ cycles on forged 316LN ring stock, smooth and notched at Kt 1.5–2. The ITER/NHMFL-style data I found stop at about 10⁶ cycles.
2. Run Code_Aster on the ring_cryo navy point (a/t ≈ 20, 9.2 T) with the real channel, fillet, cover seam and wedge contact, to get the true Kf, the cover-bolt load fraction and fretting at the wedged legs.
3. Get a ring-mill quote for a monolithic 316LN channel ring at about 0.5–0.8 m diameter.
4. Run cryogenic preload-retention tests on Inconel 718 / 316LN bolted joints through cool-down and cycling.
5. For the overband: cryogenic CFRP fatigue data and a strain check against the REBCO limit (~0.4 %), plus the CTE mismatch, since the steel shrinks away from the CFRP and loses preload.

Files: `weldfree.py` (model wrapper and optimiser), `results.json`, `run.log`, `sensitivity.py` + `sens_*.json` (Kf sweep), `composite_bound.py` + `.log`.
