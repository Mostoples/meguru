"""Render uji karakter 6 detik -> out/karakter_test/ (f_####.png + karakter_test.mp4).
  blender -b --factory-startup -P karakter_test.py -- [--res 640] [--step 1]
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aktor  # noqa: E402
import karakter  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RES = int(argv[argv.index("--res") + 1]) if "--res" in argv else 640
STEP = int(argv[argv.index("--step") + 1]) if "--step" in argv else 1
OUT = os.path.join(HERE, "out", "karakter_test")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = RES, RES * 9 // 16
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, 144
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("w")
w.color = (0.75, 0.8, 0.88)
sc.world = w
bpy.ops.mesh.primitive_plane_add(size=20)
lt = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
lt.data.energy = 3.5
lt.rotation_euler = (math.radians(50), 0, math.radians(30))
sc.collection.objects.link(lt)
# tombol uji
bpy.ops.mesh.primitive_cube_add(size=0.12, location=(0.0, 0.0, 1.05))
box = bpy.context.object
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = (0.2, -5.2, 1.4)
cam.rotation_euler = (math.radians(86), 0, 0)
cam.data.lens = 30

t = karakter.load_characters(sc)
a, b = t["siswa"], t["siswi"]
a.place(1, (-2.6, 0.35), 0)
a.walk(1, 60, (-0.45, 0.35))
a.turn(60, 72, 0)
a.press(84, "R", (0.0, 0.0, 1.05))
a.look_at(70, 100, (0.0, 0.0, 1.05))
a.idle(96, 144)
b.place(1, (1.6, -0.4), 180)
b.wave(10, 50, "R")
b.walk(56, 104, (0.40, 0.35))
b.look_at(1, 144, (-0.5, 0.35, 1.55))
a.high_five(128, b, hand="R", other_hand="L")
b.talk(108, 126)
aktor.bake(a, b)

for f in range(1, 145, STEP):
    dst = os.path.join(OUT, f"f_{f:04d}.png")
    sc.frame_set(f)
    sc.render.filepath = dst
    bpy.ops.render.render(write_still=True)
    print(f"frame {f} ok", flush=True)
