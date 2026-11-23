"""
MEGURU B2 — film use case 3 menit (Blender 5.2, EEVEE, CLI).

  blender -b --factory-startup -P cad/blender/usecase/film.py -- [--from 0] [--to 4320]
          [--res 1920] [--step 1] [--still 1800] [--nochar] [--save]

Frame PNG -> out/film/frames/f_####.png (frame yang sudah ada dilewati = bisa dilanjutkan).
Penyuntingan (judul, musik) -> edit_film.py.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import mglib as L  # noqa: E402
import meguru_b2 as B  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d):
    return type(d)(argv[argv.index(n) + 1]) if n in argv else d

FPS = 24
DUR = 180
F_FROM = arg("--from", 1)
F_TO = arg("--to", DUR * FPS)
RES = arg("--res", 1920)
STEP = arg("--step", 1)
STILL = arg("--still", 0)
STILLS = [int(x) for x in arg("--stills", "").split(",") if x]
NOCHAR = "--nochar" in argv
OUT = os.path.join(HERE, "out", "film")
FRAMES = os.path.join(OUT, "frames" if RES >= 1920 else f"frames_{RES}")
os.makedirs(FRAMES, exist_ok=True)
PROPS = os.path.join(HERE, "assets", "props")


def F(sec):
    return int(round(sec * FPS)) + 1


# ══ SKENARIO (detik) ═════════════════════════════════════════════
T = dict(
    intro=(0, 12), datang=(12, 35), isi=(35, 55), mulai=(55, 75),
    proses=(75, 110), surya=(110, 130), panen=(130, 160), outro=(160, 180),
)

random.seed(7)


# ══ studio & lingkungan ═════════════════════════════════════════
def studio(sc):
    import bmesh
    w = bpy.data.worlds.new("dunia")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.80, 0.85, 0.92, 1)
    bg.inputs[1].default_value = 0.42
    prof = [(y, 0.0) for y in (-16, -8, -3, 0, 2.0)]
    R = 3.0
    for k in range(1, 15):
        a = k / 14 * math.pi / 2
        prof.append((2.0 + math.sin(a) * R, R - math.cos(a) * R))
    prof.append((2.0 + R, 12.0))
    me = bpy.data.meshes.new("cyc")
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y + 1.4, z)) for (y, z) in prof] for x in (-18, 18)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me)
    bm.free()
    f = bpy.data.objects.new("cyc", me)
    sc.collection.objects.link(f)
    for pl in me.polygons:
        pl.use_smooth = True
    f.data.materials.append(L.mat("Lantai studio", (0.82, 0.86, 0.92), 0.0, 0.42))
    # lantai area kerja: karpet bulat lembut
    L.cyl("karpet", "z", (0.1, -0.6), 2.4, 0, 4, L.mat("Karpet", (0.90, 0.93, 0.97), 0.0, 0.8), L.coll("Set"), verts=96)

    def area(name, loc, size, energy, color=(1, 1, 1), target=(0, 0, 1.0)):
        d = bpy.data.lights.new(name, "AREA")
        d.shape = "DISK"
        d.size = size
        d.energy = energy
        d.color = color
        o = bpy.data.objects.new(name, d)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o
    area("kunci", (-3.6, -4.4, 4.6), 4.0, 760)
    area("isi", (4.4, -3.4, 2.4), 5.0, 320)
    area("atas", (0, -0.5, 6.0), 4.0, 380)
    area("rim_biru", (2.6, 2.8, 2.8), 2.0, 420, (0.45, 0.65, 1.0))
    area("rim_kiri", (-3.0, 2.4, 2.0), 2.0, 260, (0.75, 0.85, 1.0))
    sun = bpy.data.lights.new("matahari", "SUN")
    sun.energy = 0.0
    sun.color = (1.0, 0.95, 0.86)
    sun.angle = math.radians(3)
    so = bpy.data.objects.new("matahari", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(35), math.radians(-20), math.radians(25))
    return so


def import_prop(name, keep=None, height=None, size=None, loc=(0, 0, 0), rot_z=0.0, coll="Set"):
    """Impor GLB Sketchfab, gabungkan, alasnya di z=0, skala ke tinggi/ukuran sasaran."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PROPS, name, "model.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH" and (keep is None or any(k in o.name for k in keep))]
    for o in new:
        if o not in meshes:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    vs = [v.co for v in o.data.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    c = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    for v in o.data.vertices:
        v.co -= c
    dim = mx - mn
    s = height / dim.z if height else size / max(dim.x, dim.y)
    o.scale = (s, s, s)
    bpy.ops.object.transform_apply(scale=True)
    o.location = loc
    o.rotation_euler = (0, 0, math.radians(rot_z))
    for uc in list(o.users_collection):
        uc.objects.unlink(o)
    L.coll(coll).objects.link(o)
    return o


def tint(obj, color, rough=None, keep_tex=False):
    """Warnai ulang material impor (opsional pertahankan tekstur sebagai pengali)."""
    for s in obj.material_slots:
        m = s.material.copy()
        s.material = m
        b = m.node_tree.nodes.get("Principled BSDF")
        if not b:
            continue
        inp = b.inputs["Base Color"]
        if not keep_tex:
            for l in list(inp.links):
                m.node_tree.links.remove(l)
        inp.default_value = (*color, 1)
        if rough is not None:
            for l in list(b.inputs["Roughness"].links):
                m.node_tree.links.remove(l)
            b.inputs["Roughness"].default_value = rough


def tempat_sampah(M):
    """Tiga tempat pilah modern (HDPE / LDPE / PP) di kiri mesin; PET ke bank sampah."""
    C = L.coll("Set")
    warna = [((0.10, 0.70, 0.48), "HDPE"), ((0.18, 0.48, 1.0), "LDPE"), ((0.96, 0.65, 0.14), "PP")]
    for i, (col, lab) in enumerate(warna):
        x = -2050 + i * 420
        B.rbox(f"tong_{lab}", x - 180, 400, 0, x + 180, 760, 820, M["shell"], C, r=40, seg=6)
        B.rbox(f"tong_tutup_{lab}", x - 186, 394, 820, x + 186, 766, 860, L.mat(f"Tutup {lab}", col, 0.0, 0.3), C, r=20, seg=5)
        B.rbox(f"tong_lubang_{lab}", x - 90, 470, 858, x + 90, 600, 864, M["base"], C, r=40, seg=5)
        t = L.text3d(f"tong_label_{lab}", lab, (x, 393, 600), 70, L.mat(f"Label {lab}", col, 0.0, 0.4), C, extrude=1)
        t.rotation_euler = (math.radians(90), 0, 0)


# ══ animasi bantu ════════════════════════════════════════════════
def key(obj, path, frame, value, interp="BEZIER", index=-1):
    if index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)
    fc = None
    ad = obj.animation_data
    if ad and ad.action:
        for c in _fcurves(ad.action):
            if c.data_path == path and (index < 0 or c.array_index == index):
                for kp in c.keyframe_points:
                    if int(kp.co.x) == frame:
                        kp.interpolation = interp
                fc = c
    return fc


