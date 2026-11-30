#!/bin/sh
# Make web-size media for the site from the Blender renders in render/.
# Stills lose their burned-in captions (bottom strip). The reel keeps 3-28 s:
# assembly, cutaway, exploded view, field lines and proton tracks.
set -e
cd "$(dirname "$0")/.."
OUT=site/media
mkdir -p "$OUT"
python3 - <<'PY'
from PIL import Image
crop = {"still_5": 900, "still_10": 900, "still_15": 900, "still_20": 900, "still_25": 900}
for name in ["hero_top_post", "hero_arc_post", "hero_macro_post", *crop]:
    im = Image.open(f"render/{name}.png").convert("RGB")
    if name in crop:
        h = crop[name]; im = im.crop((0, 0, 1920, h))
    im.thumbnail((1600, 1600))
    im.save(f"site/media/{name.replace('_post', '')}.jpg", quality=82, optimize=True, progressive=True)
PY
ffmpeg -v error -y -i render/smes_cutaway.mp4 -an -vf scale=1280:-2 -c:v libx264 -crf 26 -preset slow -pix_fmt yuv420p -movflags +faststart "$OUT/cutaway.mp4"
ffmpeg -v error -y -ss 3 -t 25 -i render/smes_sizzle.mp4 -an -vf scale=1280:-2 -c:v libx264 -crf 27 -preset slow -pix_fmt yuv420p -movflags +faststart "$OUT/reel.mp4"
ffmpeg -v error -y -ss 9 -i render/smes_sizzle.mp4 -frames:v 1 -vf scale=1280:-2 -q:v 4 "$OUT/reel_poster.jpg"
ls -la "$OUT"
