"""
MEGURU — model 3D detail (Blender 4.x, headless)

Membangun seluruh mesin secara parametrik dalam satuan mm (1 unit Blender = 1 m),
memberi material, pencahayaan studio, lalu merender beberapa sudut pandang dan
mengekspor .blend / .glb / .stl / .obj.

Jalankan:
  "C:/Program Files/Blender Foundation/Blender 4.0/blender.exe" -b -P cad/blender/meguru_model.py
Opsi:
  -- --samples 128 --res 2200 --quick
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

# ── Argumen ───────────────────────────────────────────────────────
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default

SAMPLES = arg("--samples", 110)
RES_X = arg("--res", 2200)
QUICK = "--quick" in argv
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)))
REN = os.path.join(OUT, "render")
EXP = os.path.join(OUT, "export")
os.makedirs(REN, exist_ok=True)
os.makedirs(EXP, exist_ok=True)

MM = 0.001


# ── Utilitas scene ────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.length_unit = "MILLIMETERS"


def coll(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def mat(name, color, metallic=0.0, rough=0.5, emission=None, emission_str=1.0, alpha=1.0, transmission=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if "Transmission Weight" in b.inputs:
        b.inputs["Transmission Weight"].default_value = transmission
    if emission:
        b.inputs["Emission Color"].default_value = (*emission, 1)
        b.inputs["Emission Strength"].default_value = emission_str
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
    return m


def put(obj, c, m=None, bevel=0.0, segments=2, shade_smooth=False):
    for uc in list(obj.users_collection):
        uc.objects.unlink(obj)
    c.objects.link(obj)
    if m:
        obj.data.materials.clear()
        obj.data.materials.append(m)
    if bevel:
        b = obj.modifiers.new("bevel", "BEVEL")
        b.width = bevel * MM
        b.segments = segments
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(40)
    if shade_smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


# ── Primitif (mm) ─────────────────────────────────────────────────
def box(name, x0, y0, z0, x1, y1, z1, m, c, bevel=1.2):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.location = ((x0 + x1) / 2 * MM, (y0 + y1) / 2 * MM, (z0 + z1) / 2 * MM)
    o.scale = (abs(x1 - x0) * MM, abs(y1 - y0) * MM, abs(z1 - z0) * MM)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return put(o, c, m, bevel)


AX = {"x": (0, 1, 2), "y": (1, 0, 2), "z": (2, 0, 1)}


def cyl(name, axis, cc, r, a, b, m, c, verts=56, r2=None, bevel=0.0, smooth=True):
    """Silinder/kerucut sepanjang sumbu; cc = 2 koordinat pusat lainnya."""
    depth = abs(b - a)
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r * MM, depth=depth * MM)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r * MM, radius2=r2 * MM, depth=depth * MM)
    o = bpy.context.object
    o.name = name
    mid = (a + b) / 2
    if axis == "x":
        o.rotation_euler = (0, math.radians(90), 0)
        o.location = (mid * MM, cc[0] * MM, cc[1] * MM)
    elif axis == "y":
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = (cc[0] * MM, mid * MM, cc[1] * MM)
    else:
        o.location = (cc[0] * MM, cc[1] * MM, mid * MM)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    put(o, c, m, bevel)
    if smooth:
        bpy.ops.object.shade_smooth()
        o.data.use_auto_smooth = True if hasattr(o.data, "use_auto_smooth") else False
        if hasattr(o.data, "use_auto_smooth"):
            o.data.auto_smooth_angle = math.radians(35)
    return o


def loft(name, ring_a, ring_b, m, c, thickness=0.0, cap_bottom=True, cap_top=False):
    """Bangun selubung dari dua cincin titik (list (x,y,z) mm)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    va = [bm.verts.new((p[0] * MM, p[1] * MM, p[2] * MM)) for p in ring_a]
    vb = [bm.verts.new((p[0] * MM, p[1] * MM, p[2] * MM)) for p in ring_b]
    n = len(ring_a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((va[i], va[j], vb[j], vb[i]))
    if cap_bottom:
        bm.faces.new(va[::-1])
    if cap_top:
        bm.faces.new(vb)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    put(o, c, m)
    if thickness:
        s = o.modifiers.new("solid", "SOLIDIFY")
        s.thickness = thickness * MM
        s.offset = 1
    return o


def rect(cx, cy, w, d, z):
    return [(cx - w / 2, cy - d / 2, z), (cx + w / 2, cy - d / 2, z), (cx + w / 2, cy + d / 2, z), (cx - w / 2, cy + d / 2, z)]


def pipe(name, pts, r, m, c):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r * MM
    cu.bevel_resolution = 6
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0] * MM, p[1] * MM, p[2] * MM, 1)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    for uc in list(o.users_collection):
        uc.objects.unlink(o)
    c.objects.link(o)
    o.data.materials.append(m)
    return o


