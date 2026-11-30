#!/bin/sh
# Make web-size media for the site from the Blender renders in render/.
# Stills lose their burned-in captions (bottom strip); the quench still is re-rendered
# without them (render/sizzle.py --still 30.5 --clean) and the solenoid by render/solenoid.py. The reel keeps 3-28 s:
# assembly, cutaway, exploded view, field lines and proton tracks.
set -e
cd "$(dirname "$0")/.."
OUT=site/media
mkdir -p "$OUT"
python3 - <<'PY'
from PIL import Image
# name -> top of the 1920x900 window (captioned stills keep the top; clean renders are framed lower)
crop = {"still_5": 0, "still_10": 0, "still_15": 0, "still_20": 0, "still_25": 0,
        "still_30.5_clean": 150, "solenoid_post": 90}
for name in ["hero_top_post", "hero_arc_post", "hero_macro_post", *crop]:
    im = Image.open(f"render/{name}.png").convert("RGB")
    if name in crop:
        y = crop[name]; im = im.crop((0, y, 1920, y + 900))
    im.thumbnail((1600, 1600))
    out = {"still_30.5_clean": "quench"}.get(name, name.replace("_post", ""))
    im.save(f"site/media/{out}.jpg", quality=82, optimize=True, progressive=True)
PY
ffmpeg -v error -y -i render/smes_cutaway.mp4 -an -vf scale=1280:-2 -c:v libx264 -crf 26 -preset slow -pix_fmt yuv420p -movflags +faststart "$OUT/cutaway.mp4"
ffmpeg -v error -y -ss 3 -t 25 -i render/smes_sizzle.mp4 -an -vf scale=1280:-2 -c:v libx264 -crf 27 -preset slow -pix_fmt yuv420p -movflags +faststart "$OUT/reel.mp4"
ffmpeg -v error -y -ss 9 -i render/smes_sizzle.mp4 -frames:v 1 -vf scale=1280:-2 -q:v 4 "$OUT/reel_poster.jpg"
ls -la "$OUT"
