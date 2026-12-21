"""Iterate sizing <-> 3D field analysis until the computed peak field on the
conductor equals the target B_peak_T. Stores the factor in calibration.json."""
from smes.engineering.paths import case_root, PROJECT_ROOT

import json
import subprocess
import sys
from pathlib import Path

from smes.engineering.sizing import TARGET

HERE = case_root()
CAL = HERE / "calibration.json"
TARGET = json.loads((HERE / "target.json").read_text())
key = f"{TARGET['conductor']}_{TARGET['n_coils']}"
cal = json.loads(CAL.read_text()) if CAL.exists() else {}
cal.setdefault(key, 1.0)

for it in range(10):
    CAL.write_text(json.dumps(cal, indent=2))
    for script in ("sizing", "analysis"):
        subprocess.run([sys.executable, "-m", "smes.engineering." + script], cwd=HERE, check=True, capture_output=True)
    ratio = json.loads((HERE / "out/analysis.json").read_text())["B_peak_over_design"]
    print(f"iter {it}: factor {cal[key]:.4f}  peak/target {ratio:.4f}")
    if abs(ratio - 1) < 0.003:
        break
    cal[key] *= ratio
CAL.write_text(json.dumps(cal, indent=2))