def text3d(name, body, loc, size, m, c, rot=(math.radians(90), 0, 0), extrude=0.6):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size * MM
    cu.extrude = extrude * MM
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    for uc in list(o.users_collection):
        uc.objects.unlink(o)
    c.objects.link(o)
    o.location = (loc[0] * MM, loc[1] * MM, loc[2] * MM)
    o.rotation_euler = rot
    o.data.materials.append(m)
    return o


# ── Material ──────────────────────────────────────────────────────
reset()
M = {
    "frame": mat("Rangka", (0.030, 0.052, 0.062), 0.45, 0.38),
    "steel": mat("Stainless", (0.42, 0.46, 0.49), 0.85, 0.34),
    "alu": mat("Aluminium", (0.58, 0.61, 0.63), 0.88, 0.38),
    "teal": mat("CatTeal", (0.010, 0.215, 0.255), 0.10, 0.32),
    "aqua": mat("Aqua", (0.16, 0.66, 0.72), 0.0, 0.32),
    "dark": mat("Plastik gelap", (0.045, 0.05, 0.055), 0.0, 0.42),
    "white": mat("Panel putih", (0.78, 0.82, 0.83), 0.05, 0.35),
    "motor": mat("Motor", (0.16, 0.19, 0.21), 0.6, 0.38),
    "heater": mat("Heater band", (0.62, 0.16, 0.02), 0.35, 0.42),
    "pv": mat("Sel surya", (0.008, 0.022, 0.085), 0.3, 0.10),
    "pvline": mat("Busbar", (0.75, 0.78, 0.80), 0.8, 0.3),
    "glass": mat("Kaca", (0.85, 0.9, 0.95), 0.0, 0.05, alpha=0.25, transmission=0.9),
    "water": mat("Air", (0.28, 0.58, 0.78), 0.0, 0.1, alpha=0.55, transmission=0.8),
    "red": mat("Merah", (0.52, 0.02, 0.03), 0.0, 0.32),
    "yellow": mat("Kuning", (0.78, 0.55, 0.05), 0.0, 0.4),
    "green": mat("Hijau", (0.05, 0.45, 0.25), 0.0, 0.4),
    "rubber": mat("Karet", (0.022, 0.024, 0.026), 0.0, 0.75),
    "copper": mat("Tembaga", (0.55, 0.26, 0.10), 0.9, 0.3),
    "lcd": mat("Layar LCD", (0.02, 0.10, 0.12), 0.0, 0.15, emission=(0.10, 0.62, 0.66), emission_str=2.6),
    "filament": mat("Filamen", (0.06, 0.50, 0.56), 0.0, 0.40),
    "hose": mat("Selang", (0.10, 0.12, 0.13), 0.0, 0.6),
    "label": mat("Label", (0.93, 0.95, 0.96), 0.0, 0.45),
}

C = {k: coll(k) for k in ["Rangka", "PanelSurya", "Hopper", "PreCleaning", "Shredder", "Ekstruder",
                          "NozzleSpool", "Timbangan", "PanelKontrol", "Kelistrikan", "Air"]}

TAN15 = math.tan(math.radians(15))

# ── RANGKA & KANOPI ───────────────────────────────────────────────
for (x, y, top) in ((0, 0, 2025), (1850, 0, 2025), (0, 750, 2226), (1850, 750, 2226)):
    box(f"post_{x}_{y}", x, y, 60, x + 50, y + 50, top, M["frame"], C["Rangka"], bevel=3)
box("meja", 0, 0, 800, 1900, 800, 840, M["steel"], C["Rangka"], bevel=2)
box("meja_lip", 0, 0, 780, 1900, 800, 802, M["frame"], C["Rangka"], bevel=1)
box("rak_bawah", 0, 0, 150, 1900, 800, 180, M["frame"], C["Rangka"], bevel=2)
box("apron_depan", 50, 0, 755, 1850, 40, 800, M["frame"], C["Rangka"], bevel=2)
box("apron_belakang", 50, 760, 755, 1850, 800, 800, M["frame"], C["Rangka"], bevel=2)
box("rel_belakang", 50, 760, 470, 1850, 800, 500, M["frame"], C["Rangka"], bevel=2)
for x in (0, 1850):
    box(f"rel_samping_{x}", x, 50, 470, x + 50, 750, 500, M["frame"], C["Rangka"], bevel=2)
    box(f"brace_{x}", x + 10, 60, 505, x + 40, 740, 525, M["frame"], C["Rangka"], bevel=1)
