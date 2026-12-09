# Build the learning site

From any working directory, run `node /absolute/path/to/smes-design/site/build.cjs`. It renders one fresh economics snapshot, uses those values for the lessons and machine view, and passes the same rendered economics body into the site. It publishes the existing economics HTML, `page_values.json`, `site/index.html` and `site/artifact.html`. `./rebuild.sh quick` runs this coordinator after the checks and saved-model updates.

For an isolated rendering check, use `node site/build.cjs --output-dir /absolute/new/directory`; all four generated files go there. Their media URLs retain the existing `site/media/` layout; viewing those renders requires that media alongside the generated pages. For the standalone economics page, use `.venv/bin/python integrated/economics/build_page.py /absolute/output/page.html`; its `page_values.json` is written alongside that page. `--json` returns the rendered snapshot without publishing. Set `PYTHON` to an explicit project-compatible interpreter when the default `.venv/bin/python` is unavailable.

The builders finish placeholder, math and site validation before publication. They stage every output, then replace each file atomically while holding shared kernel locks for its output parent. Locks attach to the actual opened output directories and release when the writer exits; no runtime lock files are added to the checkout or temporary folders. Multiple legacy file paths are not a filesystem transaction; the site avoids split-epoch reads by consuming the single in-memory result, never the previously published HTML or values. Retained campaign ancestors and their symlink aliases are rejected as output destinations.

`render_math.cjs` remains usable as a library or an in-place HTML CLI. Its CLI renders every requested file successfully before staging any replacement and uses the same publisher. It compares the original HTML bytes again under the directory locks, refusing to replace a page changed by another builder in the meantime. Importing the economics builder, site builder or lesson factory does not load result snapshots or publish files.

To view an isolated rendering check with its existing media, copy those static assets without regenerating them:

```sh
mkdir -p /absolute/output/media
cp -R /absolute/path/to/smes-design/site/media/. /absolute/output/media/
```
