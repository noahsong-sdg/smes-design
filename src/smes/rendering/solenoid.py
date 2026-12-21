"""Hero still of the cheapest design found: a compact NbTi solenoid at 4.2 K (architecture B, central duty).

  blender -b -P src/smes/rendering/solenoid.py -- [--samples N] [--preview]
Geometry comes from studies/architectures/evidence/compete.json (winding box r1..r2, z1..z2). The cryostat
layers around it (helium vessel, 80 K shield, vacuum vessel) are illustrative sizes, cut away in steps.
Writes $SMES_ASSET_ROOT/render/solenoid.png (raw); post with src/smes/rendering/hero_post.py.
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
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
SAMPLES, PREVIEW = int(opt("--samples", "256")), "--preview" in argv

rows = json.loads(INPUTS.architectures.read_text())["rows"]
win = min((r for r in rows if r["kind"] == "B" and r["duty"] == "central" and r["cond"] == "NbTi_4K"
           and r["struct"] == "steel" and r["feasible_fine"]), key=lambda r: r["tco_fine_musd"])
(r1, r2, z1, z2), = win["info"]["dims_m"]
print(f"winding r {r1:.3f}-{r2:.3f} m, z {z1:.3f}..{z2:.3f} m, {win['info']['B_peak_T']:.1f} T, {win['info']['E_MJ']:.1f} MJ")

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
sc.render.filepath = str(RENDER_DIR / "solenoid.png")
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)


def mat(name, base, metal, rough, bump=900, bump_str=0.25, bands=None, aniso=0.0):
    """Principled with noise roughness and fine bump; `bands` adds horizontal turn stripes (wave along z)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, Lk = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Anisotropic"].default_value = aniso
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = bump; nz.inputs["Detail"].default_value = 12
    Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
    rr = N.new("ShaderNodeMapRange"); rr.inputs[3].default_value = rough * 0.6; rr.inputs[4].default_value = rough * 1.5
    Lk.new(nz.outputs["Fac"], rr.inputs[0]); Lk.new(rr.outputs[0], b.inputs["Roughness"])
    height = nz.outputs["Fac"]
    if bands:
        wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"
        wv.inputs["Scale"].default_value = bands; wv.inputs["Distortion"].default_value = 0.4
        Lk.new(tc.outputs["Object"], wv.inputs["Vector"])
        mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
        Lk.new(wv.outputs["Fac"], mx.inputs[0]); Lk.new(nz.outputs["Fac"], mx.inputs[1])
        height = mx.outputs[0]
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*[c * 0.4 for c in base], 1); mix.inputs[7].default_value = (*base, 1)
        Lk.new(wv.outputs["Fac"], mix.inputs[0]); Lk.new(mix.outputs[2], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump_str; bp.inputs["Distance"].default_value = 0.002
    Lk.new(height, bp.inputs["Height"]); Lk.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


M = {
    "nbti": mat("nbti", (0.78, 0.42, 0.20), 0.92, 0.32, 1200, 0.5, bands=14, aniso=0.6),
    "ss": mat("ss", (0.55, 0.56, 0.58), 0.95, 0.36, 1400, 0.2, aniso=0.4),
    "he": mat("he", (0.62, 0.63, 0.66), 0.95, 0.22, 1600, 0.15),
    "al": mat("al", (0.80, 0.80, 0.78), 0.95, 0.18, 2000, 0.1, aniso=0.7),
    "vac": mat("vac", (0.42, 0.43, 0.45), 0.9, 0.45, 1000, 0.3),
    "g10": mat("g10", (0.55, 0.47, 0.22), 0.0, 0.55, 2500, 0.6),
    "cu": mat("cu", (0.85, 0.48, 0.27), 0.95, 0.3, 600, 0.3),
    "dark": mat("dark", (0.08, 0.08, 0.09), 0.6, 0.5, 600, 0.2),
}


def ring(name, ri, ro, za, zb, m, a0=0.0, a1=2 * math.pi, seg=256):
    """Closed annular sector solid: radii ri..ro, heights za..zb, angles a0..a1 (end caps if partial)."""
    full = abs(a1 - a0 - 2 * math.pi) < 1e-9
    n = seg if full else max(8, int(seg * (a1 - a0) / (2 * math.pi)))
    bm = bmesh.new(); loops = []
    for i in range(n + (0 if full else 1)):
        t = a0 + (a1 - a0) * i / n
        c, s = math.cos(t), math.sin(t)
        loops.append([bm.verts.new((r * c, r * s, z)) for r, z in ((ri, za), (ro, za), (ro, zb), (ri, zb))])
    m_ = len(loops)
    for i in range(m_ if full else m_ - 1):
        A, B = loops[i], loops[(i + 1) % m_]
        for k in range(4):
            bm.faces.new((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
    if not full:
        bm.faces.new(loops[0][::-1]); bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(m)
    return ob


def shell(name, ri, ro, h, t, m, cut):
    """Annular vessel (warm-bore style): outer wall, bore wall, top and bottom plates, open over the cut wedge."""
    a0, a1 = cut
    ring(name + "_out", ro - t, ro, -h, h, m, a1, a0 + 2 * math.pi)
    ring(name + "_in", ri, ri + t, -h, h, m, a1, a0 + 2 * math.pi)
    ring(name + "_top", ri, ro, h - t, h, m, a1, a0 + 2 * math.pi)
    ring(name + "_bot", ri, ro, -h, -h + t, m, a1, a0 + 2 * math.pi)


def cyl(name, x, y, za, zb, r, m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=zb - za, location=(x, y, (za + zb) / 2))
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    return o


# ---------------------------------------------------------------- cold mass: winding, former, end flanges
ring("winding", r1, r2, z1, z2, M["nbti"])
ring("former", r1 - 0.025, r1, z1 - 0.03, z2 + 0.03, M["ss"])
for sgn in (1, -1):
    za, zb = (z2, z2 + 0.03) if sgn > 0 else (z1 - 0.03, z1)
    ring(f"flange{sgn}", r1 - 0.025, r2 + 0.02, za, zb, M["ss"])
# bolts on the top flange
for k in range(48):
    t = 2 * math.pi * k / 48
    for rr_ in (r1 - 0.005, r2 + 0.005):
        cyl("bolt", rr_ * math.cos(t), rr_ * math.sin(t), z2 + 0.03, z2 + 0.045, 0.009, M["dark"])

# ---------------------------------------------------------------- cryostat, stepped cutaway toward the camera
CAM_AZ = math.radians(-40)
cut = lambda half: (CAM_AZ - math.radians(half), CAM_AZ + math.radians(half))
shell("he_vessel", r1 - 0.06, r2 + 0.05, z2 + 0.07, 0.008, M["he"], cut(30))
shell("shield80", r1 - 0.10, r2 + 0.09, z2 + 0.12, 0.004, M["al"], cut(48))
shell("vacuum", r1 - 0.16, r2 + 0.16, z2 + 0.19, 0.016, M["vac"], cut(66))
# G10 suspension rods between helium vessel and vacuum vessel (visible inside the cut)
for k in range(8):
    t = 2 * math.pi * (k + 0.5) / 8
    for sgn in (1, -1):
        p0 = Vector(((r2 + 0.05) * math.cos(t), (r2 + 0.05) * math.sin(t), sgn * (z2 - 0.05)))
        p1 = Vector(((r2 + 0.15) * math.cos(t + 0.12), (r2 + 0.15) * math.sin(t + 0.12), sgn * (z2 + 0.12)))
        d = p1 - p0
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.012, depth=d.length, location=(p0 + p1) / 2)
        o = bpy.context.object; o.data.materials.append(M["g10"])
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)

# ---------------------------------------------------------------- service turret with two 4 K cryocoolers and leads
TZ = z2 + 0.19
tx, ty = 0.5 * (r1 + r2) * math.cos(math.radians(135)), 0.5 * (r1 + r2) * math.sin(math.radians(135))
cyl("turret", tx, ty, TZ, TZ + 0.30, 0.20, M["vac"])
cyl("turret_lid", tx, ty, TZ + 0.30, TZ + 0.33, 0.23, M["ss"])
for k, off in enumerate((-0.09, 0.09)):
    cx, cy = tx + off * math.cos(math.radians(45)), ty + off * math.sin(math.radians(45))
    cyl(f"cc{k}_body", cx, cy, TZ + 0.33, TZ + 0.55, 0.055, M["ss"])
    cyl(f"cc{k}_motor", cx, cy, TZ + 0.55, TZ + 0.68, 0.07, M["dark"])
    cyl(f"cc{k}_cap", cx, cy, TZ + 0.68, TZ + 0.70, 0.072, M["ss"])
for k, off in enumerate((-0.05, 0.05)):
    lx, ly = tx + 0.12 * math.cos(math.radians(-45)) + off * math.cos(math.radians(45)), ty + 0.12 * math.sin(math.radians(-45)) + off * math.sin(math.radians(45))
    cyl(f"lead{k}", lx, ly, TZ + 0.33, TZ + 0.48, 0.022, M["cu"])

# ---------------------------------------------------------------- plinth (uncut, so the base reads as one piece)
ring("plinth", r1 - 0.12, r2 + 0.12, -(z2 + 0.19) - 0.12, -(z2 + 0.19), M["dark"])

# ---------------------------------------------------------------- field: emissive dust along analytic field lines
glow = bpy.data.materials.new("dust"); glow.use_nodes = True
gn = glow.node_tree.nodes; gn.remove(gn["Principled BSDF"])
em = gn.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.75, 0.85, 1.0, 1); em.inputs["Strength"].default_value = 22
glow.node_tree.links.new(em.outputs[0], gn["Material Output"].inputs[0])


