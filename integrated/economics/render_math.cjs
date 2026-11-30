// Replace \[...\] and \(...\) TeX in HTML files with static MathML (KaTeX).
// MathML renders natively in current browsers, so the page needs no math script.
// Usage: node render_math.cjs file.html [...]   (rewrites each file in place)
const fs = require("fs");
const katex = require("katex");

const render = (tex, displayMode) =>
  katex.renderToString(tex.trim(), { output: "mathml", displayMode, throwOnError: true });

for (const f of process.argv.slice(2)) {
  let html = fs.readFileSync(f, "utf8");
  let n = 0;
  html = html.replace(/\\\[([\s\S]*?)\\\]/g, (_, t) => (n++, render(t, true)));
  html = html.replace(/\\\(([\s\S]*?)\\\)/g, (_, t) => (n++, render(t, false)));
  fs.writeFileSync(f, html);
  console.log(`${f}: ${n} expressions rendered`);
}
