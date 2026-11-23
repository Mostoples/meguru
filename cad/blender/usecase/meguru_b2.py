"""
MEGURU B2 — varian B (menara vertikal) dengan kasing tertutup, gaya putih elegan.

Modul pembangun model; dipakai oleh render konsep (konsep_b2.py) dan film use case.
Satuan mm (1 unit Blender = 1 m). Alur material tetap seperti varian B:
  tutup atas -> pengepul/cuci -> shredder -> penampung -> ekstruder vertikal -> ruang produk.

build(theme) -> dict koleksi + objek penting (untuk animasi).
"""
import math
import os
import sys

import bpy

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mglib as L  # noqa: E402

MM = 0.001

# ── dimensi utama (mm) ─────────────────────────────────────────────
DIM = dict(
    W=760, D=680,            # tapak kasing
    z_base=150,              # atas plinth
    z_top=1960,              # atas kasing
    lid_h=46,                # tebal tutup hopper
    r=70,                    # radius tepi kasing
    pv_z=2330,               # tepi depan panel surya
)

THEMES = {
    # A1 — putih gloss, garis cahaya biru brand, trim krom
    "A1": dict(shell=(0.86, 0.88, 0.90), shell_rough=0.22, trim=(0.80, 0.82, 0.85), trim_metal=0.95,
               light=(0.18, 0.48, 1.0), base=(0.10, 0.12, 0.16), accent=(0.18, 0.48, 1.0)),
    # A2 — putih satin + aksen sampanye, garis cahaya aqua MEGURU
    "A2": dict(shell=(0.85, 0.86, 0.86), shell_rough=0.38, trim=(0.72, 0.63, 0.50), trim_metal=0.9,
               light=(0.07, 0.66, 0.72), base=(0.16, 0.15, 0.14), accent=(0.07, 0.62, 0.68)),
    # A3 — dua nada putih / abu muda, plinth grafit, biru
    "A3": dict(shell=(0.88, 0.89, 0.91), shell_rough=0.30, trim=(0.55, 0.59, 0.64), trim_metal=0.2,
               light=(0.20, 0.55, 1.0), base=(0.05, 0.06, 0.08), accent=(0.20, 0.50, 0.95), two_tone=(0.62, 0.66, 0.71)),
}


def _emit(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def _shell_mat(name, color, rough, metal=0.0, coat=0.6):
    m = L.mat(name, color, metal, rough)
    b = m.node_tree.nodes["Principled BSDF"]
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    # alfa untuk efek "ghost" (dikunci kunci-frame di film)
    m.blend_method = "HASHED" if hasattr(m, "blend_method") else None
    return m


def _screen_mat():
    """Layar sentuh: tekstur UI + emisi; input 'Strength' dianimasikan saat layar menyala."""
    m = bpy.data.materials.new("Layar UI menyala")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.name = "emisi"
    e.inputs["Strength"].default_value = 1.4
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex", "layar_ui.png"))
    img.extension = "CLIP"
    # proyeksi dari depan (sumbu X->u, Z->v) memakai koordinat objek dinormalkan
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    com = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], com.inputs["X"])
    nt.links.new(sep.outputs["Z"], com.inputs["Y"])
    nt.links.new(com.outputs[0], img.inputs[0])
    nt.links.new(img.outputs["Color"], e.inputs["Color"])
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def materials(theme):
    T = THEMES[theme]
    M = L.materials()
    M.update({
        "shell": _shell_mat("Kasing", T["shell"], T["shell_rough"]),
        "shell2": _shell_mat("Kasing2", T.get("two_tone", T["shell"]), T["shell_rough"] + 0.1),
        "trim": L.mat("Trim", T["trim"], T["trim_metal"], 0.22),
        "base": L.mat("Plinth", T["base"], 0.3, 0.35),
        "light": _emit("Garis cahaya", T["light"], 4.0),
        "glow_soft": _emit("Pendar lantai", T["light"], 1.2),
        "glass": L.mat("Kaca gelap", (0.04, 0.07, 0.09), 0.0, 0.04, alpha=0.32, transmission=0.0),
        "screen": L.mat("Layar UI", (0.01, 0.02, 0.03), 0.0, 0.06),
        "accent": L.mat("Aksen", T["accent"], 0.0, 0.3),
        "flake": L.mat("Serpihan", (0.18, 0.55, 0.85), 0.0, 0.35),
        "flake2": L.mat("Serpihan2", (0.92, 0.92, 0.90), 0.0, 0.35),
        "filament": L.mat("Filamen B2", T["accent"], 0.0, 0.35),
    })
    for k in ("glass",):
        M[k].blend_method = "BLEND"
    return M


