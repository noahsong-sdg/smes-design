"""Charge-lag inputs: case c YAML (m200) with heater off and I(t)= ramp 0->2 kA (2 s), hold 1 s, then
I = I0*(0.75+0.25cos(2*pi*0.5*(t-3))) (1.0 <-> 0.5 I0) for 3 cycles. usage: python make_lag.py <rho> <tag>"""
import sys, yaml, numpy as np
from campaign_paths import arguments
ARGS = arguments(analysis=False)
CAMPAIGN = str(ARGS.campaign_dir)
rho, tag = float(ARGS.values[0]), ARGS.values[1]
y = yaml.safe_load(open(f"{CAMPAIGN}/runs/c_NI_3p2_m200.yaml")); I0 = 2000.; T0 = 3.0; TE = T0 + 6.0
t = np.concatenate([[0, 2.0], np.arange(T0, TE + 1e-9, 0.05)])
I = np.concatenate([[0, I0], I0 * (0.75 + 0.25 * np.cos(np.pi * (t[2:] - T0)))])
def walk(d):
    if isinstance(d, dict):
        for k, v in list(d.items()):
            if k == "t_control_LUT": d[k] = [float(x) for x in t]
            elif k == "I_control_LUT": d[k] = [float(x) for x in I]
            elif k == "imposedPowerDensity" and isinstance(v, dict): v["power"] = 0.0
            elif k == "end" and isinstance(v, (int, float)): d[k] = TE
            elif k == "maximumStep": d[k] = 0.05
            elif k == "resistivity" and isinstance(v, (int, float)) and v >= 1e-4: d[k] = rho
            elif k == "solution" and isinstance(v, dict) and "name" in v: v["name"] = "lag"
            else: walk(v)
    elif isinstance(d, list): [walk(x) for x in d]
walk(y); yaml.safe_dump(y, open(f"{CAMPAIGN}/runs/{tag}.yaml", "w"), sort_keys=False); print(tag, rho)
