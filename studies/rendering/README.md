# Recorded media inputs

`evidence/` contains the original reel field-line/proton-track data and rendering logs. Engineering motion/results live in `../engineering/evidence/`; immutable reference geometry lives in `../engineering/reference/`. These are recorded inputs, not automatically refreshed results. `relocation.json` records original paths and SHA-256 hashes; moving the inputs does not establish scientific or rendering reproduction.

Optional producers live in `src/smes/rendering/`; encoding tools live in `talks/rendering/tools/`. They are outside the quick scientific gate. Blender, image processing, and FFmpeg are invoked explicitly and never run during package discovery.

Blender scripts select the recorded geometry/reel/motion by default. To render another engineering case, pass `--run-dir /absolute/case` after Blender's `--`. Missing case inputs are errors; they do not fall back to the recorded files. `--reel-data /absolute/reel_data.json` and `--architecture-results /absolute/compete.json` select those individual inputs explicitly.

See [asset commands](../../data/ASSETS.md) for read-only retained masters and fresh output workspaces. Visualizations preserve their original assumptions and explanatory amplifications; relocation does not qualify them as validated physical predictions.