def rbox(name, x0, y0, z0, x1, y1, z1, m, c, r=10, seg=6):
    """Kotak bertepi bulat (bevel semua tepi)."""
    o = L.box(name, x0, y0, z0, x1, y1, z1, m, c, bevel=0)
    b = o.modifiers.new("bulat", "BEVEL")
    b.width = r * MM
    b.segments = seg
    b.limit_method = "NONE"
    b.harden_normals = False
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.shade_smooth()
    o.select_set(False)
    return o


def cutter(name, x0, y0, z0, x1, y1, z1, r=20):
    c = L.coll("_pemotong")
    o = rbox(name, x0, y0, z0, x1, y1, z1, None, c, r=r, seg=6)
    o.hide_render = True
    o.hide_viewport = True
    o.display_type = "WIRE"
    return o


def boolean(obj, cut):
    b = obj.modifiers.new(f"bool_{cut.name}", "BOOLEAN")
    b.operation = "DIFFERENCE"
    b.object = cut
    b.solver = "EXACT"


def build(theme="A1"):
    D = DIM
    M = materials(theme)
    C = {k: L.coll(k) for k in ("Kasing", "Tutup", "Pintu", "Panel", "Cahaya", "Surya", "Dalam_Hopper",
                                "Dalam_Shredder", "Dalam_Ekstruder", "Dalam_Produk", "Dalam_Utilitas")}
    W2, D2 = D["W"] / 2, D["D"] / 2
    zb, zt = D["z_base"], D["z_top"]
    yf = -D2  # muka depan

    # ── plinth gelap mundur + pendar lantai ──────────────────────
    rbox("plinth", -W2 + 40, -D2 + 40, 40, W2 - 40, D2 - 40, zb, M["base"], C["Kasing"], r=24)
    rbox("strip_lantai", -W2 + 36, -D2 + 36, 40, W2 - 36, D2 - 36, 46, M["glow_soft"], C["Cahaya"], r=24)
    for (x, y) in ((-W2 + 110, -D2 + 110), (W2 - 110, -D2 + 110), (-W2 + 110, D2 - 110), (W2 - 110, D2 - 110)):
        L.cyl(f"roda_{x}_{y}", "x", (y, 32), 32, x - 14, x + 14, M["rubber"], C["Kasing"], verts=28)

    # ── kasing: dua cangkang bulat (bawah / atas), dilubangi jendela ──
    split = 1060
    low = rbox("kasing_bawah", -W2, -D2, zb, W2, D2, split - 6, M["shell2"] if "two_tone" in THEMES[theme] else M["shell"],
               C["Kasing"], r=D["r"], seg=10)
    up = rbox("kasing_atas", -W2, -D2, split + 6, W2, D2, zt, M["shell"], C["Kasing"], r=D["r"], seg=10)
    for o in (low, up):
        s = o.modifiers.new("cangkang", "SOLIDIFY")
        s.thickness = 4 * MM
        s.offset = -1
    # sabuk cahaya di sambungan
    rbox("sabuk_trim", -W2 + 4, -D2 + 4, split - 6, W2 - 4, D2 - 4, split + 6, M["trim"], C["Kasing"], r=D["r"] - 4, seg=8)
    rbox("sabuk_cahaya", -W2 + 2, -D2 + 2, split - 2, W2 - 2, D2 - 2, split + 2, M["light"], C["Cahaya"], r=D["r"] - 2, seg=8)

    # jendela shredder (atas) & ruang produk (bawah)
    win = (-230, 1520, 230, 1830)
    cut_w = cutter("lubang_jendela", win[0], yf - 40, win[1], win[2], yf + 60, win[3], r=38)
    boolean(up, cut_w)
    rbox("kaca_jendela", win[0] - 6, yf + 6, win[1] - 6, win[2] + 6, yf + 12, win[3] + 6, M["glass"], C["Kasing"], r=40)
    rbox("bingkai_jendela", win[0] - 14, yf - 2, win[1] - 14, win[2] + 14, yf + 4, win[1] - 6, M["trim"], C["Kasing"], r=4)

    # ── pintu ruang produk (bawah) ────────────────────────────────
    door = (-300, 230, 300, 960)
    cut_d = cutter("lubang_pintu", door[0], yf - 40, door[1], door[2], yf + 60, door[3], r=44)
    boolean(low, cut_d)
    # engsel di kiri: pivot di tepi kiri pintu
    piv = bpy.data.objects.new("pivot_pintu", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = (door[0] * MM, (yf - 2) * MM, 0)
    pintu = rbox("pintu", door[0] + 3, yf - 6, door[1] + 3, door[2] - 3, yf + 4, door[3] - 3, M["shell"], C["Pintu"], r=40)
    kaca_p = rbox("kaca_pintu", -200, yf - 9, 430, 200, yf - 4, 860, M["glass"], C["Pintu"], r=30)
    cut_k = cutter("lubang_kaca_pintu", -196, yf - 30, 434, 196, yf + 30, 856, r=28)
    boolean(pintu, cut_k)
    gagang = rbox("gagang_pintu", 238, yf - 26, 520, 254, yf - 8, 760, M["trim"], C["Pintu"], r=7)
    for o in (pintu, kaca_p, gagang):
        o.parent = piv
        o.matrix_parent_inverse = piv.matrix_world.inverted()

    # ── panel kontrol: layar sentuh + tombol ──────────────────────
    rbox("bezel_layar", -170, yf - 10, 1150, 110, yf + 2, 1420, M["screen"], C["Panel"], r=18)
    layar = rbox("layar", -158, yf - 12, 1162, 98, yf - 9, 1408, M["screen"], C["Panel"], r=12)
    layar.data.materials.clear()
    layar.data.materials.append(_screen_mat())
    L.cyl("estop_cincin", "y", (200, 1360), 30, yf - 8, yf + 2, M["yellow"], C["Panel"], verts=32)
    L.cyl("estop", "y", (200, 1360), 22, yf - 26, yf - 8, M["red"], C["Panel"], verts=32)
    L.cyl("tombol_daya", "y", (200, 1240), 20, yf - 10, yf + 2, M["trim"], C["Panel"], verts=32)
    L.cyl("cincin_daya", "y", (200, 1240), 23, yf - 9, yf - 7, M["light"], C["Cahaya"], verts=32)
    L.text3d("logo", "MEGURU", (0, yf - 3, 1880), 52, M["trim"], C["Panel"], extrude=1.5)
    L.text3d("logo_sub", "SOLAR PLASTIC RECYCLER", (0, yf - 3, 1850), 15, M["accent"], C["Panel"], extrude=0.6)
    # garis cahaya vertikal di tepi depan kanan
    rbox("garis_tegak", W2 - 30, yf - 3, 300, W2 - 22, yf + 4, 1850, M["light"], C["Cahaya"], r=3)
    # kisi ventilasi samping
    for k in range(9):
        z = 1180 + k * 30
        rbox(f"kisi_kanan_{k}", W2 - 2, -150, z, W2 + 3, 150, z + 12, M["base"], C["Kasing"], r=5, seg=3)
        rbox(f"kisi_kiri_{k}", -W2 - 3, -150, z, -W2 + 2, 150, z + 12, M["base"], C["Kasing"], r=5, seg=3)

    # ── tutup hopper berengsel di belakang ────────────────────────
    lid_piv = bpy.data.objects.new("pivot_tutup", None)
    bpy.context.scene.collection.objects.link(lid_piv)
    lid_piv.location = (0, (D2 - 30) * MM, zt * MM)
    tutup = rbox("tutup", -W2 + 30, -D2 + 30, zt + 2, W2 - 30, D2 - 30, zt + D["lid_h"], M["shell"], C["Tutup"], r=28, seg=8)
    pegangan = rbox("pegangan_tutup", -140, -D2 + 20, zt + 14, 140, -D2 + 44, zt + 34, M["trim"], C["Tutup"], r=8)
    cincin = rbox("cincin_tutup", -W2 + 26, -D2 + 26, zt, W2 - 26, D2 - 26, zt + 4, M["light"], C["Cahaya"], r=30)
    boolean(cincin, cutter("lubang_cincin", -W2 + 40, -D2 + 40, zt - 10, W2 - 40, D2 - 40, zt + 14, r=20))  # hanya bingkai
    for o in (tutup, pegangan):
        o.parent = lid_piv
        o.matrix_parent_inverse = lid_piv.matrix_world.inverted()

    # ── kanopi surya ramping (2 tiang belakang) ──────────────────
    for x in (-W2 + 60, W2 - 60):
        rbox(f"tiang_pv_{x}", x - 22, D2 - 10, zt - 300, x + 22, D2 + 34, D["pv_z"] + 160, M["trim"], C["Surya"], r=10)
    rbox("palang_pv", -W2 + 40, D2 - 4, D["pv_z"] + 120, W2 - 40, D2 + 30, D["pv_z"] + 160, M["trim"], C["Surya"], r=8)
    L.solar_panel("pv_kiri", -900, -420, -10, 380, D["pv_z"], 10, {**M, "alu": M["trim"]}, C["Surya"], cells_x=4, cells_y=7)
    L.solar_panel("pv_kanan", 10, -420, 900, 380, D["pv_z"], 10, {**M, "alu": M["trim"]}, C["Surya"], cells_x=4, cells_y=7)

    # ══ isi dalam (terlihat lewat jendela / mode ghost) ═══════════
    zH = zt - 10
    L.loft("hopper", L.rect(0, 0, 300, 300, 1790), L.rect(0, 0, 600, 540, zH), M["steel"], C["Dalam_Hopper"], thickness=2.5)
    L.cyl("spray_bar", "x", (0, zH - 60), 10, -260, 260, M["alu"], C["Dalam_Hopper"], verts=20)
    # shredder dua poros
    rbox("rumah_shredder", -300, -230, 1500, 300, 230, 1520, M["steel"], C["Dalam_Shredder"], r=4)
    for si, sx in enumerate((-70, 70)):
        rig = bpy.data.objects.new(f"poros_rig_{si}", None)
        bpy.context.scene.collection.objects.link(rig)
        rig.location = (sx * MM, 0, 1670 * MM)
        parts = [L.cyl(f"poros_{si}", "y", (sx, 1670), 16, -200, 200, M["steel"], C["Dalam_Shredder"], verts=24)]
        for k in range(6):
            yy = -190 + k * 64
            parts.append(L.cyl(f"pisau_{si}_{k}", "y", (sx, 1670), 60, yy, yy + 22, M["steel"], C["Dalam_Shredder"], verts=8))
        for p in parts:
            p.parent = rig
            p.matrix_parent_inverse = rig.matrix_world.inverted()
    L.box("motor_shredder", 300, -90, 1600, 360, 90, 1740, M["motor"], C["Dalam_Shredder"], bevel=4)
    # penampung
    L.loft("penampung", L.rect(0, 0, 140, 140, 1400), L.rect(0, 0, 420, 400, 1500), M["steel"], C["Dalam_Shredder"], thickness=2)
    # ekstruder vertikal
    L.cyl("barrel", "z", (0, 0), 46, 920, 1400, M["steel"], C["Dalam_Ekstruder"], verts=40)
    for i, z in enumerate((960, 1100, 1240)):
        L.cyl(f"heater_{i}", "z", (0, 0), 60, z, z + 100, M["heater"], C["Dalam_Ekstruder"], verts=40)
    L.cyl("nozzle", "z", (0, 0), 46, 880, 920, M["steel"], C["Dalam_Ekstruder"], verts=32, r2=14)
    L.box("gearbox_ekstruder", 60, -80, 1300, 230, 80, 1400, M["motor"], C["Dalam_Ekstruder"], bevel=4)
    L.cyl("motor_ekstruder", "x", (0, 1350), 55, 230, 340, M["motor"], C["Dalam_Ekstruder"], verts=32)
    # ruang produk: spool filamen + timbangan
    sp = bpy.data.objects.new("spool_rig", None)
    bpy.context.scene.collection.objects.link(sp)
    sp.location = (0, -120 * MM, 650 * MM)
    sp_parts = [L.cyl("spool", "y", (0, 650), 120, -160, -80, M["filament"], C["Dalam_Produk"], verts=48)]
    for yy in (-170, -90):
        sp_parts.append(L.cyl(f"flens_spool_{yy}", "y", (0, 650), 135, yy, yy + 10, M["trim"], C["Dalam_Produk"], verts=48))
    for p in sp_parts:
        p.parent = sp
        p.matrix_parent_inverse = sp.matrix_world.inverted()
    L.pipe("filamen_jalur", [(0, 0, 880), (0, -40, 820), (0, -100, 780)], 4, M["filament"], C["Dalam_Produk"])
    rbox("timbangan", -220, -260, 250, 220, 120, 280, M["trim"], C["Dalam_Produk"], r=6)
    # utilitas belakang
    rbox("baterai", -300, 120, 170, -40, 300, 560, M["base"], C["Dalam_Utilitas"], r=10)
    rbox("mppt", 40, 160, 170, 300, 300, 420, M["shell"], C["Dalam_Utilitas"], r=10)
    L.cyl("tangki_air", "z", (200, 200), 90, 1450, 1760, M["water"], C["Dalam_Utilitas"], verts=36)

    return dict(M=M, C=C, pivots=dict(pintu=piv, tutup=lid_piv), spool=sp,
                poros=[bpy.data.objects["poros_rig_0"], bpy.data.objects["poros_rig_1"]],
                layar=layar, kasing=[low, up, pintu, tutup])
