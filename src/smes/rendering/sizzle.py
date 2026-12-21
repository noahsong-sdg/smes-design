"""Blender sizzle reel of the SMES, built from the build123d model and the real simulation data.

  /Applications/Blender.app/Contents/MacOS/Blender -b -P src/smes/rendering/sizzle.py -- [--preview] [--still SECONDS] [--clean]

Inputs: $SMES_ASSET_ROOT/cad/b123d/*.stl (smes.engineering cad --backend build123d-detail), studies/rendering/evidence/reel_data.json (prep_reel.py: magpylib field lines and
proton tracks), studies/engineering/evidence/mujoco_track.json (mujoco_sim.py: cold-mass motion after a single-coil quench).
Frames go to $SMES_ASSET_ROOT/render/reel_frames/; encode with talks/rendering/tools/make_reel.sh.
Select a fresh writable SMES_ASSET_ROOT; the default retained root is protected.

Shots (24 fps, 36 s):
  0-3    title over a glowing coil close-up
  3-8    macro dolly along one coil: pancakes, bolts, flanges (depth of field)
  8-13   wide orbit; cutter opens the cryostat and shield
  13-18  exploded view: coils pull out radially, pancakes fan apart
  18-23  field lines flow around the torus (magpylib, 6.4 T)
  23-28  100 MeV protons stream in and bend away (Boris-pusher tracks)
  28-33  single-coil quench: coil 0 goes dark, cold mass lurches (MuJoCo, x20)
  33-36  end card
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

from smes.rendering.inputs import selected_inputs
INPUTS = selected_inputs(sys.argv)
from smes.paths import CAD_DIR, RENDER_DIR, writable_directory
RENDER_DIR = writable_directory(RENDER_DIR)
RENDER_DIR.mkdir(parents=True, exist_ok=True)
SRC = CAD_DIR / "b123d"
FR = RENDER_DIR / "reel_frames"
P = json.loads(INPUTS.params.read_text())
RD = json.loads(INPUTS.reel.read_text())
MJ = json.loads(INPUTS.motion.read_text())
R, a, NC = P["major_radius_m"], P["minor_radius_m"], P["inputs"]["n_coils"]
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
preview = "--preview" in argv
still = float(argv[argv.index("--still") + 1]) if "--still" in argv else None
clean = "--clean" in argv  # no caption cards (for stills placed under a web caption)

FPS, SECONDS = 24, 36
S = lambda s: int(round(s * FPS)) + 1

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, SECONDS * FPS
sc.render.fps = FPS
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 16 if preview else 32
sc.render.resolution_x, sc.render.resolution_y = (960, 540) if preview else (1920, 1080)
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = str(FR / "f_")
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - High Contrast"
try:
    sc.eevee.use_raytracing = True; sc.eevee.use_shadows = True
except AttributeError:
    pass
try:
    sc.eevee.use_bloom = True
except AttributeError:
    pass
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 1.0


def mat(name, col, metal=0.0, rough=0.4, alpha=1.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = es
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    if metal >= 0.5 or name in ("g11", "rebco", "rebco_q"):
        nt = m.node_tree; N, Lk = nt.nodes, nt.links
        tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 1100; nz.inputs["Detail"].default_value = 10
        Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value = rough * 0.6; mr.inputs[4].default_value = rough * 1.5
        Lk.new(nz.outputs["Fac"], mr.inputs[0]); Lk.new(mr.outputs[0], b.inputs["Roughness"])
        h = nz.outputs["Fac"]
        if name.startswith("rebco") or name == "g11":
            wv = N.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = 260
            wv.inputs["Distortion"].default_value = 2.0; Lk.new(tc.outputs["Object"], wv.inputs["Vector"])
            mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
            Lk.new(wv.outputs["Fac"], mx.inputs[0]); Lk.new(nz.outputs["Fac"], mx.inputs[1]); h = mx.outputs[0]
            mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
            mix.inputs[6].default_value = (*[c * 0.35 for c in col], 1); mix.inputs[7].default_value = (*col, 1)
            Lk.new(wv.outputs["Fac"], mix.inputs[0]); Lk.new(mix.outputs[2], b.inputs["Base Color"])
            b.inputs["Anisotropic"].default_value = 0.6
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; bp.inputs["Distance"].default_value = 0.002
        Lk.new(h, bp.inputs["Height"]); Lk.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def bsdf(m, key):
    return m.node_tree.nodes["Principled BSDF"].inputs[key]


def kf(sock, frame, v):
    sock.default_value = v; sock.keyframe_insert("default_value", frame=frame)


def key(ob, path, frame, v):
    setattr(ob, path, v); ob.keyframe_insert(path, frame=frame)


M = {
    "winding_packs": mat("rebco", (0.72, 0.36, 0.12), 0.9, 0.35, emit=(1.0, 0.45, 0.1)),
    "cooling_plates": mat("cu", (0.85, 0.55, 0.35), 0.9, 0.2),
    "coil_cases": mat("ss", (0.5, 0.51, 0.53), 0.95, 0.38),
    "case_flanges": mat("ss2", (0.55, 0.57, 0.61), 0.9, 0.35),
    "bolts": mat("bolt", (0.35, 0.36, 0.38), 0.95, 0.25),
    "inner_wedges": mat("g11", (0.82, 0.74, 0.45), 0.0, 0.55),
    "bucking_cylinder": mat("ss3", (0.5, 0.52, 0.56), 0.9, 0.4),
    "shear_panels": mat("ss4", (0.58, 0.6, 0.64), 0.9, 0.35),
    "cryostat": mat("vessel", (0.75, 0.82, 0.95), 0.6, 0.15, alpha=0.22),
    "thermal_shield": mat("shield", (0.95, 0.78, 0.4), 0.9, 0.2, alpha=0.3),
    "ports": mat("ports", (0.7, 0.72, 0.76), 0.9, 0.25),
    "service_turret": mat("turret", (0.72, 0.74, 0.78), 0.9, 0.25),
    "current_leads": mat("leads", (0.85, 0.5, 0.25), 0.9, 0.2),
    "cryocoolers": mat("gm", (0.22, 0.24, 0.27), 0.9, 0.35),
    "support_legs": mat("g10", (0.12, 0.16, 0.12), 0.0, 0.5),
    "base": mat("base", (0.02, 0.02, 0.02), 0.3, 0.6),
}
M_q = mat("rebco_q", (0.72, 0.36, 0.12), 0.9, 0.35, emit=(1.0, 0.45, 0.1))  # coil 0 (quenches)

cold = bpy.data.objects.new("cold", None); sc.collection.objects.link(cold)
groups = []
for i in range(NC):
    e = bpy.data.objects.new(f"coil{i}", None); sc.collection.objects.link(e)
    th = 2 * math.pi * i / NC
    e.location = (R * math.cos(th), R * math.sin(th), 0); e.parent = cold
    groups.append(e)

PER_COIL = {"winding_packs", "cooling_plates", "coil_cases", "case_flanges", "bolts", "inner_wedges"}
STATIC_GROUND = {"support_legs", "base"}
objs = {}
pancakes = []
for name, m in M.items():
    bpy.ops.wm.stl_import(filepath=str(SRC / f"{name}.stl"))
    o = bpy.context.selected_objects[0]; o.name = name
    o.scale = (0.001,) * 3
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.clear(); o.data.materials.append(m)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    if name in PER_COIL:
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
        parts = [x for x in bpy.context.selected_objects]
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
        for x in parts:
            c = x.location.copy()
            i = int(round(math.atan2(c.y, c.x) / (2 * math.pi / NC))) % NC
            g = groups[i]
            mw = x.matrix_world.copy(); x.parent = g; x.matrix_world = mw
            if name == "winding_packs":
                th = 2 * math.pi * i / NC
                tng = Vector((-math.sin(th), math.cos(th), 0))
                pancakes.append((x, tng, (c - g.location).dot(tng)))
                if i == 0:
                    x.data = x.data.copy(); x.data.materials.clear(); x.data.materials.append(M_q)
        objs[name] = parts
    else:
        if name not in STATIC_GROUND:
            o.parent = cold
        objs[name] = [o]
    for x in bpy.context.selected_objects:
        x.select_set(False)

objs["base"][0].hide_render = True   # black void: no floor disc

# ---------------------------------------------------------------- cutaway cutter on vessel + shield
cut = bpy.data.objects.new("cutter", bpy.data.meshes.new("cutter")); sc.collection.objects.link(cut)
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(cut.data); bm.free()
span = 2 * (R + a) + 2.5
cut.scale = (span, span / 2, span); cut.hide_render = True; cut.display_type = "WIRE"
for nm in ("cryostat", "thermal_shield"):
    md = objs[nm][0].modifiers.new("cut", "BOOLEAN"); md.operation, md.object, md.solver = "DIFFERENCE", cut, "MANIFOLD"
key(cut, "location", S(0), (0, -span, 0)); key(cut, "location", S(9), (0, -span, 0))
key(cut, "location", S(12), (0, -span / 4, 0)); key(cut, "location", S(33), (0, -span / 4, 0))
for nm, a0 in (("cryostat", 0.22), ("thermal_shield", 0.3)):
    al = bsdf(M[nm], "Alpha")
    for f, v in ((S(0), 0.0), (S(7.9), 0.0), (S(8.2), a0), (S(12.5), a0), (S(14), 0.04), (S(33), 0.04), (S(34.5), a0)):
        kf(al, f, v)

for nm in ("coil_cases", "case_flanges", "bucking_cylinder", "shear_panels", "inner_wedges"):
    M[nm].surface_render_method = "BLENDED"
    for f, v in ((S(17.8), 1.0), (S(18.6), 0.12), (S(31.5), 0.12), (S(32.5), 1.0)):
        kf(bsdf(M[nm], "Alpha"), f, v)

# ---------------------------------------------------------------- explode (13-18 s) and reassemble (by 20 s)
EXP = 0.5 * a
for g in groups:
    c = g.location.copy(); rdir = Vector((c.x, c.y, 0)).normalized()
    for f, v in ((S(13), c), (S(15.5), c + rdir * EXP), (S(17.5), c + rdir * EXP), (S(19.5), c)):
        key(g, "location", f, v)
for x, tng, off in pancakes:
    c = x.location.copy()
    for f, v in ((S(14), c), (S(15.5), c + tng * off * 2.2), (S(17.5), c + tng * off * 2.2), (S(19), c)):
        key(x, "location", f, v)
for nm, dz in (("service_turret", 0.35), ("current_leads", 0.5), ("cryocoolers", 0.25)):
    for o in objs[nm]:
        for f, v in ((S(13), (0, 0, 0)), (S(15.5), (0, 0, dz)), (S(17.5), (0, 0, dz)), (S(19.5), (0, 0, 0))):
            key(o, "location", f, v)

# ---------------------------------------------------------------- curves: field lines and proton tracks
def poly(name, pts, radius, m, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = radius
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for k, p in enumerate(pts):
        sp.points[k].co = (*p, 1)
    sp.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); cu.materials.append(m)
    return ob, cu


m_field = mat("field", (0.7, 0.8, 1.0), emit=(0.7, 0.82, 1.0), es=0.0)
m_prot = mat("proton", (0.2, 0.8, 1.0), emit=(0.3, 0.9, 1.0), es=0.0)
m_hit = mat("proton_hit", (1.0, 0.3, 0.2), emit=(1.0, 0.25, 0.15), es=0.0)
for k, pts in enumerate(RD["field_lines"]):
    ob, cu = poly(f"fl{k}", pts, 0.0035, m_field)
    ob.parent = cold
    st = S(18) + k % 6
    cu.bevel_factor_end = 0.0; cu.keyframe_insert("bevel_factor_end", frame=st)
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=st + FPS * 2)
    cu.bevel_factor_start = 0.0; cu.keyframe_insert("bevel_factor_start", frame=S(22))
    cu.bevel_factor_start = 1.0; cu.keyframe_insert("bevel_factor_start", frame=S(23.5))
for f, v in ((S(17.9), 0), (S(18), 40), (S(23.5), 40), (S(23.6), 0)):
    kf(bsdf(m_field, "Emission Strength"), f, v)
for k, pts in enumerate(RD["tracks"]):
    ob, cu = poly(f"p{k}", pts, 0.003, m_hit if RD["hit"][k] else m_prot)
    st = S(23.2) + (k * 3) % 40
    cu.bevel_factor_start = 0.0; cu.bevel_factor_end = 0.0
    cu.keyframe_insert("bevel_factor_end", frame=st); cu.keyframe_insert("bevel_factor_start", frame=st)
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=st + 30)
    cu.bevel_factor_start = 0.75; cu.keyframe_insert("bevel_factor_start", frame=st + 36)
    cu.bevel_factor_start = 1.0; cu.keyframe_insert("bevel_factor_start", frame=S(28.2))
for m_ in (m_prot, m_hit):
    for f, v in ((S(23.1), 0), (S(23.2), 30), (S(28), 30), (S(28.3), 0)):
        kf(bsdf(m_, "Emission Strength"), f, v)

# ---------------------------------------------------------------- coil glow + quench (28-33 s)
for f, v in ((S(0), 2.5), (S(3), 2.5), (S(3.5), 0.0), (S(17.5), 0.0), (S(18.5), 1.2), (S(23), 1.2), (S(23.5), 0.0),
             (S(28), 0.0), (S(28.5), 1.5), (S(33), 1.5), (S(33.5), 0.0)):
    kf(bsdf(M["winding_packs"], "Emission Strength"), f, v)
for f, v in ((S(0), 2.5), (S(3), 2.5), (S(3.5), 0.0), (S(17.5), 0.0), (S(18.5), 1.2), (S(23), 1.2), (S(23.5), 0.0),
             (S(28), 0.0), (S(28.5), 1.5), (S(29.5), 1.5), (S(29.7), 12.0), (S(31.0), 6.0), (S(32.2), 0.0)):
    kf(bsdf(M_q, "Emission Strength"), f, v)
kf(bsdf(M_q, "Emission Color"), S(29.5), (1.0, 0.45, 0.1, 1)); kf(bsdf(M_q, "Emission Color"), S(29.7), (1.0, 0.05, 0.02, 1))
# MuJoCo cold-mass motion from t = 11.5 s (sim) mapped to 29.0 s (reel), amplified x20
t0_sim, t0_reel, AMP = 11.5, 29.0, 20.0
for k, tt in enumerate(MJ["t"]):
    if t0_sim <= tt <= t0_sim + 4.0:
        x, y, z = (v * 1e-3 * AMP for v in MJ["cold_xyz_mm"][k])
        key(cold, "location", S(t0_reel + tt - t0_sim), (x, y, z))
key(cold, "location", S(28.9), (0, 0, 0)); key(cold, "location", S(34), (0, 0, 0))

for nm in ("service_turret", "current_leads", "cryocoolers"):
    for o in objs[nm]:
        for f, v in ((S(0), False), (S(17.9), False), (S(18), True), (S(32.9), True), (S(33), False)):
            o.hide_render = v; o.keyframe_insert("hide_render", frame=f)

# ---------------------------------------------------------------- lights
for loc, e, size, col in (((-4.5, 4.5, 4.0), 2200, 0.6, (0.92, 0.96, 1.0)), ((3.5, -3.0, -1.6), 90, 3.0, (1.0, 0.55, 0.25))):
    L = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); L.data.energy, L.data.size, L.data.color = e, size, col
    L.location = loc; sc.collection.objects.link(L)
    tl = L.constraints.new("TRACK_TO"); tl.target = cold

# ---------------------------------------------------------------- cameras + markers
def camera(name, lens=40, dof_target=None, fstop=2.8):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(c)
    c.data.lens = lens; c.data.clip_start = 0.01
    if dof_target is not None:
        c.data.dof.use_dof = True; c.data.dof.focus_object = dof_target; c.data.dof.aperture_fstop = fstop
    return c


def look(c, target):
    t = c.constraints.new("TRACK_TO"); t.target = target; t.track_axis, t.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"


focus0 = bpy.data.objects.new("focus0", None); sc.collection.objects.link(focus0); focus0.location = (R + a, 0, 0.0)
tgt = bpy.data.objects.new("tgt", None); sc.collection.objects.link(tgt); tgt.location = (0, 0, 0.1)
D = 4.3 * (R + a) + 1.5

c_title = camera("c_title", 50); c_title.location = (0.75 * D, -0.55 * D, 0.32 * D); look(c_title, tgt)
c_macro = camera("c_macro", 45); look(c_macro, focus0)
for f, loc in ((S(3), (R + a + 1.0, -0.8, 0.25)), (S(8), (R + a + 0.9, 0.8, 0.45))):
    key(c_macro, "location", f, loc)
piv = bpy.data.objects.new("piv", None); sc.collection.objects.link(piv); piv.location = (0, 0, 0.1)
c_wide = camera("c_wide", 38); c_wide.parent = piv; c_wide.location = (D, 0, 0.5 * D); look(c_wide, tgt)
for f, deg in ((S(8), -120), (S(28), 60), (S(36), 110)):
    piv.rotation_euler = (0, 0, math.radians(deg)); piv.keyframe_insert("rotation_euler", frame=f)
c_quench = camera("c_quench", 45); look(c_quench, tgt)
for f, loc in ((S(18), (4.8, -2.4, 2.2)), (S(28), (3.3, 3.6, 1.9)), (S(29.5), (4.6, -1.4, 1.7)), (S(33), (4.4, -2.2, 1.8))):
    key(c_quench, "location", f, loc)

for t_, c in ((0, c_title), (3, c_macro), (8, c_wide), (18, c_quench), (33, c_wide)):
    mk = sc.timeline_markers.new(f"m{t_}", frame=S(t_)); mk.camera = c
sc.camera = c_title
for ob in (piv, c_macro, cold, *groups):
    if ob.animation_data and ob.animation_data.action and hasattr(ob.animation_data.action, "fcurves"):
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"

# ---------------------------------------------------------------- captions (text objects in front of each camera)
m_txt = mat("txt", (1, 1, 1), emit=(1, 1, 1), es=4.0)


m_plate = mat("plate", (0, 0, 0), alpha=0.8)
m_plate.surface_render_method = "DITHERED"


def caption(text, cam, t_in, t_out, h=0.032, y=-0.38, z=-0.25):
    """h: letter height as a fraction of frame width; y: offset as a fraction of frame height."""
    W = -z * cam.data.sensor_width / cam.data.lens; H = W * 9 / 16
    h = min(h, 0.86 / (0.56 * len(text)))          # never wider than 86 % of the frame
    size = h * W
    cu = bpy.data.curves.new("t", "FONT"); cu.body = text; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = size
    ob = bpy.data.objects.new("cap", cu); sc.collection.objects.link(ob); cu.materials.append(m_txt)
    ob.parent = cam; ob.location = (0, y * H, z)
    pm = bpy.data.meshes.new("plate"); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bm.to_mesh(pm); bm.free(); pm.materials.append(m_plate)
    pl = bpy.data.objects.new("plate", pm); sc.collection.objects.link(pl); pl.parent = ob
    pl.location = (0, 0, -0.002); pl.scale = (0.5 * len(text) * size + 2.2 * size, 2.0 * size, 1)
    for f, s_ in ((S(t_in) - 1, 0.0), (S(t_in) + 4, 1.0), (S(t_out) - 4, 1.0), (S(t_out), 0.0)):
        key(ob, "scale", f, (s_, s_, s_))
    return ob


if not clean:
    caption("SUPERCONDUCTING MAGNETIC ENERGY STORAGE", c_title, 0.3, 3.0, 0.042, y=0.06)
    caption("10 MJ  |  18 REBCO coils  |  20 K  |  8 T peak", c_title, 0.8, 3.0, 0.022, y=-0.06)
    caption("6 double-pancakes per coil, bolted stainless cases", c_macro, 3.4, 8.0)
    caption("Vacuum cryostat + 80 K shield, 4 cryocoolers, no liquid helium", c_wide, 9.0, 13.0)
    caption("Exploded: coils, cases, wedges, bucking cylinder", c_wide, 13.4, 18.0)
    caption("Field lines (magpylib): 6.4 T toroidal field, 18-coil ripple", c_quench, 18.4, 23.0)
    caption("100 MeV protons: the field deflects about half from the equator", c_quench, 23.4, 28.0)
    caption("Coil 0 quench + failed dump switch: 0.13 MN, cold mass moves 4 mm (MuJoCo, x20)", c_quench, 28.5, 33.0)
    caption("SMES  |  ms response  |  unlimited cycles  |  >95 % efficient", c_wide, 33.3, 36.0, 0.036, y=-0.36)

# ---------------------------------------------------------------- render
FR.mkdir(parents=True, exist_ok=True)
if still is not None:
    sc.frame_set(S(still)); sc.render.filepath = str(RENDER_DIR / f"still_{still:g}{'_clean' if clean else ''}.png")
    bpy.ops.render.render(write_still=True)
else:
    if preview:
        sc.frame_step = 8
    if "--range" in sys.argv:
        i = sys.argv.index("--range"); sc.frame_start, sc.frame_end = int(sys.argv[i + 1]), int(sys.argv[i + 2])
    bpy.ops.render.render(animation=True)
