// The page builders share Python's kernel-owned writer locks and staged publication.
const path = require("path");
const { execFileSync } = require("child_process");
const ROOT = path.resolve(__dirname, "../..");
const python = () => process.env.PYTHON || path.join(ROOT, ".venv", "bin", "python");
function publish(entries, expected = {}) {
  execFileSync(python(), [path.join(__dirname, "page_publication.py")], {
    input: JSON.stringify({ entries, expected }), encoding: "utf8", stdio: ["pipe", "pipe", "pipe"],
  });
}
module.exports = { publish, python };
