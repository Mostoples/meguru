"""
MEGURU — animasi 3D (Blender 4.x, headless)

Membuka model MEGURU.blend lalu merender 4 segmen animasi sebagai urutan PNG:
  1. turntable  — mesin berputar 360°
  2. ekstruder  — dolly menyusuri barrel & heater
  3. shredder   — rumah shredder disembunyikan, pisau berputar
  4. exploded   — komponen terurai

Jalankan:
  "C:/Program Files/Blender Foundation/Blender 4.0/blender.exe" -b -P cad/blender/meguru_video.py -- --samples 48
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default

SAMPLES = arg("--samples", 48)
RES_X = arg("--res", 1920)
FPS = arg("--fps", 24)
ONLY = arg("--only", "")

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, "export", "MEGURU.blend")
ANIM = os.path.join(HERE, "anim")
os.makedirs(ANIM, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
MM = 0.001
CENTER = Vector((0.95, 0.40, 1.05))

# ── Panggung: lantai nyata + latar gradien ───────────────────────
floor = bpy.data.objects.get("lantai")
if floor:
    floor.is_shadow_catcher = False
    m = bpy.data.materials.new("Lantai")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.80, 0.85, 0.86, 1)
    b.inputs["Roughness"].default_value = 0.45
    floor.data.materials.clear()
    floor.data.materials.append(m)

world = sc.world
wn = world.node_tree
bg = wn.nodes["Background"]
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
            print("GPU:", dtype)
            break
    except TypeError:
        pass

# ── Rig kamera ───────────────────────────────────────────────────
cam = bpy.data.objects["cam"]
target = bpy.data.objects["target"]
target.location = CENTER

rig = bpy.data.objects.new("cam_rig", None)
sc.collection.objects.link(rig)
rig.location = CENTER + Vector((0, 0, 0.12))
bpy.context.view_layer.update()
cam.parent = rig
cam.matrix_parent_inverse = rig.matrix_world.inverted()


def cam_offset(az, el, dist):
    a, e = math.radians(az), math.radians(el)
    return Vector((dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), dist * math.sin(e)))


# ── Rig poros pisau & spool (berputar) ──────────────────────────
def make_spin_rig(name, center, prefixes, coll_name="Shredder"):
    empty = bpy.data.objects.new(name, None)
    sc.collection.objects.link(empty)
    empty.location = center
    bpy.context.view_layer.update()   # perbarui matrix_world sebelum dipakai
    for o in bpy.data.collections[coll_name].objects:
        if any(o.name.startswith(p) for p in prefixes):
            mw = o.matrix_world.copy()
            o.parent = empty
            o.matrix_parent_inverse = empty.matrix_world.inverted()
            o.matrix_world = mw
    return empty


shaft_rigs = [
    make_spin_rig("rig_shaft0", Vector((0.610, 0.40, 1.170)), ("shaft_0", "blade_0", "tooth_0", "spacer_0")),
    make_spin_rig("rig_shaft1", Vector((0.770, 0.40, 1.170)), ("shaft_1", "blade_1", "tooth_1", "spacer_1")),
]
spool_rig = make_spin_rig("rig_spool", Vector((1.760, 0.40, 1.170)),
                          ("spool_filamen", "spool_flange", "spool_core"), "NozzleSpool")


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


def clear_anim(*objs):
    for o in objs:
        o.animation_data_clear()


def render_segment(name, f_start, f_end):
    if ONLY and ONLY != name:
        return
    sc.frame_start, sc.frame_end = f_start, f_end
    sc.render.filepath = os.path.join(ANIM, name, "f_")
    print(f"=== segmen {name}: {f_end - f_start + 1} frame ===")
    bpy.ops.render.render(animation=True)


def ease(obj, prop, f0, v0, f1, v1):
    setattr(obj, prop, v0)
    obj.keyframe_insert(prop, frame=f0)
    setattr(obj, prop, v1)
    obj.keyframe_insert(prop, frame=f1)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "EASE_IN_OUT"


# ── SEGMEN 1: turntable 360° (8 dtk) ────────────────────────────
N1 = FPS * 8
cam.location = cam_offset(0, 14, 6.7)
cam.data.lens = 50
rig.rotation_mode = "XYZ"
for f, ang in ((1, 0.0), (N1, 2 * math.pi)):
    rig.rotation_euler = (0, 0, ang)
    rig.keyframe_insert("rotation_euler", frame=f)
for fc in rig.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
spin(shaft_rigs[0], 6, 1, N1)
spin(shaft_rigs[1], 6, 1, N1, sign=-1)
spin(spool_rig, 1.2, 1, N1)
render_segment("01_turntable", 1, N1)

# ── SEGMEN 2: dolly ekstruder (5 dtk) ───────────────────────────
clear_anim(rig, *shaft_rigs, spool_rig, cam, target)
N2 = FPS * 5
rig.rotation_euler = (0, 0, math.radians(-18))
cam.data.lens = 58
ease(cam, "location", 1, Vector((-0.95, -1.75, 0.55)), N2, Vector((1.00, -1.55, 0.40)))
target.location = Vector((0.95, 0.40, 1.12))
target.keyframe_insert("location", frame=1)
target.location = Vector((1.60, 0.40, 1.10))
target.keyframe_insert("location", frame=N2)
spin(spool_rig, 0.8, 1, N2)
render_segment("02_ekstruder", 1, N2)

# ── SEGMEN 3: potongan shredder, pisau berputar (5 dtk) ─────────
clear_anim(rig, *shaft_rigs, spool_rig, cam, target)
N3 = FPS * 5
for n in ("shredder_body", "shredder_plate", "saringan", "chute_out", "shredder_throat", "chute_in", "shredder_label"):
    o = bpy.data.objects.get(n)
    if o:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
target.location = Vector((0.69, 0.40, 1.17))
cam.data.lens = 55
cam.location = cam_offset(36, 22, 2.15)
rig.rotation_euler = (0, 0, 0)
ease(rig, "rotation_euler", 1, (0, 0, math.radians(-14)), N3, (0, 0, math.radians(16)))
spin(shaft_rigs[0], 3.5, 1, N3)
spin(shaft_rigs[1], 3.5, 1, N3, sign=-1)
render_segment("03_shredder", 1, N3)

# ── SEGMEN 4: exploded view (6 dtk) ─────────────────────────────
clear_anim(rig, *shaft_rigs, spool_rig, cam, target)
for n in ("shredder_body", "shredder_plate", "saringan", "chute_out", "shredder_throat", "chute_in", "shredder_label"):
    o = bpy.data.objects.get(n)
    if o:
        o.animation_data_clear()
        o.hide_render = False
N4 = FPS * 6
target.location = CENTER + Vector((0, 0, 0.12))
cam.data.lens = 50
cam.location = cam_offset(30, 15, 6.6)
ease(rig, "rotation_euler", 1, (0, 0, math.radians(-12)), N4, (0, 0, math.radians(12)))
OFFSETS = {
    "PanelSurya": (0, 0.08, 0.72), "Hopper": (-0.22, 0, 0.72), "PreCleaning": (-0.75, 0, 0.22),
    "Shredder": (0, 0, 0.50), "Ekstruder": (0.12, -0.45, 0.24), "NozzleSpool": (0.75, 0, 0.14),
    "Timbangan": (0.45, 0.55, 0.08), "PanelKontrol": (0, -0.85, 0.08),
    "Kelistrikan": (-0.60, -0.45, -0.28), "Air": (0.38, -0.60, -0.28),
}
hold = int(FPS * 1.2)
for cname, off in OFFSETS.items():
    for o in bpy.data.collections[cname].objects:
        if o.parent:
            continue
        base = o.location.copy()
        o.location = base
        o.keyframe_insert("location", frame=hold)
        o.location = base + Vector(off)
        o.keyframe_insert("location", frame=N4)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "EASE_IN_OUT"
render_segment("04_exploded", 1, N4)

print("ANIMASI SELESAI")