def bfield(p, n_r=3, n_z=5):
    """Biot-Savart of the winding as a grid of circular loops, sampled at point p (relative units)."""
    Bx = By = Bz = 0.0
    for i in range(n_r):
        a_ = r1 + (r2 - r1) * (i + 0.5) / n_r
        for j in range(n_z):
            zc = z1 + (z2 - z1) * (j + 0.5) / n_z
            for k in range(48):
                t0, t1 = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
                ax, ay = a_ * math.cos(t0), a_ * math.sin(t0)
                bx, by = a_ * math.cos(t1), a_ * math.sin(t1)
                dlx, dly = bx - ax, by - ay
                mx, my = (ax + bx) / 2, (ay + by) / 2
                rx, ry, rz = p[0] - mx, p[1] - my, p[2] - zc
                r3 = (rx * rx + ry * ry + rz * rz) ** 1.5 + 1e-9
                Bx += (dly * rz) / r3; By += (-dlx * rz) / r3; Bz += (dlx * ry - dly * rx) / r3
    return Vector((Bx, By, Bz))


import random
random.seed(3)
pts = []
for k in range(14):
    t = 2 * math.pi * k / 14 + 0.1
    for r0 in (0.25, 0.55):
        p = Vector((r0 * math.cos(t), r0 * math.sin(t), 0.0))
        for direction in (1, -1):
            q = p.copy()
            for _ in range(160 if PREVIEW else 260):
                B = bfield(q)
                if B.length == 0: break
                q = q + direction * 0.02 * B.normalized()
                rho = math.hypot(q.x, q.y)
                if abs(q.z) > 2.4 or rho > 2.6: break
                if r1 - 0.17 < rho < r2 + 0.17 and abs(q.z) < z2 + 0.2: continue  # inside the cryostat: hidden
                for _ in range(2):
                    if random.random() < 0.5:
                        pts.append([q[i] + random.gauss(0, 0.006) for i in range(3)])
