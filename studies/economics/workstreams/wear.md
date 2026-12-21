# Workstream: shallow-cycle wear (supercap and shared LFP)

Code: `src/smes/integrated/economics/ws_wear.py`. Run: `W.main(output_dir=...)` writes `ws_wear.json` (about 7 min).
Input labels: **sourced** (with a citation), **judgement**, **guess**.

## Bottom line

- Any wear process that scales with charge passed dominates at 0.5–5 % swings. So the effective depth exponent is **k ≈ 1.00–1.03** (p5–p95) unless less than about 1 % of the datasheet cycle wear is throughput-proportional. The physics does not support "shallow cycles are free". The real unknown is not k but the **throughput share w**: what fraction of the datasheet's 10⁶-cycle wear is extra over float aging at the same voltage and temperature.
- With the mechanism model, supercaps on the central duty cost **$17.6M median (p5–p95 $16.5–18.6M)**. SMES costs $18.84M, so **SMES − supercap = +$1.2M (p5–p95 +$0.2 to +$2.4M)**. SMES is cheaper in **5 %** of samples, all from the corner where every wear input is pessimistic (N_full 5×10⁵, 7-yr calendar, pure throughput wear, high cycling excess: $20.0M).
- On the compliant duty the gap is **+$3.3M (p5–p95 +$2.4 to +$4.5M)**, and SMES is never cheaper.
- **Shared LFP:** the duty is about 710 full-equivalent cycles per year on a 40 MWh site battery. The cost is $3.2M / $5.5M / $11.4M / $32M if a shallow cycle does 2 % / 10 % / 30 % / 100 % of the per-FEC wear of a full cycle. Break-even with the supercap ($17M) is r ≈ 0.5. **Citation check (Dec 12):** the LFP evidence does not support a low r (see Data below), so the honest range is r = 0.05–1, **$4–32M**: the shared battery is cheapest only if shallow LFP cycles are at least about 2× gentler per FEC than full ones, which is unmeasured.
- The decisive experiment costs about **$150–250k** and takes **9–12 months**. It measures w directly by cycling cells on the real trace next to floated controls held at the same voltage and core temperature.

## 1. Physics

### EDLC (activated carbon, acetonitrile/TEABF₄)

| Mechanism | Driver | Depth dependence |
|---|---|---|
| Electrolyte oxidation at the positive electrode, and reduction at the negative. Produces gas (H₂, CO₂, propene/acetamide fragments), solid products block pores, and capacitance and ESR fade. This is the main aging route. | Electrode potential (Arrhenius-like, about ×2 per +0.1–0.2 V per cell) and temperature (about ×2 per +10 K) | None directly: **time at voltage**. Cycling lowers the mean voltage, so it is gentler than float at V_max. |
| Self-heating | I²R from RMS current | None. It depends on RMS current, which the duty sets regardless of how deep each swing is. Already in the model through core temperature. |
| Electrode "breathing": carbon expands and contracts by about 1–2 % with charge (dilatometry, Hahn et al. 2006), cycling the binder and current-collector interface | Strain per cycle, roughly proportional to the charge swing | Fatigue-like: damage per cycle ∝ (ΔQ)^m with m about 2–4 for polymers and interfaces, and possibly an endurance limit. At 1 % depth this is about 10⁻⁴–10⁻⁸ of a full cycle: negligible. |
| Ion transport and trapping in micropores, and local side reactions during charge transfer ("cycling is worse than float at the same V and T": Kreczanik/Venet et al. 2013; El Brouji et al. 2009) | Charge throughput, current density | Proportional to charge passed, **k = 1**. Recovers partly during pauses (Briat et al. 2010; Ayadi et al.) |

What a mechanism model predicts: damage per cycle = w·D + (1−w)·D^m, plus time-at-voltage and temperature. For D ≤ 5 % and m ≥ 2, the linear term wins whenever w > D^(m−1), or about 1 %. **A Miner D^−k law with one exponent is the wrong form.** It is the sum of a k = 1 term and a steep term, and at these depths it behaves like k = 1 scaled by w. The old k = 1.5 and k = 2 hypotheses correspond to w ≈ 0, which is the "fatigue" bound below.

Calibration (in code): the datasheet says 10⁶ full cycles, V_R ↔ V_R/2 at 25 °C (sourced: vendor datasheets, as in `ASSUMPTIONS.md`). The test protocol is assumed to run one cycle every about 30 s with about 15 K of self-heating (guess). On those assumptions the test spends only **7.5 %** of life on calendar aging, so about 1.08×10⁶ full cycles' worth of the wear is extra from cycling. That extra is split as w (throughput) and 1−w (fatigue).

### LFP

