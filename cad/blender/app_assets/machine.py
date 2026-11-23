"""
MEGURU app2 — citra mesin FINAL "MEGURU B2" (menara vertikal, kasing putih tertutup).

Mengimpor model dari cad/blender/usecase/meguru_b2.py (TIDAK diubah) lalu merender:
  still : build/machine/b2_hero.png (3/4, transparan), b2_front.png, b2_open.png, b2_ghost.png
  spin  : build/machine/spin/f_0000.png … (turntable 96 frame, transparan, loop mulus)
  glb   : public/assets/3d/varian-b2.glb (Draco) untuk penampil 3D

  blender -b --factory-startup -P cad/blender/app_assets/machine.py -- still [--samples 96]
  blender -b --factory-startup -P cad/blender/app_assets/machine.py -- spin  [--frames 96] [--res 720]
  blender -b --factory-startup -P cad/blender/app_assets/machine.py -- glb
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "usecase"))
sys.path.insert(0, os.path.join(HERE, ".."))
import lib as A  # noqa: E402
import mglib  # noqa: E402
import meguru_b2 as B2  # noqa: E402

OUT = os.path.join(A.BUILD, "machine")
FOCUS = Vector((0, 0, 1.12))


def scene(theme="A1"):
    sc = mglib.reset()
    A.setup((900, 1200), A.arg("--samples", 96), transparent=True, world_strength=0.75, lights=False)
    R = B2.build(theme)
    # cahaya studio lembut + rim biru (skala mesin ±2,4 m)
    A.light("kunci", (-3.2, -3.8, 4.4), 520, 3.6, "#FFFFFF", FOCUS)
    A.light("isi", (3.8, -2.8, 2.2), 180, 4.0, "#FFFFFF", FOCUS)
    A.light("atas", (0, 0.4, 5.8), 200, 3.0, "#FFFFFF", FOCUS)
    A.light("rim_biru", (2.4, 2.8, 2.6), 300, 1.8, "#7FB0FF", FOCUS)
    A.light("rim_kiri", (-2.8, 2.4, 1.9), 180, 1.8, "#CFE0FF", FOCUS)
    # tanpa penangkap bayangan: bayangan lantai dibuat di CSS (elips biru lembut) agar tepi tidak terpotong
    return sc, R


def camera(sc, az, el, dist, target=FOCUS, lens=58):
    cam = bpy.data.objects.get("kamera_b2")
    if not cam:
        cam = bpy.data.objects.new("kamera_b2", bpy.data.cameras.new("kamera_b2"))
        sc.collection.objects.link(cam)
    a, e = math.radians(az), math.radians(el)
    t = Vector(target)
    cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    return cam


def ghost(objs, alpha=0.14):
    for o in objs:
        for s in o.material_slots:
            if not s.material:
                continue
            m = s.material.copy()
            m.name = s.material.name + "_ghost"
            b = m.node_tree.nodes.get("Principled BSDF")
            if b:
                b.inputs["Alpha"].default_value = alpha
            try:
                m.blend_method = "HASHED"
            except Exception:
                pass
            s.material = m


def stills():
    sc, R = scene()
    camera(sc, 32, 9, 5.6)
    A.render(os.path.join(OUT, "b2_hero.png"))
    camera(sc, 0, 6, 5.4)
    A.render(os.path.join(OUT, "b2_front.png"))
    camera(sc, -36, 13, 4.9, target=(0, 0, 1.18), lens=55)
    R["pivots"]["tutup"].rotation_euler = (math.radians(-70), 0, 0)
    R["pivots"]["pintu"].rotation_euler = (0, 0, math.radians(-100))
    A.render(os.path.join(OUT, "b2_open.png"))
    R["pivots"]["tutup"].rotation_euler = (0, 0, 0)
    R["pivots"]["pintu"].rotation_euler = (0, 0, 0)
    ghost([o for o in bpy.data.objects if o.users_collection and o.users_collection[0].name in ("Kasing", "Pintu", "Tutup", "Panel")])
    camera(sc, 24, 6, 5.2)
    A.render(os.path.join(OUT, "b2_ghost.png"))


def spin():
    frames = A.arg("--frames", 96)
    res = A.arg("--res", 720)
    sc, R = scene()
    sc.render.resolution_x, sc.render.resolution_y = res, int(res * 1.25)
    sc.cycles.samples = A.arg("--samples", 40)
    # putar mesin pada empty di sumbu Z (kamera & cahaya tetap → pantulan bergerak natural)
    piv = A.empty("putar_b2")
    for o in list(bpy.data.objects):
        if o.parent is None and o.type in ("MESH", "CURVE", "EMPTY") and o is not piv and o.name != "penangkap_bayangan":
            mw = o.matrix_world.copy()
            o.parent = piv
            o.matrix_world = mw
    camera(sc, 28, 8, 5.7)
    seq = os.path.join(OUT, "spin")
    os.makedirs(seq, exist_ok=True)
    for f in range(frames):
        p = os.path.join(seq, "f_%04d.png" % f)
        if os.path.exists(p):
            continue
        piv.rotation_euler = (0, 0, math.radians(360 * f / frames))
        A.render(p)


def glb():
    sc, R = scene()
    # layar: pakai warna rata (tekstur proyeksi tidak terbawa ke glTF)
    for o in bpy.data.objects:
        if o.name in ("penangkap_bayangan",) or o.type == "LIGHT" or o.type == "CAMERA":
            o.select_set(False)
            continue
    for o in bpy.data.objects:
        o.select_set(o.type in ("MESH", "CURVE") and o.visible_get() and not o.hide_render and o.name != "penangkap_bayangan")
    out = os.path.join(A.ROOT, "public", "assets", "3d", "varian-b2.glb")
    kw = dict(filepath=out, export_format="GLB", use_selection=True, export_apply=True,
              export_yup=True, export_cameras=False, export_lights=False)
    try:
        bpy.ops.export_scene.gltf(**kw, export_draco_mesh_compression_enable=True,
                                  export_draco_mesh_compression_level=6)
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    print("GLB", out, os.path.getsize(out) // 1024, "KB")


def hotspots():
    """Proyeksikan titik modul B2 ke gambar b2_ghost (0..1) → hotspot digital twin di aplikasi."""
    import json
    from bpy_extras.object_utils import world_to_camera_view
    sc, R = scene()
    cam = camera(sc, 24, 6, 5.2)
    bpy.context.view_layer.update()

    def center(objs):
        lo, hi, _ = A.bbox([o for o in objs if o.type in ("MESH", "CURVE")])
        return (lo + hi) / 2

    def coll(name):
        c = bpy.data.collections.get(name)
        return list(c.all_objects) if c else []

    def named(prefix):
        return [o for o in bpy.data.objects if o.name.startswith(prefix)]

    pts = {
        "hopper": center(coll("Dalam_Hopper")) + Vector((0, 0, 0.08)),
        "cleaning": center(named("tangki_air")),
        "shredding": center(coll("Dalam_Shredder")),
        "heating": center(named("heater_")),
        "extruding": center(named("barrel")) if named("barrel") else center(coll("Dalam_Ekstruder")),
        "molding": center([o for o in coll("Dalam_Produk") if not o.name.startswith("timbangan")]),
        "weighing": center(named("timbangan")),
        "solar": center(coll("Surya")),
        "panel": center(coll("Panel")),
    }
    out = {}
    for k, p in pts.items():
        v = world_to_camera_view(sc, cam, p)
        out[k] = [round(v.x, 4), round(1 - v.y, 4)]
    path = os.path.join(OUT, "hotspots.json")
    os.makedirs(OUT, exist_ok=True)
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    print("HOTSPOTS", out)


if __name__ == "__main__":
    mode = (A.positional() or ["still"])[0]
    {"still": stills, "spin": spin, "glb": glb, "hotspots": hotspots}[mode]()
    print("DONE")
