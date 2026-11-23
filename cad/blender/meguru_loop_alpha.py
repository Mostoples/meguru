"""
MEGURU — loop turntable berlatar transparan untuk hero web.

Merender 96 frame putaran penuh dengan film transparan (alpha) + shadow catcher,
sehingga mesin dapat ditempel langsung di atas latar gelap situs.

Jalankan:
  blender -b -P cad/blender/meguru_loop_alpha.py -- --variant a --samples 26 --res 1100
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default

V = arg("--variant", "a").lower()
SAMPLES = arg("--samples", 26)
RES = arg("--res", 1100)
FRAMES = arg("--frames", 96)

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = {
    "a": ("MEGURU.blend", (0.95, 0.40, 1.08), 5.7, 11, 1.34),
    "b": ("MEGURU_varian_b_vertikal.blend", (0.0, 0.0, 1.25), 5.6, 9, 0.80),
    "c": ("MEGURU_varian_c_boks.blend", (-0.05, 0.0, 0.92), 4.7, 11, 1.18),
}
blend, center, dist, el, aspect = CFG[V]
OUT = os.path.join(HERE, "anim", "loop_alpha", V)
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "export", blend))
sc = bpy.context.scene

floor = bpy.data.objects.get("lantai")
if floor:
    floor.is_shadow_catcher = True

sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.cycles.sample_clamp_direct = 8.0
sc.cycles.sample_clamp_indirect = 3.0
sc.render.film_transparent = True
sc.render.resolution_x = RES
sc.render.resolution_y = int(RES / aspect)
sc.render.fps = 24
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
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

cam = bpy.data.objects["cam"]
target = bpy.data.objects["target"]
target.location = Vector(center)

rig = bpy.data.objects.new("loop_rig", None)
sc.collection.objects.link(rig)
rig.location = Vector(center)
bpy.context.view_layer.update()
cam.parent = rig
cam.matrix_parent_inverse = rig.matrix_world.inverted()
cam.data.lens = 52
e = math.radians(el)
cam.location = Vector((0, -dist * math.cos(e), dist * math.sin(e)))

rig.rotation_mode = "XYZ"
for f, ang in ((1, 0.0), (FRAMES + 1, 2 * math.pi)):     # frame N+1 = frame 1 → loop mulus
    rig.rotation_euler = (0, 0, ang)
    rig.keyframe_insert("rotation_euler", frame=f)
for fc in rig.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"

sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.filepath = os.path.join(OUT, "f_")
print(f"=== loop alpha varian {V.upper()}: {FRAMES} frame @ {RES}px ===")
bpy.ops.render.render(animation=True)
print("SELESAI", V)