def _fcurves(action):
    """Blender 5 memakai action berlapis (layers/strips/channelbags)."""
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except Exception:
            pass
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def key_input(node_input, owner, frame, value):
    node_input.default_value = value
    node_input.keyframe_insert("default_value", frame=frame)


def linear_all(obj_or_tree):
    ad = obj_or_tree.animation_data
    if ad and ad.action:
        for c in _fcurves(ad.action):
            for kp in c.keyframe_points:
                kp.interpolation = "LINEAR"


def vis(obj, f_on, f_off=None):
    """Tampilkan objek mulai f_on (dan sembunyikan lagi di f_off)."""
    for f, h in ((1, True), (f_on, False)) + (((f_off, True),) if f_off else ()):
        obj.hide_render = h
        obj.hide_viewport = h
        obj.keyframe_insert("hide_render", frame=f)
        obj.keyframe_insert("hide_viewport", frame=f)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ══ efek proses ══════════════════════════════════════════════════
def proses(R, M):
    C = L.coll("FX")
    f0, f1 = F(T["mulai"][0] + 14), F(T["panen"][0] + 6)

    # garis cahaya & layar menyala saat tombol Start
    light = M["light"].node_tree.nodes["Emission"].inputs["Strength"]
    fs = F(T["mulai"][0] + 9)
    for f, v in ((1, 0.6), (fs, 0.6), (fs + 18, 6.0), (fs + 40, 4.0)):
        key_input(light, M["light"], f, v)
    scr = bpy.data.materials["Layar UI menyala"].node_tree.nodes["emisi"].inputs["Strength"]
    for f, v in ((1, 0.25), (F(T["mulai"][0] + 6), 0.25), (F(T["mulai"][0] + 7), 1.6)):
        key_input(scr, None, f, v)

    # poros shredder berputar berlawanan
    for i, p in enumerate(R["poros"]):
        sgn = 1 if i == 0 else -1
        key(p, "rotation_euler", F(T["proses"][0] - 4), 0.0, index=1)
        key(p, "rotation_euler", f1, sgn * math.radians(360 * 0.55 * (f1 - F(T["proses"][0] - 4)) / FPS), index=1)
        linear_all(p)

    # semprotan air (pra-cuci) di hopper
    drop = L.mat("Tetes air", (0.55, 0.78, 1.0), 0.0, 0.05)
    ws0, ws1 = F(T["proses"][0]), F(T["proses"][0] + 8)
    for k in range(36):
        d = L.cyl(f"tetes_{k}", "z", (0, 0), 5, 0, 14, drop, C, verts=8)
        x = random.uniform(-0.24, 0.24)
        y = random.uniform(-0.18, 0.18)
        per = random.randint(10, 16)
        off = random.randint(0, per)
        vis(d, ws0, ws1)
        for f in range(ws0 - per + off, ws1 + per, per):
            key(d, "location", f, (x, y, 1.89), "LINEAR")
            key(d, "location", f + per - 1, (x * 0.6, y * 0.6, 1.70), "CONSTANT")

    # serpihan jatuh: shredder -> penampung -> ekstruder
    fl = [M["flake"], M["flake2"], L.mat("Serpihan3", (0.10, 0.62, 0.45), 0.0, 0.4)]
    fx0, fx1 = F(T["proses"][0] + 6), F(T["proses"][0] + 32)
    for k in range(70):
        s = L.box(f"serpih_{k}", -6, -5, -1, 6, 5, 1, fl[k % 3], C, bevel=0)
        per = random.randint(20, 34)
        off = random.randint(0, per)
        x0, y0 = random.uniform(-0.18, 0.18), random.uniform(-0.14, 0.14)
        vis(s, fx0, fx1)
        for f in range(fx0 - per + off, fx1 + per, per):
            key(s, "location", f, (x0, y0, 1.58), "LINEAR")
            key(s, "location", f + per - 1, (x0 * 0.15, y0 * 0.15, 1.40), "CONSTANT")
            key(s, "rotation_euler", f, (random.uniform(0, 6), random.uniform(0, 6), 0), "LINEAR")
            key(s, "rotation_euler", f + per - 1, (random.uniform(0, 6), random.uniform(0, 6), 3), "CONSTANT")

    # heater menyala (emisi)
    hm = bpy.data.materials["Heater band"]
    hb = hm.node_tree.nodes["Principled BSDF"]
    hb.inputs["Emission Color"].default_value = (1.0, 0.35, 0.08, 1)
    for f, v in ((1, 0.0), (F(T["proses"][0] + 12), 0.0), (F(T["proses"][0] + 20), 6.0), (F(T["panen"][1]), 6.0), (F(T["outro"][0] + 6), 0.8)):
        key_input(hb.inputs["Emission Strength"], hm, f, v)

    # filamen keluar nozzle -> gulungan, gulungan berputar
    cu = bpy.data.curves.new("filamen_keluar", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.0028
    cu.bevel_resolution = 4
    sp = cu.splines.new("BEZIER")
    pts = [(0, 0, 0.875), (0, -0.02, 0.82), (0.02, -0.07, 0.79), (0.0, -0.12, 0.775)]
    sp.bezier_points.add(len(pts) - 1)
    for p, c in zip(sp.bezier_points, pts):
        p.co = c
        p.handle_left_type = p.handle_right_type = "AUTO"
    fo = bpy.data.objects.new("filamen_keluar", cu)
    C.objects.link(fo)
    cu.materials.append(M["filament"])
    fe0, fe1 = F(T["proses"][0] + 22), F(T["proses"][0] + 30)
    cu.bevel_factor_end = 0.0
    cu.keyframe_insert("bevel_factor_end", frame=fe0)
    cu.bevel_factor_end = 1.0
    cu.keyframe_insert("bevel_factor_end", frame=fe1)
    spool = R["spool"]
    key(spool, "rotation_euler", fe1, 0.0, index=1)
    key(spool, "rotation_euler", F(T["panen"][0] + 4), math.radians(-720), index=1)
    linear_all(spool)
    # gulungan bertambah tebal
    sg = bpy.data.objects["spool"]
    key(sg, "scale", fe1, (0.82, 1.0, 0.82))
    key(sg, "scale", F(T["panen"][0] + 4), (1.0, 1.0, 1.0))

    # aliran energi surya: butir cahaya di sepanjang kabel ke baterai
    path = bpy.data.curves.new("jalur_energi", "CURVE")
    path.dimensions = "3D"
    s = path.splines.new("POLY")
    P = [(0.32, 0.36, 2.40), (0.32, 0.36, 1.80), (0.30, 0.30, 1.10), (-0.10, 0.25, 0.70), (-0.17, 0.21, 0.40)]
    s.points.add(len(P) - 1)
    for p, c in zip(s.points, P):
        p.co = (*c, 1)
    po = bpy.data.objects.new("jalur_energi", path)
    C.objects.link(po)
    path.use_path = True
    path.path_duration = 100
    glow = B._emit("Butir energi", (0.35, 0.65, 1.0), 25.0)
    e0, e1 = F(T["surya"][0] + 2), F(T["surya"][1])
    for k in range(14):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, segments=12, ring_count=8)
        b = bpy.context.object
        b.name = f"energi_{k}"
        for uc in list(b.users_collection):
            uc.objects.unlink(b)
        C.objects.link(b)
        b.data.materials.append(glow)
        c = b.constraints.new("FOLLOW_PATH")
        c.target = po
        c.use_fixed_location = True
        per = 40
        off = k * per // 14
        vis(b, e0, e1)
        for f in range(e0 - per + off, e1 + per, per):
            c.offset_factor = 0.0
            c.keyframe_insert("offset_factor", frame=f)
            c.offset_factor = 1.0
            c.keyframe_insert("offset_factor", frame=f + per - 1)
        ad = b.animation_data
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    # matahari & panel berkilau
    sun = bpy.data.objects["matahari"]
    for f, v in ((1, 0.0), (F(T["surya"][0]), 0.0), (F(T["surya"][0] + 3), 3.5), (F(T["surya"][1]), 3.5), (F(T["surya"][1] + 2), 0.0)):
        sun.data.energy = v
        sun.data.keyframe_insert("energy", frame=f)


