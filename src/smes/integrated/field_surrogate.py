"""Field surrogate for the integrated model: peak |B| and peak / mean B_perp on the winding pack.

For an air-core toroid of n discrete coils, every field ratio depends only on dimensionless geometry:
    k = R/a, pr/a (pack radial depth), pa/a (pack axial width), n.
Ratios are normalised to the ideal-toroid inner-leg field B_id = mu0 N I / (2 pi (R - a)).
B_perp is the component normal to the tape face. In a pancake winding the tape normal is the coil's own minor-radial
direction (rho), so B_perp = |B . rho_hat|.

One magpylib sweep fills a grid; model.py interpolates it (log pack dims). Filament discretisation under-resolves the pack-edge field; values are Richardson-extrapolated from 18 and 36
filaments per side. Replaces sizing.peak_factor and the
BPERP_OVER_BPEAK constant, which were each valid at one geometry only.
  python -m smes.integrated.field_surrogate --output-dir /absolute/new/table
"""
import itertools
import math
from pathlib import Path

import magpylib as magpy
import numpy as np

HERE = Path(__file__).parent
MU0 = 4e-7 * math.pi
NS = (12, 18, 24)
KS = (2.0, 3.0, 4.0)
PR = (0.02, 0.05, 0.1, 0.2)          # pack radial depth / a
PA = (0.05, 0.1, 0.2, 0.4, 0.7)      # pack axial width / a


def ratios(n, k, pr, pa, NF=14):
    a, R, NI = 1.0, k, 1.0e6
    pr, pa = pr * a, pa * a

    def coil(th, nr, na):
        out = []
        for dr in (np.arange(nr) + .5) / nr * pr - pr / 2:
            for da in (np.arange(na) + .5) / na * pa - pa / 2:
                L = magpy.current.Circle(current=NI / (nr * na), diameter=2 * (a + dr))
                L.rotate_from_angax(-90, "x"); L.move((R, da, 0)); L.rotate_from_angax(th, "z", anchor=0)
                out.append(L)
        return out
    c = magpy.Collection(*coil(0, NF, NF), *sum([coil(360 * j / n, 3, 3) for j in range(1, n)], []))
    psi = np.linspace(0, math.pi, 37)
    rho = a - pr / 2 + np.arange(NF + 1) * pr / NF       # cell boundaries between filaments (never on a loop)
    yy = np.arange(NF // 2 + 1) * pa / NF
    P_, Rh, Y = np.meshgrid(psi, rho, yy, indexing="ij")
    p = np.stack([R + Rh * np.cos(P_), Y, Rh * np.sin(P_)], -1).reshape(-1, 3)
    B = magpy.getB(c, p)
    rhat = np.stack([np.cos(P_), np.zeros_like(P_), np.sin(P_)], -1).reshape(-1, 3)
    Bmag, Bperp = np.linalg.norm(B, axis=1), np.abs(np.sum(B * rhat, axis=1))
    B_id = MU0 * n * NI / (2 * math.pi * (R - a))
    return Bmag.max() / B_id, Bperp.max() / B_id, Bperp.mean() / B_id


def main(argv=None):
    import argparse
    from smes.paths import writable_directory
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    output = writable_directory(args.output_dir)
    if output.exists():
        parser.error('Select a fresh field-table output directory')
    output.mkdir(parents=True, exist_ok=False)
    out = np.zeros((len(NS), len(KS), len(PR), len(PA), 3))
    for (i, n), (j, k), (l, pr), (m, pa) in itertools.product(enumerate(NS), enumerate(KS), enumerate(PR), enumerate(PA)):
        lo, hi = np.array(ratios(n, k, pr, pa, NF=18)), np.array(ratios(n, k, pr, pa, NF=36))
        out[i, j, l, m] = 2 * hi - lo            # Richardson: filament error ~ 1/NF at the pack edge
        print(n, k, pr, pa, out[i, j, l, m].round(3), flush=True)
    np.savez(output / "field_surrogate.npz", NS=NS, KS=KS, PR=PR, PA=PA, R=out)


if __name__ == "__main__":
    main()