for (x, y) in ((25, 25), (1875, 25), (25, 775), (1875, 775)):
    box(f"caster_plate_{x}_{y}", x - 40, y - 40, 52, x + 40, y + 40, 62, M["motor"], C["Rangka"], bevel=1)
    box(f"caster_fork_{x}_{y}", x - 22, y - 14, 26, x + 22, y + 14, 54, M["motor"], C["Rangka"], bevel=2)
    cyl(f"caster_wheel_{x}_{y}", "x", (y, 26), 26, x - 13, x + 13, M["rubber"], C["Rangka"], verts=40)
    cyl(f"caster_hub_{x}_{y}", "x", (y, 26), 10, x - 15, x + 15, M["alu"], C["Rangka"], verts=24)
# purlin kanopi mengikuti kemiringan 15°
for y in (120, 640):
    z = 2000 + (y + 100) * TAN15 - 45
    o = box(f"purlin_{y}", 0, y, z, 1900, y + 45, z + 32, M["frame"], C["Rangka"], bevel=1.5)
    o.rotation_euler = (math.radians(15), 0, 0)

# ── PANEL SURYA ───────────────────────────────────────────────────
for pi, (x0, x1) in enumerate(((-50, 930), (970, 1950))):
    y0, y1 = -100, 900
    zc = lambda yy: 2000 + (yy - y0) * TAN15
    fr = loft(f"pv_frame_{pi}",
              [(x0, y0, zc(y0)), (x1, y0, zc(y0)), (x1, y1, zc(y1)), (x0, y1, zc(y1))],
              [(x0, y0, zc(y0) + 38), (x1, y0, zc(y0) + 38), (x1, y1, zc(y1) + 38), (x0, y1, zc(y1) + 38)],
              M["alu"], C["PanelSurya"], cap_top=True)
    fr.modifiers.new("bev", "BEVEL").width = 2 * MM
    m_, n_ = 26, 30
    loft(f"pv_cells_{pi}",
         [(x0 + m_, y0 + m_, zc(y0 + m_) + 34), (x1 - m_, y0 + m_, zc(y0 + m_) + 34),
          (x1 - m_, y1 - m_, zc(y1 - m_) + 34), (x0 + m_, y1 - m_, zc(y1 - m_) + 34)],
         [(x0 + m_, y0 + m_, zc(y0 + m_) + 40), (x1 - m_, y0 + m_, zc(y0 + m_) + 40),
          (x1 - m_, y1 - m_, zc(y1 - m_) + 40), (x0 + m_, y1 - m_, zc(y1 - m_) + 40)],
         M["pv"], C["PanelSurya"], cap_top=True)
    for k in range(1, 6):   # busbar vertikal
        xx = x0 + m_ + k * (x1 - x0 - 2 * m_) / 6
        loft(f"pv_bar_v{pi}_{k}",
             [(xx - 3, y0 + m_, zc(y0 + m_) + 40), (xx + 3, y0 + m_, zc(y0 + m_) + 40),
              (xx + 3, y1 - m_, zc(y1 - m_) + 40), (xx - 3, y1 - m_, zc(y1 - m_) + 40)],
             [(xx - 3, y0 + m_, zc(y0 + m_) + 41.5), (xx + 3, y0 + m_, zc(y0 + m_) + 41.5),
              (xx + 3, y1 - m_, zc(y1 - m_) + 41.5), (xx - 3, y1 - m_, zc(y1 - m_) + 41.5)],
             M["pvline"], C["PanelSurya"], cap_top=True)
    for k in range(1, 10):  # garis sel horizontal
        yy = y0 + m_ + k * (y1 - y0 - 2 * m_) / 10
        loft(f"pv_bar_h{pi}_{k}",
             [(x0 + m_, yy - 2.5, zc(yy) + 40), (x1 - m_, yy - 2.5, zc(yy) + 40),
              (x1 - m_, yy + 2.5, zc(yy) + 40), (x0 + m_, yy + 2.5, zc(yy) + 40)],
             [(x0 + m_, yy - 2.5, zc(yy) + 41.2), (x1 - m_, yy - 2.5, zc(yy) + 41.2),
              (x1 - m_, yy + 2.5, zc(yy) + 41.2), (x0 + m_, yy + 2.5, zc(yy) + 41.2)],
             M["pvline"], C["PanelSurya"], cap_top=True)
    # junction box di sisi belakang panel
    jb = box(f"pv_jbox_{pi}", (x0 + x1) / 2 - 70, y1 - 220, zc(y1 - 220) - 40, (x0 + x1) / 2 + 70, y1 - 120, zc(y1 - 120) - 5, M["dark"], C["PanelSurya"], bevel=2)
    jb.rotation_euler = (math.radians(15), 0, 0)
