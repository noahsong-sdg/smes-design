# Audit of the Dec 2026 work (Dec 12)

Every step from evidence to code to write-ups to deck, checked against its source. Fixes are already applied; open items are listed last.

## Errors found and fixed

| # | Where | Error | Effect | Fix |
|---|---|---|---|---|
| 1 | `ws_headline.py` | Took supercap lives from the wear model's best bank (voltage ratio 0.80) and applied them to the old bank (0.90). The wear model's cycling term grows with voltage, so the old bank wears faster than that life implies. | Headline gap reported as **+$2.2M**; correct is **+$1.7M** (+0.8 to +2.7), and SMES wins 12 % at high prices, not 0 %. | Each wear sample now uses its own bank through the ledger (`ws_costs.sc_entry`). A built-in check reproduces the wear model's totals at old inputs: max error $0.000M. |
| 2 | `workstreams/nbti-100mw.md` | Converted the magnet-factor slope to materials cost with a 0.87 salvage factor; the right factor is 1.656 (salvage 0.188 at 40 years, plus 2 % O&M × 12.46 annuity). Also counted the NbTi conductor inside the magnet-factor base, which the model prices separately. | The two errors partly cancel. Tenth-unit factor 2.0–2.8× (was 1.9–2.5×); saving $1.5–3.7M (was ~$3M). Conclusion unchanged. | Recomputed table, RESULTS.md and deck. |
| 3 | `workstreams/wear.md`, RESULTS.md, deck (found in the citation check) | Said Naumann 2020 shows shallow mid-charge LFP cycles age much less; its abstract says unexpectedly large loss. | Shared battery $4–11M → **$4–32M**, ties supercap near r ≈ 0.5. | Corrected all three. Kötz 2010 marked unverified; Kreczanik dated 2014. |
| 4 | `ws_traces.py` | Fell back silently to a square wave if the measured trace file was missing, and read it at import. | A rerun elsewhere would give different numbers with no warning. | Raises an error unless `SMES_TRACES_SQUARE=1`; path from `SMES_TRACE_UNITS`; loads on first use. |
| 5 | `ws_bands.py` | The agent's smoke script had no `__main__` guard and changed settings in memory; worker processes never saw them, and the pool hung for 16.5 h. | No result lost (the agent's full run had finished separately). | Settings from environment variables, pool timeouts, guarded entry point. |
| 6 | Deck and RESULTS (earlier) | "190 kW" chopper loss, "85–100 % current, stores 3.5×", ΔP²/2R presented as exact. | Overstated SMES losses and coil oversizing. | 44 kW + 11 kW cryo; 73–100 %, 1.5×; formula is a floor (1.3–6× short). |
| 7 | `workstreams/traces.md`, deck | "SMES loses in 8 of 8 scenarios" counted 4 scenarios whose raw swing is already under 10 MW. | Overstated the evidence slightly. | Qualified in both. |

## Email and deck check (Dec 12, second pass)

| Claim | Finding | Fix |
|---|---|---|
| Email: "SMES loses even if the magnet cost only its tape" | At revised prices a tape-only magnet ties at central (+$0.15M vs the median wear-model supercap) and wins at high prices | Email now says it would "merely tie"; RESULTS notes it |
| Email: "the kind of site a grid operator is starting to write rules for" (0.1 Hz) | No operator has a 0.1 Hz-type rule; the only numeric draft is ERCOT 10 MW / 5 s (break-even 1.6×, won only with flat fixed costs) | Email states both and calls 100 MW "a window to test" |
| Email: 100 MW and wide-band numbers | Computed at the earlier cost inputs, not the revised ones | Labelled in the email |
| Email subject "Where SMES beats" | Overclaims | "Where SMES could beat" |
| Deck answer slide and levers slide | Still quoted $12.7M vs $11.0M and +$2.2M | Now $12.6M vs $11.0M, +$1.6M (prices alone +$2.2M) |
| Deck 100 MW stats | 1.6–3.2× and "0.1 Hz rule only" | 1.6–3.3×; "a rule no operator has adopted" |

## Checked and confirmed

- **Every number on the deck** traced to an evidence file or write-up, including the no-storage $43.2M and 3.3 MW (`floors.json`), LFP life 3.4 years (`ai_smoothing.lfp`), the 3.5 % win rate (`global_sensitivity.json`), the wear and shared-battery figures (`ws_wear.json`), wide-band results (`ws_bands.json`).
- **Anchors:** `ws_costs` ledger reproduces $18.84M / $17.03M exactly; `ws_voltage` and `ws_bands` anchor to the same totals; `ws_geometry`'s re-optimised baseline is $18.95M ($0.1M optimizer noise, stated in geometry.md).
- **Wide bands** reproduced by an independent rerun (10.5 % vs 10.6 %); the surrogate's error runs both ways (median 0.6 % high, 7 of 40 slightly low), no winner flips.
- **Shared-battery arithmetic:** r = 0.05 → $4.0M, break-even r ≈ 0.49.
- **Re-optimisation:** re-choosing both designs under the revised prices moves the central gap from +$1.7M to +$1.6M (`ws_headline.json`, `reopt`). At high prices the re-optimised SMES comes out $0.03M dearer than the fixed one, because the optimiser sees the markups only approximately; that is noise.
- **100 MW optimizer noise:** rerunning the 0.1 Hz row at 300 iterations (was 50) lowered SMES $0.3–0.5M and moved break-even 3.19 → 3.30; margin $1.2–3.6M. Conclusion unchanged.
- **Kötz 2010 citation** does not exist; replaced in wear.md by Weingarth, Foelske-Schmitz & Kötz 2013 (J. Power Sources 225:84). That paper finds voltage hold ages cells faster than cycling to the same voltage, which argues against a large cycling-excess term; the wear model's central case may be slightly pessimistic for supercaps.
- **Provenance (Dec 12):** all nine `ws_*` studies were rerun through `smes study run`; manifests (`run-spec.json` with code hashes, `completion.json` with output hashes) are in `evidence/editions/`. Every output matched the earlier evidence exactly except runtimes, and except `ws_gridrules.json`, whose ramp rows were stale (from before the ramp controller fix; the write-up already quoted `ws_gridrules_ramp.json`). The evidence files are now the CLI outputs. Bulky intermediates (`ws_bands` pickles, 1.6 GB; `ws_traces` .npy) are hashed in the manifests but not kept.
- **Tests:** 242 pass. Every `ws_*` module imports without running an optimizer or writing files.

## Open items (not fixed)

- **Grid-rule ramp variants:** `ws_gridrules_ramp.json` and `ws_gridrules_reconcile.json` come from direct calls (`main(families=('ramp',))`, `reconcile`) that the CLI cannot select, so they have no edition manifest. The CLI rerun of `ws_gridrules` reproduces the ramp file's duties exactly.
- **Unverified inputs** that only a quote or lab test can settle: IGBT module prices and PNNL/NREL table values in costs.md (covered by QUOTE-REQUESTS.md), and EDLC fade below 50 % depth (covered by PILOT-CELL-TEST.md).
- **Trace data licence (facts, not legal advice):** CC BY-NC-ND 4.0 forbids use "primarily intended for or directed towards commercial advantage" and sharing adapted material. Raw files stay outside the repo and only aggregate metrics are stored. A Spinor pitch is plausibly commercial, so before presenting, either ask the dataset authors (Elsayed et al.) for permission or show only the synthetic-trace results, which do not depend on the dataset.
