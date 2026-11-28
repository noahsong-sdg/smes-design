"""Sensitivity of the weld-free result to the fatigue notch factor Kf (ASSUMED 1.5 in weldfree.py).
  python sensitivity.py <app> <arch> <kf>   -> appends to sensitivity.json
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import weldfree as W  # noqa: E402

app, arch, kf = sys.argv[1], sys.argv[2], float(sys.argv[3])
W.KF = kf
W.base_sf.__defaults__ = (kf,)
rec = W.run(app, arch)
P = HERE / f"sens_{app}_{arch}_kf{kf:g}.json"
P.write_text(json.dumps(rec, indent=1))
