"""
MEGURU app2 — ikon 3D & dekorasi (registry @asset) + loop animasi mulus.

  blender -b --factory-startup -P cad/blender/app_assets/icons.py -- still [nama ...]
  blender -b --factory-startup -P cad/blender/app_assets/icons.py -- anim  [nama ...]

still → build/still/<nama>.png (transparan, 512 px)
anim  → build/anim/<nama>/f_0000.png … (transparan, 288 px, frame terakhir = frame pertama + 1 langkah)
Lalu jalankan: python cad/blender/app_assets/pack.py
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L  # noqa: E402
from lib import M, cyl, rbox, sphere, torus, lathe, pipe, helix, gear, drop, pellet, empty, mat, frame  # noqa: E402

ASSETS = {}


def asset(name, res=512, samples=64):
    def deco(fn):
        ASSETS[name] = (fn, res, samples)
        return fn
    return deco


def group(name="grup", rot=(0, 0, 0)):
    return empty(name, rot=rot)


def parent_all(pe):
    for o in list(bpy.context.scene.objects):
        if o is not pe and o.parent is None and o.type in ("MESH", "CURVE"):
            o.parent = pe


# ═══ TAHAP PROSES ═══════════════════════════════════════════════════
@asset("hopper")  # corong input + serpihan plastik
def a_hopper():
    m = M()
    lathe([(0.25, -0.9), (0.3, -0.9), (0.32, -0.4), (1.15, 0.55), (1.22, 0.62), (1.2, 0.7), (1.08, 0.66), (0.26, -0.35), (0.22, -0.85)],
          m["white"], sub=1, name="corong")
    torus(1.2, 0.05, m["blue_flat"], (0, 0, 0.66))
    cyl(0.33, 0.35, m["blue"], (0, 0, -1.05), bevel=0.05)
    rnd = random.Random(3)
    for i in range(9):
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(0.1, 0.75)
        mm = [m["blue_flat"], m["sky"], m["white"], m["warn"]][i % 4]
        rbox(0.32, 0.22, 0.05, 0.02, mm, (r * math.cos(a), r * math.sin(a), 0.55 + rnd.uniform(0, 0.75)),
             (rnd.uniform(0, 90), rnd.uniform(0, 90), rnd.uniform(0, 180)), name="serpih")
    frame(24, 20)


@asset("wash")  # bak cuci + air + gelembung
def a_wash():
    m = M()
    rbox(2.2, 1.5, 1.0, 0.28, m["white"], (0, 0, 0), name="bak")
    rbox(1.95, 1.25, 0.12, 0.1, m["water"], (0, 0, 0.42), name="air")
    for x, y, z, r in ((-0.5, 0.1, 0.7, 0.2), (0.15, -0.2, 0.85, 0.14), (0.55, 0.25, 0.68, 0.24), (-0.1, 0.35, 1.15, 0.1)):
        sphere(r, m["sky"] if r > 0.15 else m["white"], (x, y, z), name="gelembung")
    drop(0.22, m["blue"], (0.95, -0.4, 1.3))
    drop(0.15, m["sky"], (-0.9, -0.5, 1.45))
    pipe([(-1.2, 0.0, 1.5), (-0.9, 0, 1.75), (-0.4, 0, 1.75)], 0.07, m["chrome"])
    frame(26, 22)


@asset("shredder")  # dua poros pisau berlawanan
def a_shredder():
    m = M()
    rbox(2.3, 1.7, 0.35, 0.12, m["white"], (0, 0, -0.75), name="dudukan")
    for k, y in enumerate((-0.38, 0.38)):
        sh = group(f"poros_{k}", rot=(0, 90, 0))
        sh.location = (0, y, 0)
        cyl(0.09, 2.1, m["steel"], parent=sh)
        for j in range(6):
            g = gear(7, 0.34, 0.16, m["blue_flat"] if j % 2 == 0 else m["sky"], (0, 0, -0.8 + j * 0.32),
                     (0, 0, 25 * j + 12 * k), tooth=0.13, parent=sh)
    frame(30, 26)


@asset("heater")  # pita pemanas + pendar oranye + termometer
def a_heater():
    m = M()
    cyl(0.45, 2.4, m["steel"], (0, 0, 0), (0, 90, 0), name="barrel")
    for x in (-0.6, 0.0, 0.6):
        cyl(0.62, 0.42, m["white"], (x, 0, 0), (0, 90, 0), bevel=0.06, name="pita")
        torus(0.63, 0.035, m["hot"], (x, 0, 0), (0, 90, 0))
    lathe([(0, 0), (0.22, 0.02), (0.24, 0.2), (0.11, 0.38), (0.11, 1.35), (0.08, 1.45), (0, 1.47)], m["glass"],
          loc=(0.95, -0.55, 0.45), name="termo")
    cyl(0.06, 0.9, m["hot"], (0.95, -0.55, 0.95))
    sphere(0.17, m["hot"], (0.95, -0.55, 0.6))
    frame(24, 18)


@asset("extruder")  # tabung transparan dengan ulir screw
def a_extruder():
    m = M()
    cyl(0.48, 2.6, m["glass"], (0, 0, 0), (0, 90, 0), name="tabung")
    cyl(0.12, 2.6, m["steel"], (0, 0, 0), (0, 90, 0))
    helix(0.24, 0.32, 7, 0.11, m["blue_flat"], z0=-1.15, axis="X")
    lathe([(0.5, 0), (0.55, 0.05), (0.3, 0.45), (0.1, 0.55), (0, 0.55)], m["white"], loc=(1.3, 0, 0), rot=(0, 90, 0), name="nozel")
    pipe([(1.9, 0, 0), (2.2, 0, -0.1), (2.4, 0, -0.5)], 0.06, m["hot"])
    rbox(0.8, 0.8, 0.9, 0.15, m["white"], (-1.6, 0, 0), name="motor")
    pe = group("miring", rot=(0, -28, 0))
    parent_all(pe)
    frame(30, 18)


@asset("filament")  # gulungan filamen 1,75 mm (keluaran die)
def a_filament():
    m = M()
    pe = group("spool", rot=(90, 0, 48))
    cyl(1.2, 0.08, m["white"], (0, 0, -0.5), parent=pe, bevel=0.03)
    cyl(1.2, 0.08, m["white"], (0, 0, 0.5), parent=pe, bevel=0.03)
    cyl(0.5, 1.0, m["ice"], parent=pe)
    cyl(0.25, 1.1, m["chrome"], parent=pe)
    # lilitan filamen: cincin di sepanjang lebar spool
    for z in (-0.33, -0.16, 0.0, 0.16, 0.33):
        torus(1.06, 0.07, m["blue"], (0, 0, z), parent=pe, seg=72, rseg=12)
    pipe([(1.05, -0.35, 0.3), (1.5, -0.6, 0.0), (1.7, -0.9, -0.6)], 0.045, m["blue"])
    frame(26, 16)


@asset("sheet")  # tumpukan lembaran 100 × 3 mm
def a_sheet():
    m = M()
    for i, mm in enumerate((m["sky"], m["white"], m["blue_flat"], m["ice"])):
        rbox(2.0, 1.3, 0.12, 0.05, mm, (0.05 * i, -0.04 * i, i * 0.17), (0, 0, 4 * i), name="lembar")
    frame(30, 30)


@asset("rod")  # batang padat Ø20 mm
def a_rod():
    m = M()
    for i, (y, mm) in enumerate(((-0.45, m["blue"]), (0.0, m["white"]), (0.45, m["sky"]))):
        cyl(0.2, 2.4, mm, (0, y, 0.2 * (i == 1)), (0, 90, 0), bevel=0.05)
    frame(30, 24)


@asset("scale")  # timbangan digital + tumpukan pelet
def a_scale():
    m = M()
    rbox(2.2, 1.8, 0.35, 0.14, m["white"], (0, 0, 0), name="badan")
    rbox(1.9, 1.5, 0.08, 0.04, m["ice"], (0, 0, 0.22), name="piring")
    rbox(0.9, 0.06, 0.28, 0.04, m["navy"], (0, -0.9, 0.0), name="layar")
    rbox(0.6, 0.02, 0.12, 0.02, m["glow"], (0, -0.935, 0.0))
    rnd = random.Random(7)
    for i in range(26):
        a, r = rnd.uniform(0, 6.28), rnd.uniform(0, 0.55) ** 0.8
        h = 0.35 + (0.55 - r) * 0.9
        pellet([m["blue_flat"], m["sky"], m["white"]][i % 3], (r * math.cos(a), r * math.sin(a), 0.3 + rnd.uniform(0.05, h)),
               (rnd.uniform(0, 180), rnd.uniform(0, 180), 0), s=0.13)
    frame(26, 26)


@asset("solar")  # panel surya miring + matahari
def a_solar():
    m = M()
    pe = group("panel", rot=(38, 0, 0))
    rbox(2.6, 1.7, 0.08, 0.04, m["chrome"], parent=pe, name="bingkai")
    for i in range(4):
        for j in range(3):
            rbox(0.58, 0.5, 0.04, 0.02, m["deep"], (-0.96 + i * 0.64, -0.55 + j * 0.55, 0.05), parent=pe, name="sel")
    cyl(0.07, 1.0, m["steel"], (0, 0.2, -0.75))
    rbox(0.9, 0.6, 0.1, 0.05, m["white"], (0, 0.2, -1.28))
    sphere(0.42, mat("matahari", "#FFC24A", 0.25, coat=1.0, emit="#FFB020", emit_str=0.8), (1.35, 0.6, 1.3))
    frame(20, 24)


@asset("battery")  # baterai dengan bar isi daya
def a_battery():
    m = M()
    rbox(1.2, 0.9, 2.0, 0.22, mat("tabung", "#DDEBFF", 0.12, coat=1.0, alpha=0.4), (0, 0, 0), name="badan")
    rbox(0.5, 0.4, 0.2, 0.08, m["white"], (0, 0, 1.08), name="kutub")
    for i in range(3):
        rbox(0.92, 0.62, 0.5, 0.1, m["ok"], (0, 0, -0.66 + i * 0.6), name="sel")
    rbox(0.2, 0.05, 0.6, 0.02, m["white"], (0, -0.47, 0.1), (0, 0, 0), name="petir")
    frame(28, 16)


@asset("bell")  # notifikasi
def a_bell():
    m = M()
    lathe([(0, 0.15), (1.0, 0.1), (1.12, 0.0), (1.05, 0.2), (0.82, 0.5), (0.72, 1.2), (0.55, 1.62), (0.25, 1.78), (0, 1.8)],
          m["blue"], solid=0.05, name="lonceng")
    sphere(0.24, m["white"], (0, 0, -0.08))
    torus(0.16, 0.06, m["chrome"], (0, 0, 1.92), (90, 0, 0))
    sphere(0.28, m["red"], (0.9, -0.3, 1.5))
    frame(25, 16)


@asset("wrench")  # perawatan: kunci pas + gir
def a_wrench():
    m = M()
    pe = group("kunci", rot=(0, 0, 0))
    rbox(2.4, 0.36, 0.16, 0.08, m["blue_flat"], (0, 0, 0), parent=pe, name="gagang")
    hd = torus(0.4, 0.17, m["blue"], (1.35, 0, 0), arc=math.radians(280), parent=pe)
    hd.rotation_euler = (0, 0, math.radians(40))
    cyl(0.32, 0.18, m["blue"], (-1.3, 0, 0), parent=pe)
    pe.rotation_euler = (math.radians(70), 0, math.radians(35))
    gear(10, 0.62, 0.22, m["white"], (-0.2, 0.6, -0.55), (70, 0, 10), tooth=0.16)
    cyl(0.22, 0.26, m["sky"], (-0.2, 0.6, -0.55), (70, 0, 10))
    frame(18, 14)


@asset("recipe")  # resep proses: clipboard + labu
def a_recipe():
    m = M()
    rbox(1.6, 0.12, 2.1, 0.12, m["white"], (0, 0, 0), name="papan")
    rbox(0.7, 0.16, 0.25, 0.08, m["blue"], (0, 0, 1.05), name="klip")
    for i, w in enumerate((1.0, 0.8, 1.05, 0.6)):
        rbox(w, 0.04, 0.1, 0.05, m["sky"] if i else m["blue_flat"], (-0.5 + w / 2 - 0.05, -0.08, 0.55 - i * 0.35))
    lathe([(0, 0), (0.42, 0.0), (0.46, 0.06), (0.4, 0.3), (0.13, 0.62), (0.12, 0.9), (0.15, 0.95), (0, 0.95)], m["glass"],
          loc=(0.75, -0.45, -1.05), name="labu")
    lathe([(0, 0.02), (0.38, 0.03), (0.33, 0.28), (0, 0.28)], m["water"], loc=(0.75, -0.45, -1.05))
    frame(22, 12)


@asset("leaf")  # dampak lingkungan
def a_leaf():
    m = M()
    green = m["ok"]
    for (sx, sy, sz, curl), loc, rot in (((1.6, 0.75, 0.14, 0.35), (0, 0, 0), (35, -20, 35)),
                                          ((1.0, 0.48, 0.1, 0.22), (1.0, 0.3, -0.7), (40, 10, -30))):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1)
        for v in bm.verts:
            x, y, z = v.co
            pinch = max(0.0, 1 - abs(x)) ** 0.6
            v.co = Vector((x * sx, y * sy * pinch, z * sz + (x * x) * curl))
        L.mk(bm, "daun", green, loc, rot)
    drop(0.22, m["blue"], (-1.1, -0.5, 0.7))
    frame(10, 24)


@asset("recycle")  # tiga panah melingkar
def a_recycle():
    m = M()
    pe = group("cincin", rot=(62, 0, 0))
    for i in range(3):
        a0 = 2 * math.pi * i / 3
        mm = m["blue"] if i != 1 else m["sky"]
        ob = torus(1.1, 0.2, mm, arc=math.radians(95), parent=pe)
        ob.rotation_euler = (0, 0, a0)
        a1 = a0 + math.radians(95)
        tip = Vector((1.1 * math.cos(a1), 1.1 * math.sin(a1), 0))
        tang = Vector((-math.sin(a1), math.cos(a1), 0))
        cone = cyl(0.42, 0.55, mm, tip + tang * 0.2, r2=0.0, seg=40, parent=pe)
        cone.rotation_euler = tang.to_track_quat("Z", "Y").to_euler()
    frame(0, 10)


@asset("chart")  # produksi
def a_chart():
    m = M()
    rbox(2.8, 1.2, 0.2, 0.08, m["white"], (0, 0, 0))
    for i, (h, mm) in enumerate(((0.8, m["sky"]), (1.5, m["blue"]), (1.1, m["sky"]), (2.1, m["deep"]))):
        rbox(0.42, 0.42, h, 0.14, mm, (-0.99 + i * 0.66, 0, 0.1 + h / 2))
    frame(28, 18)


@asset("control")  # kontrol: kenop + slider
def a_control():
    m = M()
    rbox(2.6, 1.8, 0.3, 0.2, m["white"], (0, 0, 0), name="panel")
    cyl(0.55, 0.35, m["ice"], (-0.55, 0, 0.3), bevel=0.06)
    cyl(0.42, 0.42, m["blue"], (-0.55, 0, 0.45), bevel=0.08)
    rbox(0.08, 0.32, 0.06, 0.02, m["white"], (-0.55, -0.22, 0.68))
    for i, p in enumerate((0.2, -0.25)):
        rbox(0.12, 1.3, 0.05, 0.03, m["ice"], (0.55 + i * 0.45, 0, 0.17))
        rbox(0.3, 0.24, 0.2, 0.08, m["blue_flat"] if i == 0 else m["sky"], (0.55 + i * 0.45, p, 0.27))
    sphere(0.1, m["glow"], (-1.05, -0.65, 0.2))
    frame(24, 34)


@asset("gauge")  # dashboard: pengukur
def a_gauge():
    m = M()
    cyl(1.2, 0.3, m["white"], (0, 0, 0), (75, 0, 0), bevel=0.1, name="badan")
    torus(1.0, 0.08, m["ice"], (0, -0.18, 0), (75, 0, 0), arc=math.radians(240)).rotation_euler = (math.radians(75), math.radians(0), 0)
    arc = torus(1.0, 0.1, m["blue"], (0, -0.2, 0), arc=math.radians(150))
    arc.rotation_euler = (math.radians(75), 0, math.radians(15))
    nd = group("jarum", rot=(75, 0, 0))
    nd.location = (0, -0.25, 0)
    rbox(0.1, 0.06, 0.85, 0.03, m["navy"], (0, 0, 0.38), (0, 0, 0), parent=nd)
    nd.rotation_euler = (math.radians(-15), math.radians(-40), 0)
    sphere(0.16, m["navy"], (0, -0.28, 0))
    frame(14, 10)


@asset("user")
def a_user():
    m = M()
    sphere(0.62, m["white"], (0, 0, 1.15))
    lathe([(0, 0), (1.05, 0), (1.1, 0.08), (1.0, 0.5), (0.7, 0.85), (0, 0.9)], m["blue"], name="bahu")
    frame(22, 12)


@asset("phone")  # platform aplikasi
def a_phone():
    m = M()
    rbox(1.3, 0.14, 2.5, 0.2, m["white"], (0, 0, 0), name="ponsel")
    rbox(1.12, 0.04, 2.25, 0.12, m["ice"], (0, -0.07, 0), name="layar")
    rbox(0.8, 0.03, 0.55, 0.08, m["blue"], (0, -0.1, 0.6))
    for i in range(3):
        rbox(0.25, 0.03, 0.25 + 0.15 * i, 0.04, m["sky"], (-0.3 + 0.3 * i, -0.1, -0.55 + 0.075 * i))
    sphere(0.22, m["glow"], (0.85, -0.3, 1.15))
    frame(28, 10)


@asset("bottle")  # panduan pemilahan: botol + segitiga resin
def a_bottle():
    m = M()
    lathe([(0, 0), (0.5, 0), (0.56, 0.08), (0.56, 1.4), (0.4, 1.75), (0.2, 1.95), (0.2, 2.15), (0, 2.15)],
          mat("botol", "#CFE3FF", 0.12, coat=1.0, alpha=0.55), name="botol")
    cyl(0.24, 0.22, m["blue"], (0, 0, 2.2), bevel=0.04)
    tri = torus(0.38, 0.06, m["blue_flat"], (0, -0.6, 0.75), (90, 0, 0), seg=3, rseg=12)
    sphere(0.12, m["blue"], (0, -0.62, 0.75))
    frame(18, 8)


@asset("co2")  # awan CO₂ dihindari
def a_co2():
    m = M()
    for x, z, r in ((-0.7, 0, 0.6), (0, 0.25, 0.8), (0.75, 0.0, 0.62), (0.3, -0.25, 0.5), (-0.3, -0.25, 0.5)):
        sphere(r, m["white"], (x, 0, z))
    sphere(0.28, m["ok"], (1.25, -0.5, 0.75))
    torus(0.28, 0.07, m["sky"], (-1.2, -0.4, 0.8), (90, 0, 0))
    frame(10, 8)


@asset("coin")  # nilai ekonomi
def a_coin():
    m = M()
    gold = mat("emas", "#F5B83D", 0.22, metal=1.0)
    for i in range(4):
        cyl(0.9, 0.18, gold, (0.06 * i, 0, i * 0.2), bevel=0.05)
    c = cyl(0.9, 0.18, gold, (1.1, -0.5, 0.6), (75, 0, 20), bevel=0.05)
    torus(0.6, 0.05, m["white"], (1.1, -0.6, 0.6), (75, 0, 20))
    frame(24, 20)


@asset("blueprint")  # rancangan mesin
def a_blueprint():
    m = M()
    rbox(2.2, 1.6, 0.06, 0.03, m["deep"], (0, 0, 0), (0, 0, 0), name="kertas")
    for i in range(4):
        rbox(1.6 - i * 0.3, 0.03, 0.03, 0.01, m["sky"], (0, -0.5 + i * 0.3, 0.05))
    cyl(0.22, 1.9, m["ice"], (0, 0.85, 0.2), (0, 90, 0))
    rbox(0.08, 1.4, 0.08, 0.03, m["white"], (0.6, -0.1, 0.25), (0, 0, 30), name="penggaris")
    frame(24, 40)


@asset("shield")  # status aman
def a_shield():
    m = M()
    bm = bmesh.new()
    pts = [(0, 1.2), (0.95, 0.85), (0.9, -0.1), (0, -1.15), (-0.9, -0.1), (-0.95, 0.85)]
    top = [bm.verts.new((x, -0.15, z)) for x, z in pts]
    bot = [bm.verts.new((x, 0.15, z)) for x, z in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(len(pts)):
        bm.faces.new((top[i], bot[i], bot[(i + 1) % len(pts)], top[(i + 1) % len(pts)]))
    bm.normal_update()
    ob = L.mk(bm, "perisai", m["blue"], smooth=False)
    L.bev(ob, 0.12, 6)
    L.subsurf(ob, 1)
    pipe([(-0.4, -0.25, 0.05), (-0.08, -0.25, -0.3), (0.45, -0.25, 0.45)], 0.1, m["white"], kind="POLY")
    frame(16, 10)


@asset("loader", 384)  # transisi halaman: cincin daur ulang + pelet
def a_loader():
    m = M()
    torus(1.05, 0.12, m["ice"], (0, 0, 0), (90, 0, 0))
    ob = torus(1.05, 0.13, m["blue"], arc=math.radians(250))
    ob.rotation_euler = (math.radians(90), 0, 0)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.5
        pellet([m["blue_flat"], m["sky"], m["white"]][i], (1.05 * math.cos(a), -0.05, 1.05 * math.sin(a)), (90, 0, 0), s=0.17)
    sphere(0.38, m["white"], (0, 0, 0))
    sphere(0.2, m["glow"], (0, -0.25, 0))
    frame(0, 0)


@asset("emblem", 512, 96)  # merek: ubin heksagon neumorph + panah daur ulang biru
def a_emblem():
    m = M()
    base = cyl(1.25, 0.42, m["white"], (0, 0, 0), (0, 0, 30), seg=6)
    L.bev(base, 0.2, 8, angle=20)
    cyl(1.0, 0.1, m["ice"], (0, 0, 0.2), (0, 0, 30), seg=6)
    for i in range(3):
        a0 = 2 * math.pi * i / 3 + 0.3
        mm = m["blue"] if i != 1 else m["sky"]
        ob = torus(0.62, 0.11, mm, (0, 0, 0.36), arc=math.radians(92))
        ob.rotation_euler = (0, 0, a0)
        a1 = a0 + math.radians(92)
        tip = Vector((0.62 * math.cos(a1), 0.62 * math.sin(a1), 0.36))
        tang = Vector((-math.sin(a1), math.cos(a1), 0))
        cone = cyl(0.23, 0.3, mm, tip + tang * 0.1, r2=0.0, seg=32)
        cone.rotation_euler = tang.to_track_quat("Z", "Y").to_euler()
    sphere(0.17, m["glow"], (0, 0, 0.38))
    frame(0, 58, pad=1.06)


# ═══ DEKORASI ═════════════════════════════════════════════════════
@asset("deco_pellets", 512)
def d_pellets():
    m = M()
    rnd = random.Random(11)
    for i in range(14):
        pellet([m["blue_flat"], m["sky"], m["white"], m["ice"]][i % 4],
               (rnd.uniform(-1.4, 1.4), rnd.uniform(-0.4, 0.4), rnd.uniform(-1.0, 1.0)),
               (rnd.uniform(0, 180), rnd.uniform(0, 180), 0), s=rnd.uniform(0.14, 0.26))
    frame(10, 6)


@asset("deco_torus", 400)
def d_torus():
    m = M()
    torus(1.0, 0.36, m["blue"], rot=(65, 0, 20))
    frame(0, 10)


@asset("deco_ring", 400)
def d_ring():
    m = M()
    torus(1.0, 0.16, m["white"], rot=(70, 0, -15))
    torus(0.62, 0.1, m["sky"], rot=(55, 20, 10))
    frame(0, 10)


@asset("deco_sphere", 320)
def d_sphere():
    m = M()
    sphere(1.0, m["blue"], seg=64)
    frame(0, 0)


@asset("deco_pill", 400)
def d_pill():
    m = M()
    pe = group("pil", rot=(0, 55, 25))
    cyl(0.45, 1.2, m["white"], (0, 0, 0.3), parent=pe)
    sphere(0.45, m["white"], (0, 0, 0.9), parent=pe)
    cyl(0.45, 1.2, m["blue"], (0, 0, -0.9), parent=pe)
    sphere(0.45, m["blue"], (0, 0, -1.5), parent=pe)
    frame(10, 10)


@asset("deco_cube", 400)
def d_cube():
    m = M()
    rbox(1.4, 1.4, 1.4, 0.32, m["ice"], rot=(30, 20, 35))
    frame(10, 10)


# ═══ ANIMASI ══════════════════════════════════════════════════════
# nama: (gerak, amplitudo, sumbu, frame)
MOTION = {
    "hopper": ("swing", 22, "Z", 48), "wash": ("swing", 18, "Z", 48), "shredder": ("shred", 0, "X", 48),
    "heater": ("swing", 20, "Z", 48), "extruder": ("screw", 0, "X", 48), "filament": ("spin", 360, "Y", 64),
    "sheet": ("swing", 18, "Z", 48), "rod": ("swing", 20, "Z", 48), "scale": ("swing", 22, "Z", 48),
    "solar": ("swing", 20, "Z", 48), "battery": ("swing", 22, "Z", 48), "bell": ("ring", 16, "X", 40),
    "wrench": ("swing", 20, "Z", 48), "recipe": ("swing", 20, "Z", 48), "leaf": ("swing", 22, "Z", 48),
    "recycle": ("spin", 120, "RING", 48), "chart": ("swing", 22, "Z", 48), "control": ("swing", 20, "Z", 48),
    "gauge": ("swing", 16, "Z", 48), "user": ("swing", 24, "Z", 48), "phone": ("swing", 24, "Z", 48),
    "bottle": ("spin", 360, "Z", 64), "co2": ("bob", 0, "Z", 48), "coin": ("swing", 24, "Z", 48),
    "blueprint": ("swing", 18, "Z", 48), "shield": ("swing", 26, "Z", 48), "loader": ("spin", 360, "Y", 48),
    "deco_pellets": ("swing", 14, "Z", 64), "deco_torus": ("spin", 360, "Z", 72), "deco_ring": ("spin", 360, "Z", 72),
    "deco_sphere": ("bob", 0, "Z", 48), "deco_pill": ("swing", 26, "Z", 64), "deco_cube": ("spin", 90, "Z", 64),
}
ANIM_RES = 288
TILT_RING = Vector((0, -math.sin(math.radians(62)), math.cos(math.radians(62))))


def _axis(a):
    if a == "RING":
        return TILT_RING
    return {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}[a]


def pose(root, base, size, motion, amp, axis, t):
    s2 = math.sin(2 * math.pi * t)
    q = Quaternion((1, 0, 0, 0))
    loc = base.copy()
    scl = 1.0
    bob = size.z * 0.035 * s2
    if motion == "spin":
        q = Quaternion(_axis(axis), math.radians(amp * t))
    elif motion == "swing":
        q = Quaternion(_axis(axis), math.radians(amp * s2))
        loc.z += bob
    elif motion == "ring":
        q = Quaternion(_axis(axis), math.radians(amp * s2) * (0.6 + 0.4 * abs(s2)))
    elif motion == "bob":
        loc.z += size.z * 0.07 * s2
    elif motion in ("shred", "screw"):
        q = Quaternion(Vector((0, 0, 1)), math.radians(12 * s2))
    root.rotation_quaternion = q
    root.location = loc
    root.scale = (scl, scl, scl)


def inner_motion(name, t):
    """Gerak bagian dalam (poros shredder berputar, ulir ekstruder)."""
    if name == "shredder":
        for k in range(2):
            o = bpy.data.objects.get(f"poros_{k}")
            if o:
                o.rotation_mode = "ZYX"  # Rx·Ry → putar mengelilingi sumbu poros (X dunia)
                o.rotation_euler = (math.radians(360 / 7 * t * (1 if k else -1)), math.radians(90), 0)
    if name == "extruder":
        for o in bpy.context.scene.objects:
            if o.name.startswith("ulir"):
                o.rotation_euler = (math.radians(360 * t), 0, 0)


def run_still(names):
    for name, (fn, res, samples) in ASSETS.items():
        if names and name not in names:
            continue
        L.reset()
        L.setup((res, res), samples)
        fn()
        L.render(os.path.join(L.BUILD, "still", name + ".png"))


def run_anim(names):
    for name in (names or MOTION.keys()):
        if name not in MOTION or name not in ASSETS:
            continue
        fn, _res, _s = ASSETS[name]
        motion, amp, axis, frames = MOTION[name]
        L.reset()
        L.setup((ANIM_RES, ANIM_RES), 24)
        fn()
        cam = bpy.context.scene.camera
        root, size = L.wrap_root()
        cam.data.ortho_scale *= 1.16
        base = root.location.copy()
        seq = os.path.join(L.BUILD, "anim", name)
        os.makedirs(seq, exist_ok=True)
        for f in range(frames):
            p = os.path.join(seq, "f_%04d.png" % f)
            if os.path.exists(p):
                continue
            t = f / frames
            pose(root, base, size, motion, amp, axis, t)
            inner_motion(name, t)
            L.render(p)
        print("ANIM", name, frames, flush=True)


if __name__ == "__main__":
    pos = L.positional()
    mode, names = (pos[0] if pos else "still"), set(pos[1:])
    if mode == "anim":
        run_anim(names)
    else:
        run_still(names)
    print("DONE")
