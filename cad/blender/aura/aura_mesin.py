"""
MEGURU — render mesin di "aura stage" (lantai berkilap, cincin cahaya, halo, bloom).

  blender -b -P cad/blender/aura/aura_mesin.py -- --variant a --mode still
  blender -b -P cad/blender/aura/aura_mesin.py -- --variant a --mode loop --frames 120
  blender -b -P cad/blender/aura/aura_mesin.py -- --variant a --mode test

Keluaran: cad/blender/aura/out/mesin/
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aura_lib as L  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default

V = arg("--variant", "a").lower()
MODE = arg("--mode", "still")
SAMPLES = arg("--samples", 96)
FRAMES = arg("--frames", 120)
VIEW = arg("--view", "agx")

EXPORT = os.path.join(os.path.dirname(HERE), "export")
OUT = os.path.join(HERE, "out", "mesin")

# blend, pusat (x, y, z-fokus), radius panggung, jarak kamera hero, jarak kartu
CFG = {
    "a": ("MEGURU.blend", (0.95, 0.40, 1.00), 1.30, 8.8, 7.6),
    "b": ("MEGURU_varian_b_vertikal.blend", (0.0, 0.10, 1.18), 1.05, 8.6, 7.4),
    "c": ("MEGURU_varian_c_boks.blend", (-0.07, -0.03, 0.98), 1.05, 7.6, 6.6),
}
blend, CENTER, RADIUS, DIST_HERO, DIST_CARD = CFG[V]

bpy.ops.wm.open_mainfile(filepath=os.path.join(EXPORT, blend))
sc = bpy.context.scene
L.clear_studio()
L.world(sc, strength=1.0)
L.glow_accents(1.0)
L.stage(CENTER, radius=RADIUS)
L.lights(CENTER, span=1.0, key=420, rim=1100, top=140)

cam = L.new_camera()
hero_az, hero_el = (34, 9) if V == "a" else (30, 8)


def still(name, rx, ry, az, el, dist, lens):
    for o in [o for o in bpy.data.objects if o.name.startswith("aura_halo")]:
        bpy.data.objects.remove(o, do_unlink=True)
    L.camera_on(cam, CENTER, az, el, dist, lens)
    L.halo(cam.location, CENTER, dist_behind=RADIUS * 3.0, size=RADIUS * 7.5, strength=0.9)
    if VIEW == "std":
        L.setup(sc, rx, ry, samples=SAMPLES, look="None")
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.exposure = -0.35
    else:
        L.setup(sc, rx, ry, samples=SAMPLES)
    L.bloom(sc, threshold=0.85, size=8, mix=-0.4)
    L.render_still(sc, os.path.join(OUT, f"{V}_{name}.png"))


if MODE == "test":
    SAMPLES = 24
    still("test_" + VIEW, 960, 540, hero_az, hero_el, DIST_HERO, 50)

elif MODE == "still":
    still("hero", 2400, 1350, hero_az, hero_el, DIST_HERO, 50)
    still("kartu", 1200, 1500, hero_az - 6, hero_el + 3, DIST_CARD, 45)
    still("kiri", 2000, 1250, -38, 12, DIST_HERO, 50)

elif MODE == "loop":
    # putar mesin (bukan kamera): lampu, halo, dan lantai tetap → komposisi stabil
    L.camera_on(cam, CENTER, hero_az, hero_el, DIST_HERO, 50)
    L.halo(cam.location, CENTER, dist_behind=RADIUS * 3.0, size=RADIUS * 7.5, strength=0.9)
    rig = bpy.data.objects.new("aura_putar", None)
    sc.collection.objects.link(rig)
    rig.location = (CENTER[0], CENTER[1], 0)
    bpy.context.view_layer.update()
    skip = {"cam", "target", "aura_cam", "aura_putar"}
    for o in list(bpy.data.objects):
        if o.parent is None and o.name not in skip and not o.name.startswith("aura_") and o.type != "LIGHT":
            mw = o.matrix_world.copy()
            o.parent = rig
            o.matrix_parent_inverse = rig.matrix_world.inverted()
            o.matrix_world = mw
    rig.rotation_mode = "XYZ"
    for f, ang in ((1, 0.0), (FRAMES + 1, 2 * math.pi)):
        rig.rotation_euler = (0, 0, ang)
        rig.keyframe_insert("rotation_euler", frame=f)
    for fc in rig.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    L.setup(sc, arg("--res", 1600), int(arg("--res", 1600) * 9 / 16), samples=SAMPLES)
    L.bloom(sc, threshold=0.85, size=8, mix=-0.4)
    sc.frame_start, sc.frame_end = 1, FRAMES
    sc.render.fps = 24
    d = os.path.join(OUT, f"{V}_loop")
    os.makedirs(d, exist_ok=True)
    sc.render.filepath = os.path.join(d, "f_")
    print(f"=== loop aura {V.upper()}: {FRAMES} frame ===")
    bpy.ops.render.render(animation=True)

print("SELESAI", V, MODE)