def tuang_botol(sc, R, f_pour):
    """Botol meluncur dari keranjang ke hopper mulai f_pour. Botol anak dari keranjang_rig,
    jadi target dunia dikonversi ke ruang induk pada frame bersangkutan (setelah koreografi)."""
    rig = R["keranjang"]
    for i, b in enumerate(R["botol"]):
        f0 = f_pour + i * 3
        sc.frame_set(f0)
        key(b, "location", 1, b.location.copy())
        key(b, "location", f0, b.location.copy())
        tgt = Vector((random.uniform(-0.15, 0.15), random.uniform(-0.12, 0.12), 1.86))
        sc.frame_set(f0 + 14)
        loc = rig.matrix_world.inverted() @ tgt
        key(b, "location", f0 + 14, loc)
        vis(b, 1, F(T["proses"][0] + 10) + i * 5)
    sc.frame_set(1)


def ghost_anim(M):
    """Kasing memudar (ghost) selama fase proses, lalu kembali."""
    g0, g1 = F(T["proses"][0] + 1), F(T["proses"][0] + 3)
    h0, h1 = F(T["surya"][0] - 3), F(T["surya"][0] - 1)
    for name in ("Kasing", "Kasing2", "Trim", "Plinth", "Kaca gelap", "Layar UI menyala"):
        m = bpy.data.materials.get(name)
        if not m:
            continue
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "DITHERED"
        b = m.node_tree.nodes.get("Principled BSDF")
        if not b:
            continue
        a0 = b.inputs["Alpha"].default_value
        for f, v in ((1, a0), (g0, a0), (g1, 0.10 if name != "Kaca gelap" else 0.05), (h0, 0.10), (h1, a0)):
            key_input(b.inputs["Alpha"], m, f, v)


