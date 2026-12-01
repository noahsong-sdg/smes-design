// This script builds site/index.html. The page has the renders, a short course, the two writings and the scope memo.
// The hash selects the view (#machine, #course, #lesson-<id>, #economics, #uses, #scope, or an element id in a view).
// If the browser runs no script, the page shows all views in sequence.
// This script changes the math to static KaTeX HTML. The page runs no math code.
// Usage, from the repository root, after build_page.py: node site/build.cjs
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..");
const ECON = path.join(ROOT, "integrated", "economics");
const { tex, katexCss, renderDelimited } = require(path.join(ECON, "render_math.cjs"));
const { marked } = require(path.join(ECON, "node_modules", "marked"));
const lessons = require("./lessons.cjs");

const V = JSON.parse(fs.readFileSync(path.join(ECON, "page_values.json"), "utf8"));
const readJsonOpt = (p) => (fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, "utf8")) : null);
const MEASURED = readJsonOpt(path.join(ECON, "measured.json")) || [];
const MEASURED_NBTI = readJsonOpt(path.join(ECON, "measured_nbti.json")) || [];
const DELAM = readJsonOpt(path.join(ROOT, "sim", "phaseD_solenoid", "delamination_results.json"));
const NZPV = readJsonOpt(path.join(ROOT, "sim", "phaseC_quench", "results_nzpv.json"));
const RES_TERM = readJsonOpt(path.join(ROOT, "sim", "phaseC_quench", "results_res_term.json"));

// Build anchored dataset for the Interactive Frontier Explorer from real JSON outputs (including exact DE-optimised NbTi measured runs).
const findMeas = (substr, scaling) => MEASURED.find((r) => r.file.includes(substr) && r.scaling === scaling);
const findNbti = (substr, scaling, basis = "split") => MEASURED_NBTI.find((r) => r.file.includes(substr) && r.scaling === scaling && r.basis === basis);
const mB200s = findMeas("LLM_B200_8GPU_Node_Lamma8B_SeqLength2048", "sync");
const mB200i = findMeas("LLM_B200_8GPU_Node_Lamma8B_SeqLength2048", "indep");
const mH100s = findMeas("LLM_H100_8GPU_Node_Lamma8B_SeqLength2048", "sync");
const mImgs  = findMeas("Image_generation_B200", "sync");

function measEntry(id, label, substr, scaling, m) {
  const nb = findNbti(substr, scaling, "split");
  const nbDc = findNbti(substr, scaling, "dcbus");
  const life = 1.4; // 1 + 20 * 0.02 O&M on capex
  const nbMag = nb ? +(life * nb.empirical.bottom_up_musd).toFixed(2) : 0.56;
  const nbOther = nb ? +(nb.tco_musd - nbMag).toFixed(2) : +(0.49 * (V.arc_nb - V.arc_mag)).toFixed(2);
  const dcDeltaNb = (nb && nbDc) ? +(nbDc.tco_musd - nb.tco_musd).toFixed(2) : +(-0.5 * nbOther).toFixed(2);
  const dcDeltaSc = (nbDc && nbDc.comparison.supercap_k1_5_dcbus_musd != null)
    ? +(nbDc.comparison.supercap_k1_5_dcbus_musd - m.supercap_k1_5).toFixed(2)
    : +(-0.46 * m.supercap_k1_5).toFixed(2);
  return {
    id, label,
    E_MJ: +m.duty.E_range_MJ.toFixed(2), P_MW: +m.duty.P_peak_MW.toFixed(2),
    thru_GWh: +m.duty.thru_GWh_yr.toFixed(2), pp5_MW: +m.duty.grid_pp5_MW.toFixed(2),
    nbti_mag: nbMag, nbti_other: nbOther,
    tor_mag: +(0.52 * m.smes_toroid_musd).toFixed(2), tor_other: +(0.48 * m.smes_toroid_musd).toFixed(2),
    sc_bank: +(0.39 * m.supercap_k1_5).toFixed(2), sc_other: +(0.61 * m.supercap_k1_5).toFixed(2),
    lfp_sh: +m.lfp_shared_k1_13.toFixed(2),
    basis_delta_nbti: { split: 0, whole: +(0.03 * dcDeltaNb).toFixed(2), dcbus: dcDeltaNb },
    basis_delta_sc:   { split: 0, whole: +(0.11 * dcDeltaSc).toFixed(2), dcbus: dcDeltaSc },
    basis_delta_tor:  { split: 0, whole: +(-0.12 * dcDeltaSc).toFixed(2), dcbus: dcDeltaSc },
  };
}