pipe("pv_kabel", [(900, 780, 2185), (930, 800, 2150), (1880, 800, 1500), (1880, 780, 700), (1500, 780, 430), (860, 640, 400)], 7, M["hose"], C["PanelSurya"])

# ── HOPPER ────────────────────────────────────────────────────────
loft("hopper", rect(260, 400, 120, 120, 1258), rect(260, 400, 380, 380, 1500), M["steel"], C["Hopper"], thickness=2)
loft("hopper_bibir", rect(260, 400, 380, 380, 1500), rect(260, 400, 420, 420, 1516), M["steel"], C["Hopper"], thickness=2)
box("hopper_brace1", 70, 396, 1250, 450, 404, 1262, M["frame"], C["Hopper"], bevel=1)
text3d("hopper_label", "MEGURU", (260, 216, 1400), 46, M["aqua"], C["Hopper"], rot=(math.radians(104), 0, 0))

# ── PRE-CLEANING ──────────────────────────────────────────────────
loft("tangki_cuci", rect(260, 400, 400, 400, 840), rect(260, 400, 400, 400, 1258), M["steel"], C["PreCleaning"], thickness=2.5)
box("tutup_cuci", 60, 200, 1258, 460, 600, 1272, M["steel"], C["PreCleaning"], bevel=2)
cyl("engsel_tutup", "x", (600, 1272), 8, 70, 450, M["alu"], C["PreCleaning"], verts=20)
cyl("spray_bar", "x", (560, 1225), 12, 70, 450, M["alu"], C["PreCleaning"], verts=28)
for xx in (120, 190, 260, 330, 400):
    cyl(f"nozzle_{xx}", "z", (xx, 560), 7, 1200, 1225, M["alu"], C["PreCleaning"], verts=18, r2=3)
cyl("pipa_naik", "z", (150, 620), 12, 560, 1225, M["alu"], C["PreCleaning"], verts=24)
pipe("selang_pompa", [(150, 620, 560), (200, 640, 520), (900, 640, 560), (1105, 560, 600)], 11, M["hose"], C["PreCleaning"])
cyl("drain", "z", (260, 400), 16, 790, 845, M["alu"], C["PreCleaning"], verts=20)
pipe("selang_drain", [(260, 400, 800), (260, 480, 700), (700, 560, 620), (1030, 480, 560)], 12, M["hose"], C["PreCleaning"])
box("panel_cuci_label", 82, 196, 1100, 200, 200, 1150, M["label"], C["PreCleaning"], bevel=0.5)

# ── SHREDDER ──────────────────────────────────────────────────────
box("shredder_body", 520, 250, 1040, 860, 550, 1300, M["teal"], C["Shredder"], bevel=4)
loft("shredder_throat", rect(690, 400, 200, 180, 1300), rect(690, 400, 300, 260, 1400), M["teal"], C["Shredder"], thickness=2.5)
box("shredder_plate", 516, 246, 1044, 524, 554, 1296, M["steel"], C["Shredder"], bevel=1)
for (bx, bz) in ((545, 1070), (545, 1270), (835, 1070), (835, 1270)):
    cyl(f"bolt_{bx}_{bz}", "y", (bx, bz), 7, 240, 252, M["alu"], C["Shredder"], verts=16)
