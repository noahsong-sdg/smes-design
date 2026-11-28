# L09 Hybrid storage: SMES fast + supercap/battery slow

**Claim.** SMES takes the high-frequency, high-cycle part of the AI-training storage duty and a supercap or battery takes the slow energy. That should beat the best single technology on TCO (ai_smoothing) and on mass (orbital_dc).

**Kill criterion (fixed before computing).** The lever is killed unless the best SMES hybrid (any fc, SMES + supercap/LTO/LFP) beats the best single technology by >= 5 % at central supercap aging (k = 1.5), and still wins at k = 1.0 and k = 2.0. If a hybrid with no SMES in it does as well, then the split is what helps and SMES is not the reason.

## Method (`hybrid.py` -> `hybrid.json`, `hybrid.png`)
- **Load trace.** Regenerated exactly as in `load_profile.py`: seed 42, 1 kHz, 20 min, 20 MW swing, checkpoints and a restart. The total storage power comes from the same grid controller (0.2 Hz low-pass, 10 MW/s ramp limit, SoC feedback) acting on an ideal store. That reproduces 20.2 MJ used, matching `out/load_profile.json`.
- **Scaling.** The energy and power margins (x1.98 and x1.12) map the trace onto the 40 MJ / 20 MW spec, and they are applied identically to every device.
- **Spectral split.** slow = causal first-order low-pass at fc; fast = total − slow. Each device gets its own converter, so the total PCS rating is the sum of the two peaks.
- **SMES share.** Sized with `integrated/model.py` (read-only), with E_usable and P from the fast share. The AC-loss duty multiplier comes from rainflow of the actual current history; the pure case gives 0.0096 vs the 0.012 baseline. Each share is optimised by DE (popsize 14, maxiter 120). My DE re-runs of the pure designs reproduce optimize.json: $27.07M vs $26.98M, and 43.9 t vs 43.2 t. Weld fatigue keeps the model's 5 M full swings/yr convention.
- **Competitors.** Each bank is oversized, and the oversize that minimises TCO (ground) or mass (orbit) is chosen. Life comes from Miner's rule on the rainflow depth spectrum of the bank's own energy trace plus calendar aging. Replacements are launched mass in orbit.
  - **Supercap.** Maxwell BMOD0063 module: 2.3 Wh/kg and 1,700 W/kg usable. Cycle life is 1 M full cycles, with N = N_full·D^-k and k = 1/1.5/2 (`aging.py`). Calendar life is 10 yr at 2.7 V and 25 C, doubling per 0.15 V of derating. Derating to 2.5/2.3 V is allowed, with energy and power scaling as V². Price is $12 k/kWh system (band from COMPETITIVE-ANALYSIS) and $150/kW, plus 15 % BOP.
  - **LTO.** Toshiba SCiB 20 Ah: 46 Wh in 515 g, or 89 Wh/kg cell. Rated 20,000 cycles. Pack factor 0.7 and 10C are ASSUMED. $700/kWh.
  - **LFP.** CATL 280 Ah: 896 Wh, 5.4 kg, 6,000 cycles. Pack factor 0.7 and 4C are ASSUMED. $250/kWh.
  - **Battery depth exponent.** k = 1 (Ah-throughput) is ASSUMED.

## Results (central case, k = 1.5)
| | pure SMES | pure supercap | pure LTO | pure LFP | best SMES+supercap (fc) | best supercap+LTO |
|---|---|---|---|---|---|---|
| ai_smoothing TCO $M | 27.1 | **8.1** | 32.3 | 38.2 | 20.9 (3 Hz) | 8.4 |
| orbital_dc mass t | 43.9 | **32.9** | 216 | 398 | 36.4 (0.3–0.5 Hz) | 34.4 |

- **The SMES + battery hybrids are worse than pure SMES at every fc.** Batteries cannot take even the slow share: there are ~10⁷ shallow cycles a year, and the slow share still needs 5–18 MW.
- **SMES + supercap beats pure SMES**: by 23 % on TCO at fc = 3 Hz, and by 17 % on mass at fc = 0.3–0.5 Hz in orbit. The reason is that it shrinks the SMES, not that the two devices complement each other. On the ground the TCO falls steadily as fc rises, towards pure supercap. The SMES has a fixed floor of PCS, cryo, leads and controls ($13.5M even at 2.9 MJ).
- **Pure supercap is cheaper or lighter than the best SMES hybrid**: by 2.6x on the ground, and by 10 % in orbit. Once oversizing for life and voltage derating are included, the orbital supercap is 32.9 t, about 1.2 kJ/kg system. That is not the 7–10 kJ/kg module figure: it is power-limited, derated to 2.3 V, and oversized 3x. So SMES (0.9 kJ/kg) is closer than the brief's baseline suggests.
- **Supercap k sensitivity** (best SMES+supercap vs pure supercap):

| app | k = 1.0 | k = 1.5 | k = 2.0 |
|---|---|---|---|
| ai_smoothing, $M | 25.3 vs 13.6 | 20.9 vs 8.1 | 20.1 vs 7.3 |
| orbital_dc, t | **42.5 vs 123** | 36.4 vs 32.9 | 27.8 vs 20.0 |

  At k = 1, only the orbital hybrid wins, and it wins big. Fast shallow-cycle fade makes the pure supercap oversize hugely. The hybrid moves the cycle count onto the SMES, which does not wear out.
- **Cross-check.** The repo's Monte Carlo puts the supercap at $21.4M (P50, with a sine-equivalent aging approach and downtime). Even at that price the best hybrid ($20.9M) is only 2 % better, below the 5 % bar, and its own supercap share would rise under that method too.

## Verdict: KILLED
The hybrid does not beat the best single technology at central assumptions in either application, so it fails the kill criterion.
- **ai_smoothing**: it loses 2.6x to pure supercap at every k.
- **orbital_dc**: it loses 10 % at k = 1.5 and 39 % at k = 2.

It survives in only one narrow form: in orbit, it hedges against fast supercap fade (k ≈ 1). There, SMES at fc ≈ 0.3–0.5 Hz with a supercap slow share is the lightest option, at 42 t vs 123 t. Mixing technologies is not the source of the gain: a supercap + LTO hybrid lands within 5 % of pure supercap.

Model limits:
- DE noise is about 2 %.
- The weld-fatigue convention is conservative for the small fast-share SMES. L07 (cycle life) may move this.
- The space constants are ASSUMED (model.py).
- The battery pack factors and C-rates are ASSUMED.

## What it would take to test for real
1. **Measure the supercap depth exponent k**, which is decisive for orbit: cycle a few cells at 1–15 % depth for 10⁷ cycles, using this trace's fast-share depth spectrum.
2. **Get a vendor quote for a derated (2.3 V) multi-MW supercap system.**
3. **Get a flight-qualified mass for a 20 MW SiC converter.** Two converters cost the hybrid about 4 t at 5 kW/kg.
4. **Run a hardware-in-loop test of the two-converter crossover controller on the trace.**

Sources: [Maxwell BMOD0063 datasheet](https://mouser.com/datasheet/2/257/datasheet_bmod0063_1014696-1179787.pdf), [Toshiba SCiB](https://asia.toshiba.com/scib/), [CATL 280Ah spec (via ENF)](https://www.enfsolar.com/pv/storage-system-datasheet/13855), supercap price and aging sources in COMPETITIVE-ANALYSIS.md, and `aging.py`.
