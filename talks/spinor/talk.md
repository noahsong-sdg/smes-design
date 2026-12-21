---
title: "When does SMES beat supercapacitors for AI power?"
author: "Noah Song"
date: "2026-12"
aspect_ratio: "16:9"
fonts:
  heading: "Michroma"
  body: "Space Grotesk"
footer:
  left: ""
  center: ""
  right: "auto"
custom_css: deck.css
---

<!-- slide: cover -->
<!-- layout: title-left -->
<!-- class: cover -->

<svg class="coil" viewBox="0 0 560 560" fill="none" stroke="#a690ff">
<g stroke-width="1" opacity=".22"><path d="M280 40 C 80 40 80 520 280 520"/><path d="M280 40 C 480 40 480 520 280 520"/><path d="M280 0 C 10 0 10 560 280 560"/><path d="M280 0 C 550 0 550 560 280 560"/></g>
<g stroke-width="1.4"><ellipse cx="280" cy="150" rx="150" ry="34" opacity=".35"/><ellipse cx="280" cy="190" rx="150" ry="34" opacity=".45"/><ellipse cx="280" cy="230" rx="150" ry="34" opacity=".6"/><ellipse cx="280" cy="270" rx="150" ry="34" opacity=".8"/><ellipse cx="280" cy="310" rx="150" ry="34" opacity=".6"/><ellipse cx="280" cy="350" rx="150" ry="34" opacity=".45"/><ellipse cx="280" cy="390" rx="150" ry="34" opacity=".35"/></g>
<path d="M280 110 V 450" stroke-width="2"/><path d="M272 122 L280 108 L288 122" stroke-width="2"/>
</svg>

# SMES for AI power smoothing

<p class="lead">I set out to find where a superconducting magnet beats a supercapacitor bank. This is what I learned about why it mostly doesn't, and where it still could.</p>
<div class="rule"></div>
<p class="by">Noah Song · December 2026</p>

<!-- notes: One line on who you are. Independent cost and engineering model, built to find where SMES wins. Coding agents wrote most of the code; I directed it, designed the checks, and chose and interpreted the experiments. No measurements of my own and no vendor quotes: say that up front. The talk is a story with four turns; each turn leaves you a rule you can reuse on any storage problem. -->

---

<!-- slide: bet -->

<p class="eyebrow">The bet</p>

<p class="big">AI training swings a site's power millions of times a year. Batteries and supercaps <em>wear out from cycling</em>. A superconducting magnet <em>doesn't</em>.</p>

<p style="margin-top:36px;font-size:24px">So over 20 years, endless cycle life should pay for a magnet and a cryoplant. <b>That was my hypothesis.</b> The rest of the talk is what happened to it, in five turns.</p>

<div class="levers" style="margin-top:44px;grid-template-columns:repeat(5,1fr)">
<div class="lever good"><div class="what">1 · Read the duty</div><p>Power, energy, cycles</p></div>
<div class="lever good"><div class="what">2 · Price it</div><p>Per kW, per kJ, per cycle</p></div>
<div class="lever good"><div class="what">3 · Test the bet</div><p>Is wear worth anything?</p></div>
<div class="lever good"><div class="what">4 · Build it</div><p>What a cheap coil runs into</p></div>
<div class="lever good"><div class="what">5 · Know the market</div><p>Who decides, who pays, who sells</p></div>
</div>

<!-- notes: State the hypothesis plainly so the audience can watch it get tested. Spoiler is fine: it fails on today's numbers, but the reasons tell you exactly what would make it true. -->

---

<!-- slide: prior -->

<p class="eyebrow">Prior work</p>

## Both have been proposed for data centers; nobody has priced them against each other

<div class="two">
<div><h3>Supercaps for AI swings</h3><p>Mohammadi et al., arXiv 2611.03436 (Nov 2026). Battery + supercap hybrid on a 75–160 MW synthetic load, tuned to hold a 10 MW band and damp a 0.5 Hz grid mode.</p><p style="margin-top:14px"><b>No capex, no SMES,</b> and wear is a flat $5/MWh.</p></div>
<div><h3>SMES in a data center</h3><p>Chen et al., <i>Energy</i> 2023. SMES shared by a wind feeder and a DC data center to ride through voltage sags. kW prototype, MW simulation, 5.4–18.4 year payback from avoided sag losses.</p><p style="margin-top:14px"><b>Not AI swings, no supercap comparison.</b></p></div>
</div>

<p class="take">Each technology designed by an optimizer for the same AI duty, compared on 20-year cost, with wear that depends on cycle depth.</p>

<!-- notes: Spinor may know the Chen paper. Its payback comes from sag protection, which supercaps also provide, so it isn't evidence for SMES over supercaps. Both papers' ideas get tested later (ride-through slide). -->

---

<!-- slide: div-duty -->
<!-- layout: title-left -->
<!-- class: divider -->

<div class="num">01</div>

# Read the duty

<p>Before choosing a technology, turn the load into three numbers. They decide most of the answer.</p>

---

<!-- slide: duty -->

<p class="eyebrow">1 · What the load asks for</p>

## A grid ramp limit turns GPU swings into a storage duty

<div class="figside">
<img class="plot" src="out/duty.png" alt="One minute of a synthetic 20 MW training load, the ramp-limited grid draw, and the storage power that covers the difference, swinging about plus and minus 10 MW every second or two">
<div class="side">
<p>The grid may only follow slowly. Storage supplies the difference, so its duty is the <b>fast part</b> of the load.</p>
<p class="call">17 MW · 20 MJ</p>
<p>peak power P and energy swing E for a 20 MW site.</p>
<p class="call">~4 million</p>
<p>cycles a year N, almost all of them shallow.</p>
</div>
</div>

<!-- notes: Central synthetic trace: 20 MW facility, grid controller corner 0.2 Hz, rack capacitors on. The energy swing is the integral of the storage power between its turning points; rainflow counting turns the storage state of charge into a list of cycles and their depths. -->