# dua poros pisau
for si, sx in enumerate((610, 770)):
    cyl(f"shaft_{si}", "y", (sx, 1170), 18, 240, 560, M["steel"], C["Shredder"], verts=28)
    for k in range(7):
        yy = 275 + k * 42
        cyl(f"blade_{si}_{k}", "y", (sx, 1170), 46, yy, yy + 16, M["steel"], C["Shredder"], verts=8)
        for t in range(4):
            ang = t * math.pi / 2 + (k % 2) * 0.45 + si * 0.8
            tx = sx + math.cos(ang) * 44
            tz = 1170 + math.sin(ang) * 44
            tb = box(f"tooth_{si}_{k}_{t}", tx - 9, yy + 2, tz - 9, tx + 9, yy + 14, tz + 9, M["steel"], C["Shredder"], bevel=1.5)
            tb.rotation_euler = (0, -ang, 0)
        cyl(f"spacer_{si}_{k}", "y", (sx, 1170), 24, yy + 16, yy + 42, M["alu"], C["Shredder"], verts=20)
    cyl(f"bearing_{si}", "y", (sx, 1170), 32, 226, 250, M["alu"], C["Shredder"], verts=24)
    box(f"bearing_blk_{si}", sx - 38, 216, 1132, sx + 38, 250, 1208, M["alu"], C["Shredder"], bevel=2)
# saringan 5 mm
box("saringan", 540, 270, 1044, 840, 530, 1054, M["steel"], C["Shredder"], bevel=1)
# gearmotor
box("gearbox", 560, 300, 880, 820, 500, 1010, M["motor"], C["Shredder"], bevel=3)
cyl("motor_shredder", "x", (400, 940), 62, 820, 1000, M["motor"], C["Shredder"], verts=40)
for k in range(9):
    cyl(f"motor_fin_{k}", "x", (400, 940), 70, 830 + k * 18, 836 + k * 18, M["motor"], C["Shredder"], verts=40)
cyl("motor_cap", "x", (400, 940), 40, 1000, 1030, M["motor"], C["Shredder"], verts=28)
box("terminal_box", 960, 370, 980, 1020, 430, 1020, M["dark"], C["Shredder"], bevel=1.5)
cyl("kopling", "z", (690, 400), 34, 1010, 1042, M["alu"], C["Shredder"], verts=28)
# chute masuk & keluar
loft("chute_in", rect(480, 400, 130, 90, 1330), rect(560, 400, 150, 110, 1400), M["steel"], C["Shredder"], thickness=2)
loft("chute_out", rect(880, 400, 110, 80, 1230), rect(990, 400, 130, 100, 1290), M["steel"], C["Shredder"], thickness=2)
text3d("shredder_label", "SHREDDER", (690, 248, 1090), 30, M["aqua"], C["Shredder"])

# ── EKSTRUDER & HEATER ────────────────────────────────────────────
box("ext_gearbox", 880, 350, 1030, 965, 450, 1130, M["motor"], C["Ekstruder"], bevel=3)
cyl("ext_motor", "y", (922, 1080), 46, 450, 640, M["motor"], C["Ekstruder"], verts=40)
for k in range(7):
    cyl(f"ext_fin_{k}", "y", (922, 1080), 52, 470 + k * 22, 476 + k * 22, M["motor"], C["Ekstruder"], verts=40)
cyl("ext_fan", "y", (922, 1080), 40, 640, 668, M["dark"], C["Ekstruder"], verts=28)
loft("feed_throat", rect(1035, 400, 76, 76, 1105), rect(1035, 400, 170, 170, 1275), M["steel"], C["Ekstruder"], thickness=2)
cyl("barrel", "x", (400, 1080), 33, 958, 1452, M["steel"], C["Ekstruder"], verts=48)
cyl("barrel_flange", "x", (400, 1080), 52, 950, 966, M["alu"], C["Ekstruder"], verts=36)
for i, hx in enumerate((1010, 1160, 1310)):
    cyl(f"heater_{i}", "x", (400, 1080), 47, hx, hx + 100, M["heater"], C["Ekstruder"], verts=40)
    box(f"heater_clamp_{i}", hx + 40, 392, 1120, hx + 60, 408, 1146, M["alu"], C["Ekstruder"], bevel=1)
    cyl(f"thermo_{i}", "z", (hx + 50, 400), 6, 1120, 1190, M["alu"], C["Ekstruder"], verts=16)
    pipe(f"kabel_thermo_{i}", [(hx + 50, 400, 1186), (hx + 50, 330, 1150), (hx + 40, 300, 1020), (1290, 200, 940), (1330, 120, 900)], 4, M["hose"], C["Ekstruder"])
box("ext_support", 1180, 360, 840, 1260, 440, 1050, M["frame"], C["Ekstruder"], bevel=2)
text3d("ext_label", "160-230 °C", (1210, 352, 1145), 24, M["label"], C["Ekstruder"])

