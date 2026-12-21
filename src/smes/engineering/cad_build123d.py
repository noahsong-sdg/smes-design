"""High-detail parametric SMES model in build123d (OCCT kernel, algebra mode), driven by params.json.

Adds the details the CadQuery model left out, so renders read as real hardware:
- each coil as 6 double-pancakes with inter-pancake cooling plates
- coil cases with filleted edges, bolted flanges and keyed inner-leg wedges
- ribbed bucking cylinder, shear panels with lightening holes
- cryostat torus with pump port, instrumentation ports and flanged turret
- 4 two-stage GM cryocooler towers, HTS current leads, angled G10 bipod supports, base with feet
Writes $SMES_ASSET_ROOT/cad/b123d/<part>.stl (mm) and smes_b123d.step.
Default asset root: ~/omega-data/smes/assets; --output-dir selects another directory.
"""
from smes.engineering.paths import case_root, PROJECT_ROOT

import json
import math
from pathlib import Path

from build123d import (Box, Compound, Cylinder, Pos, Rot, Torus, export_step, export_stl, fillet, Axis)

HERE = case_root()
P = json.loads((HERE / "params.json").read_text())
from smes.paths import CAD_DIR, writable_directory
import argparse
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output-dir", type=Path, default=CAD_DIR / "b123d")
OUT = writable_directory(parser.parse_args().output_dir)
OUT.mkdir(parents=True, exist_ok=True)

mm = 1000.0
a, R = P["minor_radius_m"] * mm, P["major_radius_m"] * mm
pr, pa = P["winding_pack_radial_m"] * mm, P["winding_pack_axial_m"] * mm
gap = P["inputs"]["cryostat_gap_m"] * mm
n = P["inputs"]["n_coils"]
ct = max(20.0, 0.15 * pr)       # case wall
NP = 6                          # double pancakes per coil
r_cryo = a + pr / 2 + ct + gap
wall = 10.0


def coil_frame(shape):
    """Shape built around the Z axis -> coil normal along Y, centred at (R, 0, 0)."""
    return Pos(R, 0, 0) * Rot(90, 0, 0) * shape


def ring(r_mid, radial, height):
    return Cylinder(r_mid + radial / 2, height) - Cylinder(r_mid - radial / 2, height)


def around_z(shape, count=n):
    return [Rot(0, 0, 360 * i / count) * shape for i in range(count)]


# ---------------------------------------------------------------- one coil module
h_p = (pa - (NP - 1) * 1.5) / NP
pancakes = [Pos(0, 0, -pa / 2 + h_p / 2 + i * (h_p + 1.5)) * ring(a, pr, h_p) for i in range(NP)]
pancake_one = Compound(children=pancakes)
plates = Compound(children=[Pos(0, 0, -pa / 2 + h_p + 0.75 + i * (h_p + 1.5)) * ring(a, pr + 6, 1.2)
                            for i in range(NP - 1)])
case = ring(a, pr + 2 * ct, pa + 2 * ct) - ring(a, pr + 0.5, pa + 0.5)
try:
    case = fillet(case.edges().filter_by(Axis.Z, reverse=True), radius=ct * 0.35)
except Exception:
    pass
flange = ring(a, pr + 2 * ct + 40, 12)
bolts = [Pos((a + pr / 2 + ct + 12) * math.cos(t), (a + pr / 2 + ct + 12) * math.sin(t), 0) * Cylinder(5, 22)
         for t in [2 * math.pi * k / 24 for k in range(24)]]
flanges = [Pos(0, 0, s * (pa / 2 + ct - 6)) * (flange - Compound(children=bolts)) for s in (-1, 1)]
bolt_heads = [Pos(0, 0, s * (pa / 2 + ct + 2)) * Compound(children=[Pos(b.center().X, b.center().Y, 0) * Cylinder(8, 6)
                                                                    for b in bolts]) for s in (-1, 1)]
wedge_w = 2 * (R - a) * math.sin(math.pi / n) * 0.55
wedge = Pos(-(a + pr / 2 + ct + 18), 0, 0) * Box(30, wedge_w, pa + 2 * ct)  # inner-leg key (toward the torus axis)

parts = {
    "winding_packs": around_z(coil_frame(pancake_one)),
    "cooling_plates": around_z(coil_frame(plates)),
    "coil_cases": around_z(coil_frame(case)),
    "case_flanges": around_z(coil_frame(Compound(children=flanges))),
    "bolts": around_z(coil_frame(Compound(children=bolt_heads))),
    "inner_wedges": around_z(coil_frame(Rot(0, 0, 0) * wedge)),
}

