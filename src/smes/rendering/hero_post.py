"""Film finish for hero stills: bloom on highlights, vignette, luminance grain.  python -m smes.rendering.hero_post in.png out.png"""
import sys

import numpy as np
from PIL import Image, ImageFilter

from pathlib import Path
from smes.paths import writable_directory

src, dst = sys.argv[1], Path(sys.argv[2])
writable_directory(dst.parent)
im = Image.open(src).convert("RGB")
x = np.asarray(im).astype(np.float32) / 255
hi = np.clip(x - 0.6, 0, None) / 0.4
bloom = np.asarray(Image.fromarray((hi * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))).astype(np.float32) / 255
x = x + 0.35 * bloom
h, w = x.shape[:2]
yy, xx = np.mgrid[0:h, 0:w]
r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
x *= np.clip(1.15 - 0.55 * r**2, 0, 1)[..., None]
rng = np.random.default_rng(0)
g = rng.normal(0, 0.035, (h, w))[..., None] * (0.3 + 0.7 * np.sqrt(np.clip(x.mean(-1, keepdims=True), 0, 1)))
x = np.clip(x + g, 0, 1)
Image.fromarray((x * 255).astype(np.uint8)).save(dst)