mesh = bpy.data.meshes.new("dustpts"); mesh.from_pydata(pts, [], []); dust = bpy.data.objects.new("dust", mesh)
sc.collection.objects.link(dust)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); spk = bpy.context.object; spk.data.materials.append(glow)
spk.parent = dust; dust.instance_type = "VERTS"; spk.scale = (0.0016,) * 3
print(f"{len(pts)} field-dust points")


# ---------------------------------------------------------------- light and camera
def area(loc, target, energy, size, col):
    L = bpy.data.objects.new("L", bpy.data.lights.new("L", "AREA")); L.data.energy, L.data.size, L.data.color = energy, size, col
    L.location = loc; sc.collection.objects.link(L)
    e = bpy.data.objects.new("t", None); e.location = target; sc.collection.objects.link(e)
    c = L.constraints.new("TRACK_TO"); c.target = e


look = Vector((0.0, 0.0, 0.0))
er = Vector((math.cos(CAM_AZ), math.sin(CAM_AZ), 0))
area(-3.2 * er + Vector((0, 0, 2.6)), look, 900, 0.6, (0.92, 0.96, 1.0))          # hard rim from behind
area(3.0 * er + Vector((1.2, 0.4, -0.8)), look, 160, 2.5, (1.0, 0.55, 0.25))     # warm key, low
area(Vector((0.0, 0.0, 3.0)), look, 45, 3.0, (0.9, 0.93, 1.0))                  # soft top fill into the cut
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = 5.6 * er + Vector((0, 0, 2.3)); cam.data.lens = 40
tgt = bpy.data.objects.new("look", None); tgt.location = look; sc.collection.objects.link(tgt)
cc = cam.constraints.new("TRACK_TO"); cc.target = tgt
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 5.6
bpy.ops.render.render(write_still=True)
