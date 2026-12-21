# Workstream: bottom-up facility power traces

Code: `src/smes/integrated/economics/ws_traces.py` (`main(output_dir=...)`, about 11 min on 8 cores). Outputs (`ws_traces.json` and 50 Hz copies of each trace as `.npy`) are in `evidence/ws_traces.json` (the `.npy` traces are not kept). The findings are summarised in RESULTS.md under "Deeper checks".

## Question

The headline compares supercaps ($17.0M) and REBCO SMES ($18.8M) on one synthetic 20 MW trace. It assumes every GPU in the building swings together. This workstream builds the facility load from the GPU up and asks two things. How does the swing grow with GPU count? Does any realistic facility mix favour SMES?

## Answer

- **SMES does not win in any scenario.** With rack capacitors on, SMES at mf 1 costs $0.5–2.5M more than the supercap at k 1.5. Even at mf 0, where you pay for the tape and nothing else, SMES loses in every scenario. The gap at mf 0 is $0.4–1.4M against k 1.5, and $0.2–1.1M against the pessimistic k 1. (Audit, Dec 12: in 4 of the 8 scenarios, S4 four jobs, S6 32 small jobs, S7 mixed and S8 inference only, the raw 5 s swing is already at or under 10 MW, so a 10 MW swing rule would need no storage at all. They are priced here under the 0.2 Hz controller rule. Read "SMES loses in 8 of 8" as 4 of 4 sites that need storage, plus 4 that may not.)
- **Realistic facility traces are milder than the central synthetic trace.** The storage duty is 5–14 MJ and 3–13 MW, against 19.7 MJ and 16.9 MW for the central trace. Supercap cost falls to $3–11M. A smaller duty hurts SMES relatively, because the cost of its converters and cryogenics does not shrink with the duty.
- **Swing scaling.** Inside one job, the swing grows linearly with the number of GPUs (∝ N), because the job runs in lockstep. Across independent jobs it grows sublinearly. In the 5 s peak-to-peak metric, the exponent measured was 0.69 as the facility grows with fixed-size jobs, and the swing fell as K^-0.37 when a fixed facility was split into K jobs. Pure √N would give 0.5 and −0.5. The measured values sit above that because the metric takes the worst 5 s window in 20 minutes, which is an extreme value, and because iteration periods of 2–8 s beat against each other.
- **The facility swing is set by the largest synchronized job.** It is not set by GPU count. A single job that takes 95 % of the site gives a raw band-filtered swing of 13.7 MW over 5 s. Split the same GPUs into 32 jobs and it is 4.5 MW, already under the 10 MW ERCOT limit without storage. Inference alone gives 0.6 MW.
- **Lockstep breaks down at about 1/6 of an iteration of straggler jitter.** On one 17 MW job with a 6 s iteration, the swing is 15.1 MW at 0 jitter, 14.8 at 0.1 s, 13.2 at 0.3 s, 8.2 at 1 s, 4.1 at 3 s, and 2.8 MW with random phases. Real collectives keep jitter at tens of ms, so a large job stays fully lockstep.

## Results (20-yr PV, $M; supercap at $12k/kWh; rack capacitors on unless stated)