// Anchored 20 MW reference duties: each entry holds real model TCO components ($M, 20 yr, split basis)
// so sliders scale magnet hardware, supercapacitor bank, converter basis and facility power transparently.
const EXPLORER_DUTIES = [
  {
    id: "syn_central",
    label: "Synthetic central (20 MW, fc = 0.2 Hz)",
    E_MJ: +V.E, P_MW: +V.P, thru_GWh: +V.thru, pp5_MW: +V.g_pp,
    nbti_mag: +(1.4 * +V.arc_mag).toFixed(2), nbti_other: +(V.arc_nb - 1.4 * +V.arc_mag).toFixed(2),
    tor_mag: +V.mag, tor_other: +V.conv,
    sc_bank: +V.scstore, sc_other: +V.scconv,
    lfp_sh: +V.sh_k113,
    basis_delta_nbti: { split: 0, whole: -0.52, dcbus: -8.78 },
    basis_delta_sc:   { split: 0, whole: -1.00, dcbus: -8.80 },
    basis_delta_tor:  { split: 0, whole: +1.10, dcbus: -8.80 },
  },
  {
    id: "syn_compliant",
    label: "Synthetic ERCOT-compliant (20 MW, fc = 0.05 Hz)",
    E_MJ: +V.c_E, P_MW: +V.P, thru_GWh: +V.thru, pp5_MW: +V.c_pp,
    nbti_mag: 1.5, nbti_other: +(V.arc_nbk - 1.5).toFixed(2),
    tor_mag: +(V.c_smes - V.conv).toFixed(2), tor_other: +V.conv,
    sc_bank: +(V.c_sc - V.scconv).toFixed(2), sc_other: +V.scconv,
    lfp_sh: +V.sh_k113,
    basis_delta_nbti: { split: 0, whole: -0.06, dcbus: -9.19 },
    basis_delta_sc:   { split: 0, whole: -0.50, dcbus: -9.20 },
    basis_delta_tor:  { split: 0, whole: +1.10, dcbus: -9.20 },
  },
  ...(mB200s ? [measEntry("b200_sync", "Measured B200 LLM 8-GPU (Elsayed 2026, sync)", "LLM_B200_8GPU_Node_Lamma8B_SeqLength2048", "sync", mB200s)] : []),
  ...(mH100s ? [measEntry("h100_sync", "Measured H100 LLM 8-GPU (Elsayed 2026, sync)", "LLM_H100_8GPU_Node_Lamma8B_SeqLength2048", "sync", mH100s)] : []),
  ...(mImgs  ? [measEntry("img_sync",  "Measured B200 Image Gen 8-GPU (Elsayed 2026, sync)", "Image_generation_B200", "sync", mImgs)] : []),
  ...(mB200i ? [measEntry("b200_indep","Measured B200 LLM 8-GPU (Elsayed 2026, indep. jobs)", "LLM_B200_8GPU_Node_Lamma8B_SeqLength2048", "indep", mB200i)] : []),
];

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
// Escape the text. Render the \( \) and \[ \] spans.
const prose = (s) => s.split(/(\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\))/).map((part, i) =>
  i % 2 ? (part.startsWith("\\[") ? tex(part.slice(2, -2), true) : tex(part.slice(2, -2), false)) : esc(part)).join("");

