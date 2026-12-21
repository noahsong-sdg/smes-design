# Superconducting Magnetic Energy Storage for AI-Cluster Power Smoothing: Physics, Mechanics, Quench, and Measured-Telemetry Economics

**Status:** Technical Note (computational design study — no vendor quotes or hardware experiments; see [`SCOPE.md`](SCOPE.md) for trust boundaries).
**Repository:** `smes-design` (`VALIDATION.md`, `integrated/economics/`, `sim/phaseC_quench/`, `sim/phaseD_solenoid/`).

---

## Abstract

Large AI training clusters exhibit rapid, synchronized multi-megawatt power swings at 0.2–3 Hz that threaten grid power-quality rules (such as ERCOT's LLWG 10 MW 5-second peak-to-peak proposal). Superconducting Magnetic Energy Storage (SMES) is frequently proposed for this high-cycle-count, low-energy duty because superconducting coils suffer no electrochemical cycle aging. We evaluate SMES end-to-end across coupled electromagnetics, 3D finite-element structural mechanics, 3D quench propagation, and 20-year total cost of ownership (TCO) against substation supercapacitors and LFP batteries, incorporating four quantitative refinements:

1. **Measured 20-ms 8-GPU telemetry replay** (Elsayed et al., *Sci. Data* 2026) across B200 and H100 LLM and image-generation workloads under `sync`, `jitter`, and `indep` cluster scaling, optimizing both 20 K REBCO toroids and 4.2 K compact NbTi solenoids.
2. **Bottom-up vs. built-magnet cost gap**, calibrated against 34 built superconducting solenoids (Green & Strauss, 2007).
3. **REBCO transverse delamination mitigation**, verified against 3D Code_Aster Phase B2 mechanics within 1.3 % ($\sigma_r$) and 0.2 % ($\sigma_z$).
4. **3D FiQuS `Pancake3D` quench verification**, resolving an anomalous 0.18 s inductive-ramp decay to 104-mm solid RRR=100 copper terminal sleeves and extracting exact Gmsh MSH 4.2 per-turn azimuthal normal-zone propagation velocities (NZPV).

Across both synthetic and measured workloads, 20 K REBCO toroids lose to supercapacitors in every tested case (`$16.5–27.3M` vs. `$8.8–18.3M`). More decisively, a compact 4.2 K NbTi solenoid narrowly loses to supercapacitors on the conservative synthetic trace even at `1.0×` bottom-up hardware pricing (`$18.4M` vs. `$18.3M`; after the audit corrections it loses on both duties and all three converter bases by `$0.15–1.16M`). **Re-optimizing the NbTi solenoid directly on the 12 measured Elsayed et al. (2026) traces widens the gap: NbTi loses to supercapacitors in 16 of 16 measured runs (`12 split + 4 shared DC-bus`) even with a `$0` magnet**, because real 63–69 % lower cycling throughput erases SMES's cycle-life advantage. With median built-magnet pricing (Green & Strauss, 2007), NbTi costs `$28.4–38.8M` (`3.5×–7.2×` supercapacitors).

---

## 1. System Architecture and Economic Framework

All competing storage technologies are sized on an identical 20 MW AI cluster duty through a first-order low-pass + ramp-rate controller (`fc = 0.2 Hz`, `ramp = 10 MW/s`, rack capacitors enabled; ERCOT-compliant variant at `fc = 0.05 Hz`). Hardware costs share one accounting layer (`integrated/model.py`, `integrated/architectures/common.py`): identical power-conversion $/kW, controls, balance-of-plant contingency, cryostat $/m², Carnot-scaled cryocooler capital and wall-plug power, and 20-year 2 %/yr O&M.

| Architecture (Synthetic Central Duty: 19.7 MJ, 16.9 MW, 22.9 GWh/yr) | 20-yr TCO (`split` basis) | Magnet + Cryostat TCO | Converter + Ops TCO | Built-Magnet Median TCO (Green–E) |
|---|---:|---:|---:|---:|
| **REBCO toroid (20 K, 6.0 T)** | **$27.3M** | $14.2M | $13.1M | — |
| **Compact NbTi solenoid (4.2 K, 5.5 T, CFRP band)** | **$18.4M** | $1.0M | $17.4M | **$44.9M** |
| **Substation supercapacitor ($12k/kWh, $k=1.5$)** | **$18.3M** | $7.1M (bank) | $11.1M | — |
| **Dedicated LFP ($k=1.0$ / $k=1.25$)** | $48.2M / $24.5M | — | — | — |
| **Shared LFP battery (marginal, $k=1.13$)** | **$9.4M** | — | — | — |

The central economic lesson is structural: **the power converter and 20-year electricity/O&M already consume `$11–17M` (`split` basis)**, leaving almost no headroom for magnet capital cost. On a shared DC bus (`dcbus`), both NbTi and supercapacitors drop by ~$8.8M (`$9.6M` vs. `$9.5M` on the central duty; `$11.1M` vs. `$10.2M` on the compliant duty), preserving the same narrow margin in favour of supercapacitors.

Across 34 built superconducting solenoids (Green & Strauss, 2007, CPI-adjusted to 2026), a ~100 MJ magnet has a 90 % prediction interval of **`$6.0M–$100.5M`** (median **`$24.6M`**) against the bottom-up estimate of `$0.9M`. Across all six duty × converter-basis combinations, the NbTi break-even magnet cost falls in the bottom `0.1 %` of the built-magnet distribution.

---

## 2. Measured 20-ms 8-GPU Telemetry Replay (Elsayed et al., 2026)

Synthetic training-load models typically assume deep, regular iteration troughs (`19.7 MJ`, `16.9 MW`, `22.9 GWh/yr`). To test sensitivity against real hardware telemetry, we replayed four 20-ms, 15-minute 8-GPU node recordings from Elsayed et al. (*Scientific Data*, 2026, DOI `10.1038/s41597-026-07496-6`; raw CSVs kept outside the repository per CC BY-NC-ND 4.0) through `integrated/economics/measured.py` and `measured_nbti.py` under three facility-level aggregation assumptions:
- **`sync`**: all ~1,500 nodes run in lockstep (upper bound on swing);
- **`jitter`**: 32 node groups with 50 ms Gaussian phase jitter;
- **`indep`**: 32 node groups with uniform random phase offsets (lower bound).

*(Note: auditing `measured.py` caught a silent regex defect where `gpu*_Power_TDP` percentage columns matched the power filter alongside `gpu*_power_W`; adding `tdp` to the exclusion pattern and regression-testing in `tests/test_measured.py` resolved it.)*

### Key Telemetry Findings
1. **Real 8-GPU LLM workloads are markedly less severe than the synthetic baseline.** Even under lockstep `sync` scaling, B200 (seq 2048/4096) and H100 (seq 2048) LLM traces exhibit **38–46 % smaller energy swings** (`10.7–12.2 MJ` vs. `19.7 MJ`), **45–51 % lower peak buffer power** (`8.3–9.2 MW` vs. `16.9 MW`), and **63–69 % lower annual cycling throughput** (`7.2–8.5 GWh/yr` vs. `22.9 GWh/yr`).
2. **Facility synchronization dominates workload architecture.** Adding 50 ms Gaussian jitter changes energy and cost by `< 4 %` (the 0.2 Hz filter already attenuates >5 Hz edges), whereas independent jobs (`indep`) collapse storage energy by 5×–7× (`1.7–2.8 MJ`) and keep 5-second grid swings at `2.4–3.8 MW` (already compliant with ERCOT's 10 MW rule).
3. **Lower throughput shifts electrochemical economics sharply.** Because real throughput is 2.7–3.2× lower than synthetic, dedicated LFP ($k=1.25$) beats the REBCO toroid in 12/12 measured cases (`$11.8–16.4M` vs. `$16.5–20.1M` under `sync`/`jitter`), and shared LFP ($k=1.13$) costs `$3.1–3.7M`.

### NbTi Solenoid vs. REBCO Toroid vs. Supercapacitor on Measured Traces

Running the exact same `archs.evaluate_solenoid` differential-evolution optimizer (`integrated/economics/measured_nbti.py`, CFRP hoop band) across all 12 measured duties (`split`) and all 4 lockstep `sync` duties on a shared DC bus (`dcbus`) settles the central architectural question:

| Workload (Elsayed et al., 2026) | Scaling / Basis | $E_{\text{range}}$ (MJ) | Thru (GWh/yr) | NbTi bottom-up ($M) | Supercap $k=1.5$ ($M) | NbTi − SC ($M) | Break-even mag. factor | NbTi Green–E median ($M) | REBCO toroid ($M) | Shared LFP ($M) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Synthetic central** | — / `split` | **19.7** | **22.9** | **18.4** | **18.3** | **+0.15** | **0.89×** | **44.9** | **27.3** | **9.4** |
| B200 LLM seq2048 | `sync` / `split` | 12.2 | 8.23 | **9.82** | **8.95** | **+0.87** | $< 0$ | 32.55 | 17.16 | 3.63 |
| B200 LLM seq2048 | `sync` / `dcbus` | 12.2 | 8.23 | **5.69** | **4.83** | **+0.86** | $< 0$ | 28.48 | — | — |
| B200 LLM seq2048 | `indep` / `split` | 1.7 | 1.31 | **2.84** | **1.73** | **+1.10** | $< 0$ | 8.71 | 4.04 | 0.46 |
| B200 LLM seq4096 | `sync` / `split` | 11.9 | 8.46 | **10.02** | **9.14** | **+0.88** | $< 0$ | 33.07 | 17.16 | 3.74 |
| B200 LLM seq4096 | `sync` / `dcbus` | 11.9 | 8.46 | **5.78** | **4.89** | **+0.88** | $< 0$ | 29.64 | — | — |
| H100 LLM seq2048 | `sync` / `split` | 10.7 | 7.20 | **10.30** | **9.21** | **+1.08** | $< 0$ | 32.83 | 17.08 | 3.12 |
| H100 LLM seq2048 | `sync` / `dcbus` | 10.7 | 7.20 | **5.86** | **4.78** | **+1.08** | $< 0$ | 28.39 | — | — |
| B200 Image gen | `sync` / `split` | 14.1 | 2.35 | **12.15** | **9.86** | **+2.29** | $< 0$ | 38.83 | 20.08 | 1.07 |
| B200 Image gen | `sync` / `dcbus` | 14.1 | 2.35 | **6.75** | **4.45** | **+2.31** | $< 0$ | 32.02 | — | — |

**Decisive result:** Even at `1.0×` bottom-up hardware pricing (and even on a shared DC bus), the compact NbTi solenoid loses to supercapacitors in **16 of 16** measured runs (`+$0.85M` to `+$2.31M`). In every measured run, even a free (`$0`) superconducting magnet loses, because fixed cryocooler, control, and converter overhead exceeds the entire supercapacitor TCO.

---

## 3. Resolving REBCO Transverse Delamination Tension (~40 MPa)

In 3D Code_Aster contact mechanics (`sim/phaseB2_aster/RESULTS.md`), the 20 K epoxy-impregnated REBCO winding pack bonded inside a 20 mm 316LN steel four-sided box case developed **~40 MPa tape-normal radial tension ($\sigma_\rho$)** and **47–50 MPa axial tension** (60 % of nodes > 10 MPa) — squarely inside the 10–50 MPa delamination failure band of coated REBCO tape.

To isolate the mechanism and quantify engineering mitigations, we built an axisymmetric orthotropic thermo-elastic + Lorentz quadratic FE solver (`sim/phaseD_solenoid/delamination.py`, `ElementQuad2` in `scikit-fem`), verified against two independent analytic benchmarks:
- Uniform free thermal contraction: max stress $4.0\times 10^{-11}\text{ MPa}$.
- Two-ring bonded Lamé shrink-fit exact $\sigma_r(r)$: relative error **$3.18\times 10^{-5}$**.
- Cross-code benchmark against 3D Code_Aster Phase B2: combined $\sigma_{r,\max} = 38.50\text{ MPa}$ vs. `39 MPa` (**1.3 %**), $\sigma_{z,\max} = 47.10\text{ MPa}$ vs. `47 MPa` (**0.2 %**), volume $>10\text{ MPa} = 56.2\%$ vs. `~60%`.

| Configuration (Phase B2 REBCO pack, 293→20 K + 8 T Lorentz) | $\sigma_{r,\max}$ (MPa) | $\sigma_{r,\min}$ (MPa) | Pack $\sigma_{\theta,\max}$ (MPa) | Delamination Risk? |
|---|---:|---:|---:|---|
| Bonded 4-sided 316LN box, unfilled epoxy ($\varepsilon_r = -4.0\times 10^{-3}$) | **+38.50** | −4.11 | 108.4 | **High (56 % > 10 MPa)** |
| Bonded 4-sided 316LN box, steel-matched filler ($\varepsilon_r = -2.9\times 10^{-3}$) | **+14.42** | — | 109.6 | **Persists (Lorentz pull-off)** |
| Bonded radial walls only (axial PTFE slip) | +37.14 | −37.25 | 144.4 | High |
| Outer wall bonded only (inner + axial slip) | +16.10 | −28.33 | 187.8 | Persists (cool-down pull) |
| **Full release / dry-wound + 20 mm 316LN overband (0 / 200 MPa preload)** | **−0.43 / −0.50** | −20.9 / −27.1 | **169.2 / 111.4** | **Eliminated (strictly compressive)** |
| **Full release / dry-wound + 20 mm T800 CFRP overband (0 / 200 MPa preload)** | **−0.41 / −0.49** | −18.3 / −27.9 | **189.7 / 126.2** | **Eliminated (strictly compressive)** |

**Design takeaway:** Matching epoxy CTE to steel eliminates cool-down tension (`41.5 → 1.1 MPa`), **but is insufficient on its own** if the inner steel wall remains bonded, because outward Lorentz expansion pulls the inner turns in `14.4 MPa` radial tension. Only a full release/slip liner (or dry/wax winding) reacted by an external 316LN or CFRP overband guarantees strictly compressive $\sigma_r \le -0.41\text{ MPa}$ everywhere while cutting pack hoop stress by 39–60 % (trading delamination risk for cyclic fretting that requires pancake coupon testing).

---

## 4. 3D Quench Propagation (FiQuS `Pancake3D`): Sleeve-Eddy Root Cause and Verified MSH 4.2 NZPV

Two modelling anomalies previously prevented using the Phase C 3D FiQuS quench runs (`sim/phaseC_quench/`) quantitatively:
1. **Unexplained `0.18 s` inductive decay and 12× low inductance:** Ramp tests varying `terminalContactLayer.resistivity` from `1e-9` to `3e-3 Ω·m` recovered the analytic 6-turn inductance (`4.9 → 54–58 µH` vs. `57.1 µH` Grover), but left an invariant `0.18–0.19 s` exponential decay and only `6–10 µΩ` series resistance.
2. **Broken MSH 4.2 NZPV extraction:** `nz_length.py` failed to parse Gmsh MSH 4.2 entity-block `$ElementNodeData` files.

Direct inspection of `st_1e-3.msh` and `st_1e-3.pro` resolved Anomaly #1: FiQuS `Pancake3D` builds `innerTerminal` (`1000006`) and `outerTerminal` (`1000007`) as **104-mm-tall, 360° solid RRR=100 copper cylindrical sleeves** spanning the full airbox height (`±102 mm`, $A \approx 208\text{ mm}^2$, $R_{\text{sleeve}} \approx 4.1\,\mu\Omega$, $\tau_{\text{sleeve}} \approx 0.18\text{ s}$), coupled to the winding via solid copper `transitionNotch` bridges (`1000004`, `1000005`) that bypass `terminalContactLayer` for transport current. (Documented as upstream issue packet #6 for CERN STEAM FiQuS.)

Rewriting `nz_length.py` for Gmsh MSH 4.2 entity blocks with strict winding-hexahedra filtering (`1000000..1000003`) and exact 6-tetrahedron volume integration (`tests/test_nz_length.py`) separated single-turn azimuthal propagation from radial turn-to-turn spread across the 0.1 mm Kapton:

| FiQuS `Pancake3D` Case | Azimuthal NZPV, fastest turn (m/s) | Total-volume equiv. speed (m/s) | Turns ignited ($T > 35\text{ K}$) | Peak $T$ in `.pos` (K) |
|---|---:|---:|---:|---:|
| `a_ins_3p2_m200` (insulated, 3.2 mm² Cu, shorted `1e-9 Ω·m` terminals) | **0.223** | 1.19 | 6 of 6 | 396 (239 K hybrid) |
| `a_ins_3p2_res_term` (insulated, 3.2 mm² Cu, **corrected `1e-3 Ω·m` terminals**) | **0.336** | 1.71 | 6 of 6 | 400 (**224 K hybrid**) |
| `b_ins_1p0_m200` (insulated, ~1.0 mm² Cu, heater) | **0.592** | 2.66 | 4 of 6 (in 14 ms) | 413 |
| `a_defect` (insulated, 3.2 mm² Cu, natural defect) | **0.190** | 0.94 | 6 of 6 | 401 (229 K hybrid) |
| `c_NI_3p2_m200` (metal-insulated, 3.2 mm² Cu) | recovers (max arc 5.5 cm) | — | 2 of 6 | 56.4 |

Removing the `1e-9 Ω·m` terminal contact short detects 14.5 ms earlier (`73.5` vs `87.9 ms`), speeds up per-turn azimuthal NZPV by +51 % (`0.336` vs `0.223 m/s`), and lowers the hybrid hot spot by 14.8 K (`223.9` vs `238.6 K`) — confirming that the `3.2 mm²` Cu design still exceeds the 150 K limit even with non-shorted terminals. Dividing total normal-zone volume by one-turn cross-section overstates single-turn NZPV by ~5× because radial heat transfer across the 0.1 mm Kapton ignites 5–6 adjacent turns within 0.35–0.7 s.

---

## 5. Limitations and Highest-Value Experiments

No numerical check substitutes for hardware validation. Four physical measurements would decisively close the remaining uncertainty:
1. **Vendor budgetary quotes** for a ~50–100 MJ 4.2 K NbTi solenoid, bi-directional MVA converter, and substation supercapacitor bank.
2. **Multi-rack (≥10 MW) AI cluster power telemetry** at ≤20 ms sampling to replace the single-node `sync`/`jitter`/`indep` scaling assumption.
3. **A two-month shallow-cycle aging cell test** ($\Delta V / V \approx 5\text{–}15\%$) to pin down the supercapacitor/LFP fade exponent $k$.
4. **A cyclic pancake mechanical coupon test** on dry/slip-lined REBCO with external overbanding to verify fretting endurance across $5\times 10^7$ cycles.
