"""Hero still: one hard rim light, black void, micro-textured materials, Cycles, field-line sparkle.

  blender -b -P render/hero.py -- [--shot NAME] [--samples N] [--preview]
Shots: arc (low, close along 4 coils), coil (macro on one coil face), top (high 3/4 on the whole ring).
Writes $SMES_ASSET_ROOT/render/hero_<shot>.png (raw); post with render/hero_post.py (grain, vignette).
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from asset_paths import CAD_DIR, RENDER_DIR, writable_directory
RENDER_DIR = writable_directory(RENDER_DIR)
RENDER_DIR.mkdir(parents=True, exist_ok=True)
SRC = CAD_DIR / "b123d"
P = json.loads((ROOT / "params.json").read_text())
RD = json.loads((ROOT / "render" / "reel_data.json").read_text())
R, a = P["major_radius_m"], P["minor_radius_m"]
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
SHOT, SAMPLES, PREVIEW = opt("--shot", "arc"), int(opt("--samples", "256")), "--preview" in argv

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 64 if PREVIEW else SAMPLES
sc.cycles.use_denoising = True
try:
    sc.cycles.device = "GPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices: d.use = True
except Exception:
    sc.cycles.device = "CPU"
sc.render.resolution_x, sc.render.resolution_y = (960, 540) if PREVIEW else (1920, 1080)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - High Contrast"
sc.render.filepath = str(RENDER_DIR / f"hero_{SHOT}.png")
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)


def node_mat(name, base, metal, rough, bump_scale, bump_str, bands=None, aniso=0.0):
    """Principled + noise-driven roughness and a fine bump; optional wave bands (tape layers / fibres)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, Lk = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Anisotropic"].default_value = aniso
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = bump_scale; nz.inputs["Detail"].default_value = 12
    Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeMapRange"); ramp.inputs[3].default_value = rough * 0.6; ramp.inputs[4].default_value = rough * 1.5
    Lk.new(nz.outputs["Fac"], ramp.inputs[0]); Lk.new(ramp.outputs[0], b.inputs["Roughness"])
    height = nz.outputs["Fac"]
    if bands:
        wv = N.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = bands
        wv.inputs["Distortion"].default_value = 2.0; wv.inputs["Detail"].default_value = 4
        Lk.new(tc.outputs["Object"], wv.inputs["Vector"])
        mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
        Lk.new(wv.outputs["Fac"], mx.inputs[0]); Lk.new(nz.outputs["Fac"], mx.inputs[1])
        height = mx.outputs[0]
        # darken between layers
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*[c * 0.35 for c in base], 1); mix.inputs[7].default_value = (*base, 1)
        Lk.new(wv.outputs["Fac"], mix.inputs[0]); Lk.new(mix.outputs[2], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump_str; bp.inputs["Distance"].default_value = 0.002
    Lk.new(height, bp.inputs["Height"]); Lk.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


M = {
    "winding_packs": node_mat("rebco", (0.72, 0.36, 0.12), 0.9, 0.35, 900, 0.6, bands=260, aniso=0.6),
    "cooling_plates": node_mat("cu", (0.8, 0.45, 0.25), 0.95, 0.3, 600, 0.3),
    "coil_cases": node_mat("ss", (0.55, 0.56, 0.58), 0.95, 0.38, 1400, 0.25, aniso=0.4),
    "case_flanges": node_mat("ss2", (0.5, 0.51, 0.53), 0.95, 0.42, 1400, 0.25),
    "bolts": node_mat("bolt", (0.3, 0.3, 0.32), 1.0, 0.3, 800, 0.2),
    "inner_wedges": node_mat("g11", (0.55, 0.45, 0.22), 0.0, 0.6, 2500, 0.8, bands=1400),
    "bucking_cylinder": node_mat("ss3", (0.45, 0.46, 0.48), 0.95, 0.45, 1200, 0.25),
}
for name, m in M.items():
    bpy.ops.wm.stl_import(filepath=str(SRC / f"{name}.stl"))
    o = bpy.context.selected_objects[0]; o.name = name
    o.scale = (0.001,) * 3; bpy.ops.object.transform_apply(scale=True)
    o.data.materials.clear(); o.data.materials.append(m)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    if name in ("winding_packs", "coil_cases", "case_flanges", "bolts", "cooling_plates", "inner_wedges"):
        # per-part origins so ring textures centre on each coil; macro shot cuts the case off the hero coil
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
        if SHOT == "macro" and name in ("coil_cases", "case_flanges", "bolts", "cooling_plates"):
            hero = Vector((R * math.cos(math.radians(-20)), R * math.sin(math.radians(-20)), 0))
            for x in list(bpy.context.selected_objects):
                ang = math.degrees(math.atan2(x.location.y, x.location.x))
                if abs(((ang + 20) + 180) % 360 - 180) < 10 and (x.location - hero).length < a + 0.4:
                    bpy.data.objects.remove(x, do_unlink=True)

# ---------------------------------------------------------------- field-line sparkle (magpylib lines -> emissive dust)
glow = bpy.data.materials.new("dust"); glow.use_nodes = True
gn = glow.node_tree.nodes; gn.remove(gn["Principled BSDF"])
em = gn.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.75, 0.85, 1.0, 1); em.inputs["Strength"].default_value = 25
glow.node_tree.links.new(em.outputs[0], gn["Material Output"].inputs[0])
random.seed(1)
pts = []
for line in RD["field_lines"]:
    for p0, p1 in zip(line[:-1], line[1:]):
        for _ in range(3):
            if random.random() < 0.35:
                t = random.random(); j = [random.gauss(0, 0.006) for _ in range(3)]
                pts.append([p0[k] + t * (p1[k] - p0[k]) + j[k] for k in range(3)])
