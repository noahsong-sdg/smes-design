# Fixing the swing at its source

Code: `src/smes/integrated/economics/ws_source.py`. Output: `evidence/ws_source.json`.

**Short answer.** Anything upstream that shrinks the swing makes SMES relatively worse. As the swing left for site storage falls to 10 % of today's, the supercap cost falls from $10.9M to $1.5M, but the SMES gap stays at $1.3–1.7M, because the cryoplant, controls and dump circuit don't shrink with the duty. If the upstream layers take the fastest content first, as they do in practice, it is worse: +$1.8–2.7M. SMES needs big, fast duties. Upstream fixes on their own cost more than site storage today, so they will trim the duty rather than remove it.

## What the upstream layers can do (sources)

- **GPU firmware** (Choukse et al. 2025, [arXiv 2508.14318](https://arxiv.org/html/2508.14318v2), Microsoft/OpenAI/NVIDIA):
  - GB200 firmware can set ramp limits and a minimum power floor. The floor tops out at 90 % of TDP, so at least about 20 % of TDP stays as swing.
  - A 90 % floor cost 10.5 % extra energy in their simulation.
  - Software that injects dummy work costs under 5 % throughput, but needs millisecond power telemetry.
  - Their recommendation is GPU smoothing plus rack storage. Site batteries are mentioned only for "even larger" deployments.
- **Rack power shelf** (NVIDIA GB300 NVL72): a power cap on ramp-up, 65 J/GPU of electrolytic capacitors, and a power burner on ramp-down. NVIDIA claims up to 30 % lower peak demand from its own test. The model already includes these rack capacitors (rackcaps.md).
- **Rack/row PDU storage** (EasyRider, Jensen et al. 2026, [arXiv 2604.15522](https://arxiv.org/html/2604.15522v2)):
  - Hardware: an LC filter plus an LFP battery in the PDU.
  - Cost: about $0.35/W in parts at 10 kW, under 1.25 % of a GB200 rack.
  - Life: about 10 years on a harsh trace.
  - The authors argue that rack storage scales with installed load, while a site battery is a single point of failure that rack transients pass straight through.

## Method

- **Swing left for the site:** the central duty with its storage power scaled to a fraction f of today's. This is a uniform scaling of energy, power, throughput and cycle depths: a stand-in for "the upstream layers took the rest".
- **Pricing:** SMES re-optimised, revised central prices, supercap from the wear model (n = 40).
- **Upstream alternatives** on the same 20-year, 5 % basis:
  - the 10.5 % energy cost of a 90 % floor;
  - rack storage at $0.35, $0.60 and $1.00 per W of site power (parts cost, ×1.7 and ×2.9 for integration and markup: judgement), replaced every 10 years.

## Results (central prices)

| Swing left f | E / P | SMES | Supercap (p5–p95 gap) | Gap |
|---|---|---|---|---|
| 1.0 | 19.7 MJ / 16.9 MW | $12.56M | $10.93M | +$1.63M (+0.86 to +2.55) |
| 0.7 | 13.8 / 11.8 | $9.48M | $7.80M | +$1.68M |
| 0.5 | 9.9 / 8.5 | $7.40M | $5.71M | +$1.69M |
| 0.3 | 5.9 / 5.1 | $5.20M | $3.62M | +$1.58M |
| 0.2 | 3.9 / 3.4 | $4.08M | $2.58M | +$1.51M |
| 0.1 | 2.0 / 1.7 | $2.87M | $1.53M | +$1.34M |

The upstream alternatives, 20 MW site:

| Alternative | 20-year cost |
|---|---|
| 90 % GPU power floor | $18.3M |
| Rack storage, $0.35 / $0.60 / $1.00 per W | $11.3M / $19.4M / $32.3M |
| Site supercap, full swing | $10.9M |

### Realistic shape: the upstream layers take the fastest content first

GPU ramp limits and rack storage remove the fast content, so the site keeps the low-passed residual of the storage power. This duty is slower and relatively deeper, with energy nearly unchanged and peak power lower.

| Upstream removes above | E / P | E/P | SMES | Supercap | Gap |
|---|---|---|---|---|---|
| nothing | 19.7 MJ / 16.9 MW | 1.17 s | $12.56M | $10.93M | +$1.63M |
| 3 Hz | 19.6 / 15.9 | 1.24 s | $12.05M | $10.25M | +$1.80M |
| 1 Hz | 19.2 / 13.8 | 1.39 s | $10.88M | $8.56M | +$2.32M (+1.77 to +2.98) |
| 0.5 Hz | 18.2 / 11.1 | 1.63 s | $9.12M | $6.66M | +$2.47M |
| 0.3 Hz | 16.8 / 9.2 | 1.82 s | $8.08M | $5.34M | +$2.74M (+2.51 to +3.08) |

I had expected a slower residual to help SMES; it hurts it more than uniform scaling does. Peak power falls, so both converters shrink, but the stored energy barely moves. That energy is cheap in a supercap (about $0.1M per MJ in cells) and expensive in a coil (conductor, structure and cryo all scale with it). Removing the fast content strips out exactly what SMES is good at, many shallow cycles, and leaves what supercaps do cheaply.

## What it means

- **The market for site storage shrinks as upstream layers improve, and SMES's share shrinks faster.** At f = 0.1, SMES costs 1.9× the supercap.
- **Firmware floors are expensive.** At 10.5 % energy they cost more than site storage, so expect operators to use ramp limits and rack storage, not deep floors.
- **Rack storage is the real competitor to any site store.** It is close to the site supercap at parts cost, and it scales rack by rack. For SMES, it competes for the same budget.

## Caveats

- The low-pass residual assumes upstream layers remove all content above the cutoff and none below. Real ramp limits also cut the depth of slow swings somewhat.
- Rack storage is sized to the full site power. EasyRider sizes power to the fractional swing, so its real cost may be lower.
- The 10.5 % floor energy is from a simulation of one waveform.
