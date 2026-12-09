# Phase A: FiQuS CACCC against the Norris thin-strip AC loss (transport current)

This file uses the ASD-STE100 rules. Code, file names and YAML are not changed.

**Result: PASS.** FiQuS 2026.11.0 and CERNGetDP 4.0.0 (Docker `smes/fiqus`) agree with Norris in +5.8 / +3.2 / −1.9 / −11.3 % at Ia/Ic = 0.3 / 0.5 / 0.7 / 0.9. This is a numerical check against an analytic model. It is not a measurement.

## Setup
- A 4 mm REBCO tape with a 1 µm HTS layer and constant Jc = 3e10 A/m². Thus, Ic = 120 A. Power law with n = 30 and Ec = 1e-4 V/m. Self-field, 50 Hz sine current, virgin start.
- The stack also has 1 µm Ag (top and bottom), a 50 µm substrate and 1 µm Cu (all four sides). The normal layers have large constant resistivities (Cu/Ag 1e-6, substrate 1.25e-6 Ω·m). Thus, their eddy loss and current-sharing loss are very small. The Norris model is a bare superconducting strip.
- Mesh: 200 × 1 elements across the HTS width × thickness, bump 0.3, air radius 20 mm. The time step is T/200. Each run is 1.25 periods.
- Q is the integral of `txt_files/power.txt` (total power in OmegaC, W/m) from t = T/4 to 5T/4.
- Norris equation: Q = (µ0 Ic²/π)[(1−F)ln(1−F) + (1+F)ln(1+F) − F²].

## Results
| Ia/Ic | Ia (A) | Q FiQuS (J/m/cycle) | Q Norris (J/m/cycle) | error |
|---|---|---|---|---|
| 0.3 | 36 | 8.5421e-06 | 8.0702e-06 | +5.8 % |
| 0.5 | 60 | 6.9130e-05 | 6.6955e-05 | +3.2 % |
| 0.7 | 84 | 2.8762e-04 | 2.9305e-04 | −1.9 % |
| 0.9 | 108 | 9.1555e-04 | 1.0326e-03 | −11.3 % |

![FiQuS against Norris](../../data/catalog/phaseA_fiqus/fiqus_vs_norris.png)

The differences are as expected:
- At low F, the result is a little higher than Norris. The mesh and the power law make the flux front less sharp. Norris is the Bean model (n → ∞).
- At F = 0.9, the result is 11 % lower. This is the usual finite-n effect near Ic. A finite-n current front penetrates differently from the sharp Bean profile. Near F = 1, the logarithmic term of Norris is most sensitive to this.
- Other causes are the finite thickness (d/w = 2.5e-4, very small) and the single element through the thickness.

## Procedure to do the runs again

Use a fresh writable campaign outside the source and retained evidence. `base.yaml` and the custom constant-Jc template remain checked-in source inputs.

```bash
sim/phaseA_fiqus/run_all.sh /absolute/fresh/campaign
.venv/bin/python sim/phaseA_fiqus/analyze.py --campaign-dir /absolute/fresh/campaign --output-dir /absolute/separate/analysis
```

A single run is `sim/phaseA_fiqus/run_one.sh /absolute/fresh/campaign <Ia_amps>`. It replaces AMP in source `base.yaml` and writes campaign `inputs/strip_<A>.yaml`; solver outputs go to campaign `runs/I<A>/`. Docker mounts source read-only at `/source`, the selected campaign writable at `/work`, and the custom template read-only into FiQuS. The unchanged tolerance-patched driver runs from `/source/run_fiqus.py`.

Original generated YAML, raw solver fields, logs and historical outputs are retained byte-for-byte in `/Users/noahs/omega-data/smes/phaseA_fiqus/retained/`. The archived evidence marker prevents new calculations from overwriting this bundle. Published table/plot and its location identity are in `../../data/catalog/phaseA_fiqus/`. Analysis can read retained data with the same explicit arguments and a separate output directory. The current-source pre-migration table and plot replayed exactly with the old source data absent; no new FE solve ran. Relocation changes neither the benchmark assumptions nor scientific status.