mesh = bpy.data.meshes.new("dustpts"); mesh.from_pydata(pts, [], []); dust = bpy.data.objects.new("dust", mesh)
sc.collection.objects.link(dust)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); spk = bpy.context.object; spk.data.materials.append(glow)
spk.parent = dust; dust.instance_type = "VERTS"; spk.scale = (0.0007,) * 3; spk.hide_render = False

# ---------------------------------------------------------------- light: one hard rim + a whisper of warm key
def area(loc, target, energy, size, col):
    L = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); L.data.energy, L.data.size, L.data.color = energy, size, col
    L.location = loc; sc.collection.objects.link(L)
    e = bpy.data.objects.new("t", None); e.location = target; sc.collection.objects.link(e)
    c = L.constraints.new("TRACK_TO"); c.target = e
    return L


th0 = math.radians(-20)
c0 = Vector((R * math.cos(th0), R * math.sin(th0), 0))
er0, ez0, et0 = Vector((math.cos(th0), math.sin(th0), 0)), Vector((0, 0, 1)), Vector((-math.sin(th0), math.cos(th0), 0))
SHOTS = {
    "arc": dict(cam=c0 + Vector((2.3, -1.7, 0.35)), look=c0 + Vector((-0.55, 0.55, 0.02)), lens=55, f=2.0,
                rim=c0 + Vector((-1.4, 1.6, 1.4)), key=c0 + Vector((0.6, -1.4, -0.9))),
    "coil": dict(cam=c0 + Vector((0.55, -0.62, 0.22)), look=c0 + Vector((0.0, 0.0, 0.05)), lens=85, f=1.6,
                 rim=c0 + Vector((-0.8, 0.9, 1.2)), key=c0 + Vector((0.5, -0.8, -0.6))),
    "macro": dict(cam=c0 + 0.42 * er0 + (a + 0.30) * ez0 - 0.16 * et0, look=c0 + (a + 0.01) * ez0 + 0.02 * er0, lens=70, f=2.2,
                  rim=c0 - 0.6 * er0 + (a + 0.5) * ez0 + 0.35 * et0, key=c0 + 0.6 * er0 + 0.1 * ez0 - 0.4 * et0),
    "top": dict(cam=Vector((2.6, -2.9, 1.9)), look=Vector((0, 0, -0.05)), lens=45, f=4.0,
                rim=Vector((-2.5, 3.0, 2.2)), key=Vector((2.0, -2.0, -1.2))),
}
S = SHOTS[SHOT]
area(S["rim"], S["look"], 250 if SHOT not in ("coil", "macro") else 60, 0.4, (0.92, 0.96, 1.0))
area(S["key"], S["look"], 18, 2.0, (1.0, 0.55, 0.25))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = S["cam"]; cam.data.lens = S["lens"]
tgt = bpy.data.objects.new("look", None); tgt.location = S["look"]; sc.collection.objects.link(tgt)
cc = cam.constraints.new("TRACK_TO"); cc.target = tgt
sc.view_settings.exposure = -2.2 if SHOT == "macro" else 0.0; cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = S["f"]
bpy.ops.render.render(write_still=True)
