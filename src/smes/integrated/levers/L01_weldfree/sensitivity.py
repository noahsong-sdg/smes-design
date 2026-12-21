"""Sensitivity of the weld-free result to the fatigue notch factor Kf (ASSUMED 1.5 in weldfree.py).
  python sensitivity.py <app> <arch> <kf>   -> appends to sensitivity.json
"""
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import sys
from pathlib import Path

HERE = evidence_dir("L01_weldfree")
from smes.integrated.levers.L01_weldfree import weldfree as W  # noqa: E402

def main():
    global P, app, arch, kf, rec
    app, arch, kf = sys.argv[1], sys.argv[2], float(sys.argv[3])
    rec = W.run(app, arch, kf=kf)
    P = HERE / f"sens_{app}_{arch}_kf{kf:g}.json"
    output_path(Path(P).name).write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