---

<!-- slide: sync -->

<p class="eyebrow">1 · What sets the size of the swing</p>

## The largest synchronized job sets the swing, not the GPU count

<div class="two">
<div>
<div class="tool"><p class="eq">lockstep: swing ∝ N&emsp;&emsp;independent: swing ∝ √N</p><p>Inside one training job every GPU computes and communicates together. Separate jobs drift apart and partly cancel. Lockstep only breaks once timing scatter reaches about 1/6 of an iteration; real scatter is tens of milliseconds.</p></div>
<p>Built from the GPU up, realistic sites need <b>5–14 MJ</b>, not the 20 MJ assumed so far. 32 small jobs swing only 4.5 MW: inside the grid limit with no storage at all.</p>
</div>
<div>
<div class="stats" style="--n:1">
<div class="stat"><div class="v">15.1<small>MW</small></div><div class="k">one 6 s job, in perfect lockstep</div></div>
<div class="stat"><div class="v">2.8<small>MW</small></div><div class="k">the same GPUs at random phase</div></div>
<div class="stat"><div class="v acc">0 of 8</div><div class="k">facility scenarios where SMES wins (4 of them may need no storage at all)</div></div>
</div>
</div>
</div>

<p class="take">Size storage from the biggest job that can swing in step, plus its failure-restart and checkpoint steps.</p>

<!-- notes: workstreams/traces.md. GPU → node → rack → job → facility, with job mix, checkpoints, failure-restarts, inference and cooling. Measured B200 node shape stretched to each job's iteration time. A smaller duty hurts SMES, because its converter and cryogenics don't shrink with it. -->

---

<!-- slide: duration -->

<p class="eyebrow">1 · The number to compute first</p>

## E / P is about one second, so this is a power problem

<div class="tool">
<p class="eq">duration = E / P = 20 MJ / 17 MW ≈ 1.2 s</p>
<p>Every storage technology has a natural duration: batteries hours, flywheels seconds to minutes, supercaps seconds. Far from its natural duration, a technology pays for something it doesn't use.</p>
</div>

<div class="tool">
<p class="eq">E ≈ ΔP² / 2R</p>
<p>Where the energy comes from: smoothing a step of ΔP down to a ramp limit R. 10 MW at 10 MW/s is 5 MJ. Note the square: <b>double the swing, four times the energy.</b> It is a floor: on real traces the store needs 1.3–6× more, because the grid follows an uneven square wave unevenly.</p>
</div>

<p class="take">Turn any load into P, E, N, then compute E/P before looking at technologies.</p>

<!-- notes: The step formula is the energy in the triangle between a step and a ramp: ½ · ΔP · (ΔP/R). Real traces are many overlapping steps through a filter, so the model computes E from the trace directly; the formula is for intuition and for scaling. -->

---

<!-- slide: div-price -->
<!-- layout: title-left -->
<!-- class: divider -->

<div class="num">02</div>

# Price it

<p>One equation explains the whole comparison. Every option pays per kW, per kJ and per cycle, in different proportions.</p>

---

<!-- slide: lens -->

<p class="eyebrow">2 · The lens</p>

## 20-year cost ≈ a·P + b·E + wear(N, depth)

<table class="lens">
<tr><th>Option</th><th>a · per kW</th><th>b · per kJ</th><th>wear per cycle</th><th>So on a 1 s duty…</th></tr>
<tr><td>Supercaps</td><td>converter</td><td>cheap</td><td>small, if cycles are shallow</td><td>a·P dominates</td></tr>
<tr><td>SMES</td><td>converter, larger</td><td class="hi">magnet + structure</td><td>none</td><td>a·P, plus a magnet</td></tr>
<tr><td>LFP battery</td><td>converter</td><td>very cheap</td><td class="hi">large</td><td>wear dominates</td></tr>
<tr><td>Flywheels</td><td class="hi">machine priced per kW</td><td>rotor</td><td>small</td><td>pays a second a·P</td></tr>
<tr><td>No storage</td><td colspan="3">burn power to fill the dips: ~&#36;13M per MW over 20 years</td><td>worst</td></tr>
</table>

<p class="take">Predict the ranking from a, b and wear before running anything; then check the model agrees.</p>

<!-- notes: This is the mental model the whole cost section uses. Prediction: at ~1 s, per-kW costs dominate, so the winner is whoever has the cheapest power path and can survive the cycles. Flywheels buy a motor-generator per kW on top of the grid converter. LFP's per-kJ price is lowest but it ages fast under millions of cycles. -->

---

<!-- slide: answer -->

<p class="eyebrow">2 · Does the lens predict the model?</p>

## Yes: the power-priced and wear-limited options lose; it's SMES vs supercaps

<div class="bars">
<div class="n">Flywheels<small>pays per kW twice</small></div><div class="t"><i class="lo" style="width:93.7%"></i><span class="one" style="left:28.4%"></span></div><div class="x">$56M</div>
<div class="n">No storage<small>burns 3.3 MW of dips</small></div><div class="t"><i class="lo" style="width:72%"></i><span class="one" style="left:28.4%"></span></div><div class="x">$43M</div>
<div class="n">LFP battery<small>worn out every ~3.4 years</small></div><div class="t"><i class="lo" style="width:58.4%"></i><span class="one" style="left:28.4%"></span></div><div class="x">$35M</div>
<div class="n">SMES, REBCO 20 K<small>at materials cost</small></div><div class="t"><i class="lo" style="width:31.4%"></i><span class="one" style="left:28.4%"></span></div><div class="x">$18.8M</div>
<div class="n">SMES, NbTi 4 K<small>at materials cost</small></div><div class="t"><i class="lo" style="width:28%"></i><span class="one" style="left:28.4%"></span></div><div class="x">$16.8M</div>
<div class="n">Supercapacitors<small>$12k/kWh</small></div><div class="t"><i style="width:28.4%"></i><span class="one" style="left:28.4%"></span></div><div class="x">$17.0M</div>
</div>

