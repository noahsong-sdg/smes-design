// Build site/index.html: the renders, a short course, and the two writings, in one page.
// Views are routed on the hash (#machine, #course, #lesson-<id>, #economics, #uses,
// or any element id inside a view). Without script every view shows, one after another.
// Math is rendered to static KaTeX HTML here; the page runs no math code.
// Usage (from the repo root, after build_page.py): node site/build.cjs
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..");
const ECON = path.join(ROOT, "integrated", "economics");
const { tex, katexCss, renderDelimited } = require(path.join(ECON, "render_math.cjs"));
const { marked } = require(path.join(ECON, "node_modules", "marked"));
const lessons = require("./lessons.cjs");

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
// Escape prose, render \( \) and \[ \] spans.
const prose = (s) => s.split(/(\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\))/).map((part, i) =>
  i % 2 ? (part.startsWith("\\[") ? tex(part.slice(2, -2), true) : tex(part.slice(2, -2), false)) : esc(part)).join("");

// ---------- 01 machine ----------
const stills = [
  ["hero_arc", "Eighteen coils in a ring", "Arranged as a toroid, the coils close the field on itself, so little of it leaks outside."],
  ["hero_macro", "Stacked pancakes", "Each coil is a stack of flat windings of REBCO tape, a superconductor that works at 20 K."],
  ["still_5", "Coil cases", "Bolted steel cases hold each coil against the magnetic pressure, B²/2μ₀."],
  ["still_10", "The cryostat", "A vacuum vessel keeps the cold mass at 20 K. Every watt that leaks in costs about 74 W at the wall."],
  ["still_15", "Exploded assembly", "Coils, cases, supports and vessel, pulled apart along the ring."],
  ["still_20", "Field lines", "The field runs around inside the ring. Energy is stored wherever it is strong."],
  ["still_25", "Charged-particle tracks", "Protons bending in the field, from the study of SMES as a radiation shield."],
];
const machine = `
<section class="view" id="machine" aria-labelledby="machine-h">
<div class="intro"><p class="eyebrow">01 / The machine</p><h1 id="machine-h">Energy held in a magnetic field.</h1>
<p>A superconducting magnet stores energy in its field and gives it back in milliseconds. Here it absorbs the power swings of a 20 MW AI training cluster, so the grid sees a steadier load.</p></div>
<figure class="hero"><img src="media/hero_top.jpg" width="1600" height="750" alt="Render of a toroidal superconducting magnet seen from above: eighteen coils in a ring inside a cryostat."></figure>
<p class="caveat"><strong>What the renders show.</strong> Most show a 10 MJ concept toroid: 18 REBCO coils at 20 K, 8 T peak. The cost study re-sizes the magnet for the measured duty and competes several architectures. Its cheapest, a compact NbTi solenoid at 4.2 K, is <a href="#solenoid">rendered below</a>.</p>
<div class="gallery">${stills.map(([f, t, c]) => `
<figure><img src="media/${f}.jpg" width="1600" height="750" loading="lazy" alt="${esc(t)}"><figcaption><b>${esc(t)}</b>${esc(c)}</figcaption></figure>`).join("")}
</div>
<h2 id="solenoid">The cheapest design</h2>
<figure class="hero"><img src="media/solenoid.jpg" width="1600" height="750" loading="lazy" alt="Render of a compact solenoid magnet in a cryostat cut away in steps, with field lines through its bore."></figure>
<p class="caveat" style="border-color:var(--source)">A single NbTi solenoid at 4.2 K, sized by the optimiser for the 20 MW duty: winding radius 0.80–1.04 m, 0.82 m tall, 6.4 T peak, 39 MJ stored, about 75 km of conductor with co-wound steel. Around it, cut away in steps: the helium vessel, the 80 K shield and the vacuum vessel, with two 4 K cryocoolers on the turret. The winding comes from the optimiser; the cryostat sizes are illustrative. Its magnet and cryostat cost about $0.6M bottom-up, against $3.9–12.4M from what built magnets have cost.</p>
<h2>In motion</h2>
<div class="films">
<figure class="film"><video src="media/cutaway.mp4" controls muted playsinline loop preload="metadata"></video><figcaption><b>Cutaway</b>The vessel turns translucent and the assembly separates, so the coils and supports can be seen.</figcaption></figure>
<figure class="film"><video src="media/reel.mp4" poster="media/reel_poster.jpg" controls muted playsinline preload="none"></video><figcaption><b>Tour, 25 s</b>Around the ring, into a coil, and out along the field.</figcaption></figure>
</div>
<h2>What we found</h2>
<div class="found">
<div><output>$21.7M</output><span>SMES, 20-year cost on the real duty</span></div>
<div><output>$15.5M</output><span>Substation supercapacitor, central case</span></div>
<div><output>~$1.5M</output><span>Magnet cost at which SMES would tie, against a $3.9–12.4M empirical estimate</span></div>
<div><output>117–1,745×</output><span>More cycling loss at 25 T than at 3 T</span></div>
</div>
<p style="max-width:720px">On present prices, supercapacitors do this job more cheaply. The converter costs the same for both, so the contest is the magnet against the capacitor bank. A firm quote for a ~40 MJ NbTi magnet is the measurement that would settle it.</p>
<div class="next"><a class="btn" href="#lesson-energy">Start the course</a><a class="btn" href="#economics">Read the economics</a></div>
</section>`;