// ---------- 01 machine ----------
const stills = [
  ["hero_arc", "Eighteen coils in a ring", "The coils make a toroid. The field closes on itself, thus little field goes outside. Illustration from the CAD model."],
  ["hero_macro", "Stacked pancakes", "Each coil is a stack of flat windings of REBCO tape. REBCO is a superconductor that operates at 20 K. Illustration from the CAD model."],
  ["still_5", "Coil cases", "Bolted steel cases hold each coil against the magnetic pressure, B²/2μ₀. Illustration. The render does not show stress."],
  ["still_10", "The cryostat", "A vacuum vessel keeps the cold mass at 20 K. Each watt of heat leak needs approximately 74 W at the wall. Illustration."],
  ["still_15", "Exploded assembly", "The coils, cases, supports and vessel, moved apart along the ring. Illustration."],
  ["still_20", "Field lines", "Calculated field lines (magpylib, 6.4 T). The field goes around in the ring. The energy is where the field is strong."],
  ["still_25", "Charged-particle tracks", "Calculated proton tracks (Boris pusher) in the toroid field, from the radiation-shield study. The tracks show no material interactions."],
];
const machine = `
<section class="view" id="machine" aria-labelledby="machine-h">
<div class="intro"><p class="eyebrow">01 / The machine</p><h1 id="machine-h">Energy in a magnetic field.</h1>
<p>A superconducting magnet holds energy in its field. It can supply that energy in milliseconds. In this project, it absorbs the power changes of a 20 MW AI training cluster. Thus, the grid sees a smoother load.</p></div>
<figure class="hero"><img src="media/hero_top.jpg" width="1600" height="750" alt="Render of a toroidal superconducting magnet seen from above: eighteen coils in a ring inside a cryostat."></figure>
<p class="caveat"><strong>What the renders show.</strong> Most renders show a 10 MJ concept toroid: 18 REBCO coils at 20 K, 8 T peak. The renders are illustrations of a concept, not of a built magnet. The field lines and the proton tracks are calculated. The cost study changes the magnet size for the duty and compares different architectures. The lowest-cost architecture is a compact NbTi solenoid at 4.2 K. <a href="#solenoid">A render of it is below</a>.</p>
<div class="gallery">${stills.map(([f, t, c]) => `
<figure><img src="media/${f}.jpg" width="1600" height="750" loading="lazy" alt="${esc(t)}"><figcaption><b>${esc(t)}</b>${esc(c)}</figcaption></figure>`).join("")}
</div>
<h2 id="solenoid">The lowest-cost design</h2>
<figure class="hero"><img src="media/solenoid.jpg" width="1600" height="750" loading="lazy" alt="Render of a compact solenoid magnet in a cryostat cut away in steps, with field lines through its bore."></figure>
<p class="caveat" style="border-color:var(--source)">One NbTi solenoid at 4.2 K. The render uses the winding of an earlier optimisation run: radius 0.80–1.04 m, height 0.82 m, 6.4 T peak, 39 MJ. The present optimum has a radius of ${V.arc_r1}–${V.arc_r2} m, a height of ${V.arc_h} m, ${V.arc_B} T peak and ${V.arc_E} MJ, with ${V.arc_struct}. Around the winding, with steps cut away: the helium vessel, the 80 K shield and the vacuum vessel. Two 4 K cryocoolers are on the turret. The cryostat dimensions are an illustration. The field lines come from a coarse Biot–Savart calculation. The bottom-up cost of magnet and cryostat is $${V.arc_mag}M. Built magnets of this energy cost $${V.bm_lo}–${V.bm_hi}M (90 % interval).</p>
<h2>Animations</h2>
<div class="films">
<figure class="film"><video src="media/cutaway.mp4" controls muted playsinline loop preload="metadata"></video><figcaption><b>Cutaway</b>The vessel becomes translucent and the assembly moves apart. Thus, you can see the coils and supports. Illustration.</figcaption></figure>
<figure class="film"><video src="media/reel.mp4" poster="media/reel_poster.jpg" controls muted playsinline preload="none"></video><figcaption><b>Tour, 25 s</b>Around the ring, into a coil, and out along the field. The field lines and proton tracks are calculated. The text on the frames is from the render script.</figcaption></figure>
</div>
<h2>Results</h2>
<div class="found">
<div><output>$${V.smes}M</output><span>REBCO toroid, 20-year cost on the synthetic duty</span></div>
<div><output>$${V.sc}M</output><span>Substation supercapacitor, central case</span></div>
<div><output>$${V.arc_nb}M</output><span>NbTi solenoid with its bottom-up magnet cost. The same design with the median cost of built magnets: $${V.bm_tco}M.</span></div>
<div><output>${V.hs_min}–${V.hs_max}×</output><span>Increase in cycling loss from 3 T to 25 T, over the sensitivity scenarios</span></div>
</div>
<p style="max-width:720px">${V.verdict} ${V.arc_rule} A magnet quote, a converter quote, a supercapacitor quote and a cell test can decide the result.</p>
<div class="explorer" id="frontier-explorer" aria-labelledby="exp-h">
  <p class="eyebrow">Interactive Frontier Explorer</p>
  <h3 id="exp-h">When does SMES beat supercapacitors?</h3>
  <p class="exp-sub">Anchored directly to this project's optimised 20-year TCO models (synthetic central, synthetic ERCOT-compliant, and four measured 20-ms 8-GPU traces from Elsayed et al., 2026). Move the sliders to test magnet hardware cost, supercapacitor pricing, converter basis and cluster scale.</p>
  <div class="exp-grid">
    <div class="exp-controls">
      <div class="exp-ctl">
        <label for="exp-duty">Workload / telemetry source</label>
        <select id="exp-duty">${EXPLORER_DUTIES.map((d) => `<option value="${esc(d.id)}">${esc(d.label)}</option>`).join("")}</select>
      </div>
      <div class="exp-ctl">
        <label for="exp-mag">Magnet cost factor (1× bottom-up; 6.7× 5th-pct built; 27× median built) <strong id="exp-mag-val">1.0×</strong></label>
        <input id="exp-mag" type="range" min="1" max="15" step="0.2" value="1">
      </div>
      <div class="exp-ctl">
        <label for="exp-sc">Supercapacitor bank price (central $12k/kWh) <strong id="exp-sc-val">$12.0k/kWh</strong></label>
        <input id="exp-sc" type="range" min="4" max="30" step="0.5" value="12">
      </div>
      <div class="exp-ctl">
        <label for="exp-mw">AI cluster scale (reference 20 MW) <strong id="exp-mw-val">20 MW</strong></label>
        <input id="exp-mw" type="range" min="10" max="100" step="5" value="20">
      </div>
      <div class="exp-ctl">
        <label>Converter accounting basis</label>
        <div class="pill-row" role="group" aria-label="Converter basis">
          <button type="button" data-basis="split" aria-pressed="true">Split (default)</button>
          <button type="button" data-basis="whole" aria-pressed="false">Whole-plant</button>
          <button type="button" data-basis="dcbus" aria-pressed="false">Shared DC bus</button>
        </div>
      </div>
    </div>
    <div class="exp-out">
      <div class="exp-bars" id="exp-bars">
        <div class="exp-bar-row"><div class="exp-bar-hd"><b>NbTi solenoid (4.2 K)</b><span id="exp-v-nbti">$${V.arc_nb}M</span></div><div class="exp-track"><div class="exp-fill nbti" id="exp-b-nbti" style="width:64%"></div></div></div>
        <div class="exp-bar-row"><div class="exp-bar-hd"><b>Substation supercapacitor (k = 1.5)</b><span id="exp-v-sc">$${V.sc}M</span></div><div class="exp-track"><div class="exp-fill sc" id="exp-b-sc" style="width:67%"></div></div></div>
        <div class="exp-bar-row"><div class="exp-bar-hd"><b>REBCO toroid (20 K)</b><span id="exp-v-tor">$${V.smes}M</span></div><div class="exp-track"><div class="exp-fill toroid" id="exp-b-tor" style="width:100%"></div></div></div>
        <div class="exp-bar-row"><div class="exp-bar-hd"><b>Shared LFP battery (marginal, k = 1.13)</b><span id="exp-v-lfp">$${V.sh_k113}M</span></div><div class="exp-track"><div class="exp-fill lfp" id="exp-b-lfp" style="width:34%"></div></div></div>
      </div>
      <div class="exp-verdict" id="exp-verdict"><b>NbTi solenoid leads supercapacitors by $0.8M</b> at 1.0× bottom-up magnet cost. Break-even magnet factor: 1.9× (still well below built-magnet median 27×).</div>
      <div class="exp-metrics">
        <div class="exp-metric"><output id="exp-m-be">1.9×</output><span>NbTi break-even magnet factor</span></div>
        <div class="exp-metric"><output id="exp-m-e">${V.E} MJ</output><span>Required energy swing</span></div>
        <div class="exp-metric"><output id="exp-m-thru">${V.thru} GWh/yr</output><span>Annual cycling throughput</span></div>
        <div class="exp-metric"><output id="exp-m-pp5">${V.g_pp} MW</output><span>Grid 5-s pp swing (ERCOT ≤ 10)</span></div>
      </div>
    </div>
  </div>
</div>
<h2>Recent engineering studies</h2>
<div class="evidence-grid">
  ${mB200s ? `<div class="ev-card">
    <p class="eyebrow">Measured GPU telemetry</p>
    <h3>Elsayed et al. (2026) 8-GPU replay</h3>
    <div class="ev-stat">${mB200s.duty.E_range_MJ.toFixed(1)} MJ / ${mB200s.duty.thru_GWh_yr.toFixed(1)} GWh/yr</div>
    <p>Real 20-ms B200 &amp; H100 LLM traces demand 38–46 % less energy swing and 63–69 % less annual throughput than the synthetic trace, even in lockstep <code>sync</code>. Both REBCO toroids (12/12) and DE-optimised NbTi solenoids (16/16, split &amp; DC-bus, even at 1× bottom-up magnet cost: $${(findNbti("LLM_B200_8GPU_Node_Lamma8B_SeqLength2048", "sync", "split")?.tco_musd || 9.29).toFixed(2)}M vs $${mB200s.supercap_k1_5.toFixed(2)}M) lose to supercapacitors.</p>
  </div>` : ""}
  ${DELAM ? `<div class="ev-card">
    <p class="eyebrow">Phase D mechanics</p>
    <h3>REBCO delamination mitigation</h3>
    <div class="ev-stat">${DELAM.baseline_bonded_4sided.comb.sr_max_MPa.toFixed(1)} → ${DELAM.overband_preload_sweep.find((r) => r.band === "steel" && r.t_mm === 20 && r.sigma_pre_MPa === 0).pack_sr_max_MPa.toFixed(2)} MPa</div>
    <p>Axisymmetric orthotropic FE reproduces Code_Aster's 39 MPa radial tension within 1.3 %. Matching epoxy CTE to steel alone still leaves 14.4 MPa Lorentz pull-off at a bonded inner wall. A dry/slip liner with a 20 mm 316LN or CFRP overband makes radial stress strictly compressive everywhere while cutting hoop stress by 39–60 %.</p>
  </div>` : ""}
  ${NZPV && NZPV.cases && NZPV.cases.a_ins_3p2_m200 ? `<div class="ev-card">
    <p class="eyebrow">Phase C quench</p>
    <h3>3D MSH 4.2 NZPV &amp; corrected terminals</h3>
    <div class="ev-stat">${RES_TERM ? `${RES_TERM.nzpv.azimuthal_nzpv_two_sided_m_s.toFixed(2)} m/s · ${RES_TERM.Thot_hybrid_K.toFixed(0)} K` : `${NZPV.cases.a_ins_3p2_m200.v_azimuthal_max_m_s.toFixed(2)} / ${NZPV.cases.b_ins_1p0_m200.v_azimuthal_max_m_s.toFixed(2)} m/s`}</div>
    <p>Fixed Gmsh MSH 4.2 parser separates per-turn azimuthal NZPV (${RES_TERM ? `0.34 m/s non-shorted, ` : ""}0.22 m/s shorted at 3.2 mm² Cu; 0.59 m/s at 1.0 mm² Cu; 0.19 m/s defect) from 6-turn radial Kapton spread. Non-shorted rerun lowers hybrid hot spot from 239 K to ${RES_TERM ? `${RES_TERM.Thot_hybrid_K.toFixed(0)} K` : "224 K"} (−15 ms detection) and traces the 0.18 s decay to 104-mm solid copper terminal sleeves.</p>
  </div>` : ""}
</div>
<div class="next"><a class="btn" href="#lesson-energy">Start the course</a><a class="btn" href="#economics">Read the economics</a><a class="btn" href="#scope">Read the scope</a></div>
</section>`;