def pintu_tutup(R):
    pt, pd = R["pivots"]["tutup"], R["pivots"]["pintu"]
    a = T["isi"][0]
    for f, v in ((1, 0), (F(a + 3), 0), (F(a + 6), -78), (F(a + 15), -78), (F(a + 18), 0)):
        key(pt, "rotation_euler", f, math.radians(v), index=0)
    b = T["panen"][0]
    for f, v in ((1, 0), (F(b + 3), 0), (F(b + 6), -105), (F(b + 18), -105), (F(b + 21), 0)):
        key(pd, "rotation_euler", f, math.radians(v), index=2)


# ══ kamera ═══════════════════════════════════════════════════════
# (detik_mulai, detik_selesai, (az, el, jarak, target) awal, ... akhir, lensa)
SHOTS = [
    (0, 12, (8, 4, 9.5, (0, 0, 1.2)), (28, 8, 5.6, (0, 0, 1.15)), 45),
    (12, 24, (-24, 7, 6.8, (-0.7, -0.6, 1.0)), (-10, 7, 6.2, (-0.4, -0.5, 1.0)), 40),
    (24, 35, (14, 6, 4.6, (-0.2, -0.5, 1.1)), (22, 8, 4.3, (-0.1, -0.5, 1.15)), 45),
    (35, 46, (-30, 18, 4.2, (0, -0.2, 1.6)), (-22, 22, 3.8, (0, -0.1, 1.7)), 40),
    (46, 55, (6, 34, 2.4, (0, 0, 1.85)), (14, 40, 2.2, (0, 0, 1.85)), 40),
    (55, 64, (-14, 6, 3.2, (-0.3, -0.5, 1.25)), (-6, 4, 2.6, (-0.1, -0.4, 1.27)), 45),
    (64, 75, (4, 2, 1.25, (-0.03, -0.35, 1.28)), (10, 3, 1.05, (-0.03, -0.35, 1.28)), 50),
    (75, 92, (30, 10, 3.6, (0, 0, 1.55)), (8, 6, 3.0, (0, 0, 1.55)), 45),
    (92, 110, (-28, 4, 2.4, (0, 0, 1.05)), (-12, 2, 2.0, (0, -0.1, 0.95)), 50),
    (110, 130, (40, 16, 6.2, (0, 0, 1.7)), (24, 24, 5.4, (0, 0, 1.9)), 40),
    (130, 145, (-18, 8, 3.6, (0, -0.6, 0.9)), (-6, 6, 3.0, (0, -0.7, 0.9)), 45),
    (145, 160, (24, 6, 4.4, (-0.4, -0.8, 1.1)), (10, 6, 4.0, (-0.4, -0.8, 1.15)), 45),
    (160, 180, (-40, 6, 6.4, (0, 0, 1.2)), (40, 10, 6.0, (0, 0, 1.25)), 45),
]