// ---------- 02 course ----------
const lessonHtml = (L, i) => {
  const n = String(i + 1).padStart(2, "0");
  const prev = lessons[i - 1], next = lessons[i + 1];
  const p = L.prediction, c = L.calculation;
  return `
<article class="lesson" id="lesson-${L.id}" tabindex="-1" aria-labelledby="lesson-${L.id}-h">
<p class="eyebrow">Lesson ${n}</p><h2 id="lesson-${L.id}-h">${esc(L.title)}</h2>
<div class="lesson-grid"><div>
<p class="goal">${prose(L.goal)}</p>
<p>${prose(L.role)}</p>
<ol class="steps">${L.steps.map((s) => `<li>${prose(s)}</li>`).join("")}</ol>
<dl class="facts">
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
<button type="submit">Check prediction</button><p role="status"></p>
</form>
<form class="check" data-kind="number" data-answer="${c.answer}" data-tol="${c.tol}" data-unit="${esc(c.unit)}" data-why="${esc(c.why)}">
<fieldset style="border:0;padding:0;margin:0"><legend>Calculate</legend>
<p class="q">${prose(c.prompt)}</p>
<div class="num"><label style="margin:0"><span class="unit" style="position:absolute;left:-9999px">Answer in ${esc(c.unit)}</span><input type="number" step="any" inputmode="decimal" required></label><span class="unit">${esc(c.unit)}</span></div>
</fieldset>
<button type="submit">Check answer</button><p role="status"></p>
</form>
<div class="course-source"><p class="eyebrow">Read further</p>${L.sources.map(([h, t]) =>
    `<p><a href="#${h.includes("#") ? h.split("#")[1] : h}">${esc(t)}</a></p>`).join("")}</div>
</div></div>
<div class="course-toolbar">${prev ? `<a class="btn" href="#lesson-${prev.id}">← ${esc(prev.title)}</a>` : "<span></span>"}${next ? `<a class="btn" href="#lesson-${next.id}">${esc(next.title)} →</a>` : `<a class="btn" href="#economics">Read the economics →</a>`}</div>
</article>`;
};
const course = `
<section class="view" id="course" aria-labelledby="course-h">
<div class="intro"><p class="eyebrow">02 / Course</p><h1 id="course-h">From field to price, in eight lessons.</h1>
<p>Each lesson builds one idea the cost study depends on, works it with this project's numbers, and ends with a prediction and a calculation to check.</p></div>
<div class="course">
<nav aria-label="Lessons"><ol>${lessons.map((L, i) => `<li><a href="#lesson-${L.id}"><span>${String(i + 1).padStart(2, "0")}</span>${esc(L.title)}</a></li>`).join("")}</ol></nav>
<div>${lessons.map(lessonHtml).join("")}</div>
</div>
</section>`;

// ---------- 03 economics: the built page's <main>, already math-rendered ----------
const econPage = fs.readFileSync(path.join(ECON, "smes_economics.html"), "utf8");
let econ = econPage.match(/<main[^>]*>([\s\S]*)<\/main>/)[1];
econ = econ.replace(/href="(?:\.\.\/\.\.\/)?COMPETITIVE-ANALYSIS\.(?:html|md)"/g, 'href="#uses"');
const economics = `
<section class="view" id="economics" aria-labelledby="economics-h">
<div class="intro"><p class="eyebrow">03 / Economics</p><h1 id="economics-h">Where SMES stands on cost.</h1>
<p>Twenty-year cost of smoothing a 20 MW training cluster, SMES against supercapacitors and batteries, from one cost engine on one trace.</p></div>
<div class="doc">${econ}</div>
</section>`;

// ---------- 04 other uses: the memo, from Markdown ----------
let md = fs.readFileSync(path.join(ROOT, "COMPETITIVE-ANALYSIS.md"), "utf8");
const maths = [];
const hold = (html) => `MATHSLOT${maths.push(html) - 1}X`;
md = md.replace(/^([ \t]*)```math\n([\s\S]*?)\n\1```/gm, (_, ind, t) => `\n${ind}<div class="math">${hold(tex(t, true))}</div>\n`);
md = md.replace(/\$`([^`]+)`\$/g, (_, t) => hold(tex(t, false)));
let memo = marked.parse(md, { gfm: true });
memo = memo.replace(/MATHSLOT(\d+)X/g, (_, i) => maths[+i]);
memo = memo.replace(/<table>/g, '<div class="scroll"><table>').replace(/<\/table>/g, "</table></div>");
memo = memo.replace(/<a href="http/g, '<a target="_blank" rel="noopener" href="http');
memo = memo.replace(/href="(?:integrated\/economics\/)?smes_economics\.html"/g, 'href="#economics"');
let hn = 0;
memo = memo.replace(/<h2>/g, () => `<h2 id="alt-${++hn}">`);
memo = memo.replace("<code>integrated/economics/smes_economics.html</code>", '<a href="#economics">the economics</a>');
const fig = (f, alt, cap) => `<figure class="hero" style="margin:18px 0"><img src="media/${f}.jpg" width="1600" height="750" loading="lazy" alt="${esc(alt)}"><figcaption>${esc(cap)}</figcaption></figure>`;
memo = memo.replace(/(<h2 id="alt-1">[\s\S]*?<\/h2>)/, (h) => h + fig("still_25", "Proton tracks bending around the toroid's coils.",
  "100 MeV protons traced through the toroid's field. Tracks through the windings bend away; tracks down the open hole get through."));
memo = memo.replace(/(<h2 id="alt-2">[\s\S]*?<\/h2>)/, (h) => h + fig("quench", "The toroid with one coil glowing red while the others stay copper-coloured.",
  "Coil 0 (red) quenches with its dump switch failed. The cold mass shifts 4.4 mm toward it, shown 20× larger, from the MuJoCo run."));
if ((memo.match(/class="hero"/g) || []).length !== 2) throw new Error("memo figures not placed");
const uses = `
<section class="view" id="uses" aria-labelledby="uses-h">
<div class="intro"><p class="eyebrow">04 / Other uses</p><h1 id="uses-h">Shield, fault and history.</h1>
<p>What the project simulated apart from cost: the magnet as a radiation shield, the forces when one coil quenches, and where SMES has been built before.</p></div>
<div class="doc">${memo}</div>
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
      if(!c){out.textContent='Choose an answer first.';return}
      ok=c.value===d.answer;
    }else{
      var x=parseFloat(f.querySelector('input').value), a=parseFloat(d.answer);
      if(isNaN(x)){out.textContent='Enter a number first.';return}
      ok=Math.abs(x-a)<=Math.abs(a)*parseFloat(d.tol);
    }
    var why=d.why;
    if(d.kind==='number'&&!ok)why='The answer is about '+d.answer+' '+d.unit+'. '+why;
    out.innerHTML='<b class="'+(ok?'ok':'no')+'">'+(ok?'Correct.':'Not quite.')+'</b> ';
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
<nav aria-label="Views"><a href="#machine">Machine</a><a href="#course">Course</a><a href="#economics">Economics</a><a href="#uses">Other uses</a><a href="#sources">Source basis</a></nav></header>
<main>${machine}${course}${economics}${uses}</main>
<footer>Every figure comes from this project's simulations and cost engine. The renders illustrate a concept design, not a built magnet.</footer>
<script>${script}</script>
`;
if (/\\\(|\\\[/.test(html.replace(/<annotation[\s\S]*?<\/annotation>/g, "").replace(/<script>[\s\S]*?<\/script>/g, ""))) {
  throw new Error("unrendered TeX delimiter left in page");
}
fs.writeFileSync(path.join(__dirname, "index.html"), html);
console.log(`site/index.html ${(html.length / 1024).toFixed(0)} KB, ${lessons.length} lessons, ${maths.length} memo equations`);
