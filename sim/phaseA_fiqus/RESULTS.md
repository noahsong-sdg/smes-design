# Phase A: FiQuS CACCC vs Norris thin-strip AC loss (transport current)

**Result: PASS.** FiQuS 2026.11.0 + CERNGetDP 4.0.0 (Docker `smes/fiqus`) reproduces Norris to within +5.8 / +3.2 / -1.9 / -11.3 % at Ia/Ic = 0.3 / 0.5 / 0.7 / 0.9.

## Setup
- A 4 mm wide REBCO tape with a 1 um HTS layer and constant Jc = 3e10 A/m², so Ic = 120 A. Power law with n = 30 and Ec = 1e-4 V/m. Self-field, 50 Hz sine current, virgin start.
- The stack also has 1 um Ag (top and bottom), a 50 um substrate and 1 um Cu (all four sides). The normal layers get large constant resistivities (Cu/Ag 1e-6, substrate 1.25e-6 Ohm·m). This keeps their eddy and current-sharing loss negligible, because Norris models a bare superconducting strip.
- Mesh: 200 × 1 elements across the HTS width × thickness, bump 0.3, air radius 20 mm. The time step is T/200, and each run covers 1.25 periods.
- Q is the integral of `txt_files/power.txt` (total dissipated power in OmegaC, W/m) from t = T/4 to 5T/4.
- Norris formula: Q = (mu0 Ic²/pi)[(1-F)ln(1-F) + (1+F)ln(1+F) - F²].

## Results
| Ia/Ic | Ia (A) | Q FiQuS (J/m/cycle) | Q Norris (J/m/cycle) | error |
|---|---|---|---|---|
| 0.3 | 36 | 8.5421e-06 | 8.0702e-06 | +5.8 % |
| 0.5 | 60 | 6.9130e-05 | 6.6955e-05 | +3.2 % |
| 0.7 | 84 | 2.8762e-04 | 2.9305e-04 | -1.9 % |
| 0.9 | 108 | 9.1555e-04 | 1.0326e-03 | -11.3 % |

![FiQuS vs Norris](fiqus_vs_norris.png)

The deviations are what you would expect. At low F the result is slightly higher than Norris; this is consistent with the mesh and power-law smoothing of the flux front (Norris is the Bean model, n → ∞). At F = 0.9 the result is 11 % lower, which is the usual finite-n effect near Ic. A finite-n current front penetrates differently, and the self-consistent Jc (field-independent here) differs from the sharp Bean profile. At F → 1, Norris's logarithmic term is most sensitive to this. Other contributors are the finite thickness (d/w = 2.5e-4, negligible) and the single element through the thickness.

## Reproduce
```bash
cd sim/phaseA_fiqus
./run_all.sh          # 4 Docker runs in parallel (~12 min total on Apple Silicon/amd64 emulation)
/Users/noahs/omega/explorations/smes-design/.venv/bin/python analyze.py   # table + plot
```
A single run is `./run_one.sh <Ia_amps>`. It substitutes AMP in `base.yaml` and writes `inputs/strip_<A>.yaml`, and the outputs go to `runs/I<A>/`. The docker command used is:
```bash
docker run --rm --platform linux/amd64 -v "$PWD":/work \
  -v "$PWD/CAC_CC_constJc_template.pro":/usr/local/lib/python3.11/site-packages/fiqus/pro_templates/combined/CAC_CC_constJc_template.pro:ro \
  -w /work smes/fiqus python3.11 /work/run_fiqus.py /work/inputs/strip_<A>.yaml /work/runs/I<A>
```

## Problems and workarounds (no Dockerfile changes)
1. **Settings file is missing.** `python -m fiqus.MainFiQuS` expects `site-packages/tests/settings.SYSTEM.yaml`. `run_fiqus.py` passes `DataSettings(GetDP_path='/usr/local/bin/getdp')` directly instead.
2. **Geometry collapse.** `GmshUtils.initialize` hard-codes `Geometry.ToleranceBoolean = 1e-6` m. That is at least as large as the 1 um layer thicknesses, so `removeAllDuplicates` merges the tape stack into one surface, and the run fails with `Unknown OpenCASCADE entity of dimension 2 with tag 1`. `run_fiqus.py` monkeypatches `gmsh.option.setNumber` to clamp the tolerance to 1e-10.
3. **No constant-Jc option in the CACCC template.** The template only supports the Succi, Fujikura and ATACS fits, and it only accepts CFUN_* resistivities. `CAC_CC_constJc_template.pro` is a copy that adds a `Constant Jc` branch and accepts numeric `rho_material_*` values. It is bind-mounted into the package's template folder and selected via `solve.pro_template`.
4. FiQuS shells out to the Windows `copy` command to back up the input file, which prints a harmless `copy: command not found`.
5. On the host, numpy 2 has removed `np.trapz`, so `analyze.py` uses `np.trapezoid`.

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
