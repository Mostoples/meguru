"""
MEGURU — ikon 3D kaca beraksen cahaya (dimodelkan prosedural, dirender Blender CLI).

  blender -b -P cad/blender/aura/aura_ikon.py -- [--only surya,gigi] [--samples 128] [--res 640]

Keluaran: cad/blender/aura/out/ikon/<nama>.png (latar transparan, kaca ikut transparan)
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

ONLY = [s for s in arg("--only", "").split(",") if s]
SAMPLES = arg("--samples", 128)
RES = arg("--res", 640)
OUT = os.path.join(HERE, "out", "ikon")


# ── Material bersama ──────────────────────────────────────────────
def mats():
    return {
        "kaca": L.glass_mat("ik_kaca", tint=L.AQUA, rough=0.27, ior=1.42, coat=0.6),
        "kaca_bening": L.glass_mat("ik_bening", tint=(1, 1, 1), rough=0.05, ior=1.45, coat=0.8),
        "kaca_hijau": L.glass_mat("ik_hijau", tint=(0.35, 0.95, 0.70), rough=0.24, ior=1.42, coat=0.6),
        "nyala": L.emission_mat("ik_nyala", (0.30, 0.86, 0.92), 2.6),
        "nyala_lembut": L.emission_mat("ik_nyala_l", (0.30, 0.86, 0.92), 1.1),
        "indigo": L.emission_mat("ik_indigo", L.INDIGO, 2.4),
        "oranye": L.emission_mat("ik_oranye", (1.0, 0.36, 0.10), 3.0),
        "kuning": L.emission_mat("ik_kuning", (1.0, 0.70, 0.18), 3.4),
        "hijau": L.emission_mat("ik_hijau_n", (0.20, 0.92, 0.55), 2.2),
        "logam": L.metal_mat("ik_logam", (0.05, 0.07, 0.08), 0.22),
        "satin": satin(),
        "sinar": L.emission_mat("ik_sinar", (1.0, 0.72, 0.22), 1.6),
    }


def satin():
    m = bpy.data.materials.new("ik_satin")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.78, 0.86, 0.88, 1)
    bs.inputs["Roughness"].default_value = 0.32
    bs.inputs["Coat Weight"].default_value = 0.5
    return m


# ── Primitif ──────────────────────────────────────────────────────
def smooth(o, bevel=0.0, seg=4):
    if bevel:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = seg
        mod.limit_method = "ANGLE"
    for p in o.data.polygons:
        p.use_smooth = True
    try:
        o.data.use_auto_smooth = True
        o.data.auto_smooth_angle = math.radians(40)
    except AttributeError:
        pass
    return o


def put(o, mat, name):
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(mat)
    return o


def cyl(r, d, loc=(0, 0, 0), rot=(0, 0, 0), verts=64, mat=None, name="cyl", bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    return smooth(put(bpy.context.object, mat, name), bevel)


def box(sx, sy, sz, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, name="box", bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return smooth(put(o, mat, name), bevel)


def sphere(r, loc=(0, 0, 0), mat=None, name="bola", seg=64):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    return smooth(put(bpy.context.object, mat, name))


def torus(R, r, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, name="torus"):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=24,
                                     location=loc, rotation=rot)
    return smooth(put(bpy.context.object, mat, name))


def cone(r1, r2, d, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, name="kerucut"):
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r1, radius2=r2, depth=d, location=loc, rotation=rot)
    return smooth(put(bpy.context.object, mat, name))


def shape(points, depth, mat, name, bevel=0.04, loc=(0, 0, 0), rot=(math.radians(90), 0, 0)):
    """Bentuk 2D tertutup (list titik x,y) diekstrusi — dipakai untuk perisai & daun."""
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "2D"
    cd.fill_mode = "BOTH"
    cd.extrude = depth / 2
    cd.bevel_depth = bevel
    cd.bevel_resolution = 6
    sp = cd.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, (x, y) in enumerate(points):
        sp.points[i].co = (x, y, 0, 1)
    sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    cd.materials.append(mat)
    return o


def tube(points, r, mat, name, cyclic=False):
    """Pipa sepanjang polyline 3D."""
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = r
    cd.bevel_resolution = 8
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (*p, 1)
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(o)
    cd.materials.append(mat)
    return o


def arc(R, a0, a1, n=64, z=0.0, plane="XZ"):
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        x, y = R * math.cos(a), R * math.sin(a)
        pts.append((x, 0, y) if plane == "XZ" else (x, y, z))
    return pts


def gear(R, teeth, depth, loc, mat, name, rot=(math.radians(90), 0, 0)):
    parts = [cyl(R * 0.82, depth, verts=96, mat=mat, name=name)]
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        t = box(R * 0.26, R * 0.22, depth, loc=(math.cos(a) * R * 0.9, math.sin(a) * R * 0.9, 0),
                rot=(0, 0, a), mat=mat, name=f"{name}_gigi{i}")
        parts.append(t)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    g = bpy.context.object
    smooth(g, bevel=R * 0.035, seg=3)
    g.location = loc
    g.rotation_euler = rot
    return g


# ── Ikon ──────────────────────────────────────────────────────────
def ikon_surya(M):
    sphere(0.6, mat=M["kaca"], name="kulit")
    sphere(0.40, mat=M["kuning"], name="inti")
    for i in range(10):
        a = 2 * math.pi * i / 10
        c = (math.cos(a) * 1.02, 0, math.sin(a) * 1.02)
        cyl(0.075, 0.46, loc=c, rot=(0, math.pi / 2 - a, 0), mat=M["sinar"], name=f"sinar{i}", bevel=0.02)
    torus(1.28, 0.012, rot=(math.radians(90), 0, 0), mat=M["nyala"], name="orbit")


def ikon_gigi(M):
    gear(0.72, 12, 0.26, (-0.34, 0, -0.18), M["kaca"], "roda1")
    gear(0.46, 9, 0.26, (0.62, 0.02, 0.48), M["kaca"], "roda2", rot=(math.radians(90), math.radians(16), 0))
    cyl(0.18, 0.34, loc=(-0.34, 0, -0.18), rot=(math.radians(90), 0, 0), mat=M["nyala"], name="hub1")
    cyl(0.12, 0.34, loc=(0.62, 0.02, 0.48), rot=(math.radians(90), 0, 0), mat=M["nyala"], name="hub2")


def ikon_panas(M):
    cyl(0.22, 1.5, loc=(0, 0, 0.25), mat=M["kaca_bening"], name="tabung", bevel=0.0)
    sphere(0.22, loc=(0, 0, 1.0), mat=M["kaca_bening"], name="tutup")
    sphere(0.40, loc=(0, 0, -0.62), mat=M["kaca_bening"], name="bulb")
    sphere(0.29, loc=(0, 0, -0.62), mat=M["oranye"], name="raksa_b")
    cyl(0.1, 1.05, loc=(0, 0, 0.0), mat=M["oranye"], name="raksa")
    for i in range(5):
        box(0.16, 0.02, 0.03, loc=(0.26, 0, -0.05 + i * 0.22), mat=M["nyala_lembut"], name=f"skala{i}")
    for k, x in enumerate((0.62, 0.84)):
        pts = [(x + 0.07 * math.sin(t * 0.5), 0, -0.1 + t * 0.14) for t in range(10)]
        tube(pts, 0.022, M["oranye"], f"uap{k}")


def ikon_spool(M):
    for y in (-0.36, 0.36):
        cyl(0.86, 0.07, loc=(0, y, 0), rot=(math.radians(90), 0, 0), mat=M["kaca"], name="piring", bevel=0.02)
    cyl(0.26, 0.8, loc=(0, 0, 0), rot=(math.radians(90), 0, 0), mat=M["logam"], name="as")
    for i in range(6):
        torus(0.62, 0.052, loc=(0, -0.26 + i * 0.105, 0), rot=(math.radians(90), 0, 0), mat=M["nyala"], name=f"lilit{i}")
    pts = [(0.62, 0.26, 0.0), (0.9, 0.28, -0.3), (1.2, 0.3, -0.72)]
    tube(pts, 0.05, M["nyala"], "benang")


def ikon_ponsel(M):
    box(0.9, 0.12, 1.7, mat=M["logam"], name="badan", bevel=0.12)
    box(0.8, 0.02, 1.56, loc=(0, -0.066, 0), mat=M["kaca_bening"], name="kaca", bevel=0.05)
    # grafik di layar
    pts = [(-0.3, -0.09, -0.3), (-0.12, -0.09, -0.08), (0.02, -0.09, -0.18), (0.28, -0.09, 0.28)]
    tube(pts, 0.022, M["nyala"], "grafik")
    for i, h in enumerate((0.18, 0.3, 0.24)):
        box(0.12, 0.01, h, loc=(-0.24 + i * 0.22, -0.085, -0.56 + h / 2), mat=M["nyala_lembut"], name=f"bar{i}")
    box(0.36, 0.01, 0.05, loc=(0, -0.085, 0.62), mat=M["nyala_lembut"], name="notch")
    sphere(0.07, loc=(0.28, -0.1, 0.28), mat=M["nyala"], name="titik")


def ikon_daun(M):
    pts = []
    for i in range(40):
        t = i / 39
        pts.append((math.sin(t * math.pi) * 0.86 * (1 - 0.15 * t), -1.0 + 2.0 * t))
    for i in range(39, -1, -1):
        t = i / 39
        pts.append((-math.sin(t * math.pi) * 0.86 * (1 - 0.15 * t), -1.0 + 2.0 * t))
    o = shape(pts, 0.16, M["kaca_hijau"], "daun", bevel=0.06)
    o.rotation_euler = (math.radians(90), math.radians(-28), 0)
    vein = [(math.sin(math.radians(-28)) * (-0.9 + 1.8 * t), -0.12, math.cos(math.radians(-28)) * (-0.9 + 1.8 * t))
            for t in (i / 12 for i in range(13))]
    tube(vein, 0.03, M["hijau"], "tulang")
    tube([(0.42, -0.02, -1.0), (0.3, -0.02, -1.3)], 0.05, M["kaca_hijau"], "tangkai")


def ikon_perisai(M):
    kanan = [(0.82 * math.cos(t * math.pi / 2) ** 0.6, 0.88 - 1.98 * t) for t in (i / 23 for i in range(24))]
    kiri = [(-x, y) for x, y in reversed(kanan[:-1])]
    shape([(0.0, 1.02)] + kanan + kiri, 0.26, M["kaca"], "perisai", bevel=0.06)
    tube([(-0.34, -0.2, 0.02), (-0.06, -0.2, -0.28), (0.4, -0.2, 0.34)], 0.07, M["nyala"], "centang")


def ikon_chip(M):
    box(1.2, 1.2, 0.22, mat=M["logam"], name="dasar", bevel=0.08)
    box(0.74, 0.74, 0.18, loc=(0, 0, 0.18), mat=M["kaca"], name="tutup", bevel=0.06)
    box(0.34, 0.34, 0.08, loc=(0, 0, 0.3), mat=M["nyala"], name="inti", bevel=0.02)
    for i in range(5):
        o = -0.44 + i * 0.22
        for (x, y, rx, ry) in ((o, 0.74, 0.07, 0.3), (o, -0.74, 0.07, 0.3), (0.74, o, 0.3, 0.07), (-0.74, o, 0.3, 0.07)):
            box(rx, ry, 0.05, loc=(x, y, -0.04), mat=M["satin"], name="pin", bevel=0.015)
    for (x, y) in ((0.5, 0.5), (-0.5, -0.5)):
        box(0.08, 0.08, 0.04, loc=(x, y, 0.13), mat=M["indigo"], name="led")


def ikon_baterai(M):
    box(1.0, 0.6, 1.5, mat=M["kaca_bening"], name="badan", bevel=0.12)
    box(0.36, 0.3, 0.14, loc=(0, 0, 0.82), mat=M["logam"], name="kutub", bevel=0.04)
    for i in range(3):
        box(0.72, 0.4, 0.3, loc=(0, 0, -0.5 + i * 0.38), mat=M["hijau"],
            name=f"sel{i}", bevel=0.05)
    tube([(0.1, -0.34, 0.38), (-0.12, -0.34, 0.02), (0.08, -0.34, 0.02), (-0.14, -0.34, -0.36)], 0.035,
         M["kuning"], "petir")


def ikon_daurulang(M):
    for k in range(3):
        a0 = math.radians(100 + k * 120)
        a1 = a0 + math.radians(88)
        tube(arc(0.82, a0, a1), 0.11, M["kaca"], f"panah{k}")
        ax, az = 0.82 * math.cos(a1), 0.82 * math.sin(a1)
        tang = a1 + math.pi / 2
        cone(0.24, 0.0, 0.34, loc=(ax + 0.12 * math.cos(tang), 0, az + 0.12 * math.sin(tang)),
             rot=(0, math.pi / 2 - tang, 0), mat=M["nyala"], name=f"ujung{k}")
    sphere(0.2, mat=M["nyala"], name="inti")
    torus(0.46, 0.012, rot=(math.radians(90), 0, 0), mat=M["indigo"], name="lingkar")


def ikon_awan(M):
    for (x, z, r) in ((-0.5, -0.12, 0.44), (0.05, 0.18, 0.62), (0.58, -0.08, 0.46), (0.0, -0.28, 0.4)):
        sphere(r, loc=(x, 0, z), mat=M["kaca"], name="awan")
    torus(0.3, 0.035, loc=(0.05, -0.62, 0.02), rot=(math.radians(90), 0, 0), mat=M["nyala"], name="sync")
    cone(0.09, 0, 0.16, loc=(0.35, -0.62, 0.02), rot=(0, 0, 0), mat=M["nyala"], name="sync_ujung")


def ikon_pabrik(M):
    box(1.8, 0.7, 0.7, loc=(0, 0, -0.35), mat=M["kaca"], name="badan", bevel=0.05)
    for i, x in enumerate((-0.6, 0.0, 0.6)):
        box(0.56, 0.7, 0.36, loc=(x, 0, 0.14), rot=(0, math.radians(-24), 0), mat=M["kaca"], name=f"atap{i}", bevel=0.04)
        box(0.32, 0.02, 0.2, loc=(x, -0.36, -0.36), mat=M["nyala_lembut"], name=f"jendela{i}")
    cyl(0.14, 1.2, loc=(0.72, 0.1, 0.5), mat=M["logam"], name="cerobong")
    sphere(0.14, loc=(0.72, 0.1, 1.2), mat=M["hijau"], name="asap")


def plastik(nama, warna):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*warna, 1)
    bs.inputs["Roughness"].default_value = 0.4
    bs.inputs["Coat Weight"].default_value = 0.4
    return m


def serpihan(n, pusat, sebar, ukuran, seed=3):
    import random
    rnd = random.Random(seed)
    warna = [(0.85, 0.92, 0.94), (0.2, 0.55, 0.95), (0.15, 0.78, 0.62), (0.95, 0.55, 0.2)]
    mats = [plastik(f"ik_pl{i}", c) for i, c in enumerate(warna)]
    for i in range(n):
        loc = tuple(pusat[k] + rnd.uniform(-sebar[k], sebar[k]) for k in range(3))
        b = box(ukuran * rnd.uniform(0.8, 1.5), ukuran * rnd.uniform(0.8, 1.3), ukuran * 0.25, loc=loc,
                rot=(rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)), mat=mats[i % 4],
                name=f"serpih{i}", bevel=ukuran * 0.06)


def spin_profile(nama, profil, mat, steps=72):
    import bmesh
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0, z)) for r, z in profil]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
    bmesh.ops.spin(bm, geom=verts + edges, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=steps,
                   use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nama, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for f in me.polygons:
        f.use_smooth = True
    return o


def ikon_corong(M):
    spin_profile("corong", [(0.12, -0.95), (0.2, -0.95), (0.2, -0.45), (0.92, 0.55), (0.98, 0.62), (0.9, 0.62),
                            (0.14, -0.4), (0.12, -0.95)], M["kaca"])
    torus(0.95, 0.03, loc=(0, 0, 0.62), mat=M["nyala"], name="bibir")
    serpihan(16, (0, 0, 0.9), (0.45, 0.45, 0.35), 0.13, seed=4)
    serpihan(4, (0, 0, -1.25), (0.08, 0.08, 0.18), 0.1, seed=9)


def ikon_timbang(M):
    box(1.5, 1.0, 0.36, loc=(0, 0, -0.3), mat=M["satin"], name="dasar", bevel=0.1)
    box(1.36, 0.86, 0.06, loc=(0, 0, 0.0), mat=M["kaca"], name="piring", bevel=0.03)
    box(0.66, 0.02, 0.14, loc=(0, -0.51, -0.3), mat=M["nyala"], name="layar", bevel=0.01)
    for i, x in enumerate((-0.2, 0.0, 0.2)):
        box(0.1, 0.01, 0.07, loc=(x, -0.525, -0.3), mat=M["logam"], name=f"digit{i}")
    serpihan(22, (0, 0, 0.1), (0.42, 0.24, 0.04), 0.14, seed=7)


def ikon_lonceng(M):
    spin_profile("lonceng", [(0.0, 0.92), (0.14, 0.9), (0.26, 0.8), (0.46, 0.5), (0.54, 0.0), (0.66, -0.34),
                             (0.8, -0.46), (0.8, -0.52), (0.0, -0.52)], M["kaca"])
    sphere(0.14, loc=(0, 0, -0.66), mat=M["nyala"], name="bandul")
    torus(0.12, 0.04, loc=(0, 0, 1.0), rot=(math.radians(90), 0, 0), mat=M["logam"], name="gantungan")
    for k, r in enumerate((1.05, 1.3)):
        tube(arc(r, math.radians(18), math.radians(52), n=16), 0.022, M["nyala"] if k == 0 else M["indigo"], f"gelombang{k}")
        tube(arc(r, math.radians(128), math.radians(162), n=16), 0.022, M["nyala"] if k == 0 else M["indigo"], f"gelombangk{k}")


IKON = {
    "surya": ikon_surya, "gigi": ikon_gigi, "panas": ikon_panas, "spool": ikon_spool,
    "ponsel": ikon_ponsel, "daun": ikon_daun, "perisai": ikon_perisai, "chip": ikon_chip,
    "baterai": ikon_baterai, "daurulang": ikon_daurulang, "awan": ikon_awan, "pabrik": ikon_pabrik,
    "corong": ikon_corong, "timbang": ikon_timbang, "lonceng": ikon_lonceng,
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    L.world(sc, color=(0.02, 0.05, 0.07), strength=0.6)
    return sc


def frame_camera(cam, az=28, el=20, lens=70, margin=1.28):
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o.type in ("MESH", "CURVE"):
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    center = (mn + mx) / 2
    radius = (mx - mn).length / 2
    fov = 2 * math.atan(18 / lens)
    dist = radius * margin / math.sin(fov / 2)
    L.camera_on(cam, tuple(center), az, el, dist, lens)
    return center, radius


def render_ikon(nama):
    sc = reset()
    M = mats()
    IKON[nama](M)
    cam = L.new_camera()
    center, radius = frame_camera(cam)
    c = tuple(center)
    L.area("key", (c[0] - 3, c[1] - 4, c[2] + 4.5), c, 900, 3.0, (0.95, 0.98, 1.0))
    L.area("rim_aqua", (c[0] + 3.4, c[1] + 3.0, c[2] + 1.5), c, 1500, 2.0, L.AQUA)
    L.area("rim_indigo", (c[0] - 3.6, c[1] + 2.6, c[2] + 0.4), c, 1100, 2.0, L.INDIGO)
    L.area("bawah", (c[0], c[1] - 2.0, c[2] - 3.2), c, 220, 3.0, L.AQUA)
    L.setup(sc, RES, RES, samples=SAMPLES, transparent=True, glass=True)
    L.bloom(sc, threshold=1.2, size=7, mix=-0.55, dispersion=0.0)
    L.render_still(sc, os.path.join(OUT, f"{nama}.png"))


for nama in (ONLY or IKON.keys()):
    render_ikon(nama)
print("SELESAI ikon")
