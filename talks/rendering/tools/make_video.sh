#!/bin/sh
# Composite the transparent frames on white and encode H.264.
set -e
PROJECT=$(CDPATH= cd -- "$(dirname "$0")/../../.." && pwd)
RENDER_DIR=${SMES_ASSET_ROOT:-"$HOME/omega-data/smes/assets"}/render
RENDER_DIR=$(PYTHONPATH="$PROJECT/src" python3 -m smes.paths --writable-dir "$RENDER_DIR")
cd "$RENDER_DIR"
STEP=${1:-1}
ffmpeg -loglevel error -y -f lavfi -i color=white:s=$(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=s=x:p=0 frames/f_0001.png) \
  -framerate $((24 / STEP)) -pattern_type glob -i 'frames/f_*.png' \
  -filter_complex "[0][1]overlay=shortest=1,format=yuv420p" -c:v libx264 -crf 18 -movflags +faststart smes_cutaway.mp4
echo "wrote $RENDER_DIR/smes_cutaway.mp4"