## Problems and corrections (no Dockerfile changes)
1. **The settings file is missing.** `python -m fiqus.MainFiQuS` needs `site-packages/tests/settings.SYSTEM.yaml`. Thus, `run_fiqus.py` gives `DataSettings(GetDP_path='/usr/local/bin/getdp')` directly.
2. **The geometry collapses.** `GmshUtils.initialize` sets `Geometry.ToleranceBoolean = 1e-6` m. This is equal to or larger than the 1 µm layers. Thus, `removeAllDuplicates` merges the tape stack into one surface, and the run fails with `Unknown OpenCASCADE entity of dimension 2 with tag 1`. `run_fiqus.py` monkeypatches `gmsh.option.setNumber` to limit the tolerance to 1e-10.
3. **The CACCC template has no constant-Jc option.** The template supports only the Succi, Fujikura and ATACS fits, and it accepts only CFUN_* resistivities. `CAC_CC_constJc_template.pro` is a copy that adds a `Constant Jc` branch and accepts numeric `rho_material_*` values. The run mounts it into the template folder of the package and selects it with `solve.pro_template`.
4. FiQuS uses the Windows `copy` command to make a backup of the input file. On Linux, this prints `copy: command not found`. This message causes no problem.
5. On the host, numpy 2 does not have `np.trapz`. Thus, `analyze.py` uses `np.trapezoid`.

## Input YAML (`base.yaml`, AMP = current amplitude in A)
```yaml
general:
  magnet_name: strip
run:
  type: start_from_yaml
  geometry: 1
  mesh: 1
  solution: AMP
  overwrite: true
  launch_gui: false
  verbosity_Gmsh: 1
  verbosity_GetDP: 2
  verbosity_FiQuS: false
conductors:
  tape4mm:
    cable: {type: Mono}
    Jc_fit: {type: Constant Jc, Jc_constant: 3.0e10}   # Ic = Jc*w*d = 3e10*4e-3*1e-6 = 120 A
    strand:
      type: CC
      HTS_thickness: 1.0e-6
      HTS_width: 4.0e-3
      number_of_filaments: 1
      substrate_thickness: 50.0e-6
      silver_thickness: {top: 1.0e-6, bottom: 1.0e-6}
      copper_thickness: {top: 1.0e-6, bottom: 1.0e-6, left: 1.0e-6, right: 1.0e-6}
      n_value_superconductor: 30
      ec_superconductor: 1.0e-4
      minimum_jc_fraction: 0.001
      minimum_jc_field: 0.0
      rho_material_stabilizer: 1.0e-6   # deliberately resistive: isolate HTS loss (Norris has no normal metal)
      rho_material_silver: 1.0e-6
      rho_material_substrate: 1.25e-6
magnet:
  type: CACCC
  geometry: {air_radius: 0.02}
  mesh:
    HTS_n_elem_width: 200
    HTS_n_elem_thickness: 1
    substrate_elem_scale: 0.3
    substrate_side_progression: 1.0
    silver_elem_scale: 1.0
    copper_elem_scale: 1.0
    air_boundary_mesh_size_ratio: 1.0
    scaling_global: 1.0
    bump_coef: 0.3
  solve:
    pro_template: CAC_CC_constJc_template.pro
    conductor_name: tape4mm
    general_parameters: {temperature: 77.0, noOfMPITasks: false}
    initial_conditions: {init_type: virgin}
    source_parameters:
      source_type: sine
      sine: {frequency: 50.0, field_amplitude: 0.0, current_amplitude: AMP}
      field_angle_with_respect_to_normal_direction: 0.0
    numerical_parameters:
      relative_tolerance: 1.0e-6
      relaxation_factors: true
      sine: {timesteps_per_period: 200, number_of_periods_to_simulate: 1.25}
```
