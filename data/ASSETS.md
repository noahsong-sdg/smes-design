# CAD exports and render masters

The retained asset root is `/Users/noahs/omega-data/smes/assets`:

- `cad/`: primary CAD exports and detailed `b123d/` exports.
- `render/`: original PNG stills and MP4 masters.

[The relocation manifest](catalog/render-assets/relocation.json) records every original path, destination, size and SHA-256. All 55 files (414,537,444 bytes) matched the pre-migration backup before and after moving. Small simulation inputs (`render/reel_data.json`, `out/mujoco_track.json`) remain source-owned. Published `site/media` remains a compact release input.

`SMES_ASSET_ROOT` explicitly selects one asset workspace; there is no old source-tree fallback. Readers default to the retained root. Its `.retained-campaign` marker protects the original masters: producers reject any output with a marked ancestor, including another campaign's archive or a nested child.

## Rebuild website media from retained masters

From the SMES project root:

```sh
PATH="$PWD/.venv/bin:$PATH" sh site/prepare_media.sh
```

`SMES_MEDIA_OUTPUT=/absolute/new/directory` selects a different destination. The source masters are only read. Pillow and FFmpeg are required; published media are unchanged by relocation.

## Generate new CAD or renders

Choose a fresh workspace and seed its retained inputs explicitly. Do not copy the protection marker:

```sh
export SMES_ASSET_ROOT="$HOME/omega-data/smes/assets-work/new-design"
mkdir -p "$SMES_ASSET_ROOT"
cp -R "$HOME/omega-data/smes/assets/cad" "$SMES_ASSET_ROOT/cad"
cp -R "$HOME/omega-data/smes/assets/render" "$SMES_ASSET_ROOT/render"
.venv/bin/python model.py
.venv-build123d/bin/python model_b123d.py
/Applications/Blender.app/Contents/MacOS/Blender -b -P render/sizzle.py -- --still 20
PATH="$PWD/.venv/bin:$PATH" sh render/make_reel.sh
```

Both CAD commands accept `--output-dir /absolute/new/directory` for an individual export. This changes paths only; geometry, render algorithms, and the two isolated CAD environments are unchanged. `hero_post.py` already accepts explicit input/output image paths; pass the selected workspace's render paths. Copying all retained masters is optional when generating from scratch; copy only the CAD inputs required by the chosen Blender script.