<p class="legend">20-year cost, 20 MW site, discounted at 5 %, net of salvage. Dashed line: supercaps. SMES at materials cost only; building it costs more (turn 3). With sourced cost inputs and a mechanism wear model, both fall about &#36;6–8M and the gap holds: <b>&#36;12.3M vs &#36;10.9M</b> with both designs re-optimised (best of 24 optimiser starts).</p>

<!-- notes: alternatives.py, floors.py. Flywheels would need ~$140/kW to tie; sourced range $600–2,400/kW (PNNL/DOE 2019). LFP is $20M if shallow-cycle wear is slow. At materials cost SMES and supercaps are within $2M, so the details now matter. -->

---

<!-- slide: breakdown -->

<p class="eyebrow">2 · Inside the two finalists</p>

## The storage itself is a small part of the bill; converters are most of it

<div class="figside">
<img class="plot" src="out/breakdown.png" alt="Stacked bars of 20-year cost. SMES: storage 3.4, converters 8.2, controls and cryocooler 0.7, operating 5.3, replacements 4.0, minus 2.8 salvage, total 18.8 million dollars. Supercap: storage 2.3, converters 7.6, controls 0.4, operating 5.0, replacements 4.5, minus 2.8 salvage, total 17.0">
<div class="side">
<p class="call">P × &#36;250/kW</p>
<p>× 1.56 for contingency and balance of plant, bought twice in 20 years: about $11M of each total.</p>
<p>The lens said a·P would dominate at 1 s. It does: storage is $2–3M.</p>
</div>
</div>

<!-- notes: Totals reconcile exactly (decomp.py). The $1.8M gap: magnet vs cells +1.1, bigger SMES converter +1.0, chopper losses +0.3, supercap replacement −0.5. -->

---

<!-- slide: current -->

<p class="eyebrow">2 · Why SMES pays more per kW</p>

## A magnet stores energy as current, and current never stops flowing

<div class="two">
<div>
<div class="tool"><p class="eq">E = ½ L I²&emsp;&emsp;P = V · I</p><p>The converter's voltage is capped. At the bottom of a swing the current is lowest, so that is where power is hardest to deliver.</p></div>
<p>The optimizer keeps current between about <b>73 % and 100 %</b> of its peak, so the coil stores about <b>1.5×</b> the energy it uses. That floor is set by converter cost against coil size. The 10 kV cap doesn't bind: raising it saves nothing.</p>
</div>
<div>
<div class="tool"><p class="eq">loss = I · V_switch, all the time</p><p>A supercap's converter idles between swings. An SMES chopper carries the full coil current continuously: about <b>44 kW</b> of extra loss around the clock, plus 11 kW for the cryocooler.</p></div>
<p>So SMES gets a bigger converter <b>and</b> a permanent loss. Together: +$1.3M.</p>
</div>
</div>

<p class="take">Current-source storage pays for its current all the time; voltage-source storage pays only when it moves energy.</p>

<!-- notes: Usable fraction of a coil cycled between s·I_max and I_max is 1 − s². The optimizer picks about 7 kV, 3.7 kA, s ≈ 0.73: about 63 MJ stored for 42 MJ usable (workstreams/voltage.md). Converter cost rises as 1/s and coil size as 1/(1 − s²); that trade sets s. The other ~146 kW of converter loss is per-kWh loss the supercap pays too (workstreams/costs.md). A cheaper or lower-loss current-source converter would help SMES more than a cheaper magnet. -->

---

<!-- slide: div-bet -->
<!-- layout: title-left -->
<!-- class: divider -->

<div class="num">03</div>

# Test the bet

<p>SMES's whole advantage is no wear. How much is the supercap's wear actually worth?</p>

---

<!-- slide: wear -->

<p class="eyebrow">3 · How shallow cycles wear a cell</p>

## At shallow depth, wear is set by charge moved, so the bet is worth about $1M

<div class="two">
<div>
<div class="tool"><p class="eq">wear per cycle = w · D + (1 − w) · D<sup>k_f</sup></p><p>Two mechanisms: one scales with charge moved (D), the other is fatigue (k_f = 2–4). At D = 0.5–5 %, D beats D<sup>k_f</sup> by orders of magnitude, so the charge term wins whenever w is above about 1 %. The effective exponent is <b>k ≈ 1</b>.</p></div>
<p>The unknown isn't k: it's w, the share of rated cycle wear that comes from charge moved. The bank is oversized 7–8× for heat and voltage, which keeps every cycle shallow.</p>
</div>
<div>
<div class="stats" style="--n:1">
<div class="stat"><div class="v">$16.3M</div><div class="k">supercaps if wear is all fatigue (w = 0)</div></div>
<div class="stat"><div class="v">$17.6M</div><div class="k">mechanism model, median: SMES +$1.2M</div></div>
<div class="stat"><div class="v acc">$20.0M</div><div class="k">every wear input pessimistic: the only case SMES ($18.8M) wins</div></div>
</div>
</div>
</div>

<p class="take">SMES is cheaper in 5 % of samples. A $30k, 4-week pilot (trace-cycled vs floated cells) bounds w; the full test is $150–250k.</p>

<!-- notes: workstreams/wear.md. No public EDLC fade data exists below about 50 % depth. The model is calibrated to the datasheet's 10^6 full cycles, after removing calendar aging during that test (about 7.5 %, assuming 30 s cycles and 15 K self-heating). Electrolyte oxidation depends on time at voltage and temperature, already in the calendar term. SMES wins if trace-cycled cells fade more than about 1.5× faster than the datasheet implies. This is the turn where the hypothesis breaks: wear is real but cheap, because oversizing for heat and voltage already buys shallow cycles. -->

