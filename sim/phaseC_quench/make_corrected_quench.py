"""Generate the controlled non-shorting-terminal quench case for Case a (insulated, 3.2 mm^2 Cu).

Isolates the single defect identified in RESULTS_NI_lag.md: sets terminalContactLayer.resistivity
from 1e-9 Ohm*m (which short-circuited turns 1 and 6 and dropped L by 12x) to 1e-3 Ohm*m,
restoring the true ~54 uH coil inductance while keeping all winding, cable, heater, and EE
parameters identical to a_ins_3p2_m200.

Uses a 2.0 s ramp to 2000 A + 1.0 s hold (>5.5x the 0.18 s copper-sleeve eddy decay time)
before firing the identical 200 W x 50 ms heater at t = 3.0 s.
Usage: python make_corrected_quench.py -> runs/a_ins_3p2_res_term.yaml
"""
import yaml
from campaign_paths import arguments
ARGS = arguments(analysis=False)
CAMPAIGN = str(ARGS.campaign_dir)

d = yaml.safe_load(open(f"{CAMPAIGN}/inputs/a_ins_3p2.yaml"))
n = "a_ins_3p2_res_term"
d["general"]["magnet_name"] = n
d["run"].update(type="start_from_yaml", solution=n, overwrite=True)

# 2.0 s ramp + 1.0 s settle (>5.5 tau_sleeve = 0.18 s) + 1.0 s quench window
d["power_supply"].update(t_control_LUT=[0.0, 2.0, 4.0], I_control_LUT=[0.0, 2000.0, 2000.0])

s = d["magnet"]["solve"]
s["terminals"]["terminalContactLayer"]["resistivity"] = 1.0e-3
s["imposedPowerDensity"].update(startTime=3.0, endTime=3.05)

tcfg = s["time"]
tcfg.update(start=0.0, end=4.0)
tcfg["adaptiveSteppingSettings"].update(
    initialStep=0.05,
    maximumStep=0.25,
    breakPoints_input=[2.0, 3.0, 3.05],
)

out = f"{CAMPAIGN}/runs/{n}.yaml"
yaml.safe_dump(d, open(out, "w"), sort_keys=False)
print("wrote", out)
