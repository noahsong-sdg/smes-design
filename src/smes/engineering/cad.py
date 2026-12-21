"""Parametric CAD model of a modular toroidal SMES, driven by params.json.

Uses CadQuery in the primary .venv environment. It can also run with build123d
in .venv-build123d when CadQuery is absent. The incompatible OCP providers must
not be installed together; see README.md for the two environment commands.

Run sizing.py first. Outputs to $SMES_ASSET_ROOT/cad (default ~/omega-data/smes/assets/cad):
  smes_assembly.step  (assembly, open in Fusion/SolidWorks/FreeCAD)
  <part>.stl          (one per part)
  smes_preview.svg    (when CadQuery is active)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from smes.engineering.paths import REFERENCE_ROOT
from smes.paths import CAD_DIR, writable_directory
OUT = CAD_DIR


def _load_params(path: Path = REFERENCE_ROOT / "params.json") -> dict:
    return json.loads(Path(path).read_text())


def _build_with_cadquery(cq, P: dict, out_dir: Path, write_files: bool = True) -> dict:
    mm = 1000.0
    a = P["minor_radius_m"] * mm
    R = P["major_radius_m"] * mm
    n = P["inputs"]["n_coils"]
    gap = P["inputs"]["cryostat_gap_m"] * mm
    pr = P["winding_pack_radial_m"] * mm
    pa = P["winding_pack_axial_m"] * mm
    case_t = max(20.0, 0.15 * pr)

    def ring(r_mean, radial, axial):
        return (
            cq.Workplane("XZ")
            .circle(r_mean + radial / 2)
            .circle(r_mean - radial / 2)
            .extrude(axial / 2, both=True)
            .translate((R, 0, 0))
        )

    def around_z(shape, count):
        out = None
        for i in range(count):
            s = shape.rotate((0, 0, 0), (0, 0, 1), 360.0 * i / count)
            out = s if out is None else out.union(s)
        return out

    winding = around_z(ring(a, pr, pa), n)
    case_one = ring(a, pr + 2 * case_t, pa + 2 * case_t).cut(ring(a, pr, pa))
    cases = around_z(case_one, n)
    r_in = R - a - pr / 2 - case_t
    bucking = cq.Workplane("XY").circle(r_in).circle(r_in - 2 * case_t).extrude((a + pr) * 0.9, both=True)
    panel = cq.Workplane("XY").circle(R + a * 0.15).circle(R - a * 0.15).extrude(case_t)
    z_off = a + pr / 2 + case_t
    shear = panel.translate((0, 0, z_off)).union(panel.translate((0, 0, -z_off - case_t)))
    r_cryo = a + pr / 2 + case_t + gap
    wall = 10.0
    cryostat = cq.Workplane().add(cq.Solid.makeTorus(R, r_cryo + wall).cut(cq.Solid.makeTorus(R, r_cryo)))
    r_sh = a + pr / 2 + case_t + gap / 2
    shield = cq.Workplane().add(cq.Solid.makeTorus(R, r_sh + 3).cut(cq.Solid.makeTorus(R, r_sh)))
    z_floor = -(r_cryo + wall) - 400
    legs = None
    for i in range(4):
        th = math.radians(45 + 90 * i)
        leg = cq.Workplane("XY").circle(60).extrude(r_cryo + wall + 400 - 1).translate((R * math.cos(th), R * math.sin(th), z_floor))
        legs = leg if legs is None else legs.union(leg)
    base = cq.Workplane("XY").circle(R + r_cryo + 300).circle(max(R - r_cryo - 300, 100)).extrude(-60).translate((0, 0, z_floor))
    turret = cq.Workplane("XY").circle(250).extrude(600).translate((R, 0, r_cryo + wall - 50))
    leads = cq.Workplane("XY").pushPoints([(R - 90, 0), (R + 90, 0)]).circle(35).extrude(400).translate((0, 0, r_cryo + wall + 550))

    parts = {
        "winding_packs": (winding, cq.Color(0.80, 0.45, 0.10)),
        "coil_cases": (cases, cq.Color(0.65, 0.67, 0.70)),
        "bucking_cylinder": (bucking, cq.Color(0.45, 0.47, 0.52)),
        "shear_panels": (shear, cq.Color(0.55, 0.57, 0.60)),
        "thermal_shield": (shield, cq.Color(0.85, 0.75, 0.40, 0.35)),
        "cryostat": (cryostat, cq.Color(0.75, 0.80, 0.90, 0.20)),
        "support_legs": (legs, cq.Color(0.30, 0.50, 0.30)),
        "base": (base, cq.Color(0.25, 0.25, 0.28)),
        "service_turret": (turret, cq.Color(0.70, 0.72, 0.75)),
        "current_leads": (leads, cq.Color(0.72, 0.45, 0.20)),
    }
    if write_files:
        out_dir.mkdir(parents=True, exist_ok=True)
        asm = cq.Assembly(name="SMES")
        for name, (shape, color) in parts.items():
            asm.add(shape, name=name, color=color)
            cq.exporters.export(shape, str(out_dir / f"{name}.stl"), tolerance=1.0, angularTolerance=0.2)
        asm.save(str(out_dir / "smes_assembly.step"))
        half = cq.Workplane("XY").box(1e5, 1e5, 1e5).translate((0, -5e4, 0))
        preview = winding.union(cases).union(bucking).union(shear).union(legs).union(base).union(turret).union(cryostat.intersect(half))
        cq.exporters.export(
            preview, str(out_dir / "smes_preview.svg"),
            opt={"projectionDir": (1, -1.2, 0.8), "showHidden": False, "width": 1000, "height": 700},
        )
    return dict(backend="cadquery", parts=list(parts.keys()))


def _build_with_build123d(P: dict, out_dir: Path, write_files: bool = True) -> dict:
    from build123d import Compound, Cylinder, Pos, Rot, Torus, export_step, export_stl

    mm = 1000.0
    a = P["minor_radius_m"] * mm
    R = P["major_radius_m"] * mm
    n = P["inputs"]["n_coils"]
    gap = P["inputs"]["cryostat_gap_m"] * mm
    pr = P["winding_pack_radial_m"] * mm
    pa = P["winding_pack_axial_m"] * mm
    case_t = max(20.0, 0.15 * pr)

    def ring(r_mean, radial, height):
        return Cylinder(r_mean + radial / 2, height) - Cylinder(r_mean - radial / 2, height)

    def coil_frame(shape):
        return Pos(R, 0, 0) * Rot(90, 0, 0) * shape

    def around_z(shape, count):
        return [Rot(0, 0, 360.0 * i / count) * shape for i in range(count)]

    winding = around_z(coil_frame(ring(a, pr, pa)), n)
    case_one = ring(a, pr + 2 * case_t, pa + 2 * case_t) - ring(a, pr, pa)
    cases = around_z(coil_frame(case_one), n)
    r_in = R - a - pr / 2 - case_t
    bucking = [Cylinder(r_in, (a + pr) * 1.8) - Cylinder(r_in - 2 * case_t, (a + pr) * 1.8)]
    panel = Cylinder(R + a * 0.15, case_t) - Cylinder(R - a * 0.15, case_t)
    z_off = a + pr / 2 + case_t
    shear = [Pos(0, 0, z_off + case_t / 2) * panel, Pos(0, 0, -z_off - case_t / 2) * panel]
    r_cryo = a + pr / 2 + case_t + gap
    wall = 10.0
    cryostat = [Torus(R, r_cryo + wall) - Torus(R, r_cryo)]
    r_sh = a + pr / 2 + case_t + gap / 2
    shield = [Torus(R, r_sh + 3.0) - Torus(R, r_sh)]
    z_floor = -(r_cryo + wall) - 400.0
    leg_h = r_cryo + wall + 400.0 - 1.0
    legs = [
        Pos(R * math.cos(math.radians(45 + 90 * i)), R * math.sin(math.radians(45 + 90 * i)), z_floor + leg_h / 2)
        * Cylinder(60.0, leg_h)
        for i in range(4)
    ]
    base = [Pos(0, 0, z_floor - 30.0) * (Cylinder(R + r_cryo + 300.0, 60.0) - Cylinder(max(R - r_cryo - 300.0, 100.0), 60.0))]
    turret = [Pos(R, 0, r_cryo + wall + 250.0) * Cylinder(250.0, 600.0)]
    leads = [Pos(R + dx, 0, r_cryo + wall + 750.0) * Cylinder(35.0, 400.0) for dx in (-90.0, 90.0)]

    parts = {
        "winding_packs": winding,
        "coil_cases": cases,
        "bucking_cylinder": bucking,
        "shear_panels": shear,
        "thermal_shield": shield,
        "cryostat": cryostat,
        "support_legs": legs,
        "base": base,
        "service_turret": turret,
        "current_leads": leads,
    }
    if write_files:
        out_dir.mkdir(parents=True, exist_ok=True)
        all_shapes = []
        for name, shapes in parts.items():
            comp = Compound(children=shapes)
            export_stl(comp, str(out_dir / f"{name}.stl"), tolerance=1.0, angular_tolerance=0.2)
            all_shapes.extend(shapes)
        export_step(Compound(children=all_shapes), str(out_dir / "smes_assembly.step"))
    return dict(backend="build123d", parts=list(parts.keys()))


def build_model(out_dir: Path = OUT, write_files: bool = True, params: dict | None = None) -> dict:
    """Build the toroidal SMES CAD assembly using CadQuery if compatible, else build123d."""
    if write_files:
        out_dir = writable_directory(out_dir)
    P = _load_params() if params is None else params
    try:
        import cadquery as cq  # type: ignore
        return _build_with_cadquery(cq, P, out_dir, write_files=write_files)
    except ImportError:
        return _build_with_build123d(P, out_dir, write_files=write_files)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args()
    info = build_model(args.output_dir, write_files=True)
    print(f"built with {info['backend']}:", ", ".join(info["parts"]))