---

<!-- slide: budget -->

<p class="eyebrow">3 · So what may the magnet cost?</p>

## Cost is a straight line in magnet price, so there is an exact budget

<div class="bars">
<div class="n">REBCO: tape alone<small>$18/m, before any winding</small></div><div class="t"><i class="lo" style="width:41.6%"></i><span class="one" style="left:40.4%"></span></div><div class="x">$2.1M</div>
<div class="n">REBCO: materials<small>tape, copper, steel, cryostat</small></div><div class="t"><i class="lo" style="width:65.8%"></i><span class="one" style="left:40.4%"></span></div><div class="x">$3.3M</div>
<div class="n">NbTi: materials<small>wire, copper, steel, cryostat</small></div><div class="t"><i style="width:21%"></i><span class="one" style="left:24.2%"></span></div><div class="x">$1.05M</div>
<div class="n">NbTi: 100th coil built<small>line-by-line estimate</small></div><div class="t"><i class="lo" style="width:48.6%"></i><span class="one" style="left:24.2%"></span></div><div class="x">$2.4M</div>
<div class="n">NbTi: first coil built<small>line-by-line estimate</small></div><div class="t"><i class="lo" style="width:90.6%"></i><span class="one" style="left:24.2%"></span></div><div class="x">$4.5M</div>
</div>

<p class="legend">Dashed line: the most the whole magnet may cost to tie supercaps, &#36;2.0M for REBCO and &#36;1.2M for NbTi. Scale $0–5M. Each extra "materials cost" of build overhead adds $1.2M to SMES.</p>

<p class="take">When cost is linear in one input, solve for the break-even value instead of sweeping it.</p>

<!-- notes: floors.py. REBCO's tape alone is over its budget. Past built magnets of this size cost far more: REBCO median $18M, best 5 % $4.8M; NbTi median $25M, best 5 % $6.6M (fit to 34 magnets). -->

---

<!-- slide: wbs -->

<p class="eyebrow">3 · Why a built coil costs 4× its materials</p>

## Engineering is a fixed cost, and bought parts don't learn

<div class="two" style="grid-template-columns:1.25fr 1fr">
<div>
<div class="bars" style="grid-template-columns:200px 1fr 70px;gap:9px 14px">
<div class="n">Engineering<small>2k–12k hours</small></div><div class="t"><i style="width:90.6%"></i></div><div class="x">1.26</div>
<div class="n">Winding<small>33.5 km of wire</small></div><div class="t"><i class="lo" style="width:31.7%"></i></div><div class="x">0.44</div>
<div class="n">Cold test</div><div class="t"><i class="lo" style="width:27.3%"></i></div><div class="x">0.38</div>
<div class="n">Steel structure<small>10 t</small></div><div class="t"><i class="lo" style="width:25.2%"></i></div><div class="x">0.35</div>
<div class="n">Tooling</div><div class="t"><i class="lo" style="width:23.7%"></i></div><div class="x">0.33</div>
<div class="n">Cryostat<small>40 m²</small></div><div class="t"><i class="lo" style="width:22.3%"></i></div><div class="x">0.31</div>
<div class="n">9 smaller lines<small>wire, leads, dump, switch, QA…</small></div><div class="t"><i class="lo" style="width:100%"></i></div><div class="x">1.39</div>
</div>
<p class="legend">First NbTi coil, median $M: 103 MJ, 4.9 T, 3.3 m across. 20,000 samples of labelled guesses.</p>
</div>
<div>
<div class="tool"><p class="eq">labour × 0.85<sup>log₂ n</sup></p><p>An 85 % learning curve: each doubling of output cuts labour 15 %. 100 coils is 6.6 doublings, so labour falls to 34 %.</p></div>
<p>Wire, steel and cryostat don't learn, so the 100th coil still costs <b>$2.4M</b>, twice the budget. <b>0 of 20,000</b> samples fit under it.</p>
</div>
</div>

<!-- notes: wbs.py. Engineering and tooling are shared across a series. The converter, controls, cryoplant and land are priced elsewhere. The first-coil estimate sits below the best 5 % of past builds ($6.6M), so it isn't pessimistic. -->

---

<!-- slide: loads -->

<p class="eyebrow">3 · Where the bet could still pay</p>

## Faster swings mean more cycles per joule, which is where SMES gains

<div class="bars">
<div class="n">Typical load<small>rack caps on, 4×10⁶ cyc/yr</small></div><div class="t"><i style="width:0%"></i><span class="one" style="left:33.3%"></span></div><div class="x">none</div>
<div class="n">1 s lockstep<small>1.9×10⁷ cyc/yr</small></div><div class="t"><i style="width:91.3%"></i><span class="one" style="left:33.3%"></span></div><div class="x">2.7×</div>
<div class="n">3 s lockstep<small>9×10⁶ cyc/yr</small></div><div class="t"><i style="width:54.3%"></i><span class="one" style="left:33.3%"></span></div><div class="x">1.6×</div>
<div class="n">10 s lockstep<small>3×10⁶ cyc/yr</small></div><div class="t"><i style="width:2%"></i><span class="one" style="left:33.3%"></span></div><div class="x">0.06×</div>
<div class="n">42 measured H100/B200 traces<small>82 of 84 runs</small></div><div class="t"><i style="width:0%"></i><span class="one" style="left:33.3%"></span></div><div class="x">none</div>
</div>

<p class="legend">Bar: the build overhead (× materials cost) SMES can afford and still tie; dashed line = built at materials cost. "None": SMES loses even paying only for tape.</p>

<p class="take">In the lens: shorter swings shrink b·E and grow the wear term, the one SMES doesn't pay. Real traces aren't fast or synchronized enough.</p>

