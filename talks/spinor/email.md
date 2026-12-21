Subject: Testing the commercial boundary for SMES in AI power smoothing (6–8 week project)

Hi [name],

I've built an independent physics and 20-year cost model comparing SMES against supercapacitors for smoothing AI training power swings, and I'd like to propose a focused 6–8 week project to pin down the exact bus and scale boundary where SMES becomes commercially viable.

**What the model says on a 20 MW AC site.** On a standard 20 MW AC bus (central 0.2 Hz reference duty: 16.9 MW / 19.7 MJ trace residual, margined to 19 MW / 29.6 MJ usable), a physically constrained REBCO coil optimised end-to-end with 3.3 kV converter physics (5.3 kV, 57.6 MJ stored, 5.6 kA, 11.6 T, 9.8 t FAT-90 steel, 41.5 W cold load on 3×25 W N+1 cryocoolers, 11.6 T Cu magnetoresistance, anisotropic stabilizer eddy losses, and radial delamination limits) costs about $13.6M PV over 20 years against $11.0M for a supercapacitor bank (+$2.6M). Across 120 supercap wear-model bank samples at fixed central prices, the 90% interval is +$1.6M to +$3.6M (0% SMES win). On 32 measured 8-GPU node traces scaled to 20 MW (evaluated on our earlier price basis), none favour SMES. This prices smoothing-only TCO with zero credit for grid-forming or other non-smoothing services.

**Two hypotheses that could flip it.** Converters are the largest total cost line on both sides, so bus architecture and scale move the answer far more than REBCO tape price alone (fixed-design break-even on 20 MW AC is ~$0.4/m, well below an assumed $3/m long-run floor):

1. **MVDC bus topology.** On an 800 V DC bus, SMES loses by about $3.1M direct-coupled ($6.9M with an isolated step-up stage). On a 10 kV MVDC bus, SMES drops its grid inverter while a low-voltage supercap bank requires an isolated high-ratio stage — flipping a preliminary 20 MW single-optimiser run to **-$1.4M** at 1× bottom-up materials cost. Whether that advantage holds on real solid-state transformer (SST) architectures (which often use modular ~1 kV cascaded cells) and against series-stacked MVDC supercap banks is an open engineering question.
2. **100 MW scale and series builds.** Commercial first-of-a-kind magnet builds typically run 3–10× bottom-up materials. In a separate preliminary 100 MW study under a hypothetical 0.1 Hz grid rule (grid-connected AC), a 4 K NbTi coil (~420 MJ stored) leads by **-$11.1M** on materials cost, narrowing to roughly **$1.2–3.6M** (~2–4% of ~$86M TCO) at modeled tenth-unit multiples of **2.1–2.9× materials** (extrapolated with an assumed scaling exponent). No published commercial SMES build-cost data exists at this scale.

**The 6–8 week project I'd propose.** Test those two hypotheses with real hardware and quote data:

1. Build a transparent, vendor-quoted parametric WBS (winding, joints, structure, cryostat, HV feedthroughs, test) for a 100 MW-class coil, structured so Spinor can plug in confidential internal numbers without sharing them externally.
2. Audit commercial SST storage-port topologies and pair matched converter quotes (SMES chopper vs isolated and series-stacked supercap topologies), plus multi-start verification of the MVDC and 100 MW runs.
3. Deliver a quote-backed first-unit and tenth-unit crossover map showing which bus voltage, SST integration point, and build-cost multiple make SMES win decisively.

The model is interactive, so you can drag any input and see the 20-year ledger move: [explainer link]. I'd be glad to walk you through it on a short call — would this be useful to the team?

Best,
Noah Song
