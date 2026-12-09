"""Generate FiQuS Pancake3D input YAMLs for the SMES coil-module quench cases.
Run on host: python3 make_inputs.py  -> inputs/<case>.yaml"""
import yaml, os, copy, sys
from campaign_paths import arguments
ARGS = arguments(analysis=False)
CAMPAIGN = str(ARGS.campaign_dir)
NT = int(os.environ.get("NT", 6))            # turns in reduced pancake
T_RAMP, T_HOLD = 5.0, 5.5                    # ramp 0->2 kA in 5 s; heater fires at 5.5 s
T_END = float(os.environ.get("T_END", 7.5))
I_OP = 2000.0
import math
# heater mid-winding (start of turn 3): arc length ~ 3 turns * 2*pi*r_mean; away from the Cu terminals
HEAT_S0 = float(os.environ.get("HEAT_S0", round(3 * 2 * math.pi * 0.2635, 3)))
CU_LAYER = {"a_ins_3p2": 0.80e-3, "b_ins_1p0": 0.24e-3, "c_NI_3p2": 0.80e-3}   # Cu thickness (m) over 4 mm height
HAST, AG, HTS = 6*50e-6, 6*3e-6, 6*1.5e-6

def case(name, cu, contact):
    t = cu + HAST + AG + HTS
    rel = dict(Cu=cu/t, Hast=HAST/t, Ag=AG/t)
    rel["HTS"] = 1 - sum(rel.values())
    ri = 0.283 - 0.0225                        # inner radius of the coil pack (minor radius a minus half pack)
    d = {
     "general": {"magnet_name": name},
     "run": {"type": os.environ.get("RUNTYPE", "start_from_yaml"), "geometry": 1, "mesh": 1, "solution": os.environ.get("SOL", "1"), "overwrite": True,
             "launch_gui": False, "verbosity_Gmsh": 1, "verbosity_GetDP": 3, "verbosity_FiQuS": False},
     "power_supply": {"I_initial": 0.0, "t_control_LUT": [0.0, T_RAMP, T_END], "I_control_LUT": [0.0, I_OP, I_OP],
                      "R_crowbar": 1.0e-6},
     "quench_detection": {"voltage_thresholds": [0.1], "discrimination_times": [0.01], "voltage_tap_pairs": [[0, 1]]},
     "quench_protection": {"energy_extraction": {"R_EE": 1.0}},
     "magnet": {
      "type": "Pancake3D",
      "geometry": {
        "numberOfPancakes": 1, "gapBetweenPancakes": 0.01,
        "winding": {"innerRadius": ri, "thickness": round(t, 9), "numberOfTurns": NT, "height": 4.0e-3,
                    "numberOfVolumesPerTurn": 2},
        "contactLayer": {"thinShellApproximation": True, "thickness": 1.0e-4},
        "terminals": {"inner": {"thickness": 2e-3}, "outer": {"thickness": 2e-3}},
        "air": {"type": "cylinder", "radius": round(1.6*(ri+NT*(t+1e-4)+2e-3), 4), "axialMargin": 0.1},
      },
      "mesh": {
        "winding": {"axialNumberOfElements": 2, "azimuthalNumberOfElementsPerTurn": int(os.environ.get("NAZ", 60)),
                    "radialNumberOfElementsPerTurn": 1, "elementType": "hexahedron"},
        "contactLayer": {"radialNumberOfElementsPerTurn": [1]},
        "terminals": {"structured": False, "radialElementSize": 1},
        "air": {"structured": False, "radialElementSize": 1},
        "minimumElementSize": 1, "maximumElementSize": 3,
      },
      "solve": {
        "type": "weaklyCoupled",
        "time": {"start": 0.0, "end": T_END, "extrapolationOrder": 1, "timeSteppingType": "adaptive",
                 "adaptiveSteppingSettings": {
                    "initialStep": 0.05, "minimumStep": 1e-6, "maximumStep": 0.5, "integrationMethod": "Euler",
                    "breakPoints_input": [T_RAMP, T_HOLD, T_HOLD + 0.05],
                    "tolerances": [
                      {"quantity": "maximumTemperature", "relative": 0.02, "absolute": 0.5, "normType": "LinfNorm"},
                      {"quantity": "currentThroughCoil", "relative": 0.02, "absolute": 5, "normType": "LinfNorm"}]}},
        "nonlinearSolver": {"maximumNumberOfIterations": 50, "relaxationFactor": 0.7, "tolerances": [
                      {"quantity": "maximumTemperature", "relative": 1e-3, "absolute": 0.05, "normType": "LinfNorm"},
                      {"quantity": "currentThroughCoil", "relative": 1e-3, "absolute": 0.5, "normType": "LinfNorm"}]},
        "winding": {"material": [
            {"name": "Copper", "RRR": 100, "RRRRefTemp": 295, "relativeThickness": rel["Cu"]},
            {"name": "Hastelloy", "relativeThickness": rel["Hast"]},
            {"name": "Silver", "RRR": 20, "relativeThickness": rel["Ag"]},
            {"name": "HTSFujikura", "relativeThickness": rel["HTS"], "nValue": 30,
             "IcAtTAndBref": 2996.0, "IcReferenceTemperature": 20.0, "IcReferenceBmagnitude": 8.0,
             "IcReferenceBangle": 90.0, "electricFieldCriterion": 1e-4}]},
        "contactLayer": contact,
        "terminals": {"material": {"name": "Copper", "RRR": 100}, "cooling": "fixedTemperature",
                      "transitionNotch": {"material": {"name": "Copper", "RRR": 100}},
                      "terminalContactLayer": {"resistivity": 1.0e-9, "material": {"name": "Copper", "RRR": 100}}},
        "air": {"permeability": 1.2566e-6},
        "initialConditions": {"temperature": 20.0},
        "boundaryConditions": {"imposedAxialField": 8.0},
        "imposedPowerDensity": {"power": float(os.environ.get("PHEAT", 30.0)), "startTime": T_HOLD, "endTime": T_HOLD + 0.05,
                                "startArcLength": HEAT_S0, "endArcLength": HEAT_S0 + 0.06},
        "voltageTapPositions": [{"turnNumber": 0.0, "whichPancakeCoil": 1}, {"turnNumber": float(NT), "whichPancakeCoil": 1}],
        "EECircuit": {"enable": True, "inductanceInSeriesWithPancakeCoil": 0.278,
                      "stopSimulationAtCurrent": 20.0, "stopSimulationWaitingTime": 0.05},
        "stopWhenTemperatureReaches": 400.0,
        "quantitiesToBeSaved": [{"quantity": q} for q in
             ["currentThroughCoil", "voltageBetweenTerminals", "maximumTemperature", "totalResistiveHeating"]]
             + [{"quantity": "temperature"}],
      },
     },
    }
    return d
INS = {"resistivity": "perfectlyInsulating", "material": {"name": "Kapton"}}
NI  = {"resistivity": float(os.environ.get("RHO_CT", 1e-3)), "material": {"name": "Stainless Steel"}}  # metal-insulation
os.makedirs(f"{CAMPAIGN}/inputs", exist_ok=True)
for n, c in [("a_ins_3p2", INS), ("b_ins_1p0", INS), ("c_NI_3p2", NI)]:
    yaml.safe_dump(case(n, CU_LAYER[n], c), open(f"{CAMPAIGN}/inputs/{n}.yaml", "w"), sort_keys=False)
print("written", os.listdir(f"{CAMPAIGN}/inputs"))
