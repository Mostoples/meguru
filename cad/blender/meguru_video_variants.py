"""
MEGURU — animasi 3D untuk varian B (vertikal) & C (boks).

Segmen per varian:
  1. turntable — mesin berputar 360° (pisau shredder ikut berputar)
  2. modul     — kamera menyusuri modul (B: naik menara, C: potongan pintu dilepas)
  3. exploded  — komponen terurai

Jalankan:
  blender -b -P cad/blender/meguru_video_variants.py -- --variant vertikal --samples 40 --res 1920
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default

VARIANT = arg("--variant", "vertikal")
SAMPLES = arg("--samples", 40)
RES_X = arg("--res", 1920)
FPS = arg("--fps", 24)
ONLY = arg("--only", "")

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = "varian_b_vertikal" if VARIANT.startswith("v") else "varian_c_boks"
BLEND = os.path.join(HERE, "export", f"MEGURU_{TAG}.blend")
ANIM = os.path.join(HERE, "anim", TAG)
os.makedirs(ANIM, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene

# ── Panggung untuk video: lantai nyata, bukan shadow catcher ─────
floor = bpy.data.objects.get("lantai")
if floor:
    floor.is_shadow_catcher = False
    m = bpy.data.materials.new("LantaiVideo")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.80, 0.85, 0.86, 1)
    b.inputs["Roughness"].default_value = 0.45
    floor.data.materials.clear()
    floor.data.materials.append(m)

bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.62, 0.72, 0.76, 1)
bg.inputs[1].default_value = 0.5

sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.cycles.sample_clamp_direct = 8.0
sc.cycles.sample_clamp_indirect = 3.0
sc.render.resolution_x = RES_X
sc.render.resolution_y = int(RES_X * 9 / 16)
sc.render.fps = FPS
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = -0.5

prefs = bpy.context.preferences.addons["cycles"].preferences
for dtype in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = dtype
        prefs.get_devices()
        if [d for d in prefs.devices if d.type == dtype]:
            for d in prefs.devices:
                d.use = d.type in (dtype, "CPU")
            sc.cycles.device = "GPU"
            break
    except TypeError:
        pass

# ── Konfigurasi per varian ───────────────────────────────────────
if VARIANT.startswith("v"):
    CENTER = Vector((0, 0, 1.25))
    DIST = 6.1
    SHAFTS = [((-0.085, 0.0, 1.770), "Shredder"), ((0.085, 0.0, 1.770), "Shredder")]
    SHAFT_PREFIX = [("poros_0", "pisau_0", "gigi_0", "spacer_0"), ("poros_1", "pisau_1", "gigi_1", "spacer_1")]
    SPOOL = ((0.0, 0.0, 0.0), None)
    HIDE_CUTAWAY = []
    MODUL = [(1, (0.0, 0.0, 0.62), 2.4, 12), (96, (0.0, 0.0, 2.05), 2.4, 10)]   # naik menara
    EXPLODE = {"Hopper": (0, 0, 0.75), "Shredder": (0, 0, 0.45), "Penampung": (0, 0, 0.26),
               "Ekstruder": (0.35, 0, 0.10), "Pencetak": (0, -0.55, -0.05), "Utilitas": (-0.55, 0.35, -0.10),
               "PanelSurya": (0, 0.25, 0.85), "PanelKontrol": (0, -0.70, 0.05), "Spooler": (-0.60, 0, 0.05),
               "Kaki": (0, 0, -0.18)}
    EXPL_DIST = 7.6
else:
    CENTER = Vector((-0.05, 0, 0.90))
    DIST = 5.0
    SHAFTS = [((-0.370, 0.0, 1.280), "Internal"), ((-0.250, 0.0, 1.280), "Internal")]
    SHAFT_PREFIX = [("poros_0", "pisau_0", "spacer_0"), ("poros_1", "pisau_1", "spacer_1")]
    SPOOL = ((0.0, 0.0, 0.0), None)
    HIDE_CUTAWAY = ["pintu_kiri", "pintu_kanan", "gagang_-70", "gagang_70", "strip_teal",
                    "brand_pintu", "tag_pintu", "kaca_pintu", "bingkai_kaca"]
    MODUL = [(1, (-0.35, 0.0, 1.15), 2.6, 10), (96, (0.25, 0.0, 0.80), 2.2, 8)]   # pan potongan
    EXPLODE = {"Pintu": (0, -0.85, 0), "Hopper": (0, 0, 0.55), "PanelSurya": (0, 0.20, 0.70),
               "Internal": (0, 0, 0.30), "Utilitas": (-0.30, 0, -0.45), "PanelKontrol": (0.35, -1.05, 0.10),
               "Spooler": (-0.75, 0, 0.05), "Kabinet": (0, 0.25, -0.05)}
    EXPL_DIST = 6.2

cam = bpy.data.objects["cam"]
target = bpy.data.objects["target"]
rig = bpy.data.objects.new("cam_rig", None)
sc.collection.objects.link(rig)
rig.location = CENTER
bpy.context.view_layer.update()
cam.parent = rig
cam.matrix_parent_inverse = rig.matrix_world.inverted()


def cam_offset(az, el, dist):
    a, e = math.radians(az), math.radians(el)
    return Vector((dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), dist * math.sin(e)))


def make_spin_rig(name, center, prefixes, coll_name):
    empty = bpy.data.objects.new(name, None)
    sc.collection.objects.link(empty)
    empty.location = Vector(center)
    bpy.context.view_layer.update()
    for o in bpy.data.collections[coll_name].objects:
        if any(o.name.startswith(p) for p in prefixes):
            mw = o.matrix_world.copy()
            o.parent = empty
            o.matrix_parent_inverse = empty.matrix_world.inverted()
            o.matrix_world = mw
    return empty


shaft_rigs = [make_spin_rig(f"rig_shaft{i}", c, SHAFT_PREFIX[i], coll)
              for i, (c, coll) in enumerate(SHAFTS)]


def spin(obj, turns, f0, f1, axis=1, sign=1):
    obj.rotation_mode = "XYZ"
    for f, val in ((f0, 0.0), (f1, sign * turns * 2 * math.pi)):
        r = [0, 0, 0]
        r[axis] = val
        obj.rotation_euler = r
        obj.keyframe_insert("rotation_euler", frame=f)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def ease(obj, prop, frames_vals):
    for f, v in frames_vals:
        setattr(obj, prop, v)
        obj.keyframe_insert(prop, frame=f)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "EASE_IN_OUT"


def clear_anim(*objs):
    for o in objs:
        o.animation_data_clear()


def render_segment(name, n):
    if ONLY and ONLY != name:
        return
    sc.frame_start, sc.frame_end = 1, n
    sc.render.filepath = os.path.join(ANIM, name, "f_")
    print(f"=== {TAG} / {name}: {n} frame ===")
    bpy.ops.render.render(animation=True)


# ── SEGMEN 1: turntable (6 dtk) ─────────────────────────────────
N1 = FPS * 6
cam.location = cam_offset(0, 12, DIST)
cam.data.lens = 50
rig.rotation_mode = "XYZ"
for f, ang in ((1, 0.0), (N1, 2 * math.pi)):
    rig.rotation_euler = (0, 0, ang)
    rig.keyframe_insert("rotation_euler", frame=f)
for fc in rig.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
spin(shaft_rigs[0], 5, 1, N1)
spin(shaft_rigs[1], 5, 1, N1, sign=-1)
render_segment("01_turntable", N1)

# ── SEGMEN 2: modul / potongan (4 dtk) ──────────────────────────
clear_anim(rig, *shaft_rigs, cam, target)
N2 = FPS * 4
hidden = [bpy.data.objects[n] for n in HIDE_CUTAWAY if n in bpy.data.objects]
for o in hidden:
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=1)
cam.data.lens = 55
(f0, foc0, d0, e0), (f1, foc1, d1, e1) = MODUL
ease(cam, "location", [(1, cam_offset(24, e0, d0)), (N2, cam_offset(-6, e1, d1))])
target.location = Vector(foc0)
target.keyframe_insert("location", frame=1)
target.location = Vector(foc1)
target.keyframe_insert("location", frame=N2)
ease(rig, "rotation_euler", [(1, (0, 0, math.radians(-10))), (N2, (0, 0, math.radians(10)))])
spin(shaft_rigs[0], 2.5, 1, N2)
spin(shaft_rigs[1], 2.5, 1, N2, sign=-1)
render_segment("02_modul", N2)

# ── SEGMEN 3: exploded (5 dtk) ──────────────────────────────────
clear_anim(rig, *shaft_rigs, cam, target)
for o in hidden:
    o.animation_data_clear()
    o.hide_render = False
N3 = FPS * 5
cam.data.lens = 50
cam.location = cam_offset(30, 13, EXPL_DIST)
target.location = CENTER + Vector((0, 0, 0.15))
ease(rig, "rotation_euler", [(1, (0, 0, math.radians(-12))), (N3, (0, 0, math.radians(12)))])
hold = int(FPS * 1.0)
for cname, off in EXPLODE.items():
    if cname not in bpy.data.collections:
        continue
    for o in bpy.data.collections[cname].objects:
        if o.parent:
            continue
        base = o.location.copy()
        o.location = base
        o.keyframe_insert("location", frame=hold)
        o.location = base + Vector(off)
        o.keyframe_insert("location", frame=N3)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "EASE_IN_OUT"
render_segment("03_exploded", N3)

print("ANIMASI SELESAI", TAG)