<!-- notes: Lockstep loads: square waves from 100 % to 15 % compute, every GPU in step, no rack capacitors. Measured: Elsayed et al. 2026, 8-GPU nodes at 20 ms, scaled to 20 MW. Offsetting nodes by ~50 ms barely changes it; independent phases make SMES lose everywhere. Spinor probably has better duty data than I do: ask. -->

---

<!-- slide: levers -->

<p class="eyebrow">3 · What would have to be true</p>

## Three things move the answer; finance doesn't

<div class="levers">
<div class="lever good"><div class="what">Fast lockstep load</div><div class="eff">none → 2.7×</div><p>1 s swings, no rack capacitors.</p></div>
<div class="lever good"><div class="what">Tape at $6/m</div><div class="eff">wins at 1×</div><p>Low end of 2030 forecasts; $10/m still loses by $0.4M.</p></div>
<div class="lever good"><div class="what">Pessimistic supercaps</div><div class="eff">none → 2.3×</div><p>$18k/kWh with fast wear, k = 1.</p></div>
<div class="lever"><div class="what">40-year horizon</div><div class="eff">2.3× → 2.6×</div><p>Best case; supercaps get replaced, the magnet doesn't.</p></div>
<div class="lever flat"><div class="what">Discount rate 3–10 %</div><div class="eff">2.8× → 1.7×</div><p>Best case; central stays at none.</p></div>
<div class="lever flat"><div class="what">Hybrid SMES + supercap</div><div class="eff">+$5–13M</div><p>Two converters and two stores for a small fast share.</p></div>
</div>

<p class="take">Stacking all three good levers passes 5×: enough for the best past builds (~2×), not the median (~13×).</p>

<!-- notes: Frame these as what Spinor would need to be true, not as my prediction. -->

---

<!-- slide: ways -->

<p class="eyebrow">3 · Every other way out, tested</p>

## Shape, voltage, rack storage and better prices don't close the gap

<div class="levers">
<div class="lever flat"><div class="what">Toroid instead of solenoid</div><div class="eff">+$4.8M</div><p>2.2× the tape, 4.5× the steel. The squat solenoid is optimal.</p></div>
<div class="lever flat"><div class="what">Force-balanced coil</div><div class="eff">+$9.5M</div><p>Saves cheap steel, spends expensive tape.</p></div>
<div class="lever flat"><div class="what">Raise the 10 kV cap</div><div class="eff">$0 to +$1.8M</div><p>It doesn't bind; insulation and series devices cost more.</p></div>
<div class="lever flat"><div class="what">Sourced cost inputs</div><div class="eff">gap +$1.4M</div><p>Both totals fall $6–8M. Prices alone give +$2.2M; the wear model and multi-start re-optimised designs bring it to +$1.4M. All inputs uncertain at once: SMES wins 21 % of draws.</p></div>
<div class="lever flat"><div class="what">Rack capacitors</div><div class="eff">no change</div><p>Today's 65 J/GPU only removes content above 8 Hz.</p></div>
<div class="lever good"><div class="what">In-rack supercap shelves</div><div class="eff">3.8 MJ left</div><p>Could shrink the facility store, if shelves cost under ~$10.5k.</p></div>
</div>

<p class="take">The magnet is only about $3.4M of an $18.9M total. Levers on the magnet alone can't move much; converters and the duty can.</p>

<!-- notes: workstreams/geometry.md, voltage.md, costs.md, rackcaps.md. The cost workstream's most valuable quote: the SMES chopper and the supercap DC-DC from the same vendor, so the margin cancels. -->

---

<!-- slide: voi -->

<p class="eyebrow">3 · Should we study more before deciding?</p>

## Information is only worth something if it could change the decision

<div class="two">
<div>
<div class="tool"><p class="eq">EVPI = E[cost | choose after knowing] − cost | choose now</p><p>The most it is worth paying to remove every uncertainty before choosing.</p></div>
<p>Inputs were varied together across their full ranges: SMES was cheaper in <b>3.5 %</b> of 200 sampled worlds, and only by a little.</p>
</div>
<div>
<div class="stats" style="--n:1">
<div class="stat"><div class="v">$31k</div><div class="k">value of perfect information, judgement ranges</div></div>
<div class="stat"><div class="v acc">$2.7M</div><div class="k">on very wide ranges: SMES cheaper in 10.6 % of 3,000 worlds</div></div>
<div class="stat"><div class="v">0</div><div class="k">inputs worth learning on their own</div></div>
</div>
</div>
</div>

<p class="take">On our ranges, nothing is worth measuring. Widen them and the one quote worth buying is a magnet build price together with tape.</p>

<!-- notes: voi.py, on the global-sensitivity samples (compliant load: $3k). Wear moves the supercap total by $2M, but even fast wear leaves SMES behind, so learning k doesn't change the choice. It only sees inside the sampled ranges, which are themselves judgement. Wide bands (workstreams/bands.md): magnet factor up to 30×, tape, supercap price, traces, site size; SMES wins ~2 in 3 when mf ≤ 3.3, supercap > $16k/kWh, tape ≤ $11/m. -->

---

<!-- slide: ride -->

<p class="eyebrow">3 · Two more ways out, tested</p>

## Ride-through favors supercaps; a 100 MW site is the one place SMES could win