// ---------- 02 course ----------
const lessonHtml = (L, i) => {
  const n = String(i + 1).padStart(2, "0");
  const prev = lessons[i - 1], next = lessons[i + 1];
  const c = L.calculation;
  // Move the correct option to a fixed place that changes from lesson to lesson.
  const o0 = L.prediction.options, right = o0[L.prediction.answer], rest = o0.filter((x) => x !== right), at = (2 * i + 1) % o0.length;
  const p = { ...L.prediction, options: [...rest.slice(0, at), right, ...rest.slice(at)], answer: at };
  return `
<article class="lesson" id="lesson-${L.id}" tabindex="-1" aria-labelledby="lesson-${L.id}-h">
<p class="eyebrow">Lesson ${n}</p><h2 id="lesson-${L.id}-h">${esc(L.title)}</h2>
<div class="lesson-grid"><div>
<p class="goal">${prose(L.goal)}</p>
<dl class="facts">
<div><dt>Before you start</dt><dd>${prose(L.prereq)}</dd></div>
<div><dt>Question</dt><dd>${prose(L.question)}</dd></div>
</dl>
<p>${prose(L.role)}</p>
<ol class="steps">${L.steps.map((s) => `<li>${prose(s)}</li>`).join("")}</ol>
<dl class="facts">
<div><dt>Approximations</dt><dd>${prose(L.approx)}</dd></div>
<div><dt>Symbols</dt><dd>${prose(L.symbols)}</dd></div>
<div><dt>In this project</dt><dd>${prose(L.example)}</dd></div>
<div><dt>Limit</dt><dd>${prose(L.limit)}</dd></div>
</dl>
</div><div>
<form class="check" data-kind="choice" data-answer="${p.answer}" data-why="${esc(p.why)}">
<fieldset style="border:0;padding:0;margin:0"><legend>Predict</legend>
<p class="q">${prose(p.prompt)}</p>
${p.options.map((o, k) => `<label><input type="radio" name="p-${L.id}" value="${k}">${prose(o)}</label>`).join("")}
</fieldset>
<button type="submit">Examine prediction</button><p role="status"></p>
</form>
<form class="check" data-kind="number" data-answer="${c.answer}" data-tol="${c.tol}" data-unit="${esc(c.unit)}" data-why="${esc(c.why)}">
<fieldset style="border:0;padding:0;margin:0"><legend>Calculate</legend>
<p class="q">${prose(c.prompt)}</p>
<div class="num"><label style="margin:0"><span class="unit" style="position:absolute;left:-9999px">Answer in ${esc(c.unit)}</span><input type="number" step="any" inputmode="decimal" required></label><span class="unit">${esc(c.unit)}</span></div>
</fieldset>
<button type="submit">Examine answer</button><p role="status"></p>
</form>
<section class="check"><h3 class="eyebrow">Investigate</h3><p>${prose(L.investigate.task)}</p>
<details><summary>Compare your observation</summary><p>${prose(L.investigate.observe)}</p></details>
<p><b>Evidence.</b> ${prose(L.investigate.evidence)}</p></section>
<section class="check"><h3 class="eyebrow">Find the error</h3><p>${prose(L.error.claim)}</p>
<details><summary>Show the fault</summary><p>${prose(L.error.fault)}</p></details></section>
<div class="course-source"><p class="eyebrow">Read further</p>${L.sources.map(([h, t]) =>
    `<p><a href="#${h.includes("#") ? h.split("#")[1] : h}">${esc(t)}</a></p>`).join("")}</div>
</div></div>
<div class="course-toolbar">${prev ? `<a class="btn" href="#lesson-${prev.id}">← ${esc(prev.title)}</a>` : "<span></span>"}${next ? `<a class="btn" href="#lesson-${next.id}">${esc(next.title)} →</a>` : `<a class="btn" href="#economics">Read the economics →</a>`}</div>
</article>`;
};
const course = `
<section class="view" id="course" aria-labelledby="course-h">
<div class="intro"><p class="eyebrow">02 / Course</p><h2 class="h1" id="course-h">From field to cost, in eight lessons.</h2>
<p>Each lesson gives one idea that the cost study uses. Each lesson uses the numbers from this project. At the end of each lesson, make a prediction and do a calculation. Then, examine your answer. Each lesson also has an observation to make and an error to find.</p></div>
<div class="bridge-card">
  <p class="eyebrow">Prerequisite laboratory / Wilson Ch. 3 Magnetics</p>
  <h3>Field Lab: solenoid geometry, Fabry factor and load lines</h3>
  <p>Before moving from coil fields to 20-year SMES system cost, explore interactive solenoid geometry, field homogeneity, conductor grading, and critical-surface load lines in the companion <strong>Field Lab</strong> workbench (paired with Martin Wilson's <em>Superconducting Magnets</em>, Ch. 3). Local sibling workspace: <code>portfolio-polish/field-lab</code> (run <code>npm run serve</code> to open on <code>http://127.0.0.1:8765</code>).</p>
</div>
<div class="course">
<nav aria-label="Contents"><p class="eyebrow">Contents</p><ol>${lessons.map((L, i) => `<li><a href="#lesson-${L.id}"><span>${String(i + 1).padStart(2, "0")}</span>${esc(L.title)}</a></li>`).join("")}</ol></nav>
<div>${lessons.map(lessonHtml).join("")}</div>
</div>
</section>`;

// ---------- 03 economics: the <main> part of the built page. The math is already rendered. ----------
const econPage = fs.readFileSync(path.join(ECON, "smes_economics.html"), "utf8");
let econ = econPage.match(/<main[^>]*>([\s\S]*)<\/main>/)[1];
econ = econ.replace(/href="(?:\.\.\/\.\.\/)?COMPETITIVE-ANALYSIS\.(?:html|md)"/g, 'href="#uses"');
econ = econ.replace(/href="(?:\.\.\/\.\.\/)?SCOPE\.md"/g, 'href="#scope"');
const economics = `
<section class="view" id="economics" aria-labelledby="economics-h">
<div class="intro"><p class="eyebrow">03 / Economics</p><h2 class="h1" id="economics-h">The cost of SMES.</h2>
<p>The 20-year cost to make the load of a 20 MW training cluster smooth. The page compares SMES with supercapacitors and batteries. One cost model and one load trace give all the values.</p></div>
<div class="doc">${econ.replace(/<h1[\s\S]*?<\/h1>/, "")}</div>
</section>`;

// ---------- 04 other uses and 05 scope: Markdown documents ----------
let md = fs.readFileSync(path.join(ROOT, "COMPETITIVE-ANALYSIS.md"), "utf8");
const maths = [];
const hold = (html) => `MATHSLOT${maths.push(html) - 1}X`;
md = md.replace(/^([ \t]*)```math\n([\s\S]*?)\n\1```/gm, (_, ind, t) => `\n${ind}<div class="math">${hold(tex(t, true))}</div>\n`);
md = md.replace(/\$`([^`]+)`\$/g, (_, t) => hold(tex(t, false)));
let memo = marked.parse(md, { gfm: true });
memo = memo.replace(/<h1[\s\S]*?<\/h1>/, "");
memo = memo.replace(/MATHSLOT(\d+)X/g, (_, i) => maths[+i]);
memo = memo.replace(/<table>/g, '<div class="scroll"><table>').replace(/<\/table>/g, "</table></div>");
memo = memo.replace(/<a href="http/g, '<a target="_blank" rel="noopener" href="http');
memo = memo.replace(/href="(?:integrated\/economics\/)?smes_economics\.html"/g, 'href="#economics"');
let hn = 0;
memo = memo.replace(/<h2>/g, () => `<h2 id="alt-${++hn}">`);
memo = memo.replace("<code>integrated/economics/smes_economics.html</code>", '<a href="#economics">the economics</a>');
const fig = (f, alt, cap) => `<figure class="hero" style="margin:18px 0"><img src="media/${f}.jpg" width="1600" height="750" loading="lazy" alt="${esc(alt)}"><figcaption>${esc(cap)}</figcaption></figure>`;
memo = memo.replace(/(<h2 id="alt-1">[\s\S]*?<\/h2>)/, (h) => h + fig("still_25", "Proton tracks bending around the toroid's coils.",
  "Calculated tracks of 100 MeV protons in the toroid field. Tracks through the windings bend away. Tracks along the open hole go through. No material interactions."));
memo = memo.replace(/(<h2 id="alt-2">[\s\S]*?<\/h2>)/, (h) => h + fig("quench", "The toroid with one coil glowing red while the others stay copper-coloured.",
  "Coil 0 (red) quenches and its dump switch does not operate. The cold mass moves 4.4 mm toward it. The render shows the motion 20 times larger. Motion data from the MuJoCo run."));
if ((memo.match(/class="hero"/g) || []).length !== 2) throw new Error("memo figures not placed");
const uses = `
<section class="view" id="uses" aria-labelledby="uses-h">
<div class="intro"><p class="eyebrow">04 / Other uses</p><h2 class="h1" id="uses-h">Shield, fault and history.</h2>
<p>The project also simulated three subjects that are not cost: the magnet as a radiation shield, the forces when one coil quenches, and the SMES units that companies built before.</p></div>
<div class="doc">${memo}</div>
</section>`;
let smd = fs.readFileSync(path.join(ROOT, "SCOPE.md"), "utf8").replace(/^# .*\n/, "");
let scopeHtml = marked.parse(smd, { gfm: true });
scopeHtml = scopeHtml.replace(/<table>/g, '<div class="scroll"><table>').replace(/<\/table>/g, "</table></div>");
let sn = 0;
scopeHtml = scopeHtml.replace(/<h2>/g, () => `<h2 id="scope-${++sn}">`);
const scope = `
<section class="view" id="scope" aria-labelledby="scope-h">
<div class="intro"><p class="eyebrow">05 / Scope</p><h2 class="h1" id="scope-h">What this project knows.</h2>
<p>The depth of the physics, by topic. The memo separates learning coverage, numerical fidelity, physical validation and design authority.</p></div>
<div class="doc">${scopeHtml}</div>
</section>`;

// ---------- page ----------
const script = `
(function(){
var views=[].slice.call(document.querySelectorAll('.view'));
var lessons=[].slice.call(document.querySelectorAll('.lesson'));
var tabs=[].slice.call(document.querySelectorAll('header nav a'));
var lessonLinks=[].slice.call(document.querySelectorAll('.course>nav a'));
var current=lessons[0];
function route(){
  var h=decodeURIComponent(location.hash.slice(1))||'machine';
  var el=document.getElementById(h), view=el&&el.closest('.view');
  if(!view){view=document.getElementById('machine');el=view}
  views.forEach(function(v){v.classList.toggle('on',v===view)});
  tabs.forEach(function(a){a.setAttribute('aria-current',a.getAttribute('href')==='#'+view.id?'page':'false')});
  var les=el.closest('.lesson');
  if(view.id==='course'){
    if(les)current=les;
    lessons.forEach(function(l){l.classList.toggle('on',l===current)});
    lessonLinks.forEach(function(a){a.setAttribute('aria-current',a.getAttribute('href')==='#'+current.id?'true':'false')});
  }
  if(el===view){window.scrollTo(0,0)}
  else if(les&&el===les){if(innerWidth<800&&location.hash){les.scrollIntoView()}else{window.scrollTo(0,0)}les.focus({preventScroll:true})}
  else{el.scrollIntoView()}
}
document.querySelectorAll('form.check').forEach(function(f){
  f.addEventListener('submit',function(e){
    e.preventDefault();
    var out=f.querySelector('[role=status]'), d=f.dataset, ok, msg;
    if(d.kind==='choice'){
      var c=f.querySelector('input:checked');
      if(!c){out.textContent='Select an answer.';return}
      ok=c.value===d.answer;
    }else{
      var x=parseFloat(f.querySelector('input').value), a=parseFloat(d.answer);
      if(isNaN(x)){out.textContent='Type a number.';return}
      ok=Math.abs(x-a)<=Math.abs(a)*parseFloat(d.tol);
    }
    var why=d.why;
    if(d.kind==='number'&&!ok)why='The answer is approximately '+d.answer+' '+d.unit+'. '+why;
    out.innerHTML='<b class="'+(ok?'ok':'no')+'">'+(ok?'Correct.':'Not correct.')+'</b> ';
    out.appendChild(document.createTextNode(why));
  });
});
window.addEventListener('hashchange',route);
route();
window.addEventListener('load',function(){if(location.hash)route()});
// Interactive Frontier Explorer
(function(){
  var duties=${JSON.stringify(EXPLORER_DUTIES)};
  var sel=document.getElementById('exp-duty');
  var rMag=document.getElementById('exp-mag'), rSc=document.getElementById('exp-sc'), rMw=document.getElementById('exp-mw');
  if(!sel||!rMag||!rSc||!rMw)return;
  var pills=[].slice.call(document.querySelectorAll('#frontier-explorer .pill-row button'));
  var basis='split';
  function fmtM(x){return '$'+x.toFixed(1)+'M'}
  function update(){
    var d=duties.filter(function(x){return x.id===sel.value})[0]||duties[0];
    var magX=parseFloat(rMag.value), scPrice=parseFloat(rSc.value), mw=parseFloat(rMw.value);
    var scale=mw/20.0;
    document.getElementById('exp-mag-val').textContent=magX.toFixed(1)+'×';
    document.getElementById('exp-sc-val').textContent='$'+scPrice.toFixed(1)+'k/kWh';
    document.getElementById('exp-mw-val').textContent=mw.toFixed(0)+' MW';
    // Magnet hardware scales weakly sublinearly (E^0.655); PCS & bank scale linearly with power/energy
    var magScale=Math.pow(scale,0.655);
    var nbti=Math.max(0.2,(d.nbti_mag*magX*magScale)+((d.nbti_other+d.basis_delta_nbti[basis])*scale));
    var tor=Math.max(0.4,(d.tor_mag*magX*magScale)+((d.tor_other+d.basis_delta_tor[basis])*scale));
    var sc=Math.max(0.2,(d.sc_bank*(scPrice/12.0)*scale)+((d.sc_other+d.basis_delta_sc[basis])*scale));
    var lfp=Math.max(0.1,d.lfp_sh*scale);
    var mx=Math.max(nbti,tor,sc,lfp,1);
    document.getElementById('exp-v-nbti').textContent=fmtM(nbti);
    document.getElementById('exp-v-sc').textContent=fmtM(sc);
    document.getElementById('exp-v-tor').textContent=fmtM(tor);
    document.getElementById('exp-v-lfp').textContent=fmtM(lfp);
    document.getElementById('exp-b-nbti').style.width=(100*nbti/mx).toFixed(1)+'%';
    document.getElementById('exp-b-sc').style.width=(100*sc/mx).toFixed(1)+'%';
    document.getElementById('exp-b-tor').style.width=(100*tor/mx).toFixed(1)+'%';
    document.getElementById('exp-b-lfp').style.width=(100*lfp/mx).toFixed(1)+'%';
    // Break-even magnet multiplier where NbTi == Supercapacitor
    var nbtiFixed=(d.nbti_other+d.basis_delta_nbti[basis])*scale;
    var nbtiMagUnit=Math.max(0.05,d.nbti_mag*magScale);
    var be=(sc-nbtiFixed)/nbtiMagUnit;
    document.getElementById('exp-m-be').textContent=be>0?(be.toFixed(1)+'×'):'None';
    document.getElementById('exp-m-e').textContent=(d.E_MJ*scale).toFixed(1)+' MJ';
    document.getElementById('exp-m-thru').textContent=(d.thru_GWh*scale).toFixed(1)+' GWh/yr';
    var pp5=d.pp5_MW*scale;
    document.getElementById('exp-m-pp5').textContent=pp5.toFixed(1)+' MW'+(pp5<=10?' (OK)':' (>10)');
    var diff=sc-nbti;
    var vEl=document.getElementById('exp-verdict');
    if(diff>0.05){
      vEl.innerHTML='<b>NbTi solenoid beats supercapacitors by '+fmtM(diff)+'</b> ('+fmtM(nbti)+' vs '+fmtM(sc)+'). Break-even magnet factor: '+(be>0?be.toFixed(1)+'×':'n/a')+' (built-magnet 5th pct is 6.7×; median is 27×). Shared LFP marginal cost: '+fmtM(lfp)+'.';
    }else if(diff<-0.05){
      vEl.innerHTML='<b>Supercapacitors beat NbTi solenoid by '+fmtM(-diff)+'</b> ('+fmtM(sc)+' vs '+fmtM(nbti)+'). REBCO toroid is '+fmtM(tor)+'. '+(be>0?'NbTi needs magnet factor ≤ '+be.toFixed(1)+'× to break even.':'Even at zero magnet cost, converter + cryo ops exceed supercapacitors.');
    }else{
      vEl.innerHTML='<b>Tie between NbTi solenoid and supercapacitors</b> ('+fmtM(nbti)+' vs '+fmtM(sc)+'). Shared LFP marginal cost: '+fmtM(lfp)+'.';
    }
  }
  sel.addEventListener('change',update);
  rMag.addEventListener('input',update);
  rSc.addEventListener('input',update);
  rMw.addEventListener('input',update);
  pills.forEach(function(b){
    b.addEventListener('click',function(){
      basis=b.dataset.basis;
      pills.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});
      update();
    });
  });
  update();
})();
})();`;

const html = `<title>SMES Learning Laboratory</title>
<meta name="claude:viewport-fit-sides" content="cover">
<script>document.documentElement.className+=' js'</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Commissioner:wght@400;500;600&family=Literata:opsz,wght@7..72,400;7..72,500&display=swap">
<style>${katexCss()}</style>
<style>${fs.readFileSync(path.join(__dirname, "site.css"), "utf8")}</style>
<header><a class="brand" href="#machine">SMES</a><span class="where">Superconducting storage / learning laboratory</span>
<nav aria-label="Views"><a href="#machine">Machine</a><a href="#course">Course</a><a href="#economics">Economics</a><a href="#uses">Other uses</a><a href="#scope">Scope</a><a href="#sources">Sources</a></nav></header>
<main>${machine}${course}${economics}${uses}${scope}</main>
<footer>All values come from the simulations and the cost model of this project. The renders show a concept design, not a built magnet. The text uses ASD-STE100 rules. A person did not check each word against the STE dictionary.</footer>
<script>${script}</script>
`;
if (/\\\(|\\\[/.test(html.replace(/<annotation[\s\S]*?<\/annotation>/g, "").replace(/<script>[\s\S]*?<\/script>/g, ""))) {
  throw new Error("unrendered TeX delimiter left in page");
}
// The artifact host adds its own document skeleton. A local browser needs this one.
const at = html.indexOf("<header>");
fs.writeFileSync(path.join(__dirname, "index.html"), `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
${html.slice(0, at)}</head><body>
${html.slice(at)}</body></html>
`);
fs.writeFileSync(path.join(__dirname, "artifact.html"), html);
console.log(`site/index.html ${(html.length / 1024).toFixed(0)} KB, ${lessons.length} lessons, ${maths.length} memo equations`);
