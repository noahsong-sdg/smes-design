"""Precompute data for the sizzle reel from the real models: field lines and proton tracks (magpylib field).
Writes render/reel_data.json (metres). Run with the project venv: .venv/bin/python render/prep_reel.py
"""
import contextlib
import io
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
with contextlib.redirect_stdout(io.StringIO()):
    import analysis as A

rng = np.random.default_rng(11)

# field lines: follow B/|B| from seeds across the torus cross-section, one toroidal loop each
lines = []
for rr in (0.25, 0.5, 0.75):
    for ang in np.linspace(0, 2 * math.pi, 6, endpoint=False) + rr:
        x = np.array([[A.R + rr * A.a * math.cos(ang), 0.0, rr * A.a * math.sin(ang)]])
        pts = [x[0].copy()]
        ds, travelled, step = 0.02, 0.0, 0
        while travelled < 2 * math.pi * (A.R + rr * A.a * math.cos(ang)) * 1.02:
            b = A.B(x)[0]; b /= np.linalg.norm(b)
            xm = x + 0.5 * ds * b
            bm = A.B(xm)[0]; bm /= np.linalg.norm(bm)
            x = x + ds * bm; travelled += ds; step += 1
            if step % 2 == 0:
                pts.append(x[0].copy())
        lines.append(np.round(np.array(pts), 4).tolist())

# proton tracks, 100 MeV, aimed at the central hole from near-equatorial directions
C, MP, QE = 2.998e8, 0.938272, 1.602e-19
KE = 0.1
gamma = 1 + KE / MP; beta = math.sqrt(1 - 1 / gamma**2); m = MP * 1.783e-27
N = 36
el = rng.uniform(-0.35, 0.35, N); az = rng.uniform(0, 2 * math.pi, N)
d = np.c_[np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)]
tgt = np.c_[rng.uniform(-0.2, 0.2, N), rng.uniform(-0.2, 0.2, N), rng.uniform(-0.15, 0.15, N)]
x = tgt - 2.6 * d; u = d * gamma * beta * C
ds = 0.01; dt = ds / (beta * C); q = QE / (m * gamma) * dt / 2
tracks = [[x[i].tolist()] for i in range(N)]
alive = np.ones(N, bool); hit = np.zeros(N, bool)
for step in range(700):
    idx = np.where(alive)[0]
    if not idx.size:
        break
    t = q * A.B(x[idx]); s = 2 * t / (1 + np.sum(t * t, axis=1))[:, None]
    up = u[idx] + np.cross(u[idx], t); u[idx] = u[idx] + np.cross(up, s)
    x[idx] += u[idx] / gamma * dt
    r = np.hypot(x[idx, 0], x[idx, 1])
    inside = (r < 0.2) & (np.abs(x[idx, 2]) < 0.15)
    hit[idx[inside]] = True
    gone = inside | (np.linalg.norm(x[idx], axis=1) > 2.8)
    alive[idx[gone]] = False
    if step % 3 == 0:
        for i in idx:
            tracks[i].append(np.round(x[i], 4).tolist())
for i in range(N):
    tracks[i].append(np.round(x[i], 4).tolist())
(ROOT / "render" / "reel_data.json").write_text(json.dumps({"field_lines": lines, "tracks": tracks, "hit": hit.tolist()}))
print(len(lines), "field lines;", N, "tracks,", int(hit.sum()), "reach the centre")
