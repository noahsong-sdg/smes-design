"""Filament engine (axisym.py) and cost constants against published data. Only the inputs of the papers are here."""
import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "integrated/architectures"))
import axisym as X
# --- A: 1 GWh NbTi reference design, LA-7885-MS Vol. II, Table A-I. Average radius 66 m, radial thickness 0.30 m, 12 axial block pairs, 50 kA.
B = [(970, 8.8, 0), (476, 4.4, 6.6), (235, 2.2, 9.9), (210, 2, 12), (200, 2, 14), (94, 1, 15.5), (91, 1, 16.5), (89, 1, 17.5), (87, 1, 18.5), (71, 1, 19.5), (65, 1, 20.5), (37, 1, 21.5)]
def gwh(t, nfm, r=66):
    cs = []
    for k, (n, h, z) in enumerate(B):
        for s in ((1,) if k == 0 else (-1, 1)):
            cs.append(X.coil(r - t / 2, r + t / 2, s * z - h / 2, s * z + h / 2, n * 5e4, max(2, int(nfm * h))))
    return cs
for nfm in (10, 40):
    cs = gwh(0.30, nfm); NT = sum(c["NI"] for c in cs) / 5e4; E = X.energy(cs)
    # mid-height inner face (windings are 5 radial turns: the field just inside the sheet), top end and fence
    Z = np.linspace(0, 22, 89); Br, Bz = X.field(cs, np.full(89, 65.85 - .05), Z); pk = np.hypot(Br, Bz)
    print(f"A {nfm}/m turns {NT:.0f}  L {2 * E / 5e4**2:.1f} H  E {E:.3e} J  B inner face max {pk.max():.2f} T at z {Z[pk.argmax()]:.1f} m, mid {pk[0]:.2f} T")
print(f"  total radial force dE/dR at constant current {(X.energy(gwh(.3, 10, 66.1)) - X.energy(gwh(.3, 10, 65.9))) / .2:.3e} N")
# --- B: 5 MJ HTS solenoid, arXiv 1511.00807, Table II. Inner radius 320 mm, height 2425 mm, 183 pancakes x 16 turns, pancake thickness 10.6 mm (taken as radial)
for nf in (400, 1600):
    c = X.coil(.320, .3306, -1.2125, 1.2125, 183 * 16, nf); L = 2 * X.energy([c]); pr, pz, Br, Bz = X.winding_field([c], c)
    print(f"B nf {nf} L {L:.3f} H  max perpendicular / max parallel field {np.abs(Br).max() / np.abs(Bz).max():.2f}  parallel {np.abs(Bz).max():.4e} T/A perpendicular {np.abs(Br).max():.4e} T/A")
