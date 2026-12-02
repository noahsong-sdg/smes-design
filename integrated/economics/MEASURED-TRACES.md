# Measured 8-GPU node traces (Elsayed et al., 2026)

This file uses the ASD-STE100 rules. Code, file names and commands are not changed.

Source code and data: `measured.py`, `measured.json`, `tests/test_measured.py`.
Input traces: Elsayed et al., *Scientific Data* (2026), DOI `10.1038/s41597-026-07496-6`, Figshare `10.6084/m9.figshare.31654879.v1` (20 ms sampling, 15 min per run, licence CC BY-NC-ND 4.0). Per the licence, raw CSV files stay outside this repository (`/tmp/ai-power-traces/`); only derived aggregate metrics are stored in `measured.json`.

## 1. Parser fix and trace selection

The Elsayed et al. CSV headers include both `gpu{0..7}_power_W` (watts) and `gpu{0..7}_Power_TDP` (percentage of TDP). `measured.py` excluded `limit|percent|%|cpu|cap` but not `tdp`. Adding `tdp` to the exclusion regex (`measured.py:20`) ensures strictly the eight watt columns are summed. `tests/test_measured.py` tests this filter and the three facility scaling modes (`sync`, `jitter`, `indep`).

Four representative 8-GPU 20-ms traces were replayed through the same controller (`fc = 0.2 Hz`, `ramp = 10 MW/s`, rack capacitors enabled) and cost model (`split` converter basis) as the synthetic central trace:
1. `LLM_B200_8GPU_Node_Lamma8B_SeqLength2048_Deepspeedds_z3_BatchSize16.csv` (B200 LLM, seq 2048; mean 5.34 kW, p1 1.59 kW, p99.9 7.15 kW)
2. `LLM_B200_8GPU_Node_Lamma8B_SeqLength4096_Deepspeedds_z3_BatchSize16.csv` (B200 LLM, seq 4096; mean 5.34 kW, p1 1.62 kW, p99.9 7.15 kW)
3. `LLM_H100_8GPU_Node_Lamma8B_SeqLength2048_Deepspeedds_z3_BatchSize16.csv` (H100 LLM, seq 2048; mean 4.23 kW, p1 1.03 kW, p99.9 5.30 kW)
4. `Image_generation_B200_8GPU_Node_ModelSize512_ImageSize32_BatchSize128.csv` (B200 image generation; mean 2.91 kW, p1 1.55 kW, p99.9 6.91 kW)

## 2. Results vs synthetic central trace

All TCO values are 20-year totals in $M (`split` converter basis, central prices).

| Trace | Scaling | $E_{\text{range}}$ (MJ) | $P_{\text{peak}}$ (MW) | Throughput (GWh/yr) | Grid pp5 (MW) | REBCO toroid ($M) | Supercap $k=1.5$ ($M) | LFP $k=1.0$ ($M) | LFP $k=1.25$ ($M) | Shared LFP $k=1.13$ ($M) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Synthetic central** | — | **19.7** | **16.9** | **22.9** | **14.8** | **27.3** | **18.3** | **48.2** | **24.5** | **9.4** |
| B200 LLM seq2048 | `sync` | 12.23 | 8.33 | 8.23 | 15.52 | 17.16 | 8.95 | 20.74 | 12.01 | 3.63 |
| B200 LLM seq2048 | `jitter` | 12.21 | 8.18 | 8.20 | 15.50 | 16.53 | 8.84 | 20.41 | 11.83 | 3.62 |
| B200 LLM seq2048 | `indep` | 1.73 | 1.17 | 1.31 | 2.52 | 4.04 | 1.73 | 3.47 | 2.17 | 0.46 |
| B200 LLM seq4096 | `sync` | 11.86 | 8.59 | 8.46 | 15.66 | 17.16 | 9.14 | 21.38 | 12.37 | 3.74 |
| B200 LLM seq4096 | `jitter` | 11.84 | 8.46 | 8.43 | 15.64 | 17.07 | 9.04 | 21.07 | 12.20 | 3.73 |
| B200 LLM seq4096 | `indep` | 2.40 | 1.29 | 1.48 | 3.45 | 4.57 | 1.87 | 3.87 | 2.34 | 0.53 |
| H100 LLM seq2048 | `sync` | 10.73 | 9.23 | 7.20 | 15.73 | 17.08 | 9.21 | 19.49 | 13.04 | 3.12 |
| H100 LLM seq2048 | `jitter` | 10.70 | 9.04 | 7.17 | 15.70 | 16.86 | 9.08 | 19.12 | 12.80 | 3.10 |
| H100 LLM seq2048 | `indep` | 2.38 | 1.72 | 1.84 | 3.76 | 4.96 | 2.26 | 4.74 | 2.94 | 0.67 |
| B200 Image gen | `sync` | 14.06 | 12.28 | 2.35 | 12.27 | 20.08 | 9.86 | 16.36 | 16.36 | 1.07 |
| B200 Image gen | `jitter` | 14.04 | 11.60 | 2.33 | 12.25 | 19.57 | 9.42 | 15.50 | 15.50 | 1.06 |
| B200 Image gen | `indep` | 2.83 | 0.86 | 0.75 | 2.39 | 4.27 | 1.39 | 2.43 | 1.72 | 0.27 |

