"""Parametric CadQuery model of a modular toroidal SMES, driven by params.json.

Run sizing.py first. Outputs to ./out:
  smes_assembly.step  (colored assembly, open in Fusion/SolidWorks/FreeCAD)
  <part>.stl          (one per part)
  smes_preview.svg    (quick isometric line drawing)
"""
import json
import math
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).parent
P = json.loads((HERE / "params.json").read_text())
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)

a = P["minor_radius_m"]
R = P["major_radius_m"]
n = P["inputs"]["n_coils"]
gap = P["inputs"]["cryostat_gap_m"]
pr = P["winding_pack_radial_m"]
pa = P["winding_pack_axial_m"]
case_t = max(0.02, 0.15 * pr)  # coil case wall

# Work in mm for CAD tools.
mm = 1000.0
a, R, gap, pr, pa, case_t = (v * mm for v in (a, R, gap, pr, pa, case_t))


def ring(r_mean, radial, axial):
    """Annulus with its axis along Y, centered at (R, 0, 0)."""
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


# Winding packs (the superconductor) and their stainless cases
winding = around_z(ring(a, pr, pa), n)
case_one = ring(a, pr + 2 * case_t, pa + 2 * case_t).cut(ring(a, pr, pa))
cases = around_z(case_one, n)

# Bucking cylinder: reacts the centripetal (inward) force on the inner legs
r_in = R - a - pr / 2 - case_t
bucking = (
    cq.Workplane("XY").circle(r_in).circle(r_in - 2 * case_t)
    .extrude((a + pr) * 0.9, both=True)
)

# Inter-coil shear panels (top and bottom) tying the modules together
panel = (
    cq.Workplane("XY")
    .circle(R + a * 0.15).circle(R - a * 0.15)
    .extrude(case_t)
)
z_off = a + pr / 2 + case_t
shear = panel.translate((0, 0, z_off)).union(panel.translate((0, 0, -z_off - case_t)))

# Cryostat: thin torus vacuum vessel around everything
r_cryo = a + pr / 2 + case_t + gap
wall = 10.0
torus_out = cq.Solid.makeTorus(R, r_cryo + wall)
torus_in = cq.Solid.makeTorus(R, r_cryo)
cryostat = cq.Workplane().add(torus_out.cut(torus_in))

# Thermal shield (80 K) halfway between coils and vessel
r_sh = a + pr / 2 + case_t + gap / 2
shield = cq.Workplane().add(cq.Solid.makeTorus(R, r_sh + 3).cut(cq.Solid.makeTorus(R, r_sh)))

# Cold-mass support legs (low-conductivity G10 struts) and base
z_floor = -(r_cryo + wall) - 400
legs = None
for i in range(4):
    th = math.radians(45 + 90 * i)
    leg = (
        cq.Workplane("XY").circle(60).extrude(r_cryo + wall + 400 - 1)
        .translate((R * math.cos(th), R * math.sin(th), z_floor))
    )
    legs = leg if legs is None else legs.union(leg)
base = (
    cq.Workplane("XY").circle(R + r_cryo + 300).circle(max(R - r_cryo - 300, 100))
    .extrude(-60).translate((0, 0, z_floor))
)

# Vapor-cooled current leads + LHe service turret on top
turret = (
    cq.Workplane("XY").circle(250).extrude(600)
    .translate((R, 0, r_cryo + wall - 50))
)
leads = (
    cq.Workplane("XY").pushPoints([(R - 90, 0), (R + 90, 0)])
    .circle(35).extrude(400).translate((0, 0, r_cryo + wall + 550))
)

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

asm = cq.Assembly(name="SMES")
for name, (shape, color) in parts.items():
    asm.add(shape, name=name, color=color)
    cq.exporters.export(shape, str(OUT / f"{name}.stl"), tolerance=1.0, angularTolerance=0.2)
asm.save(str(OUT / "smes_assembly.step"))

# Cutaway preview: everything except the vessel/shield, plus a half-section of the cryostat
half = cq.Workplane("XY").box(1e5, 1e5, 1e5).translate((0, -5e4, 0))
preview = winding.union(cases).union(bucking).union(shear).union(legs).union(base) \
    .union(turret).union(cryostat.intersect(half))
cq.exporters.export(
    preview, str(OUT / "smes_preview.svg"),
    opt={"projectionDir": (1, -1.2, 0.8), "showHidden": False, "width": 1000, "height": 700},
)
print("wrote", *sorted(p.name for p in OUT.iterdir()))