- SEI growth is mostly calendar (time, SoC, temperature), with a smaller term proportional to throughput. Particle cracking and the resulting SEI regrowth scale steeply with depth. Graphite staging transitions near certain SoC values add damage at specific depths.
- Data: Naumann, Spingler and Jossen 2020 (J. Power Sources 451, 227666; [record](https://portal.fis.tum.de/en/publications/analysis-and-modeling-of-cycle-aging-of-a-commercial-lifepo4graph/)) report the opposite of what this section first said: in their abstract, **shallow cycles around medium state of charge caused unexpectedly large capacity loss**, part of it reversible (Spingler et al., JES 2020, recover much of it with a hold at 0 % or 100 % SoC). The earlier version of this note, written from memory, said shallow mid-SoC cycles age much less; that was wrong. Preger et al. 2020 (J. Electrochem. Soc. 167, 120532) find LFP is the least sensitive chemistry to DOD and C-rate. Ecker 2014 and Schmalstieg 2014 find shallow cycles gentler per FEC for NMC, which is a different chemistry (not re-checked). I could not extract a 0.1 %-depth point from any of these. **r is unmeasured; 0.05–1 is the defensible range, and r > 1 cannot be ruled out for LFP at mid-SoC.**
- Why the old LFP result swung from $4.5M to $29M: D was measured against 40 MWh, so D is about 10⁻⁴. Then D^−0.25 alone is a factor of about 10. The exponent law extrapolates three decades past any data. A per-FEC ratio r is the honest parameterisation.

## 2. Data

| Source | What it gives | Usable for k? |
|---|---|---|
| Vendor datasheets (Maxwell/UCAP, Skeleton, Eaton): 10⁶ cycles, V_R ↔ V_R/2, 25 °C; end of life at −20 % C or +100 % ESR | Full-depth anchor | Anchor only |
| Weingarth, Foelske-Schmitz & Kötz 2013, J. Power Sources 225:84, "Cycle versus voltage hold" (voltage hold ages faster than cycling to the same peak voltage; replaces a "Kötz 2010, JPS 195:923" citation that does not exist); Ruch et al. 2010 (verified), Electrochim. Acta 55:4412 (aging vs voltage, acetonitrile) | Voltage and temperature mechanisms; gas and pore blocking | Calendar law |
| Bohlen, Kowal, Sauer 2007, J. Power Sources 172/173 (Parts I and II) | Aging model in V and T; cycling treated through time at voltage | Supports a large calendar share |
| Kreczanik, Venet et al., IEEE Trans. Ind. Electron. 61(9):4895–4902, 2014 (online 2013; verified) ([HAL hal-00947824](https://hal.archives-ouvertes.fr/hal-00947824)) | Cycling ages faster than float at the same V and core T; an aging law in V, T and I_rms | Gives sign of w > 0; magnitude not extracted (full text not read) |
| El Brouji et al. 2009, IEEE TVT; Briat et al. 2010, Microelectron. Reliab. 50:1796 | Calendar vs power-cycling contributions; recovery in pauses | Qualitative |
| Metrology & Meas. Syst. 2016 ([PDF](https://www.czasopisma.pan.pl//Content/106342/PDF/10.15.15mms-2016-0038%20paper%2003.pdf)) | ESR linear in cycles at 75 % and 100 % energy depth; super-linear at 100 % | Two depths, both deep |
| Wind-pitch field use (vendor claims of 10+ yr) | Survival, not fade-vs-depth data | No |

**Finding: there is no published EDLC fade data below about 50 % depth.** The k value cannot be fitted from public data. Any "fitted k" would be an extrapolation. The model therefore samples w (uniform 0–1, judgement) and reports the resulting **k_eq = 1.00 / 1.00 / 1.03 (p5/p50/p95)** between 0.5 % and 5 % depth.

## 3. Model and results

Damage rate (per year) = calendar(V(t), T_core) × (1 + a·I_rms/(I_pk/2)) + Σ_rainflow [w·D_q + (1−w)·D_q^m] / N_exc × f(V̄, T).

- Calendar: the same anchor as `ai_smoothing.SC` (sourced).
- a: extra cycling penalty over float driven by RMS current, 0–0.5 (guess).
- D_q: charge depth of each rainflow cycle against the window charge.
- f(V̄, T): scales the cycling excess like the side reactions (judgement).

The sizing and cost loop copies `ai_smoothing.supercap`. Samples: N_full 5×10⁵–2×10⁶ log-uniform, L_cal 7–15 yr (both sourced ranges), w 0–1, m 2–4 (judgement), a 0–0.5 (guess). There are 120 samples.

| Central duty, $12k/kWh | TCO | Life | Cycle share | Bank oversize |
|---|---|---|---|---|
| Old law: voltage only / k2 / k1.5 / k1 | 16.22 / 16.40 / 17.03 / 18.34 | | | |
| Pure fatigue (w = 0) | $16.31M | 28.2 yr | 19 % | 7.3× |
| Mechanism, central (w 0.5, m 3, a 0.25) | $17.61M | 20.3 yr | 50 % | 6.8× |
| Pure throughput (w = 1) | $18.29M | 18.0 yr | 62 % | 8.3× |
| Worst corner | $20.04M | 9.8 yr | 70 % | 8.3× |
| **Monte Carlo p5 / p50 / p95** | **16.47 / 17.62 / 18.64** | | | |
| **SMES − supercap** | **+0.20 / +1.22 / +2.37** | P(SMES cheaper) 5 % | | |

Median cycle depth is about 1.2–1.5 % of charge; the largest single swing is 8–9 %. Compliant duty: supercap $17.6 / 18.8 / 19.7M, gap **+$2.4 / +3.3 / +4.5M**.

Reading: the mechanism model reproduces the old k = 1 to k = 1.5 band. The pure-fatigue bound matches the old k ≥ 2 and voltage-only answers. SMES still loses unless every wear input is pessimistic at once.

## 4. Decisive experiment (lab-ready)

**Question:** On the real rack-smoothing trace, what fraction of capacitance and ESR fade is beyond floated twins held at the same voltage history average and core temperature? That fraction gives w directly.

- **Cells:** 3,000 F / 2.7–3.0 V large cells from the bank's intended vendor (Skeleton SCA3200 class or Maxwell BCAP3000), one production lot, 40 cells, about $60 each.
- **Groups (n = 8 each):**
  1. Trace: the `make_duty` central supercap current, scaled per cell, looped.
  2. Trace ×2 in amplitude (tests depth scaling; with w the fade doubles, with fatigue it rises about 8×).
  3. Float at the trace's time-averaged V^p_cal-equivalent voltage, heated to the matched core temperature.
  4. Float at V_max of the trace.
  5. Datasheet full cycles, V_R ↔ V_R/2: ties the lab to the 10⁶ anchor.
- **Rig:** 40-channel bipolar cycler at ±300 A with ≥1 kHz control (Digatron/Arbin class, or rented time at a battery lab). Thermocouples bonded to the can, plus core-temperature estimates from ESR. Chambers held at 45 °C and 60 °C (two temperatures check that Arrhenius acceleration is valid; the 25 °C service case is reached by the fitted activation energy).
- **Readouts:** weekly C and ESR by datasheet method, EIS at 3 SoCs, can bulge and gas pressure at the end. Teardown of 2 cells per group (SEM/BET of the positive electrode).
- **Duration and statistics:** At 60 °C, calendar fade is about 16× the service rate, so 9 months covers about 12 service-years at the trace voltage. Cell-to-cell scatter is about 2–3 % in fade rate (judgement). With n = 8, the trace-vs-float fade difference resolves to about ±10 % of the float rate (95 %). That is enough to separate w < 0.1 from w > 0.5.
- **Validity:** Temperature acceleration is valid only if the 45 °C and 60 °C activation energies agree (checks for no change of mechanism). Pauses must not be removed from the trace, because recovery is real. Voltage is not raised to accelerate: that would inflate the calendar term the study is trying to separate.
- **Cost:** cells $3k, cycler time and chambers $80–150k, analysis and teardown $40–60k, staff 0.5 FTE. Total about **$150–250k** over 9–12 months.
- **What flips the decision:**
  - If the trace group fades faster than float by more than about 1.5× the full-cycle anchor implies (w > 1 and a > 0.5 equivalent), *and* the 7-yr calendar is confirmed, supercaps rise to about $20M, and SMES (at $18.8M) wins on the central duty.
  - If trace fade is within about 20 % of float, the supercap is about $16.3M and the gap is about $2.5M.
  - Any result inside those bounds keeps supercaps cheaper.
  - A 4-week pilot with groups 1 and 3 at 60 °C costs about $30k and already bounds w to about ±0.3.

## Integration

1. Add `ws_wear` to `cli.py` study registry (owner of cli.py).
2. In `ASSUMPTIONS.md`, replace the row "Depth exponent k (guess)" with: "Throughput share w of cycling excess (unmeasured, 0–1); k_eq ≈ 1 at 0.5–5 % depth (mechanism argument)". Add the LFP "shallow per-FEC ratio r 0.05–0.3 (judgement)".
3. In `RESULTS.md` "Supercap wear", add the mechanism rows and the gap +$1.2M (p5–p95 +$0.2 to +$2.4M). Replace the shared-LFP $29/9.4/4.5M with $4–11M (r 0.05–0.3), with $32M at r = 1 as the bound.
4. Optional: move `supercap_mech` into `ai_smoothing` as a fifth hypothesis "mech" so `global_sensitivity` samples w instead of k.

Caveats: the datasheet test period and self-heating (30 s, 15 K) are guesses; at 60 s and 25 K the calendar share of the anchor roughly doubles to about 15 % and the excess shrinks by about 8 %. The Kreczanik magnitude was not extracted. SMES costs are taken from `evidence/alternatives.json` and not re-optimised. The LFP r range is judgement from papers whose shallowest points are deeper than this duty.