| Scenario | E (MJ) | P (MW) | Raw load pp5 (MW) | Grid pp5 after storage (MW) | SMES mf 0 / mf 1 | SC k 1 / 1.5 / 2 | SMES mf 1 − SC k 1.5 |
|---|---:|---:|---:|---:|---|---|---:|
| Anchor: central synthetic (A.P0) | 19.7 | 16.9 | 19.2 | 14.8 | 17.19 / 18.84 | 18.34 / 17.03 / 16.40 | +1.81 |
| S1 one big sync job (6 s iteration, 1 checkpoint) | 9.5 | 6.2 | 13.6 | 11.5 | 7.29 / 8.23 | 7.12 / 6.76 / 6.54 | +1.47 |
| S2 S1 + failure and restart (3 min down) | 13.8 | 12.8 | 15.4 | 13.0 | 12.48 / 13.61 | 11.37 / 11.09 / 10.85 | +2.52 |
| S3 one big sync job, fast 1.2 s iteration | 8.6 | 7.5 | 10.5 | 8.5 | 8.07 / 8.93 | 7.48 / 7.11 / 6.92 | +1.82 |
| S4 four jobs (40/30/15/10 %), one starts mid-window | 7.0 | 3.4 | 8.6 | 7.8 | 4.70 / 5.35 | 4.10 / 3.91 / 3.78 | +1.44 |
| S5 S4 with a checkpoint storm (all jobs save together) | 9.2 | 8.1 | 10.3 | 9.2 | 8.49 / 9.43 | 7.62 / 7.37 / 7.20 | +2.06 |
| S6 32 small jobs (0.5–4 s iterations) | 4.7 | 3.1 | 4.5 | 2.2 | 4.03 / 4.47 | 3.18 / 3.08 / 3.03 | +1.39 |
| S7 55 % big job + 30 % inference + 10 small jobs | 5.8 | 3.6 | 8.3 | 6.6 | 4.86 / 5.42 | 4.37 / 4.17 / 4.04 | +1.25 |
| S8 inference only | 0.3 | 0.1 | 0.4 | 0.5 | 1.03 / 1.11 | 0.62 (all k) | +0.49 |
| S1, no rack capacitors | 9.5 | 6.2 | 13.7 | 11.6 | 7.31 / 8.26 | 7.14 / 6.78 / 6.56 | +1.48 |
| S1, rack BBU (5 kJ/GPU) | 6.3 | 2.2 | 6.2 | 6.5 | 3.66 / 4.25 | 3.02 / 2.88 / 2.79 | +1.37 |
| S3, no rack capacitors | 8.6 | 8.2 | 10.8 | 8.6 | 8.59 / 9.49 | 7.97 / 7.60 / 7.40 | +1.89 |
| S3, rack BBU (5 kJ/GPU) | 5.4 | 1.9 | 4.9 | 5.0 | 3.08 / 3.60 | 2.14 / 2.09 / 2.06 | +1.51 |

The anchor row reproduces the RESULTS.md headline exactly ($17.03M and $18.84M), so the cost path is unchanged.

Notes:
- The ERCOT 10 MW limit was missed after storage in S1 (11.5 MW) and S2 (13.0 MW). Both misses come from the slow parts of the trace: the checkpoint pause, and the failure and restart. The 0.2 Hz controller lets these through. Fixing them is a controller question (a lower corner frequency or a ramp limit), not a question of storage size. Costs were left at the duty the controller produced.
- The failure and restart (S2) and the checkpoint storm (S5) are the largest duties. Both are slow, multi-second-to-minute steps. That is energy-heavy work, where supercaps are cheaper per MJ. These events do not create the fast, deep cycling where SMES would gain.
- Rack capacitors (65 J/GPU) change almost nothing at facility scale (S1: $8.26M → $8.23M). A 5 kJ/GPU BBU absorbs most of the swing and makes the supercap cost $2.1–2.9M. SMES still loses.

## Method

1. **GPU/node shape.** The measured Elsayed et al. 2026 B200 Llama-8B ZeRO-3 node trace (20 ms resolution; low level about 0.23 of p99.9, median 0.90). Its dominant period, 8.5 s, was found from the FFT peak. The trace is time-stretched to each job's iteration time. The derived unit cache `/tmp/ai-power-traces/units.npz` is read only. If it is missing, the code uses a square wave with the same levels.
2. **Parallel groups → job.** Each job has 4–32 groups. All groups share one phase, because collectives make the job lockstep. Each group adds a fixed pipeline-stage offset (0.15 s × stage index) and a straggler offset (σ 30 ms). Job power is the mean over its groups.
3. **Job events.** Checkpoints every 600 s: 30 s at 25 % power. A job start: idle, then a 30 s ramp. A failure: drop to idle for 180 s, then restart.
4. **Facility.** Training jobs + inference + idle GPUs (10 % power) make up the IT load, sized at 17 MW. Inference is an aggregate of n independent replicas: an Ornstein–Uhlenbeck process with std 0.25·mean/√n and a 2 s correlation time. Cooling is 0.20 × IT, passed through a 120 s first-order lag. Half of it is continuous (fans and pumps) and half is quantized into 4 chiller stages.
5. **Duty and cost.** These steps are unchanged. The facility trace goes to `ai_smoothing.make_duty(trace=(P−0.5 MW)/20 MW, rack, fc=0.2 Hz)`. That runs the rack filter, the grid controller and the rainflow cycle count. The duty then goes to `global_sensitivity.one` (REBCO SMES, DE optimizer, mf 0 and 1, `DEFAULT_STUDY` with tape at $18/m) and to `ai_smoothing.supercap` (k 1 / 1.5 / 2). These are the same calls as `traces.py`. For these runs only, the GPU count used for the rack energy is set to 17 MW / 1.8 kW = 9,444 GPUs. The BBU case uses the same mechanism at 5 kJ/GPU. Both module globals are restored after each call.
6. **Scaling sweeps** (cooling off, measured as band-filtered 5 s peak-to-peak, 3 seeds):
   - a fixed 17 MW split into K = 1–64 equal jobs, iterations 2–8 s;
   - one job with straggler jitter swept from 0 to 100 s;
   - a facility grown by adding 2.1 MW jobs (1–16 jobs).

