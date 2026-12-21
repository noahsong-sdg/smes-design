"""Peak |B| on the winding pack vs pack cross-section, power design (NI = 1.268 MA/coil, 18 coils)."""
import math, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from smes.campaigns.power_cli import geometry_loader
load_geometry = geometry_loader("B3")
from smes.campaigns.power_paths import arguments
args = arguments()
import numpy as np
import magpylib as magpy
globals().update(load_geometry(args.run_dir / "design.json"))
def peak(prr, paa, NFr=24, NFa=24):
    def coil(th, nr, na):
        out = []
        for dr in (np.arange(nr) + .5) / nr * prr - prr / 2:
            for da in (np.arange(na) + .5) / na * paa - paa / 2:
                L = magpy.current.Circle(current=NI / (nr * na), diameter=2 * (a + dr)); L.rotate_from_angax(-90, "x"); L.move((R, da, 0)); L.rotate_from_angax(th, "z", anchor=0); out.append(L)
        return out
    c = magpy.Collection(*coil(0, NFr, NFa), *sum([coil(360 * k / n, 4, 4) for k in range(1, n)], []))
    psi = np.linspace(0, math.pi, 37); rho = a - prr / 2 + np.arange(NFr + 1) * prr / NFr; yy = np.arange(NFa // 2 + 1) * paa / NFa
    P_, Rh, Y = np.meshgrid(psi, rho, yy, indexing="ij")
    p = np.stack([R + Rh * np.cos(P_), Y, Rh * np.sin(P_)], -1).reshape(-1, 3)
    return float(np.linalg.norm(magpy.getB(c, p), axis=1).max())
res = {}
for name, prr, paa in [("B3 model 64x68 mm", 0.064, 0.068), ("sizing.py 50.6x101 mm", 0.0506, 0.1012), ("flat 30x170 mm", 0.030, 0.170), ("flat 20x400 mm", 0.020, 0.400)]:
    res[name] = {"J_A_per_mm2": NI / (prr * paa) / 1e6, "B_peak_T": peak(prr, paa)}; print(name, res[name])
json.dump(res, open(args.output_dir / "peak_check.json", "w"), indent=1)