def kamera(sc):
    cam = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
    sc.collection.objects.link(cam)
    tgt = bpy.data.objects.new("target_kamera", None)
    sc.collection.objects.link(tgt)
    tc = cam.constraints.new("TRACK_TO")
    tc.target = tgt
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = tgt
    cam.data.dof.aperture_fstop = 4.0
    sc.camera = cam

    def pos(az, el, dist, t):
        a, e = math.radians(az), math.radians(el)
        return Vector(t) + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    for (s0, s1, A, Bk, lens) in SHOTS:
        f0, f1 = F(s0), F(s1) - 1
        for f, (az, el, d, t) in ((f0, A), (f1, Bk)):
            cam.location = pos(az, el, d, t)
            cam.keyframe_insert("location", frame=f)
            tgt.location = t
            tgt.keyframe_insert("location", frame=f)
            cam.data.lens = lens
            cam.data.keyframe_insert("lens", frame=f)
    # potongan tajam: antar-shot konstan, dalam shot ease
    for ob in (cam, tgt, cam.data):
        for fc in _fcurves(ob.animation_data.action):
            pts = fc.keyframe_points
            for i, kp in enumerate(pts):
                kp.interpolation = "BEZIER" if i % 2 == 0 else "CONSTANT"
    return cam


# ══ adegan ═══════════════════════════════════════════════════════
def bangun(sc):
    studio(sc)
    R = B.build("A1")
    M = R["M"]
    tempat_sampah(M)
    # properti Sketchfab
    meja = import_prop("meja", height=0.62, loc=(-1.25, -0.55, 0))
    tint(meja, (0.93, 0.94, 0.96), 0.3)
    for i, (x, y) in enumerate(((1.35, 0.55), (-2.6, 0.2), (2.3, -0.2))):
        import_prop("tanaman", keep=["lod1"], height=0.75 + 0.15 * (i % 2), loc=(x, y, 0), rot_z=37 * i)
    ker = import_prop("keranjang", size=0.46, loc=(-1.25, -0.55, 0.62))
    tint(ker, (0.88, 0.91, 0.96), 0.35)
    # isi keranjang: botol HDPE (sampo/deterjen) & gelas PP — PET tidak diproses MEGURU
    botol = []
    warna = [(0.95, 0.96, 0.97), (0.30, 0.62, 0.95), (0.20, 0.72, 0.52), (0.98, 0.80, 0.35), (0.92, 0.45, 0.55)]
    for i in range(10):
        col = warna[i % len(warna)]
        mb = L.mat(f"HDPE {i % 5}", col, 0.0, 0.45)
        x, y = -1.25 + (i % 5 - 2) * 0.085, -0.55 + (i // 5 - 0.5) * 0.15
        if i % 3 == 2:   # gelas PP bening-susu
            b = L.cyl(f"botol_{i}", "z", (0, 0), 38, 0, 95, L.mat("Gelas PP", (0.92, 0.94, 0.96), 0.0, 0.25),
                      L.coll("Set"), verts=24, r2=30)
        else:
            b = B.rbox(f"botol_{i}", -32, -20, 0, 32, 20, 170, mb, L.coll("Set"), r=16, seg=4)
            n = L.cyl(f"leher_{i}", "z", (0, 0), 12, 170, 200, mb, L.coll("Set"), verts=16)
            c = L.cyl(f"tutup_{i}", "z", (0, 0), 15, 200, 222, L.mat("Tutup PP", (0.12, 0.35, 0.85), 0.0, 0.4),
                      L.coll("Set"), verts=16)
            bpy.ops.object.select_all(action="DESELECT")
            for o in (b, n, c):
                for mod in list(o.modifiers):
                    bpy.context.view_layer.objects.active = o
                    bpy.ops.object.modifier_apply(modifier=mod.name)
                o.select_set(True)
            bpy.context.view_layer.objects.active = b
            bpy.ops.object.join()
        b.location = (x, y, 0.66)
        b.rotation_euler = (math.radians(75), 0, math.radians(random.uniform(-30, 30)))
        botol.append(b)
    # keranjang & botol ikut dibawa aktor: induk bersama
    pemb = bpy.data.objects.new("keranjang_rig", None)
    sc.collection.objects.link(pemb)
    pemb.location = ker.location.copy()
    bpy.context.view_layer.update()
    for o in [ker] + botol:
        o.parent = pemb
        o.matrix_parent_inverse = pemb.matrix_world.inverted()
    R["keranjang"] = pemb
    R["botol"] = botol
    ponsel = import_prop("ponsel", size=0.155, loc=(1.10, -0.70, 0.62))
    R["ponsel"] = ponsel
    return R, M


def render_setup(sc):
    sc.render.engine = "BLENDER_EEVEE"
    ee = sc.eevee
    for attr, v in (("taa_render_samples", 48), ("use_raytracing", True), ("use_shadows", True),
                    ("shadow_ray_count", 2), ("use_gtao", True), ("fast_gi_method", "GLOBAL_ILLUMINATION")):
        if hasattr(ee, attr):
            setattr(ee, attr, v)
    sc.render.resolution_x = RES
    sc.render.resolution_y = RES * 9 // 16
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, DUR * FPS
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = -0.45
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    sc.render.use_persistent_data = False


def main():
    sc = L.reset()
    render_setup(sc)
    R, M = bangun(sc)
    pintu_tutup(R)
    proses(R, M)
    ghost_anim(M)
    kamera(sc)
    if NOCHAR:
        tuang_botol(sc, R, F(T["isi"][0] + 9))
    else:
        try:
            import koreografi
            info = koreografi.jalankan(sc, R, T, F) or {}
            tuang_botol(sc, R, info.get("f_tuang", F(T["isi"][0] + 9)))
        except ImportError as e:
            print("!! karakter belum siap:", e)
            tuang_botol(sc, R, F(T["isi"][0] + 9))
    if "--save" in argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "film.blend"))
    frames = STILLS or ([STILL] if STILL else range(F_FROM, F_TO + 1, STEP))
    for f in frames:
        dst = os.path.join(FRAMES, f"f_{f:04d}.png")
        if os.path.exists(dst) and not (STILL or STILLS):
            continue
        sc.frame_set(f)
        sc.render.filepath = dst
        bpy.ops.render.render(write_still=True)
        print(f"frame {f} ok", flush=True)


main()