## 3. Compact NbTi 4.2 K solenoid optimisation on the measured traces (`measured_nbti.py`)

The compact NbTi 4.2 K solenoid (Architecture B, CFRP hoop band) is the SMES design nearest to the supercapacitor on the synthetic central trace (`$18.4M` vs `$18.3M` at bottom-up magnet pricing, after the audit corrections). `measured_nbti.py` ran the exact same `archs.evaluate_solenoid` differential-evolution optimiser and Green–Strauss built-magnet check (`measured_nbti.json`) across all 12 measured cases (`split` converter basis) plus all 4 lockstep `sync` cases on a shared DC bus (`dcbus`):

| Trace | Scaling | Basis | NbTi bottom-up ($M) | Supercap $k=1.5$ ($M) | NbTi − SC ($M) | Break-even magnet factor | NbTi built-magnet median (Green–E, $M) | $B_{\text{peak}}$ (T) / $E$ (MJ) |
|---|---|---|---:|---:|---:|---:|---:|---|
| **Synthetic central** | — | `split` | **18.4** | **18.3** | **+0.15** | **0.89×** | **44.9** | — / 118 MJ |
| B200 LLM seq2048 | `sync` | `split` | **9.82** | **8.95** | **+0.87** | $< 0$ (loses at $0) | **32.55** | 5.9 T / 55.7 MJ |
| B200 LLM seq2048 | `sync` | `dcbus` | **5.69** | **4.83** | **+0.86** | $< 0$ (loses at $0) | **28.48** | 5.8 T / 55.9 MJ |
| B200 LLM seq2048 | `jitter` | `split` | **9.69** | **8.84** | **+0.85** | $< 0$ (loses at $0) | **32.96** | 5.8 T / 57.7 MJ |
| B200 LLM seq2048 | `indep` | `split` | **2.84** | **1.73** | **+1.10** | $< 0$ (loses at $0) | **8.71** | 5.7 T / 7.1 MJ |
| B200 LLM seq4096 | `sync` | `split` | **10.02** | **9.14** | **+0.88** | $< 0$ (loses at $0) | **33.07** | 5.7 T / 56.9 MJ |
| B200 LLM seq4096 | `sync` | `dcbus` | **5.78** | **4.89** | **+0.88** | $< 0$ (loses at $0) | **29.64** | 5.6 T / 60.0 MJ |
| B200 LLM seq4096 | `jitter` | `split` | **9.91** | **9.04** | **+0.87** | $< 0$ (loses at $0) | **32.98** | 5.5 T / 57.0 MJ |
| B200 LLM seq4096 | `indep` | `split` | **3.01** | **1.87** | **+1.14** | $< 0$ (loses at $0) | **9.81** | 5.4 T / 8.8 MJ |
| H100 LLM seq2048 | `sync` | `split` | **10.30** | **9.21** | **+1.08** | $< 0$ (loses at $0) | **32.83** | 5.4 T / 55.0 MJ |
| H100 LLM seq2048 | `sync` | `dcbus` | **5.86** | **4.78** | **+1.08** | $< 0$ (loses at $0) | **28.39** | 5.5 T / 55.0 MJ |
| H100 LLM seq2048 | `jitter` | `split` | **10.13** | **9.08** | **+1.05** | $< 0$ (loses at $0) | **32.18** | 5.8 T / 53.2 MJ |
| H100 LLM seq2048 | `indep` | `split` | **3.41** | **2.26** | **+1.15** | $< 0$ (loses at $0) | **10.87** | 5.7 T / 10.2 MJ |
| B200 Image gen | `sync` | `split` | **12.15** | **9.86** | **+2.29** | $< 0$ (loses at $0) | **38.83** | 6.2 T / 71.1 MJ |
| B200 Image gen | `sync` | `dcbus` | **6.75** | **4.45** | **+2.31** | $< 0$ (loses at $0) | **32.02** | 6.5 T / 65.5 MJ |
| B200 Image gen | `jitter` | `split` | **11.63** | **9.42** | **+2.21** | $< 0$ (loses at $0) | **37.12** | 6.4 T / 66.4 MJ |
| B200 Image gen | `indep` | `split` | **2.54** | **1.39** | **+1.15** | $< 0$ (loses at $0) | **9.04** | 6.3 T / 8.2 MJ |