# ---------------------------------------------------------------- structure
r_in = R - a - pr / 2 - ct - 35
H_b = (a + pr) * 1.8
buck = Cylinder(r_in, H_b) - Cylinder(r_in - 2 * ct, H_b)
ribs = [Rot(0, 0, 360 * i / n + 180 / n) * Pos(r_in - ct, 0, 0) * Box(2.2 * ct, 14, H_b * 0.95) for i in range(n)]
parts["bucking_cylinder"] = [buck, *ribs]
z_off = a + pr / 2 + ct
panel = Cylinder(R + a * 0.18, ct) - Cylinder(R - a * 0.18, ct)
holes = [Rot(0, 0, 360 * i / n) * Pos(R, 0, 0) * Cylinder(a * 0.08, ct * 3) for i in range(n)]
panel = panel - Compound(children=holes)
parts["shear_panels"] = [Pos(0, 0, z_off + ct / 2) * panel, Pos(0, 0, -z_off - ct / 2) * panel]

# ---------------------------------------------------------------- cryostat, shield, ports
parts["cryostat"] = [Torus(R, r_cryo + wall) - Torus(R, r_cryo)]
r_sh = a + pr / 2 + ct + gap / 2
parts["thermal_shield"] = [Torus(R, r_sh + 3) - Torus(R, r_sh)]
port = Rot(0, 90, 0) * (Cylinder(90, 260) - Cylinder(80, 262))
port_fl = Rot(0, 90, 0) * (Cylinder(130, 20) - Cylinder(80, 22))
ports = []
for ang, rr in ((200, 90), (340, 60), (100, 60)):
    s = rr / 90
    ports += [Rot(0, 0, ang) * Pos(R + r_cryo + 120, 0, 0) * (Rot(0, 90, 0) * (Cylinder(rr, 260) - Cylinder(rr - 10 * s, 262))),
              Rot(0, 0, ang) * Pos(R + r_cryo + 250, 0, 0) * (Rot(0, 90, 0) * (Cylinder(rr + 40, 20) - Cylinder(rr - 10 * s, 22)))]
parts["ports"] = ports

# ---------------------------------------------------------------- turret, leads, cryocoolers
z_top = r_cryo + wall
turret = Pos(R, 0, z_top + 250) * (Cylinder(250, 600) - Cylinder(235, 600))
turret_fl = Pos(R, 0, z_top + 555) * Cylinder(300, 30)
parts["service_turret"] = [turret, turret_fl]
parts["current_leads"] = [Pos(R + dx, 0, z_top + 760) * Cylinder(32, 400) for dx in (-90, 90)] + \
                         [Pos(R + dx, 0, z_top + 975) * Cylinder(48, 40) for dx in (-90, 90)]
coolers = []
for ang in (45, 135, 225, 315):
    base_ = Rot(0, 0, ang) * Pos(R, 0, z_top)
    coolers += [base_ * Pos(0, 0, 60) * Cylinder(110, 40),          # mounting flange
                base_ * Pos(0, 0, 230) * Cylinder(75, 300),         # 1st stage
                base_ * Pos(0, 0, 430) * Cylinder(95, 140),         # motor head
                base_ * Pos(0, 115, 470) * (Rot(90, 0, 0) * Cylinder(14, 90))]  # helium line stubs
parts["cryocoolers"] = coolers

# ---------------------------------------------------------------- supports and base
z_floor = -(r_cryo + wall) - 450
legs = []
for i in range(6):
    th = math.radians(30 + 60 * i)
    for dphi in (-6, 6):  # bipod
        t2 = th + math.radians(dphi)
        top = (R * math.cos(t2), R * math.sin(t2), -(r_cryo + wall) + 40)
        bot = ((R + 120) * math.cos(th), (R + 120) * math.sin(th), z_floor)
        L = math.dist(top, bot)
        mid = [(p + q) / 2 for p, q in zip(top, bot)]
        dx, dy, dz = (q - p for p, q in zip(bot, top))
        tilt = math.degrees(math.acos(dz / L)); az = math.degrees(math.atan2(dy, dx))
        legs.append(Pos(*mid) * Rot(0, 0, az) * Rot(0, tilt, 0) * Cylinder(40, L))
parts["support_legs"] = legs
ring_base = Pos(0, 0, z_floor - 30) * (Cylinder(R + r_cryo + 300, 60) - Cylinder(max(R - r_cryo - 300, 100), 60))
feet = [Rot(0, 0, 30 + 60 * i) * Pos(R + 120, 0, z_floor - 90) * Box(300, 300, 60) for i in range(6)]
parts["base"] = [ring_base, *feet]

all_children = []
for name, shapes in parts.items():
    c = Compound(children=shapes, label=name)
    export_stl(c, str(OUT / f"{name}.stl"), tolerance=0.6, angular_tolerance=0.15)
    all_children.append(c)
export_step(Compound(children=all_children, label="SMES"), str(OUT / "smes_b123d.step"))
print("wrote", len(parts), "parts to", OUT)
