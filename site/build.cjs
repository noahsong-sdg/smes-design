// Render the site and standalone page from one freshly computed economics snapshot.
// CLI: node site/build.cjs [--output-dir DIR]. No argument preserves published paths.
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const ROOT = path.resolve(__dirname, "..");
const ECON = path.join(ROOT, "integrated", "economics");
const { tex, katexCss, renderDelimited } = require(path.join(ECON, "render_math.cjs"));
const { marked } = require(path.join(ECON, "node_modules", "marked"));
const createLessons = require("./lessons.cjs");
const { publish, python } = require(path.join(ECON, "publication.cjs"));

function renderSite(economicsSnapshot) {
const V = economicsSnapshot.values;
const lessons = createLessons(V);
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
<div class="course">
<nav aria-label="Contents"><p class="eyebrow">Contents</p><ol>${lessons.map((L, i) => `<li><a href="#lesson-${L.id}"><span>${String(i + 1).padStart(2, "0")}</span>${esc(L.title)}</a></li>`).join("")}</ol></nav>
<div>${lessons.map(lessonHtml).join("")}</div>
</div>
</section>`;

// ---------- 03 economics: the <main> part of the built page. The math is already rendered. ----------
let econ = economicsSnapshot.body;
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
if ((memo.match(/class="hero"/g) || []).length !== 1) throw new Error("memo figures not placed");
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
return { index: `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
${html.slice(0, at)}</head><body>
${html.slice(at)}</body></html>
`, artifact: html, lessonCount: lessons.length, memoEquationCount: maths.length };
}

function build(outputDir) {
  const snapshot = JSON.parse(execFileSync(python(), [path.join(ECON, "build_page.py"), "--json"], {
    encoding: "utf8", maxBuffer: 16 * 1024 * 1024,
  }));
  const result = renderSite(snapshot);
  const siteDir = outputDir ? path.resolve(outputDir) : __dirname;
  const economicsDir = outputDir ? siteDir : ECON;
  publish({
    [path.join(economicsDir, "page_values.json")]: snapshot.values_json,
    [path.join(economicsDir, "smes_economics.html")]: snapshot.html,
    [path.join(siteDir, "index.html")]: result.index,
    [path.join(siteDir, "artifact.html")]: result.artifact,
  });
  console.log(`site/index.html ${(result.artifact.length / 1024).toFixed(0)} KB, ${result.lessonCount} lessons, ${result.memoEquationCount} memo equations`);
  return result;
}

module.exports = { renderSite, build };

if (require.main === module) {
  const args = process.argv.slice(2);
  if (args.length && (args.length !== 2 || args[0] !== "--output-dir")) {
    throw new Error("usage: node site/build.cjs [--output-dir DIR]");
  }
  build(args[1]);
}