# ── NOZZLE, PENDINGIN, PULLER, SPOOL ─────────────────────────────
cyl("die_holder", "x", (400, 1080), 50, 1452, 1470, M["alu"], C["NozzleSpool"], verts=36)
cyl("nozzle", "x", (400, 1080), 32, 1470, 1516, M["steel"], C["NozzleSpool"], verts=36, r2=11)
cyl("filamen", "x", (400, 1080), 5, 1516, 1690, M["filament"], C["NozzleSpool"], verts=16)
box("trough", 1540, 340, 900, 1720, 460, 975, M["white"], C["NozzleSpool"], bevel=3)
box("trough_air", 1548, 348, 908, 1712, 452, 962, M["water"], C["NozzleSpool"], bevel=1)
for xx in (1560, 1700):
    box(f"trough_kaki_{xx}", xx - 10, 380, 840, xx + 10, 420, 900, M["frame"], C["NozzleSpool"], bevel=1)
for z in (1058, 1102):
    cyl(f"roller_{z}", "y", (1600, z), 17, 340, 460, M["alu"], C["NozzleSpool"], verts=32)
    cyl(f"roller_shaft_{z}", "y", (1600, z), 6, 320, 480, M["steel"], C["NozzleSpool"], verts=16)
box("puller_frame", 1575, 320, 980, 1625, 470, 1130, M["frame"], C["NozzleSpool"], bevel=2)
box("puller_motor", 1560, 300, 1040, 1600, 340, 1090, M["motor"], C["NozzleSpool"], bevel=2)
cyl("spool_core", "y", (1760, 1170), 26, 356, 444, M["dark"], C["NozzleSpool"], verts=28)
cyl("spool_filamen", "y", (1760, 1170), 88, 372, 428, M["filament"], C["NozzleSpool"], verts=56)
for yy in (360, 430):
    cyl(f"spool_flange_{yy}", "y", (1760, 1170), 101, yy, yy + 10, M["dark"], C["NozzleSpool"], verts=56)
box("spool_stand", 1745, 385, 860, 1775, 415, 1150, M["frame"], C["NozzleSpool"], bevel=2)
box("spool_base", 1700, 350, 840, 1820, 450, 862, M["frame"], C["NozzleSpool"], bevel=2)
cyl("spool_axle", "y", (1760, 1170), 12, 340, 460, M["steel"], C["NozzleSpool"], verts=20)
# cetakan cadangan (die lembaran & batang) tergantung di rak
for i, xx in enumerate((1180, 1260)):
    cyl(f"die_spare_{i}", "y", (xx, 620), 48, 700, 716, M["alu"], C["NozzleSpool"], verts=32)

# ── TIMBANGAN DIGITAL ─────────────────────────────────────────────
box("scale_base", 1530, 540, 840, 1830, 780, 862, M["white"], C["Timbangan"], bevel=3)
box("scale_plate", 1545, 555, 862, 1815, 765, 876, M["steel"], C["Timbangan"], bevel=2)
box("scale_disp", 1560, 516, 845, 1700, 542, 905, M["white"], C["Timbangan"], bevel=3)
box("scale_screen", 1575, 512, 858, 1685, 518, 892, M["lcd"], C["Timbangan"], bevel=0.5)
box("produk_tray", 1580, 590, 876, 1780, 740, 880, M["aqua"], C["Timbangan"], bevel=1)

# ── PANEL KONTROL ─────────────────────────────────────────────────
box("panel_box", 1120, 0, 860, 1410, 95, 1010, M["white"], C["PanelKontrol"], bevel=4)
box("panel_door", 1124, -6, 864, 1406, 2, 1006, M["white"], C["PanelKontrol"], bevel=3)
box("panel_lcd", 1145, -9, 890, 1268, -3, 966, M["lcd"], C["PanelKontrol"], bevel=1)
box("panel_lcd_bezel", 1140, -7, 885, 1273, -2, 971, M["dark"], C["PanelKontrol"], bevel=1)
cyl("estop_base", "y", (1370, 950), 30, -8, -2, M["yellow"], C["PanelKontrol"], verts=32)
cyl("estop", "y", (1370, 950), 22, -28, -8, M["red"], C["PanelKontrol"], verts=32)
for (bx, bz, mm_) in ((1305, 905, M["green"]), (1345, 905, M["dark"]), (1305, 870, M["aqua"])):
    cyl(f"btn_{bx}_{bz}", "y", (bx, bz), 11, -16, -6, mm_, C["PanelKontrol"], verts=24)