<div class="two">
<div>
<h3>Hold the whole site through a sag</h3>
<div class="bars" style="grid-template-columns:110px 1fr 80px;gap:10px 14px">
<div class="n">none</div><div class="t"><i class="lo" style="width:46%"></i></div><div class="x">+$1.8M</div>
<div class="n">0.5 s</div><div class="t"><i class="lo" style="width:64%"></i></div><div class="x">+$2.5M</div>
<div class="n">1 s</div><div class="t"><i class="lo" style="width:77%"></i></div><div class="x">+$3.0M</div>
<div class="n">2 s</div><div class="t"><i class="lo" style="width:99%"></i></div><div class="x">+$3.9M</div>
</div>
<p class="legend">SMES minus supercap. A reserve is pure E: SMES pays b·E for it, while the oversized supercap bank already holds it.</p>
</div>
<div>
<h3>A 100 MW site: the one opening</h3>
<p>Under absolute grid limits, energy grows faster than the site: 5× the site needs hundreds of MJ. Magnet cost grows more slowly than energy, so a large <b>NbTi</b> coil wins on every filter and band rule, if it's cheap to build.</p>
<div class="stats" style="--n:2;margin-top:16px">
<div class="stat"><div class="v acc">1.6–3.3×</div><div class="k">materials cost: the most the NbTi coil may cost to win</div></div>
<div class="stat"><div class="v">2.1–2.9×</div><div class="k">a tenth ~420 MJ coil, scaled from our build estimate: wins by 1–4 %, under a 0.1 Hz rule no operator has adopted</div></div>
</div>
</div>
</div>

<!-- notes: ridethrough.py. Sag protection's value (Chen et al.'s payback) is equal for both, so it cancels; only the reserve's cost differs. workstreams/gridrules.md: break-even magnet factor 1.6 (ERCOT 10 MW / 5 s), 1.7 (0.2 Hz + 10 MW/s), 2.1 (0.3–0.7 Hz notch), 3.2 (0.1 Hz low-pass). REBCO loses (+$15M, matches ridethrough.py). ±$1M optimizer noise. workstreams/nbti-100mw.md: fixed build costs ($2.85M at 103 MJ) amortize on bigger coils. Only the 0.1 Hz rule survives: ~420 MJ, needs < $7M first unit / $5M at ten. ERCOT and ride-through need 2–6 GJ coils and win only under implausible scaling. -->

---

<!-- slide: shared -->

<p class="eyebrow">3 · The competitor I didn't expect</p>

## A battery the site already owns might smooth cheaply, or might not

