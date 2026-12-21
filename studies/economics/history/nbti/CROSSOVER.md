# Crossover: where the NbTi solenoid beats the supercapacitor

Source: `crossover.py` → `crossover.json`, `crossover.log` (65 s, 8 workers). All other constants are at their central values (`global_sensitivity.PAR`). The synthetic trace has rack capacitors and the split converter basis. SMES is optimized again for each (fc, magnet factor) pair, and the supercapacitor for each (fc, price, k).

**Magnet factor** is the multiplier on the bottom-up cost of the magnet and cryostat. The median of 34 built magnets is about 20×. **k** is the supercapacitor's shallow-cycle fade exponent: a lower k means shallow cycles wear the cells faster, which is worse for supercapacitors. **fc** is the corner frequency of the grid controller: a lower fc means a smoother grid draw and a larger energy swing in storage.

## Break-even magnet factor (SMES costs less below this value)

The table gives the magnet factor at which the two have equal cost. "0" means SMES loses even with a free magnet. "∞" means SMES wins at every factor up to 5.

| fc (Hz) | k | $6k/kWh | $9k | $12k (central) | $18k | $25k |
|---|---|---|---|---|---|---|
| 0.2 (central) | 1.0 | 0 | 0 | 1.8 | 3.9 | ∞ |
| 0.2 | 1.5 | 0 | 0 | 0 | 1.9 | 3.3 |
| 0.2 | 2.0 | 0 | 0 | 0 | 1.1 | 2.1 |
| 0.1 | 1.0 | 0 | 0 | 1.4 | 3.1 | ∞ |
| 0.1 | 1.5 | 0 | 0 | 0 | 1.5 | 2.7 |
| 0.05 (compliant) | 1.0 | 0 | 0 | 0 | 2.1 | 3.7 |
| 0.05 | 1.5 | 0 | 0 | 0 | 1.1 | 2.0 |
| 0.02 | 1.0 | 0 | 0 | 0 | 1.5 | 2.4 |
| 0.02 | 1.5 | 0 | 0 | 0 | 0 | 1.5 |

## Findings

1. **SMES wins only when two conditions hold together:** supercapacitors cost $18k/kWh or more, and the magnet is built for less than about 2–4× its bottom-up cost. Below $12k/kWh, SMES loses even with a free magnet.
2. **Built magnets today are about 20×.** The target for an SMES company is therefore a 5–10× cut in the cost of building a magnet, not better physics.
3. **Fast supercapacitor fade (k = 1) is the most favorable case for SMES.** It is the only case with a break-even point at the central supercapacitor price. This makes a two-month shallow-cycle test of supercapacitor cells the cheapest experiment that could move the result.
4. **Smoother grid draw (lower fc) hurts SMES.** A larger energy swing raises SMES cost faster than supercapacitor cost (at a factor of 1: $18.6M → $23.1M, against $18.3M → $21.0M). SMES has the advantage at power, not at energy, so its niche is a fast, shallow, high-cycle duty.
5. **On the measured 8-GPU traces, SMES loses even with a free magnet** (`MEASURED-TRACES.md` §3). The real LLM duty is milder than the synthetic trace, which removes the cycle-life advantage of SMES.

## Limits

- This is one-at-a-time slicing at central values, not a joint distribution. The ranges are judgement.
- The magnet factor is applied uniformly to conductor, copper, structure and cryostat.
- The only SMES design tested is the compact NbTi solenoid. The REBCO toroid is worse (`MEASURED-TRACES.md`).