for k in range(6):
    box(f"louver_{k}", 1290, -8, 990 - k * 9, 1400, -4, 994 - k * 9, M["dark"], C["PanelKontrol"], bevel=0.4)
cyl("cable_gland", "z", (1160, 60), 12, 840, 862, M["alu"], C["PanelKontrol"], verts=20)
pipe("kabel_panel", [(1160, 60, 845), (1170, 90, 780), (1100, 300, 700), (940, 470, 560), (860, 520, 470)], 9, M["hose"], C["PanelKontrol"])
text3d("panel_brand", "MEGURU", (1200, -10, 990), 22, M["teal"], C["PanelKontrol"])

# ── KELISTRIKAN (baterai, MPPT, inverter) ────────────────────────
box("battery", 80, 250, 180, 480, 650, 430, M["dark"], C["Kelistrikan"], bevel=4)
box("battery_label", 110, 246, 250, 450, 250, 370, M["label"], C["Kelistrikan"], bevel=0.5)
for (bx, mm_) in ((140, M["red"]), (420, M["dark"])):
    cyl(f"term_{bx}", "z", (bx, 330), 15, 430, 452, M["copper"], C["Kelistrikan"], verts=20)
    cyl(f"term_cap_{bx}", "z", (bx, 330), 19, 452, 460, mm_, C["Kelistrikan"], verts=20)
pipe("kabel_baterai", [(140, 330, 455), (300, 300, 500), (560, 340, 430)], 10, M["hose"], C["Kelistrikan"])
box("mppt", 530, 280, 180, 830, 420, 385, M["white"], C["Kelistrikan"], bevel=3)
for k in range(8):
    box(f"mppt_fin_{k}", 556 + k * 34, 262, 200, 566 + k * 34, 282, 365, M["alu"], C["Kelistrikan"], bevel=0.8)
box("mppt_disp", 560, 276, 300, 680, 282, 345, M["lcd"], C["Kelistrikan"], bevel=0.5)
box("inverter", 530, 460, 180, 830, 640, 420, M["white"], C["Kelistrikan"], bevel=3)
cyl("inv_fan", "y", (760, 300), 42, 452, 462, M["dark"], C["Kelistrikan"], verts=32)
box("inv_disp", 560, 452, 330, 700, 458, 392, M["lcd"], C["Kelistrikan"], bevel=0.5)
box("busbar_box", 860, 250, 180, 980, 400, 300, M["dark"], C["Kelistrikan"], bevel=2)
pipe("kabel_ac", [(830, 560, 300), (1000, 690, 300), (1400, 740, 330), (1800, 750, 470)], 9, M["hose"], C["Kelistrikan"])

# ── AIR ───────────────────────────────────────────────────────────
cyl("tangki_air", "z", (1150, 430), 168, 182, 520, M["white"], C["Air"], verts=56)
cyl("tangki_tutup", "z", (1150, 430), 52, 520, 552, M["aqua"], C["Air"], verts=32)
cyl("tangki_level", "z", (1150, 430), 170, 300, 310, M["aqua"], C["Air"], verts=56)
cyl("pompa", "z", (1300, 300), 30, 182, 260, M["motor"], C["Air"], verts=28)
box("pompa_base", 1260, 260, 180, 1340, 340, 190, M["frame"], C["Air"], bevel=1)
box("filter", 1010, 250, 300, 1070, 310, 430, M["glass"], C["Air"], bevel=2)

# ── LANTAI & KAMERA ───────────────────────────────────────────────
bpy.ops.mesh.primitive_plane_add(size=14, location=(0.95, 0.4, 0))
floor = bpy.context.object
floor.name = "lantai"
floor.is_shadow_catcher = True

world = bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.72, 0.80, 0.84, 1)
bg.inputs[1].default_value = 0.42

