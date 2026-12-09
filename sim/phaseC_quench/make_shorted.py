"""FiQuS test of the shorted-turn hypothesis: the insulated pancake, ramp at 400 A/s for 0.6 s, for different resistivities
of the terminal contact layer. dV/dI and V at I -> 0 separate R and L.   python make_shorted.py -> runs/st_*.yaml"""
import yaml
from campaign_paths import arguments
ARGS = arguments(analysis=False)
CAMPAIGN = str(ARGS.campaign_dir)
for tag, rho in (("1e-9", 1e-9), ("1e-3", 1e-3), ("3e-3", 3e-3)):
    d = yaml.safe_load(open(f"{CAMPAIGN}/inputs/a_ins_3p2.yaml")); n = "st_" + tag; m = d["magnet"]; s = m["solve"]
    d["general"]["magnet_name"] = n; d["run"].update(type="start_from_yaml", solution=n)
    d["power_supply"].update(t_control_LUT=[0.0, 5.0], I_control_LUT=[0.0, 2000.0])
    s["terminals"]["terminalContactLayer"]["resistivity"] = rho
    s.pop("imposedPowerDensity", None); s.pop("EECircuit", None)
    a = s["time"]["adaptiveSteppingSettings"]; s["time"]["end"] = 0.6; a["breakPoints_input"] = [0.6]; a.update(initialStep=0.01, maximumStep=0.05)
    yaml.safe_dump(d, open(f"{CAMPAIGN}/runs/{n}.yaml", "w"), sort_keys=False)
