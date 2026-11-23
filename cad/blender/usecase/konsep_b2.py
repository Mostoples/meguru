"""
Render konsep MEGURU B2 (studio putih). Satu still per tema + satu potongan "ghost".

  blender -b --factory-startup -P cad/blender/usecase/konsep_b2.py -- [--res 1600] [--samples 64] [--only A1]
          [--w 3840 --h 2160] [--dist 1.67] [--tz 0.1] [--exp -0.7] [--sfx _4K] [--transparan]
          (ukuran bebas; --dist mengali jarak kamera, --tz menaikkan titik bidik, --exp eksposur,
           --transparan: PNG latar transparan bersih, tanpa bayangan lantai)
Keluaran: cad/blender/usecase/out/konsep/
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
sys.path.append(os.path.dirname(HERE))
import mglib as L  # noqa: E402
import meguru_b2 as B  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d):
    return type(d)(argv[argv.index(n) + 1]) if n in argv else d

RES = arg("--res", 1600)
SAMPLES = arg("--samples", 64)
ONLY = arg("--only", "")
W = arg("--w", RES)
H = arg("--h", int(RES * 1.25))
DIST = arg("--dist", 1.0)
SFX = arg("--sfx", "")
TZ = arg("--tz", 0.0)
EXP = arg("--exp", -0.35)
TRANSPARAN = "--transparan" in argv
OUT = os.path.join(HERE, "out", "konsep")
os.makedirs(OUT, exist_ok=True)

BG = (0.82, 0.86, 0.92)   # #E9EFF7 kira-kira dalam linear


def studio(sc):
    w = bpy.data.worlds.new("dunia")
    sc.world = w
    w.use_nodes = True
    bgn = w.node_tree.nodes["Background"]
    bgn.inputs[0].default_value = (*BG, 1)
    bgn.inputs[1].default_value = 0.30
    # cyclorama: profil lantai -> lengkung -> dinding, diekstrusi sepanjang X
    import bmesh
    prof = [(y, 0.0) for y in (-12, -6, -2, 0, 1.5)]
    R = 2.2
    for k in range(1, 13):
        a_ = k / 12 * math.pi / 2
        prof.append((1.5 + math.sin(a_) * R, R - math.cos(a_) * R))
    prof.append((1.5 + R, 9.0))
    me = bpy.data.meshes.new("cyc")
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y + 1.6, z)) for (y, z) in prof] for x in (-14, 14)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me)
    bm.free()
    f = bpy.data.objects.new("cyc", me)
    sc.collection.objects.link(f)
    for pl in me.polygons:
        pl.use_smooth = True
    m = L.mat("Lantai studio", (0.80, 0.84, 0.90), 0.0, 0.5)
    f.data.materials.append(m)
    f.visible_camera = not TRANSPARAN   # tetap memantulkan cahaya ke mesin, tapi tak terlihat kamera

    def area(name, loc, size, energy, color=(1, 1, 1)):
        d = bpy.data.lights.new(name, "AREA")
        d.shape = "DISK"
        d.size = size
        d.energy = energy
        d.color = color
        o = bpy.data.objects.new(name, d)
        sc.collection.objects.link(o)
        o.location = loc
        dirv = Vector((0, 0, 1.15)) - Vector(loc)
        o.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
        return o
    area("kunci", (-3.2, -3.6, 4.2), 3.5, 420)
    area("isi", (3.8, -2.6, 2.0), 4.0, 140)
    area("atas", (0, 0.5, 5.5), 3.0, 160)
    area("rim_biru", (2.2, 2.6, 2.6), 1.6, 260, (0.45, 0.65, 1.0))
    area("rim_kiri", (-2.6, 2.2, 1.8), 1.6, 160, (0.75, 0.85, 1.0))


def setup(sc):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dt
            prefs.get_devices()
            if [d for d in prefs.devices if d.type == dt]:
                for d in prefs.devices:
                    d.use = d.type == dt
                sc.cycles.device = "GPU"
                break
        except TypeError:
            pass
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W
    sc.render.resolution_y = H
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = EXP
    sc.render.image_settings.file_format = "PNG"
    if TRANSPARAN:
        sc.render.film_transparent = True
        sc.render.image_settings.color_mode = "RGBA"


def camera(sc, az, el, dist, target=(0, 0, 1.15), lens=58):
    cam = bpy.data.objects.get("kamera") or bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    a, e = math.radians(az), math.radians(el)
    t = Vector(target) + Vector((0, 0, TZ))
    cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist * DIST
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    return cam


def ghost(objs, alpha=0.12):
    for o in objs:
        for s in o.material_slots:
            m = s.material.copy()
            m.name = s.material.name + "_ghost"
            b = m.node_tree.nodes.get("Principled BSDF")
            if b:
                b.inputs["Alpha"].default_value = alpha
            s.material = m


def render(sc, name):
    sc.render.filepath = os.path.join(OUT, name + SFX + ".png")
    bpy.ops.render.render(write_still=True)
    print("  ->", sc.render.filepath)


for theme in ("A1", "A2", "A3"):
    if ONLY and theme != ONLY:
        continue
    sc = L.reset()
    setup(sc)
    studio(sc)
    R = B.build(theme)
    R["pivots"]["tutup"].rotation_euler = (math.radians(-12), 0, 0) if theme == "A2" else (0, 0, 0)
    camera(sc, 32, 9, 5.4)
    render(sc, f"konsep_{theme}")
    if theme == "A1":
        camera(sc, -38, 14, 4.6, target=(0, 0, 1.2), lens=55)
        R["pivots"]["tutup"].rotation_euler = (math.radians(-70), 0, 0)
        R["pivots"]["pintu"].rotation_euler = (0, 0, math.radians(-100))
        render(sc, "konsep_A1_terbuka")
        R["pivots"]["tutup"].rotation_euler = (0, 0, 0)
        R["pivots"]["pintu"].rotation_euler = (0, 0, 0)
        ghost([o for o in bpy.data.objects if o.users_collection and o.users_collection[0].name in ("Kasing", "Pintu", "Tutup", "Panel")])
        camera(sc, 24, 6, 5.0)
        render(sc, "konsep_A1_ghost")