def add_light(name, kind, loc, energy, size=3.0, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    if kind == "AREA":
        ld.size = size
    if kind == "SUN":
        ld.angle = math.radians(3)
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o

add_light("key", "AREA", (-2.2, -3.0, 3.4), 330, 4.5, (math.radians(52), 0, math.radians(-35)))
add_light("fill", "AREA", (4.2, -2.6, 2.2), 130, 4.5, (math.radians(70), 0, math.radians(58)))
add_light("rim", "AREA", (2.0, 3.6, 3.0), 170, 3.5, (math.radians(-55), 0, math.radians(20)))
add_light("sun", "SUN", (0, 0, 6), 0.9, rot=(math.radians(35), math.radians(12), math.radians(-40)))

target = bpy.data.objects.new("target", None)
bpy.context.scene.collection.objects.link(target)
target.location = (0.95, 0.4, 1.0)

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 58
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.scene.collection.objects.link(cam)
tr = cam.constraints.new("TRACK_TO")
tr.target = target
bpy.context.scene.camera = cam


def shot(name, az, el, dist, focus=(0.95, 0.4, 1.0), lens=58):
    target.location = focus
    cam_data.lens = lens
    a, e = math.radians(az), math.radians(el)
    cam.location = (focus[0] + dist * math.cos(e) * math.sin(a),
                    focus[1] - dist * math.cos(e) * math.cos(a),
                    focus[2] + dist * math.sin(e))
    bpy.context.scene.render.filepath = os.path.join(REN, name)
    bpy.ops.render.render(write_still=True)
    print("render ->", name)


# ── Setting render ────────────────────────────────────────────────
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 24 if QUICK else SAMPLES
sc.cycles.use_denoising = True
sc.cycles.sample_clamp_direct = 8.0
sc.cycles.sample_clamp_indirect = 3.0
sc.cycles.blur_glossy = 1.5
sc.cycles.max_bounces = 6
sc.render.resolution_x = RES_X
sc.render.resolution_y = int(RES_X * 0.75)
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = -0.55

prefs = bpy.context.preferences.addons["cycles"].preferences
for dtype in ("OPTIX", "CUDA", "NONE"):
    try:
        prefs.compute_device_type = dtype
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == dtype]
        if gpus:
            for d in prefs.devices:
                d.use = d.type in (dtype, "CPU")
            sc.cycles.device = "GPU"
            print("GPU:", dtype, [d.name for d in gpus])
            break
    except TypeError:
        continue

# ── Ekspor ────────────────────────────────────────────────────────
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(EXP, "MEGURU.blend"))
try:
    bpy.ops.export_scene.gltf(filepath=os.path.join(EXP, "MEGURU.glb"), export_format="GLB", use_visible=True)
    print("glb ok")
except Exception as e:
    print("glb gagal:", e)
try:
    bpy.ops.wm.obj_export(filepath=os.path.join(EXP, "MEGURU.obj"), export_materials=True)
    print("obj ok")
except Exception as e:
    print("obj gagal:", e)
try:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_mesh.stl(filepath=os.path.join(EXP, "MEGURU.stl"), use_selection=True)
    bpy.ops.object.select_all(action="DESELECT")
    print("stl ok")
except Exception as e:
    print("stl gagal:", e)

# ── Render ────────────────────────────────────────────────────────
shot("meguru_hero_kanan", 38, 18, 5.4)
shot("meguru_depan_kiri", -42, 15, 5.4)
shot("meguru_belakang", 158, 20, 5.4)
shot("meguru_detail_ekstruder", 22, 10, 1.75, focus=(1.20, 0.40, 1.10), lens=70)
shot("meguru_detail_panel", -8, 12, 1.25, focus=(1.26, 0.05, 0.94), lens=65)
shot("meguru_detail_shredder", 55, 16, 1.85, focus=(0.69, 0.40, 1.19), lens=70)
hidden = [bpy.data.objects[n] for n in ("shredder_body", "shredder_plate") if n in bpy.data.objects]
for o in hidden:
    o.hide_render = True
shot("meguru_potongan_shredder", 40, 14, 1.35, focus=(0.69, 0.40, 1.17), lens=72)
for o in hidden:
    o.hide_render = False
shot("meguru_atas", 30, 62, 5.0)

# exploded view
for cname, offset in (("PanelSurya", (0, 0.10, 1.45)), ("Hopper", (-0.30, 0, 0.95)), ("PreCleaning", (-0.95, 0, 0.30)),
                      ("Shredder", (0, 0, 0.62)), ("Ekstruder", (0.15, -0.55, 0.30)), ("NozzleSpool", (0.95, 0, 0.18)),
                      ("Timbangan", (0.55, 0.70, 0.10)), ("PanelKontrol", (0, -1.05, 0.10)),
                      ("Kelistrikan", (-0.75, -0.55, -0.35)), ("Air", (0.45, -0.75, -0.35))):
    for o in C[cname].objects:
        o.location = Vector(o.location) + Vector(offset)
shot("meguru_exploded", 34, 14, 7.6, focus=(0.95, 0.25, 1.15), lens=54)
print("SELESAI")
