#!/bin/sh
# Encode the sizzle reel frames (render/sizzle.py) to H.264.
cd "$(dirname "$0")"
ffmpeg -y -framerate 24 -i reel_frames/f_%04d.png -vf "vignette=angle=PI/4.5,noise=c0s=7:allf=t,fade=t=in:st=0:d=0.5,fade=t=out:st=35.2:d=0.8" -c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart smes_sizzle.mp4
