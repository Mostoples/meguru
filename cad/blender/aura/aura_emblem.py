"""
MEGURU — emblem 3D: bingkai heksagon kaca, tiga panah daur ulang bercahaya, inti berpendar.

  blender -b -P cad/blender/aura/aura_emblem.py -- --mode still|loop|test [--frames 96]

Keluaran: cad/blender/aura/out/emblem/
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

MODE = arg("--mode", "still")
FRAMES = arg("--frames", 96)
SAMPLES = arg("--samples", 128)
OUT = os.path.join(HERE, "out", "emblem")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
L.world(sc, color=(0.02, 0.05, 0.07), strength=0.5)

kaca = L.glass_mat("em_kaca", tint=L.AQUA, rough=0.08, ior=1.45, coat=0.8)
kaca_beku = L.glass_mat("em_beku", tint=L.AQUA, rough=0.3, ior=1.4, coat=0.5)
nyala = L.emission_mat("em_nyala", (0.30, 0.86, 0.92), 3.2)
indigo = L.emission_mat("em_indigo", L.INDIGO, 3.0)
inti_m = L.emission_mat("em_inti", (0.55, 0.95, 1.0), 7.0)


def poly_curve(name, pts, r, mat, cyclic=True, res=8):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = r
    cd.bevel_resolution = res
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(o)
    cd.materials.append(mat)
    return o


def hexagon(R, rounding=0.16, steps=6):
    """Heksagon bersudut membulat di bidang XZ (menghadap kamera -Y)."""
    pts = []
    for k in range(6):
        a = math.radians(90 + 60 * k)
        cx, cz = (R - rounding) * math.cos(a), (R - rounding) * math.sin(a)
        for j in range(steps + 1):
            b = a - math.radians(30) + math.radians(60) * j / steps
            pts.append((cx + rounding * math.cos(b), 0, cz + rounding * math.sin(b)))
    return pts


rig = bpy.data.objects.new("emblem", None)
sc.collection.objects.link(rig)

# bingkai heksagon: pipa kaca tebal + garis cahaya tipis di dalamnya + garis indigo di luar
luar = poly_curve("hex_kaca", hexagon(1.0), 0.11, kaca)
dalam = poly_curve("hex_nyala", hexagon(1.0), 0.028, nyala)
aura = poly_curve("hex_indigo", hexagon(1.22, 0.2), 0.008, indigo)
aura.location.y = 0.12

# tiga panah daur ulang yang saling mengejar
panah = bpy.data.objects.new("panah", None)
sc.collection.objects.link(panah)
for k in range(3):
    a0 = math.radians(95 + 120 * k)
    a1 = a0 + math.radians(86)
    pts = [(0.56 * math.cos(a0 + (a1 - a0) * i / 40), -0.02, 0.56 * math.sin(a0 + (a1 - a0) * i / 40)) for i in range(41)]
    t = poly_curve(f"panah{k}", pts, 0.062, kaca_beku, cyclic=False)
    t.parent = panah
    g = poly_curve(f"panah_nyala{k}", pts, 0.022, nyala, cyclic=False)
    g.parent = panah
    tang = a1 + math.pi / 2
    tip = (0.56 * math.cos(a1) + 0.09 * math.cos(tang), -0.02, 0.56 * math.sin(a1) + 0.09 * math.sin(tang))
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.15, radius2=0.0, depth=0.24, location=tip,
                                    rotation=(0, math.pi / 2 - tang, 0))
    c = bpy.context.object
    c.name = f"ujung{k}"
    c.data.materials.append(nyala)
    for p in c.data.polygons:
        p.use_smooth = True
    c.parent = panah

# inti: bola kaca berisi cahaya
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.2)
k_o = bpy.context.object; k_o.name = "inti_kaca"; k_o.data.materials.append(kaca)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.09)
i_o = bpy.context.object; i_o.name = "inti_nyala"; i_o.data.materials.append(inti_m)
for o in (k_o, i_o):
    for p in o.data.polygons:
        p.use_smooth = True

for o in (luar, dalam, aura, panah, k_o, i_o):
    o.parent = rig

cam = L.new_camera()
L.camera_on(cam, (0, 0, 0), 0, 4, 6.2, 60)
L.area("key", (-3.2, -4.0, 3.6), (0, 0, 0), 700, 3.0, (0.95, 0.98, 1.0))
L.area("rim_aqua", (3.6, 2.6, 1.8), (0, 0, 0), 1300, 2.0, L.AQUA)
L.area("rim_indigo", (-3.8, 2.4, -0.6), (0, 0, 0), 1000, 2.0, L.INDIGO)
L.area("bawah", (0, -2.0, -3.4), (0, 0, 0), 180, 3.0, L.AQUA)


def setup(res):
    L.setup(sc, res, res, samples=SAMPLES, transparent=True, glass=True)
    L.bloom(sc, threshold=1.2, size=7, mix=-0.5, dispersion=0.0)


if MODE in ("still", "test"):
    if MODE == "test":
        SAMPLES = 32
    rig.rotation_euler = (math.radians(6), 0, math.radians(-22))
    setup(640 if MODE == "test" else 1400)
    L.render_still(sc, os.path.join(OUT, "emblem_test.png" if MODE == "test" else "emblem.png"))

elif MODE == "loop":
    # emblem berayun ±28° (bukan 360° agar tak terlihat pipih dari samping), panah berputar penuh
    rig.rotation_mode = "XYZ"
    for f in range(1, FRAMES + 2, 6):
        t = (f - 1) / FRAMES
        rig.rotation_euler = (math.radians(6), 0, math.radians(28) * math.sin(2 * math.pi * t))
        rig.keyframe_insert("rotation_euler", frame=f)
    panah.rotation_mode = "XYZ"
    for f, ang in ((1, 0.0), (FRAMES + 1, -2 * math.pi / 3)):      # sepertiga putaran = pola identik → loop mulus
        panah.rotation_euler = (0, ang, 0)
        panah.keyframe_insert("rotation_euler", frame=f)
    for fc in panah.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    setup(arg("--res", 720))
    sc.frame_start, sc.frame_end = 1, FRAMES
    sc.render.fps = 24
    d = os.path.join(OUT, "loop")
    os.makedirs(d, exist_ok=True)
    sc.render.filepath = os.path.join(d, "f_")
    bpy.ops.render.render(animation=True)

print("SELESAI emblem", MODE)
