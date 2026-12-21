"""Blender (bpy) animated cutaway of the SMES. Run headless:

  /Applications/Blender.app/Contents/MacOS/Blender -b -P src/smes/rendering/cutaway.py -- [--preview]

Reads $SMES_ASSET_ROOT/cad/*.stl (made by smes.engineering cad) and selected case/reference params.json, then renders PNG frames to
$SMES_ASSET_ROOT/render/frames/. The mp4 is encoded with ffmpeg afterwards (see talks/rendering/tools/make_video.sh).

Storyboard (24 fps, 18 s):
  0-3 s    full assembly, translucent vessel, slow orbit
  3-6 s    cutting plane sweeps through the cryostat + thermal shield (half removed)
  6-10 s   exploded view: coils push outward, turret + leads lift, shell layers separate
  10-13 s  toroidal field loop (magenta) and current arrows light up, then hold
  13-18 s  reassemble while the camera keeps orbiting
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

from smes.rendering.inputs import selected_inputs
INPUTS = selected_inputs(sys.argv)
from smes.paths import CAD_DIR, RENDER_DIR, writable_directory
RENDER_DIR = writable_directory(RENDER_DIR)
RENDER_DIR.mkdir(parents=True, exist_ok=True)
OUT = CAD_DIR
FRAMES = RENDER_DIR / "frames"
P = json.loads(INPUTS.params.read_text())
R = P["major_radius_m"]
a = P["minor_radius_m"]
preview = "--preview" in sys.argv

FPS, SECONDS = 24, 18
N = FPS * SECONDS
S = lambda s: int(round(s * FPS)) + 1  # seconds -> frame

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, N
scene.render.fps = FPS
scene.eevee.taa_render_samples = 32
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = (960, 540) if preview else (1920, 1080)
scene.render.film_transparent = True  # white background is composited in make_video.sh
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(FRAMES / "f_")
scene.view_settings.view_transform = "AgX"
scene.render.use_freestyle = True
scene.render.line_thickness = 0.9 if preview else 1.2
fs = scene.view_layers[0].freestyle_settings
ls = fs.linesets.new("edges") if not fs.linesets else fs.linesets[0]
ls.select_by_visibility, ls.visibility = True, "VISIBLE"
ls.select_silhouette = ls.select_border = ls.select_crease = True
if ls.linestyle is None:
    ls.linestyle = bpy.data.linestyles.new("LS")
ls.linestyle.color = (0.12, 0.12, 0.14)
ls.linestyle.alpha = 0.8

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.45


def mat(name, color, alpha=1.0, metallic=0.0, rough=0.4, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = 0.0
    if alpha < 1:
        m.surface_render_method = "BLENDED"
        m.use_transparency_overlap = False
    return m


MATS = {
    "winding_packs": mat("copper", (0.85, 0.45, 0.18), metallic=0.8, rough=0.3, emit=(1.0, 0.5, 0.1)),
    "coil_cases": mat("steel", (0.62, 0.65, 0.70), alpha=0.35, metallic=0.5, rough=0.35),
    "bucking_cylinder": mat("steel_dk", (0.55, 0.57, 0.62), metallic=0.6, rough=0.4),
    "shear_panels": mat("steel_md", (0.62, 0.64, 0.68), metallic=0.6, rough=0.4),
    "thermal_shield": mat("shield", (0.95, 0.80, 0.45), alpha=0.25, metallic=0.3, rough=0.2),
    "cryostat": mat("vessel", (0.80, 0.84, 0.95), alpha=0.18, rough=0.1),
    "support_legs": mat("g10", (0.35, 0.55, 0.35), rough=0.6),
    "base": mat("base", (0.30, 0.30, 0.33), rough=0.7),
    "service_turret": mat("turret", (0.75, 0.77, 0.80), metallic=0.5),
    "current_leads": mat("leads", (0.80, 0.50, 0.22), metallic=0.8),
}

objs = {}
for name, m in MATS.items():
    bpy.ops.wm.stl_import(filepath=str(OUT / f"{name}.stl"))
    o = bpy.context.selected_objects[0]
    o.name = name
    o.scale = (0.001, 0.001, 0.001)  # CAD is in mm
    o.data.materials.clear()
    o.data.materials.append(m)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    objs[name] = o

# split the windings/cases into per-coil objects so they can explode radially
for name in ("winding_packs", "coil_cases"):
    o = objs[name]
    bpy.context.view_layer.objects.active = o
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
coil_parts = [ob for ob in bpy.data.objects if ob.name.startswith(("winding_packs", "coil_cases"))]
for ob in coil_parts:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
for ob in coil_parts:
    ob.select_set(False)

# ---------------------------------------------------------------- cutaway: boolean box that slides in
cut = bpy.data.objects.new("cutter", bpy.data.meshes.new("cutter"))
bpy.context.collection.objects.link(cut)
import bmesh
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(cut.data); bm.free()
span = 2 * (R + a) + 2.0
cut.scale = (span, span / 2, span)
cut.display_type = "WIRE"
cut.hide_render = True
for name in ("cryostat", "thermal_shield"):
    md = objs[name].modifiers.new("cut", "BOOLEAN")
    md.operation, md.object, md.solver = "DIFFERENCE", cut, "MANIFOLD"


def key(ob, path, frame, value, index=-1):
    setattr(ob, path, value) if index < 0 else getattr(ob, path).__setitem__(index, value)
    ob.keyframe_insert(data_path=path, frame=frame, index=index)


key(cut, "location", S(0), (0, -span, 0))
key(cut, "location", S(3), (0, -span, 0))
key(cut, "location", S(6), (0, -span / 4, 0))
key(cut, "location", S(13), (0, -span / 4, 0))
key(cut, "location", S(16), (0, -span, 0))

# ---------------------------------------------------------------- exploded view
EXP = 0.45 * a
for ob in coil_parts:
    c = ob.location.copy()
    rdir = Vector((c.x, c.y, 0)).normalized()
    key(ob, "location", S(6), c)
    key(ob, "location", S(9), c + rdir * EXP)
    key(ob, "location", S(13), c + rdir * EXP)
    key(ob, "location", S(16), c)
for name, dz in (("service_turret", 0.3), ("current_leads", 0.45)):
    ob = objs[name]
    key(ob, "location", S(6), (0, 0, 0))
    key(ob, "location", S(9), (0, 0, dz))
    key(ob, "location", S(13), (0, 0, dz))
    key(ob, "location", S(16), (0, 0, 0))

# fade the vessel and shield further while exploded so the coils read clearly
for name, a0 in (("cryostat", 0.18), ("thermal_shield", 0.25)):
    al = MATS[name].node_tree.nodes["Principled BSDF"].inputs["Alpha"]
    for f, v in ((S(6), a0), (S(9), 0.05), (S(13), 0.05), (S(16), a0)):
        al.default_value = v; al.keyframe_insert("default_value", frame=f)

# ---------------------------------------------------------------- field loop + glow
curve = bpy.data.curves.new("field", "CURVE"); curve.dimensions = "3D"
curve.bevel_depth = 0.02
sp = curve.splines.new("NURBS")
pts = 96
sp.points.add(pts - 1)
for i in range(pts):
    t = 2 * math.pi * i / pts
    sp.points[i].co = (R * math.cos(t), R * math.sin(t), 0, 1)
sp.use_cyclic_u = True
field = bpy.data.objects.new("field_loop", curve)
bpy.context.collection.objects.link(field)
fm = mat("field", (0.85, 0.1, 0.85), emit=(0.95, 0.1, 0.95))
field.data.materials.append(fm)
emis = fm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
for f, v in ((S(0), 0), (S(10), 0), (S(11), 12), (S(13), 12), (S(15), 0)):
    emis.default_value = v; emis.keyframe_insert("default_value", frame=f)
key(field, "scale", S(0), (0.0, 0.0, 0.0))
key(field, "scale", S(10), (0.0, 0.0, 0.0))
key(field, "scale", S(11), (1, 1, 1))
key(field, "scale", S(14), (1, 1, 1))
key(field, "scale", S(15), (0.0, 0.0, 0.0))
cw = MATS["winding_packs"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
for f, v in ((S(0), 0), (S(10), 0), (S(11), 1.5), (S(13), 1.5), (S(15), 0)):
    cw.default_value = v; cw.keyframe_insert("default_value", frame=f)

# ---------------------------------------------------------------- camera orbit + lights
pivot = bpy.data.objects.new("pivot", None)
bpy.context.collection.objects.link(pivot)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
bpy.context.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 40
dist = 4.3 * (R + a) + 1.5
pivot.location = (0, 0, 0.15)
cam.location = (dist, 0, 0.55 * dist)
cam.parent = pivot
tc = cam.constraints.new("TRACK_TO"); tc.target = pivot
tc.track_axis, tc.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
pivot.rotation_euler = (0, 0, math.radians(-110))
pivot.keyframe_insert("rotation_euler", frame=1)
pivot.rotation_euler = (0, 0, math.radians(-110 + 200))
pivot.keyframe_insert("rotation_euler", frame=N)
for fc in pivot.animation_data.action.fcurves if hasattr(pivot.animation_data.action, "fcurves") else []:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"

for loc, energy in (((3, -3, 5), 350), ((-4, 2, 3), 160), ((0, 4, -2), 60)):
    L = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA"))
    L.data.energy, L.data.size = energy, 3
    L.location = loc
    tl = L.constraints.new("TRACK_TO"); tl.target = pivot
    bpy.context.collection.objects.link(L)

# ---------------------------------------------------------------- render
FRAMES.mkdir(parents=True, exist_ok=True)
if preview:
    scene.frame_step = 6
bpy.ops.render.render(animation=True)
