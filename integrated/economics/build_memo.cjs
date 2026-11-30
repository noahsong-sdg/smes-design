// Build COMPETITIVE-ANALYSIS.html from COMPETITIVE-ANALYSIS.md (the source of truth).
// Math uses GitHub syntax: $`inline`$ and ```math fences; it becomes static MathML.
// Styling is copied from page_template.html so the memo matches the economics page.
// Usage: node integrated/economics/build_memo.cjs
const fs = require("fs");
const path = require("path");
const katex = require("katex");
const { marked } = require("marked");

const ROOT = path.resolve(__dirname, "../..");
const md = fs.readFileSync(path.join(ROOT, "COMPETITIVE-ANALYSIS.md"), "utf8");
const style = fs.readFileSync(path.join(__dirname, "page_template.html"), "utf8").match(/<style>[\s\S]*?<\/style>/)[0];

const unescape = (s) => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&");
const tex = (t, displayMode) => katex.renderToString(unescape(t).trim(), { output: "mathml", displayMode, throwOnError: true });

let body = marked.parse(md, { gfm: true });
let n = 0;
body = body.replace(/<pre><code class="language-math">([\s\S]*?)<\/code><\/pre>/g, (_, t) => (n++, `<div class="math">${tex(t, true)}</div>`));
body = body.replace(/\$<code>([\s\S]*?)<\/code>\$/g, (_, t) => (n++, tex(t, false)));
body = body.replace(/<table>/g, '<div class="scroll"><table>').replace(/<\/table>/g, "</table></div>");
body = body.replace(/<a href="http/g, '<a target="_blank" rel="noopener" href="http');

const extra = `<style>
.math{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:6px 14px;margin:12px 0;overflow-x:auto;max-width:100%}
math{font-size:1.08em}
h2{scroll-margin-top:12px}
ol li,ul li{margin:.2em 0}
</style>`;
const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>SMES Competitive Analysis</title>
${style}
${extra}
</head>
<body>
<main>
${body}
</main>
</body>
</html>
`;
const out = path.join(ROOT, "COMPETITIVE-ANALYSIS.html");
fs.writeFileSync(out, html);
console.log(`wrote ${out}: ${n} expressions rendered`);
