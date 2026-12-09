"""Defect-triggered quench input: case a (insulated, 3.2 mm2) with the heater removed and a local Jc defect:
Jc -> 30 % over 2 cm of turn 3 (turn fraction 0.02/(2 pi r)). FiQuS's localDefects startTime is ignored (defect is
active from t=0), so the coil is ramped quickly (0 -> 2 kA in 0.5 s) and held: the defect is driven past its Ic
essentially at 2 kA.  usage: python make_defect.py -> runs/a_defect.yaml"""
import yaml, math
from campaign_paths import arguments
ARGS = arguments(analysis=False)
CAMPAIGN = str(ARGS.campaign_dir)
y = yaml.safe_load(open(f"{CAMPAIGN}/runs/a_ins_3p2_m200.yaml")); TE = 2.0; T_R = 0.5
y["general"]["magnet_name"] = "a_defect"; y["run"].update(type="start_from_yaml", solution="defect")
y["power_supply"].update(t_control_LUT=[0.0, T_R, TE], I_control_LUT=[0.0, 2000.0, 2000.0])
s = y["magnet"]["solve"]; s.pop("imposedPowerDensity", None)
w = y["magnet"]["geometry"]["winding"]; th = w["thickness"]; r3 = w["innerRadius"] + 3 * (th + 1e-4)
rel = 0.007985803016858806; jc_ref = 2996.0 / (rel * th * w["height"])
s["localDefects"] = {"criticalCurrentDensity": {"value": 0.3 * jc_ref, "startTurn": 3.0, "endTurn": 3.0 + 0.02 / (2 * math.pi * r3),
                                                "startTime": 0.0, "whichPancakeCoil": 1}}
def walk(d):
    if isinstance(d, dict):
        for k, v in d.items():
            if k == "end" and isinstance(v, (int, float)): d[k] = TE
            elif k == "breakPoints_input": d[k] = [T_R]
            elif k == "maximumStep": d[k] = 0.02
            elif k == "initialStep": d[k] = 0.01
            else: walk(v)
    elif isinstance(d, list): [walk(x) for x in d]
walk(s); yaml.safe_dump(y, open(f"{CAMPAIGN}/runs/a_defect.yaml", "w"), sort_keys=False)
print(s["localDefects"], "Jc_ref", jc_ref)