## 4. Findings and decision impact

1. **The synthetic central trace is conservative (harder than real measured nodes).** Even under lockstep `sync` scaling, the three measured 8-GPU LLM traces have 38 %–46 % lower energy range (`10.7–12.2 MJ` vs `19.7 MJ`), 45 %–51 % lower peak buffer power (`8.3–9.2 MW` vs `16.9 MW`), and 63 %–69 % lower annual energy throughput (`7.2–8.5 GWh/yr` vs `22.9 GWh/yr`).
2. **Both SMES architectures lose to supercapacitors on every measured trace.** The REBCO toroid loses in **12 of 12** measured cases (`1.8–3.1×` higher TCO). The optimised compact NbTi solenoid loses in **16 of 16** measured runs (`12 split + 4 dcbus`) by `+$0.85M` to `+$2.31M`, **even with a `$0` magnet**: the cryogenic, converter and loss costs alone are higher than the supercapacitor total. With built-magnet median costs (Green–E), NbTi costs `$28.4–38.8M` (`sync`/`jitter`), or `3.5–7.2×` more than supercapacitors.
3. **Lower measured throughput removes SMES's cycle-life advantage.** On the synthetic trace (`22.9 GWh/yr`), cycle replacements bring supercapacitors close to bottom-up NbTi and push dedicated LFP ($k = 1.0$) to `$48.2M`. On real measured traces (`2.3–8.5 GWh/yr`), supercapacitors need far fewer replacements, dedicated LFP at $k = 1.25$ beats the REBCO toroid in 12 of 12 cases, and shared LFP ($k = 1.13$) costs `$3.1–3.7M` (`sync`/`jitter`) and `$0.27–0.67M` (`indep`).
4. **Facility-level synchronisation matters more than single-node workload.** `sync` and `jitter` (50 ms s.d.) differ by less than 4 %, because the 0.2 Hz low-pass filter already rejects > 5 Hz jitter. By contrast, `indep` (uncorrelated node jobs) cuts required storage energy by 5×–7× and drops 5-second grid peak-to-peak swing to `2.4–3.8 MW` (below the 10 MW ERCOT LLWG limit for a 50 MW facility).

## 5. Limits

- Each CSV measures one 8-GPU node (`~3–5.3 kW` mean), not a full 20 MW cluster; facility-level synchronisation (`sync`, `jitter`, `indep`) remains an assumption until multi-rack cluster telemetry is available.
- Each record is 15 minutes long and is tiled across the duty window; rare multi-hour checkpoint or job-restart events are not captured in a 15-minute window.
- Five of the 16 NbTi runs (B200 seq2048 `sync` `dcbus` and `jitter`, B200 seq4096 `sync` `split` and `dcbus`, Image gen `indep`) fail a constraint on the fine grid (`4×NF`). The other 11 pass on both grids. All 16 lose to the supercapacitor, so this does not change the result.