## Inputs and their basis

| Input | Value | Basis |
|---|---|---|
| GPU iteration shape | measured B200 node trace | Sourced: Elsayed et al., *Sci. Data* 2026, doi:10.1038/s41597-026-07496-6 |
| Rack capacitors | 65 J/GPU, 50 % usable | Sourced: NVIDIA GB300 NVL72 power shelf (developer.nvidia.com blog, 2025); the usable share is the existing assumption |
| Large-job iteration | 6 s | Sourced-derived: Llama 3 405B, 16M-token batch, 16k H100 at about 400 TFLOP/s (Dubey et al. 2024, arXiv:2407.21783) |
| Fluctuation at Meta scale | "tens of MW" | Sourced (qualitative): Dubey et al. 2024, §3.3 |
| Failure rate | 419 interruptions in 54 days on 16k GPUs | Sourced: Dubey et al. 2024. Restart down-time of 180 s is judgement |
| Compute/communication swings grow with job size; checkpoints are a low-power phase | qualitative | Sourced: Choukse et al., "Power Stabilization for AI Training Datacenters", arXiv:2508.14318 (2025). No checkpoint magnitude is given |
| Checkpoint every 600 s, 30 s at 25 % | – | Judgement |
| Small-job iterations | 0.5–4 s | Judgement |
| Straggler jitter | 30 ms | Guess |
| Pipeline-stage offset | 0.15 s | Judgement |
| Idle GPU power | 10 % | Judgement |
| Inference variability | std/mean 0.25 per replica, τ 2 s | Guess |
| Cooling | 0.20 × IT, 120 s lag, 4 stages | Judgement (PUE 1.2 is the existing assumption) |
| Rack BBU | 5 kJ/GPU | Guess, used as an option flag only |
| IT size | 17 MW (about 20 MW with cooling) | Judgement, to stay comparable with the 20 MW study |

## Caveats:
- Every job uses one measured shape, a small Llama-8B run on a single node. The low phase of a frontier job, set by its communication share, may be deeper or shallower. A deeper low phase scales every swing up roughly in proportion, but the ranking did not change in any scenario.
- The window is 1200 s. Checkpoint and failure events are placed by hand, not drawn from a rate, so their yearly cycle counts are overstated where the window holds one (S2 and S5 count each event 26,000 times a year). Those two rows are upper bounds on the duty.
- Inference and cooling models are simple and guessed. They matter little, because both are slow or small.
- The supercap is still the only rival priced. LFP, flywheels and hybrids were not rerun.
- The controller was not retuned per scenario, so S1 and S2 miss the 10 MW limit.
- Patching `A.RACK_J_PER_GPU` and `A.N_GPU` inside a context manager is safe only in a process that runs this module alone (as `main` does). A separate parameter would be cleaner.

## For the integrator

- Register the study in `cli.py`, for example as `ws_traces`, calling `main(output_dir=...)`. It needs the measured cache at `/tmp/ai-power-traces/units.npz` or falls back to the square wave. Record that dependency.
- Optionally add one line to RESULTS.md: "Bottom-up facility traces (8 scenarios): SMES loses in all; duty is set by the largest synchronized job, not by GPU count."
