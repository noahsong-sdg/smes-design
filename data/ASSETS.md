# CAD exports and render masters

Retained masters at `/Users/noahs/omega-data/smes/assets` are read-only:

- `cad/`: primary exports and detailed `b123d/` exports.
- `render/`: original PNG stills and MP4 masters.

[The original relocation manifest](catalog/render-assets/relocation.json) records 55 files (414,537,444 bytes), verified against their pre-migration backup. The later source/evidence split is recorded in [rendering relocation](../studies/rendering/relocation.json): reel data/logs live in `studies/rendering/evidence/`; the 29 recorded engineering results live in `studies/engineering/evidence/`; geometry/calibration inputs live in `studies/engineering/reference/`. Recorded bytes are preserved. The retired teaching site is in the external archive identified by `releases/retired-renderer-receipt.json`; Atom owns the maintained public presentation.

`SMES_ASSET_ROOT` selects the CAD/render asset workspace. Readers default to the retained masters. Producers require a fresh workspace outside source and retained `omega-data`; symlink aliases and marked retained ancestors are rejected before creating outputs.

## Generate new CAD and renders

Choose fresh external asset and engineering case directories. Copy only necessary CAD inputs from retained masters; do not copy protection markers.

```sh
export PYTHONPATH="$PWD/src"
export SMES_ASSET_ROOT="$HOME/omega-runs/smes/new-design-assets"
.venv/bin/python -m smes.engineering.cli create --run-dir "$HOME/omega-runs/smes/new-design-case"
.venv/bin/python -m smes.engineering.cli cad --backend cadquery --run-dir "$HOME/omega-runs/smes/new-design-case" --output-dir "$SMES_ASSET_ROOT/cad"
.venv-build123d/bin/python -m smes.engineering.cli cad --backend build123d-detail --run-dir "$HOME/omega-runs/smes/new-design-case" --output-dir "$SMES_ASSET_ROOT/cad/b123d"
```

CadQuery and build123d retain their incompatible, separate environment locks. Rendering against the recorded reference geometry/reel/motion is explicit optional work:

```sh
/Applications/Blender.app/Contents/MacOS/Blender --python-use-system-env -b -P src/smes/rendering/sizzle.py -- --still 20
sh talks/rendering/tools/make_reel.sh
.venv/bin/python -m smes.rendering.hero_post "$SMES_ASSET_ROOT/render/hero_arc.png" "$SMES_ASSET_ROOT/render/hero_arc_post.png"
```

For a new case, prepare its required engineering analysis and motion results first. Reel preparation recalculates the selected case's analysis, then writes only the explicit fresh reel destination:

```sh
.venv/bin/python -m smes.rendering.prep_reel --run-dir "$HOME/omega-runs/smes/new-design-case" --output-dir "$HOME/omega-runs/smes/new-design-case/render"
/Applications/Blender.app/Contents/MacOS/Blender --python-use-system-env -b -P src/smes/rendering/sizzle.py -- --run-dir "$HOME/omega-runs/smes/new-design-case"
```

Rendering and field-integration formulas are unchanged by path migration. No Blender, render, or native campaign reproduction is part of the quick gate. Historical site media preparation remains available only in the verified renderer archive.
