"""Domain 5a: availability / downtime of SMES vs supercap plant (Monte Carlo over failure-rate bands).

Each failure mode: rate per year (band) x downtime per event (band). Redundant subsystems (N+1) only cause
downtime when a second unit fails during the first one's repair window. Rates are literature/vendor ranges:
- GM / Brayton cryocooler: compressor + cold head MTBF 20-50 kh, service interval 10-20 kh (Sumitomo, Cryomech data)
- MW IGBT converter modules: 5-15 yr MTBF per module (wind/solar converter field data)
- quench detection false trips: 0.2-3 / yr (fusion and accelerator magnet experience); recharge only
- real quench: 0.02-0.2 / yr; hot spot / partial warm-up and re-cool (thermal_network: 30 t cold mass)
- supercap: cell failures in large strings; module swap; balancing / BMS faults
Downtime is priced as the cost of throttling the cluster or paying grid ramp penalties (band, $/h).
Writes out/reliability.json ; downtime_h_yr() is also used by
integrated/economics/ai_smoothing.py with the cryocooler count of each optimised design.
"""
import json
import random
from pathlib import Path

import numpy as np


H = 8760.0


def tri(lo, md, hi):
    return random.triangular(lo, hi, md)


def smes(n_cc=6):                                        # 5 + 1 cryocoolers (power design, thermal_network)
    lam_cc = H / tri(20e3, 35e3, 50e3)                   # per unit per yr
    repair_h = tri(8, 24, 72)
    # second failure within the repair window; ride-through 3.7 h (thermal_network) does not cover a 24 h repair
    p2 = (n_cc - 1) * lam_cc * repair_h / H
    dt_cc = n_cc * lam_cc * p2 * tri(24, 72, 240)       # partial warm-up + re-cool if two are down
    n_mod = 10
    lam_mod = 1 / tri(5, 10, 15)
    dt_conv = n_mod * lam_mod * (n_mod - 1) * lam_mod * tri(24, 72, 168) / H * tri(4, 12, 48)  # N+1 modules
    dt_false = tri(0.2, 1, 3) * tri(0.5, 1, 2)          # dump + recharge
    dt_quench = tri(0.02, 0.05, 0.2) * tri(48, 168, 500)  # local warm-up, inspect, re-cool
    return dt_cc + dt_conv + dt_false + dt_quench


def supercap():
    n_mod = 10
    lam_mod = 1 / tri(5, 10, 15)
    dt_conv = n_mod * lam_mod * (n_mod - 1) * lam_mod * tri(24, 72, 168) / H * tri(4, 12, 48)
    dt_cells = tri(0.5, 2, 6) * tri(1, 4, 12)            # string trips -> module swap
    dt_bms = tri(0.2, 1, 3) * tri(0.5, 1, 4)
    return dt_conv + dt_cells + dt_bms


def downtime_h_yr(kind, n_cc=6, n=20000, seed=5):
    """P10 / P50 / P90 downtime hours per year for kind 'smes' or 'supercap'."""
    random.seed(seed)
    f = (lambda: smes(n_cc)) if kind == "smes" else supercap
    return np.percentile([f() for _ in range(n)], [10, 50, 90]).tolist()


if __name__ == "__main__":
    random.seed(5)
    S = np.array([smes() for _ in range(20000)]); C = np.array([supercap() for _ in range(20000)])
    res = {"smes_downtime_h_yr": np.percentile(S, [10, 50, 90]).tolist(),
           "supercap_downtime_h_yr": np.percentile(C, [10, 50, 90]).tolist(),
           "downtime_cost_usd_per_h": [5_000, 20_000, 50_000],
           "note": "20 MW of GPUs ~ 15k accelerators; throttling costs roughly their hourly rental"}
    from smes.engineering.paths import case_root
    OUT = case_root() / "out"
    (OUT / "reliability.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=1))