<div class="two">
<div>
<div class="tool"><p class="eq">charge only what this job adds</p><p>If a 20 MW, 2-hour battery is there for backup or trading anyway, smoothing costs only its extra wear and losses. Its huge E makes every swing tiny: about 710 full-equivalent cycles a year.</p></div>
<p>Same unknown as supercaps: <b>nobody has measured</b> wear at these depths. It also assumes the battery's converter can follow 1-second swings.</p>
</div>
<div>
<div class="stats" style="--n:1">
<div class="stat"><div class="v acc">&#36;4M</div><div class="k">if shallow cycles are 20× gentler per cycle-equivalent (r = 0.05)</div></div>
<div class="stat"><div class="v">r ≈ 0.5</div><div class="k">ties the supercap (&#36;17M)</div></div>
<div class="stat"><div class="v">&#36;32M</div><div class="k">if shallow cycles wear like full ones (r = 1): the main LFP study suggests they may</div></div>
</div>
</div>
</div>

<!-- notes: alternatives.py / ai_smoothing.lfp_shared_marginal. workstreams/wear.md: r is a shallow cycle's wear per full-equivalent cycle relative to a full cycle; Naumann 2020 (TUM, JPS 451:227666) found shallow mid-SoC cycles caused unexpectedly large, partly reversible loss, so a low r is not supported; 0.05–1 is the honest range. A lower bound: no extra converter, no conflict with backup reserve or trading. If true, the competitor for SMES on AI sites is a battery the customer already bought. -->

---

<!-- slide: div-eng -->
<!-- layout: title-left -->
<!-- class: divider -->

<div class="num">04</div>

# Build it

<p>To meet the budget, a magnet needs less copper and less steel. Two pieces of physics say how far you can go.</p>

---

<!-- slide: engineering -->

<p class="eyebrow">4 · Limits of a cheap coil</p>

## Less copper runs into quench; less steel runs into delamination

<div class="two">
<div>
<div class="tool"><p class="eq">∫ J² dt = ∫ C(T) / ρ(T) dT</p><p>In a quench, the current's heat goes into the copper until the dump finishes. Less copper means higher J, so a hotter hot spot. REBCO's normal zone spreads at only 0.2–0.3 m/s, so detection is slow.</p></div>
<div class="stats" style="--n:1"><div class="stat"><div class="v acc">224<small>K</small></div><div class="k">hot spot, against a 150 K limit (FiQuS; not mesh-converged)</div></div></div>
</div>
<div>
<div class="tool"><p class="eq">σ ≈ J · B · r     M ≥ E ρ / σ</p><p>The Lorentz force grows with field and radius. The virial theorem sets a floor on structure mass: ~3 t of steel at 300 MPa for 103 MJ. The design carries 10 t.</p></div>
<div class="stats" style="--n:1"><div class="stat"><div class="v acc">~40<small>MPa</small></div><div class="k">transverse tension in REBCO: delamination range (Code_Aster 3D)</div></div></div>
</div>
</div>

<!-- notes: Both are models without measurement. The cost model uses a 0.5 s detection time for REBCO; faster detection (fiber, co-wound sensing) would let the magnet carry less copper. A band with no case walls gave only +0.4 MPa compression; it needs a 3D model and a test. -->

---

<!-- slide: div-market -->
<!-- layout: title-left -->
<!-- class: divider -->

<div class="num">05</div>

# Know the market

<p>The physics says what each technology costs. The market says who has to pay, who decides, and who is already selling.</p>

---

<!-- slide: chain -->

<p class="eyebrow">5 · Who is who</p>

## The grid has the problem, the site owner pays, and three kinds of fix compete with doing nothing

<div class="levers">
<div class="lever flat"><div class="what">Grid operator</div><div class="eff">sets the rule</div><p>ERCOT, PJM, NERC. Sees oscillations and ride-through trips; writes the limit every site must meet.</p></div>
<div class="lever flat"><div class="what">Site owner</div><div class="eff">pays to comply</div><p>Hyperscaler, neocloud or colo. Buys the cheapest way to meet the rule, including doing nothing clever.</p></div>
<div class="lever good"><div class="what">In the rack</div><div class="eff">NVIDIA, PSU makers</div><p>GB300-class power smoothing: rack capacitors, power caps, burn modes. Free to the site, first in line.</p></div>
<div class="lever good"><div class="what">At the site</div><div class="eff">supercaps, batteries</div><p>Siemens + Skeleton, Panasonic, Musashi via FLEX, Capacitech; battery integrators.</p></div>
<div class="lever flat"><div class="what">Superconducting</div><div class="eff">startups</div><p>Canyon Magnet Energy (SMES + rack demo), Spinor, VEIR (superconducting cables, not storage).</p></div>
<div class="lever flat"><div class="what">Fallback</div><div class="eff">&#36;43.2M</div><p>No storage: waste power to hide the swing. Every option is priced against this.</p></div>
</div>

<p class="take">You are not selling storage. You are selling the cheapest way for a site owner to pass a grid rule, against rivals one layer closer to the GPU.</p>

<!-- notes: Siemens invested in Skeleton and announced an exclusive partnership on 14 Oct 2026 (Verdantix). Canyon Magnet Energy, NJ, founded 2023, SMASH product (Data Center Frontier podcast, Nov 2025). Spinor: the public profile (f4.fund) says only "superconducting power systems". The $43.2M is our burn-only compliant case (floors.json). Ask yourself: why does the in-rack layer win ties? -->

---

<!-- slide: rules -->

<p class="eyebrow">5 · How rules get made</p>

## The rule is still being written, and it decides the winner

<div class="two">
<div><h3>ERCOT, the furthest along</h3><p><b>Oct 2024:</b> ~50 MW peak-to-peak oscillation at ~23 Hz seen in large-load telemetry.<br><b>Feb 2026:</b> working group proposes "no more than 10 MW change in any 5 s".<br><b>Jul 2026:</b> regulator approves NOGRR 282, ride-through only.<br><b>Sep 2026:</b> a draft rule on MW variation is listed, not adopted.</p></div>
<div><h3>Everyone else</h3><p><b>PJM:</b> ride-through now; ramp rules planned for Q1 2027.<br><b>NERC:</b> large-load guideline mentions oscillation mitigation, no number.<br><b>EirGrid:</b> ride-through and RoCoF, no ramp limit.<br><b>No one</b> has a frequency-band rule like "nothing faster than 0.1 Hz".</p></div>
</div>

<div class="stats">
<div class="stat"><div class="v">1.6×</div><div class="k">break-even magnet factor at 100 MW under ERCOT's 10 MW / 5 s draft</div></div>
<div class="stat"><div class="v acc">3.3×</div><div class="k">under a 0.1 Hz rule nobody has written</div></div>
<div class="stat"><div class="v">0</div><div class="k">adopted limits on how fast a large load may swing; ride-through is the only rule in force</div></div>
</div>

<p class="take">A strict, low-frequency rule at large sites is SMES's only market. Watching how rules are drafted is worth more than another design iteration.</p>

<!-- notes: sources in workstreams/gridrules.md; ERCOT LLWG decks Feb, Apr, Jun 2026; PUCT approved NOGRR 282 on 9 Jul 2026. ERCOT's own trade-off: a strict rule means fewer grid studies but costs loads more. Who pays for monitoring and mitigation is not stated in anything I found; open question. -->

---

<!-- slide: incumbents -->

<p class="eyebrow">5 · What the money says</p>

## Incumbents are betting on supercaps, so SMES must win on a duty they can't serve

<div class="two">
<div><h3>Signals</h3><p><b>Siemens</b> took a stake in Skeleton and sells a site-level supercap bank (E-statcom).<br><b>Panasonic and Musashi</b> push supercaps into PSUs and racks.<br><b>Analysts</b> split: IDTechEx sees supercaps in three roles; others expect batteries to do most of the smoothing.<br><b>OCP</b> rates SMES "exploratory" for data center power quality.</p></div>
<div><h3>What that means for SMES</h3><p>Supercaps have a <b>channel</b> (Siemens sells to every big site) and <b>learning</b> (cells by the million). A magnet has neither.<br>Our model agrees: at 20 MW, converters dominate and SMES loses by about &#36;1.6M.<br>So the opening is where stored energy dominates: <b>100 MW, hundreds of MJ, a strict rule</b>.</p></div>
</div>

<p class="take">Ask of any storage pitch: which rule, at what site size, against whose channel?</p>

<!-- notes: Verdantix, 14 Oct 2026; IDTechEx Sep 2026; OCP document on data-center power quality. Battery view: datacenterknowledge "Can supercapacitors smooth AI's power swings?". These are market signals, not evidence about cost. -->

---

<!-- slide: reframe -->

<p class="eyebrow">5 · Questioning the frame</p>

## Change the frame and the answer holds, except where the voltage fits

<div class="levers">
<div class="lever flat"><div class="what">800 V DC data center</div><div class="eff">+&#36;3.2M</div><p>Supercaps sit near 800 V; a coil there needs 32 kA or a step-up stage. Each extra stage costs ~&#36;4M.</p></div>
<div class="lever flat"><div class="what">GPUs and racks smooth first</div><div class="eff">+&#36;1.3–2.7M</div><p>The site market shrinks, and GPUs and racks take the fast content first: exactly what SMES is good at.</p></div>
<div class="lever flat"><div class="what">Hybrid split by frequency</div><div class="eff">+&#36;2.0–5.6M</div><p>Both halves still peak near full power, so you buy two converters.</p></div>
<div class="lever flat"><div class="what">Wait for cheaper tape</div><div class="eff">2029–32, if</div><p>…supercap prices stop falling. At their historical −3 %/yr it shrinks to +&#36;0.2M by 2040 without crossing.</p></div>
<div class="lever good"><div class="what">10 kV DC bus</div><div class="eff">−&#36;2.4M</div><p>Only if the supercap can't be stacked to 10 kV, and a tie at EV-charger module prices. Nobody is building this bus, but an SST has medium-voltage stages inside.</p></div>
<div class="lever good"><div class="what">100 MW, built soon</div><div class="eff">window narrows</div><p>NbTi's materials-cost lead falls from &#36;11M to ~&#36;6M by 2040 as supercaps learn.</p></div>
</div>

<p class="take">Rule seven: match the bus voltage. The store that needs an extra conversion stage loses, whatever its physics.</p>

<!-- notes: workstreams/dc.md, source.md, hybrid.md, time.md. Questions to ask yourself: why does removing the inverter from both sides change nothing? Why does removing the fast content hurt SMES more than shrinking the whole duty? Where inside a solid-state transformer is the DC voltage medium, and could a coil live there? -->

---

<!-- slide: tools -->

<p class="eyebrow">What to take away</p>

## Six rules that work on any storage problem

<div class="levers">
<div class="lever good"><div class="what">E / P first</div><p>The duration tells you which technologies are even in range.</p></div>
<div class="lever good"><div class="what">a·P + b·E + wear</div><p>Predict the ranking before you model it.</p></div>
<div class="lever good"><div class="what">E ≥ ΔP² / 2R</div><p>Energy grows with the square of the swing; real traces need more.</p></div>
<div class="lever good"><div class="what">Wear ∝ charge moved</div><p>At shallow depth, throughput wear dominates: k ≈ 1.</p></div>
<div class="lever good"><div class="what">Solve for break-even</div><p>A linear cost gives an exact budget, not a sweep.</p></div>
<div class="lever good"><div class="what">EVPI before more study</div><p>Only uncertainty that can flip the choice is worth buying down.</p></div>
</div>

<p class="take">For SMES on AI duty today: converters and current, not the magnet's wear advantage, decide it.</p>

<!-- notes: Recap the story: the bet was no wear; wear turned out cheap because supercaps are already oversized; what's left is the magnet's energy cost and a larger, always-on converter. -->

---

<!-- slide: methods -->

<p class="eyebrow">Methods</p>

## From a power trace to a 20-year cost

<div class="chain">
<div class="link"><b>Trace</b><span>synthetic or measured GPU power</span></div><div class="arr">→</div>
<div class="link"><b>Grid controller</b><span>corner frequency, ramp limit</span></div><div class="arr">→</div>
<div class="link"><b>Duty</b><span>P, E, rainflow cycle spectrum</span></div><div class="arr">→</div>
<div class="link"><b>Optimize + cost</b><span>each technology designed for the duty</span></div>
</div>

<div class="two">
<div><h3>Economics</h3><ul><li>SciPy differential evolution per design</li><li>rainflow cycle counting → aging</li><li>discounting, replacements, salvage value</li></ul></div>
<div><h3>Engineering and checks</h3><ul><li>FiQuS (AC loss, quench), dolfinx, Code_Aster</li><li>blind 5 MJ coil field check: 0.86 vs 0.872</li><li>three adversarial audits; every fix ablated one at a time</li></ul></div>
</div>

<!-- notes: Checks: FiQuS AC loss matches Norris; inductance within 1 %; filament-loop field engine within 0.1 %; a mutation test (13 planted defects). Numerical checks show the code solves the equations; they do not show the equations describe a real magnet. -->

---

<!-- slide: assumptions -->

<p class="eyebrow">What I'm least sure of</p>

## The guesses that matter most

<table class="reg">
<tr><td>Supercap wear exponent k</td><td class="v">1.5</td><td>worth ~$2M; unmeasured at 0.5–5 % swings</td><td><span class="chip guess">guess</span></td></tr>
<tr><td>Build hours and rates</td><td class="v">$4.5M coil</td><td>line-by-line estimate; engineering hours drive the spread</td><td><span class="chip guess">guess</span></td></tr>
<tr><td>Converter cost</td><td class="v">$250/kW</td><td>~$11M of each total with replacement; no quote</td><td><span class="chip">judgement</span></td></tr>
<tr><td>How node traces add up</td><td class="v">lockstep</td><td>synchronous training keeps nodes close in phase</td><td><span class="chip">judgement</span></td></tr>
<tr><td>REBCO tape price</td><td class="v">$18/m</td><td>market reports, no quotes; $6–30 tested</td><td><span class="chip src">sourced</span></td></tr>
<tr><td>Supercap installed price</td><td class="v">$12k/kWh</td><td>public quotes; $6–25k tested</td><td><span class="chip">judgement</span></td></tr>
<tr><td>Flywheel price</td><td class="v">$1,200/kW</td><td>PNNL/DOE 2019 range $600–2,400</td><td><span class="chip src">sourced</span></td></tr>
</table>

<p class="foot">Full register: studies/economics/ASSUMPTIONS.md, each entry labeled sourced, judgement or guess.</p>

<!-- notes: This is where I'd most like their input. Quotes for tape, supercaps and converters would replace three of these. -->

---

<!-- slide: close -->

<p class="eyebrow">Questions for you</p>

## What would you push on?

<div class="two" style="margin-top:10px">
<div>
<p class="ask">What duty are you designing for?</p>
<p class="ask">What does your first magnet cost, against its materials?</p>
<p class="ask">Which of my assumptions is weakest?</p>
</div>
<div>
<h3>Where I could help</h3>
<ul>
<li>grid rules → a sizing spec</li>
<li>a lower-loss current-source converter case</li>
<li>magnet layouts that use less tape</li>
<li>a costed build plan for your coil</li>
<li>replacing assumed prices with quotes</li>
<li>a supercap shallow-cycle wear test</li>
</ul>
</div>
</div>

<!-- notes: End on questions, not a verdict. Gaps I know about: no quotes, no measurements, no engineer review. -->
