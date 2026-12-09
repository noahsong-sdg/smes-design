// Render TeX to static KaTeX HTML (with hidden MathML for screen readers), plus the
// KaTeX stylesheet with its core fonts embedded as data URIs. Pages need no script
// and no network access to show equations.
//
// As a library: const { tex, katexCss, renderDelimited } = require("./render_math.cjs")
// As a CLI:     node render_math.cjs file.html [...]   (rewrites \[..\] and \(..\) in place
//               and adds the stylesheet before </head>)
const fs = require("fs");
const path = require("path");
const katex = require("katex");

const DIST = path.dirname(require.resolve("katex/dist/katex.min.css"));
const FONTS = ["AMS-Regular", "Main-Regular", "Main-Italic", "Main-Bold", "Math-Italic",
  "Size1-Regular", "Size2-Regular", "Size3-Regular", "Size4-Regular"];

const tex = (t, displayMode = false) =>
  katex.renderToString(t.trim(), { displayMode, throwOnError: true, output: "htmlAndMathml" });

function katexCss() {
  let css = fs.readFileSync(path.join(DIST, "katex.min.css"), "utf8");
  // Keep only the embedded faces; others fall back to these or to the page font.
  css = css.replace(/@font-face\{[^}]*\}/g, (face) => {
    const m = face.match(/url\(fonts\/KaTeX_([A-Za-z0-9-]+)\.woff2\)/);
    if (!m || !FONTS.includes(m[1])) return "";
    const data = fs.readFileSync(path.join(DIST, "fonts", `KaTeX_${m[1]}.woff2`)).toString("base64");
    return face.replace(/src:[^;}]*/, `src:url(data:font/woff2;base64,${data}) format("woff2")`);
  });
  return css;
}

// One pass, so rendered output (whose annotations hold the TeX) is never re-scanned.
const renderDelimited = (html) =>
  html.replace(/\\\[([\s\S]*?)\\\]|\\\(([\s\S]*?)\\\)/g,
    (_, d, i) => (d !== undefined ? tex(d, true) : tex(i, false)));

function renderDocument(html) {
  html = renderDelimited(html);
  if (!html.includes('id="katex-css"')) html = html.replace("</head>", `<style id="katex-css">${katexCss()}</style>\n</head>`);
  return html;
}

function renderEconomics(html) {
  html = renderDocument(html);
  const mains = [...html.matchAll(/<main\b[^>]*>([\s\S]*?)<\/main>/g)];
  if (mains.length !== 1) throw new Error("economics page requires one main body");
  return { html, body: mains[0][1] };
}

module.exports = { tex, katexCss, renderDelimited, renderDocument, renderEconomics };

if (require.main === module) {
  if (process.argv[2] === "--json") {
    process.stdout.write(JSON.stringify(renderEconomics(JSON.parse(fs.readFileSync(0, "utf8")).html)));
  } else {
    const entries = {}, originals = {};
    for (const file of process.argv.slice(2)) {
      originals[file] = fs.readFileSync(file, "utf8");
      entries[file] = renderDocument(originals[file]);
    }
    if (Object.keys(entries).length) require("./publication.cjs").publish(entries, originals);
    for (const file of Object.keys(entries)) console.log(`${file}: math rendered`);
  }
}
