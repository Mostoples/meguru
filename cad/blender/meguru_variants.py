"""
MEGURU — varian bentuk mesin (Blender 4.x, headless)

  B. vertikal  : menara sesuai sketsa (pengepul → shredder → penampung → ekstruder → pencetak)
  C. boks      : kabinet tertutup beroda dengan pintu depan

Varian A (horizontal / meja kerja) tetap di meguru_model.py.

Jalankan:
  blender -b -P cad/blender/meguru_variants.py -- --variant vertikal --samples 110 --res 2000
  blender -b -P cad/blender/meguru_variants.py -- --variant boks
"""
import math
import os
import sys

import bpy

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import mglib as L  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default

VARIANT = arg("--variant", "vertikal")
SAMPLES = arg("--samples", 110)
RES_X = arg("--res", 2000)

HERE = os.path.dirname(os.path.abspath(__file__))
REN = os.path.join(HERE, "render")
EXP = os.path.join(HERE, "export")
os.makedirs(REN, exist_ok=True)
os.makedirs(EXP, exist_ok=True)


# ══════════════════════════════════════════════════════════════════
# VARIAN B — VERTIKAL (menara)
# ══════════════════════════════════════════════════════════════════
def build_vertikal(M):
    C = {k: L.coll(k) for k in ["Kaki", "Pencetak", "Ekstruder", "Penampung", "Shredder",
                                "Hopper", "PanelSurya", "PanelKontrol", "Spooler", "Utilitas"]}
    # ── Kaki & rangka dasar ──────────────────────────────────────
    for (x, y) in ((-320, -320), (320, -320), (-320, 320), (320, 320)):
        L.box(f"kaki_{x}_{y}", x - 35, y - 35, 120, x + 35, y + 35, 560, M["frame"], C["Kaki"], bevel=3)
        L.caster(f"roda_{x}_{y}", x, y, M, C["Kaki"])
    for (ax, sy) in (("x", -320), ("x", 320)):
        L.box(f"brace_{sy}", -320, sy - 25, 300, 320, sy + 25, 340, M["frame"], C["Kaki"], bevel=2)
    for sx in (-320, 320):
        L.box(f"brace_y{sx}", sx - 25, -320, 300, sx + 25, 320, 340, M["frame"], C["Kaki"], bevel=2)
    L.box("dek_bawah", -330, -330, 520, 330, 330, 560, M["steel"], C["Kaki"], bevel=2)

    # ── Modul pencetak + utilitas (z 560–920) ────────────────────
    L.box("kabinet_bawah", -260, -260, 560, 260, 260, 920, M["white"], C["Pencetak"], bevel=6)
    L.box("pintu_bawah", -250, -268, 580, 250, -258, 900, M["teal"], C["Pencetak"], bevel=4)
    L.cyl("gagang_bawah", "z", (190, -272), 9, 640, 760, M["alu"], C["Pencetak"], verts=20)
    L.louvers("vent_bawah", 120, 240, 262, 880, M, C["Pencetak"], n=6, step=26)
    # laci produk + timbangan
    L.box("laci", -200, -400, 600, 200, -270, 660, M["steel"], C["Pencetak"], bevel=3)
    L.box("timbangan", -150, -380, 660, 150, -300, 676, M["white"], C["Pencetak"], bevel=2)
    L.box("layar_timbangan", -80, -382, 678, 80, -378, 706, M["lcd"], C["Pencetak"], bevel=1)
    L.box("produk", -110, -360, 676, 110, -320, 700, M["aqua"], C["Pencetak"], bevel=2)
    # cetakan / die di dalam
    L.cyl("meja_cetak", "z", (0, 60), 150, 700, 720, M["steel"], C["Pencetak"], verts=40)
    L.text3d("label_cetak", "PENCETAK", (0, -269, 840), 34, M["aqua"], C["Pencetak"])

    # ── Utilitas: tangki air, baterai, MPPT ──────────────────────
    L.cyl("tangki_air", "z", (-120, 120), 110, 580, 880, M["white"], C["Utilitas"], verts=40)
    L.cyl("tutup_tangki", "z", (-120, 120), 38, 880, 906, M["aqua"], C["Utilitas"], verts=24)
    L.box("baterai", 40, 40, 580, 240, 230, 720, M["dark"], C["Utilitas"], bevel=3)
    L.box("mppt", 40, 40, 730, 240, 180, 830, M["white"], C["Utilitas"], bevel=3)
    L.cyl("pompa", "z", (-120, -80), 34, 580, 660, M["motor"], C["Utilitas"], verts=24)
    L.pipe("selang_air", [(-120, -80, 660), (-190, -60, 900), (-200, 0, 1500), (-150, 0, 1960)], 12, M["dark"], C["Utilitas"])

    # ── Ekstruder vertikal (z 900–1300) ──────────────────────────
    L.cyl("barrel", "z", (0, 0), 78, 900, 1300, M["steel"], C["Ekstruder"], verts=48)
    for i, z in enumerate((940, 1065, 1190)):
        L.cyl(f"heater_{i}", "z", (0, 0), 98, z, z + 92, M["heater"], C["Ekstruder"], verts=44)
        L.cyl(f"termokopel_{i}", "x", (0, z + 46), 6, 98, 150, M["alu"], C["Ekstruder"], verts=14)
    L.cyl("nozzle", "z", (0, 0), 78, 840, 900, M["steel"], C["Ekstruder"], verts=40, r2=28)
    L.cyl("die_holder", "z", (0, 0), 96, 890, 910, M["alu"], C["Ekstruder"], verts=40)
    L.cyl("flens_atas", "z", (0, 0), 104, 1290, 1312, M["alu"], C["Ekstruder"], verts=40)
    # penggerak: gearbox + motor di sisi kanan
    L.box("gearbox", 110, -110, 1180, 320, 110, 1330, M["motor"], C["Ekstruder"], bevel=4)
    L.cyl("motor_ekstruder", "x", (0, 1255), 76, 320, 500, M["motor"], C["Ekstruder"], verts=40)
    for k in range(7):
        L.cyl(f"sirip_motor_{k}", "x", (0, 1255), 84, 336 + k * 22, 342 + k * 22, M["motor"], C["Ekstruder"], verts=40)
    L.cyl("kipas_motor", "x", (0, 1255), 60, 500, 528, M["dark"], C["Ekstruder"], verts=28)
    L.box("rumah_ekstruder", -150, -150, 1300, 150, 150, 1340, M["teal"], C["Ekstruder"], bevel=3)

    # ── Penampung (buffer) z 1340–1600 ───────────────────────────
    L.loft("penampung", L.rect(0, 0, 220, 220, 1340), L.rect(0, 0, 500, 500, 1600), M["steel"], C["Penampung"], thickness=2.5)
    L.box("sensor_level", 150, -30, 1480, 190, 30, 1520, M["dark"], C["Penampung"], bevel=2)
    L.text3d("label_penampung", "PENAMPUNG", (0, -190, 1470), 30, M["aqua"], C["Penampung"], rot=(math.radians(76), 0, 0))

    # ── Shredder z 1600–1930 ─────────────────────────────────────
    L.box("rumah_shredder", -280, -280, 1600, 280, 280, 1930, M["teal"], C["Shredder"], bevel=6)
    L.box("jendela", -170, -288, 1700, 170, -278, 1850, L.mat("KacaGelap", (0.02, 0.06, 0.07), 0.0, 0.08, alpha=0.55), C["Shredder"], bevel=2)
    L.box("bingkai_jendela", -180, -290, 1690, 180, -284, 1860, M["alu"], C["Shredder"], bevel=2)
    for si, sx in enumerate((-85, 85)):
        L.cyl(f"poros_{si}", "y", (sx, 1770), 20, -260, 260, M["steel"], C["Shredder"], verts=28)
        for k in range(6):
            yy = -230 + k * 78
            L.cyl(f"pisau_{si}_{k}", "y", (sx, 1770), 66, yy, yy + 22, M["steel"], C["Shredder"], verts=8)
            for t in range(4):
                a = t * math.pi / 2 + (k % 2) * 0.45 + si * 0.8
                tx, tz = sx + math.cos(a) * 62, 1770 + math.sin(a) * 62
                tb = L.box(f"gigi_{si}_{k}_{t}", tx - 11, yy + 3, tz - 11, tx + 11, yy + 19, tz + 11, M["steel"], C["Shredder"], bevel=1.5)
                tb.rotation_euler = (0, -a, 0)
            L.cyl(f"spacer_{si}_{k}", "y", (sx, 1770), 34, yy + 22, yy + 56, M["alu"], C["Shredder"], verts=20)
        L.box(f"bearing_{si}", sx - 50, 240, 1720, sx + 50, 300, 1820, M["alu"], C["Shredder"], bevel=3)
    L.box("gearbox_shredder", 280, -150, 1680, 420, 150, 1860, M["motor"], C["Shredder"], bevel=4)
    L.cyl("motor_shredder", "x", (0, 1770), 76, 420, 600, M["motor"], C["Shredder"], verts=40)
    for k in range(8):
        L.cyl(f"sirip_shr_{k}", "x", (0, 1770), 83, 436 + k * 20, 441 + k * 20, M["motor"], C["Shredder"], verts=40)
    L.box("terminal_shr", 470, -60, 1870, 560, 60, 1930, M["dark"], C["Shredder"], bevel=2)
    L.text3d("label_shredder", "SHREDDER", (0, -282, 1900), 34, M["aqua"], C["Shredder"])
    # saringan 5 mm di bawah pisau
    L.box("saringan", -250, -250, 1610, 250, 250, 1624, M["steel"], C["Shredder"], bevel=1)

    # ── Hopper / pengepul + pre-cleaning z 1930–2180 ─────────────
    L.loft("hopper", L.rect(0, 0, 520, 520, 1930), L.rect(0, 0, 780, 780, 2180), M["steel"], C["Hopper"], thickness=2.5)
    L.box("bibir_hopper", -400, -400, 2180, 400, 400, 2198, M["steel"], C["Hopper"], bevel=3)
    lid = L.box("tutup_hopper", -400, -400, 2198, 400, 400, 2214, M["steel"], C["Hopper"], bevel=3)
    lid.rotation_euler = (math.radians(-38), 0, 0)
    lid.location.y += 0.30
    lid.location.z += 0.10
    L.cyl("spray_bar", "x", (0, 2090), 14, -330, 330, M["alu"], C["Hopper"], verts=24)
    for xx in (-220, -75, 75, 220):
        L.cyl(f"nozzle_spray_{xx}", "z", (xx, 0), 8, 2060, 2090, M["alu"], C["Hopper"], verts=16, r2=4)
    L.text3d("label_hopper", "PENGEPUL", (0, -330, 2090), 36, M["aqua"], C["Hopper"], rot=(math.radians(104), 0, 0))

    # ── Panel kontrol (depan modul ekstruder) ────────────────────
    L.box("panel_kontrol", -190, -300, 980, 190, -258, 1200, M["white"], C["PanelKontrol"], bevel=5)
    L.box("lcd", -150, -304, 1060, -10, -298, 1160, M["lcd"], C["PanelKontrol"], bevel=1)
    L.box("bezel_lcd", -156, -302, 1054, -4, -299, 1166, M["dark"], C["PanelKontrol"], bevel=1)
    L.cyl("estop_base", "y", (110, 1080), 32, -308, -300, M["yellow"], C["PanelKontrol"], verts=30)
    L.cyl("estop", "y", (110, 1080), 24, -328, -308, M["red"], C["PanelKontrol"], verts=30)
    for (bx, bz, mm_) in ((60, 1010, M["green"]), (110, 1010, M["dark"]), (160, 1010, M["aqua"])):
        L.cyl(f"tombol_{bx}", "y", (bx, bz), 12, -314, -304, mm_, C["PanelKontrol"], verts=22)
    L.text3d("brand", "MEGURU", (-60, -306, 1185), 26, M["teal"], C["PanelKontrol"])

    # ── Spooler (lengan kiri) ────────────────────────────────────
    L.box("lengan_spool", -420, -50, 940, -250, 50, 990, M["frame"], C["Spooler"], bevel=3)
    L.box("tiang_spool", -430, -50, 700, -390, 50, 1100, M["frame"], C["Spooler"], bevel=3)
    L.cyl("as_spool", "x", (0, 1040), 14, -560, -380, M["steel"], C["Spooler"], verts=20)
    L.cyl("spool_filamen", "x", (0, 1040), 105, -520, -440, M["filament"], C["Spooler"], verts=48)
    for xx in (-530, -450):
        L.cyl(f"flens_spool_{xx}", "x", (0, 1040), 120, xx, xx + 12, M["dark"], C["Spooler"], verts=48)
    L.cyl("pemandu_filamen", "z", (-230, 0), 8, 900, 1040, M["alu"], C["Spooler"], verts=16)
    L.pipe("filamen", [(0, 0, 860), (-90, 0, 880), (-230, 0, 1040), (-400, 0, 1040)], 5, M["filament"], C["Spooler"])

    # ── Kanopi panel surya ───────────────────────────────────────
    for (x, y) in ((-320, 320), (320, 320)):
        L.box(f"tiang_pv_{x}", x - 30, y - 30, 560, x + 30, y + 30, 2520, M["frame"], C["PanelSurya"], bevel=3)
    for (x, y) in ((-320, -320), (320, -320)):
        L.box(f"tiang_pv_d{x}", x - 30, y - 30, 2198, x + 30, y + 30, 2330, M["frame"], C["PanelSurya"], bevel=3)
    L.box("gording_depan", -880, -360, 2300, 880, -300, 2340, M["frame"], C["PanelSurya"], bevel=2)
    L.box("gording_belakang", -880, 300, 2470, 880, 360, 2510, M["frame"], C["PanelSurya"], bevel=2)
    L.solar_panel("pv_kiri", -880, -360, -20, 360, 2340, 12, M, C["PanelSurya"], cells_x=4, cells_y=8)
    L.solar_panel("pv_kanan", 20, -360, 880, 360, 2340, 12, M, C["PanelSurya"], cells_x=4, cells_y=8)
    L.pipe("kabel_pv", [(300, 340, 2420), (340, 340, 2000), (340, 300, 1200), (240, 240, 840)], 8, M["dark"], C["PanelSurya"])

    center = (0, 0, 1.20)
    shots = [
        ("varian_b_hero", 34, 12, 4.7, center, 50),
        ("varian_b_kiri", -40, 10, 4.7, center, 50),
        ("varian_b_detail", 18, 4, 1.9, (0, 0, 1.08), 62),
        ("varian_b_shredder", 30, 16, 2.1, (0, 0, 1.78), 58),
    ]
    explode = {"Hopper": (0, 0, 0.75), "Shredder": (0, 0, 0.45), "Penampung": (0, 0, 0.26),
               "Ekstruder": (0.35, 0, 0.10), "Pencetak": (0, -0.55, -0.05), "Utilitas": (-0.55, 0.35, -0.10),
               "PanelSurya": (0, 0.25, 0.85), "PanelKontrol": (0, -0.70, 0.05), "Spooler": (-0.60, 0, 0.05),
               "Kaki": (0, 0, -0.18)}
    return C, center, shots, explode


# ══════════════════════════════════════════════════════════════════
# VARIAN C — BOKS (kabinet tertutup)
# ══════════════════════════════════════════════════════════════════
def build_boks(M):
    C = {k: L.coll(k) for k in ["Kabinet", "Pintu", "Hopper", "PanelSurya", "Internal",
                                "PanelKontrol", "Spooler", "Utilitas"]}
    X0, X1 = -650, 650
    Y0, Y1 = -375, 375
    Z0, Z1 = 120, 1520

    # ── Rangka & badan kabinet ───────────────────────────────────
    for (x, y) in ((X0 + 40, Y0 + 40), (X1 - 40, Y0 + 40), (X0 + 40, Y1 - 40), (X1 - 40, Y1 - 40)):
        L.box(f"pilar_{x}_{y}", x - 40, y - 40, Z0, x + 40, y + 40, Z1, M["teal"], C["Kabinet"], bevel=6)
        L.caster(f"roda_{x}_{y}", x, y, M, C["Kabinet"], z_top=Z0)
    L.box("sisi_kiri", X0, Y0 + 40, Z0, X0 + 14, Y1 - 40, Z1, M["white"], C["Kabinet"], bevel=3)
    L.box("sisi_kanan", X1 - 14, Y0 + 40, Z0, X1, Y1 - 40, Z1, M["white"], C["Kabinet"], bevel=3)
    L.box("belakang", X0 + 40, Y1 - 14, Z0, X1 - 40, Y1, Z1, M["white"], C["Kabinet"], bevel=3)
    L.box("alas", X0, Y0, Z0, X1, Y1, Z0 + 40, M["frame"], C["Kabinet"], bevel=3)
    L.box("top_plate", X0, Y0, Z1, X1, Y1, Z1 + 40, M["steel"], C["Kabinet"], bevel=3)
    L.box("kick_plate", X0 + 40, Y0, Z0 - 40, X1 - 40, Y0 + 20, Z0 + 10, M["frame"], C["Kabinet"], bevel=2)
    L.louvers("vent_kanan", -240, 240, Y1 - 15, Z1 - 120, M, C["Kabinet"], n=8, step=34)
    L.cyl("kipas_buang", "x", (200, 900), 90, X1 - 16, X1, M["dark"], C["Kabinet"], verts=36)

    # ── Pintu depan (dua daun) ───────────────────────────────────
    L.box("pintu_kiri", X0 + 40, Y0 - 12, Z0 + 40, -10, Y0, Z1 - 20, M["white"], C["Pintu"], bevel=5)
    L.box("pintu_kanan", 10, Y0 - 12, Z0 + 40, X1 - 40, Y0, Z1 - 20, M["white"], C["Pintu"], bevel=5)
    for gx in (-70, 70):
        L.cyl(f"gagang_{gx}", "z", (gx, Y0 - 22), 11, 700, 900, M["alu"], C["Pintu"], verts=20)
    L.box("strip_teal", X0 + 40, Y0 - 14, Z0 + 40, X1 - 40, Y0 - 2, Z0 + 150, M["teal"], C["Pintu"], bevel=3)
    L.text3d("brand_pintu", "MEGURU", (-330, Y0 - 16, 1320), 62, M["teal"], C["Pintu"])
    L.text3d("tag_pintu", "Smart Solar Plastic Recycling", (-330, Y0 - 15, 1250), 22, M["aqua"], C["Pintu"])
    # jendela inspeksi
    L.box("kaca_pintu", -520, Y0 - 16, 950, -180, Y0 - 6, 1180, L.mat("KacaGelap", (0.02, 0.06, 0.07), 0.0, 0.08, alpha=0.55), C["Pintu"], bevel=2)
    L.box("bingkai_kaca", -532, Y0 - 18, 938, -168, Y0 - 10, 1192, M["alu"], C["Pintu"], bevel=2)

    # ── Panel kontrol pada pintu kanan ───────────────────────────
    L.box("panel_kontrol", 160, Y0 - 26, 980, 600, Y0 - 10, 1300, M["white"], C["PanelKontrol"], bevel=5)
    L.box("lcd", 200, Y0 - 30, 1090, 400, Y0 - 24, 1240, M["lcd"], C["PanelKontrol"], bevel=1)
    L.box("bezel_lcd", 192, Y0 - 28, 1082, 408, Y0 - 25, 1248, M["dark"], C["PanelKontrol"], bevel=1)
    L.cyl("estop_base", "y", (520, 1180), 34, Y0 - 34, Y0 - 26, M["yellow"], C["PanelKontrol"], verts=30)
    L.cyl("estop", "y", (520, 1180), 26, Y0 - 54, Y0 - 34, M["red"], C["PanelKontrol"], verts=30)
    for (bx, mm_) in ((460, M["green"]), (520, M["dark"]), (580, M["aqua"])):
        L.cyl(f"tombol_{bx}", "y", (bx, 1040), 13, Y0 - 40, Y0 - 28, mm_, C["PanelKontrol"], verts=22)
    L.text3d("label_panel", "KONTROL", (300, Y0 - 31, 1275), 24, M["teal"], C["PanelKontrol"])

    # ── Hopper di atas + tutup ───────────────────────────────────
    L.loft("hopper", L.rect(-150, 0, 420, 420, Z1 + 40), L.rect(-150, 0, 620, 620, Z1 + 260), M["steel"], C["Hopper"], thickness=2.5)
    L.box("bibir_hopper", -470, -320, Z1 + 260, 170, 320, Z1 + 276, M["steel"], C["Hopper"], bevel=3)
    lid = L.box("tutup_hopper", -470, -320, Z1 + 276, 170, 320, Z1 + 292, M["steel"], C["Hopper"], bevel=3)
    lid.rotation_euler = (math.radians(-42), 0, 0)
    lid.location.y += 0.26
    lid.location.z += 0.10
    L.text3d("label_hopper", "INPUT PLASTIK", (-150, -325, Z1 + 170), 30, M["aqua"], C["Hopper"], rot=(math.radians(104), 0, 0))

    # ── Isi dalam (terlihat saat pintu dilepas / exploded) ───────
    L.box("shredder", -520, -280, 1100, 100, 280, 1460, M["teal"], C["Internal"], bevel=5)
    for si, sx in enumerate((-370, -250)):
        L.cyl(f"poros_{si}", "y", (sx, 1280), 18, -260, 260, M["steel"], C["Internal"], verts=24)
        for k in range(5):
            yy = -220 + k * 90
            L.cyl(f"pisau_{si}_{k}", "y", (sx, 1280), 58, yy, yy + 20, M["steel"], C["Internal"], verts=8)
            L.cyl(f"spacer_{si}_{k}", "y", (sx, 1280), 30, yy + 20, yy + 70, M["alu"], C["Internal"], verts=18)
    L.box("gearbox_shr", 100, -140, 1180, 250, 140, 1380, M["motor"], C["Internal"], bevel=4)
    L.loft("penampung", L.rect(-310, 0, 180, 180, 900), L.rect(-310, 0, 460, 460, 1100), M["steel"], C["Internal"], thickness=2)
    L.cyl("barrel", "x", (0, 800), 74, -300, 380, M["steel"], C["Internal"], verts=44)
    for i, x in enumerate((-160, 0, 160)):
        L.cyl(f"heater_{i}", "x", (0, 800), 94, x, x + 110, M["heater"], C["Internal"], verts=40)
    L.cyl("nozzle", "x", (0, 800), 74, 380, 440, M["steel"], C["Internal"], verts=36, r2=26)
    L.box("gearbox_ext", -480, -110, 720, -300, 110, 880, M["motor"], C["Internal"], bevel=4)
    L.cyl("motor_ext", "x", (0, 800), 72, -640, -480, M["motor"], C["Internal"], verts=36)
    L.box("bak_pendingin", 330, -160, 560, 620, 160, 660, M["white"], C["Internal"], bevel=3)
    L.box("air_pendingin", 342, -148, 572, 608, 148, 646, M["water"], C["Internal"], bevel=1)
    L.box("rak_tengah", X0 + 40, Y0 + 40, 520, X1 - 40, Y1 - 40, 545, M["frame"], C["Internal"], bevel=2)

    # ── Utilitas di rak bawah ────────────────────────────────────
    L.box("baterai", -560, -260, 180, -240, 120, 420, M["dark"], C["Utilitas"], bevel=4)
    L.box("mppt", -180, -240, 180, 60, 60, 380, M["white"], C["Utilitas"], bevel=3)
    L.box("inverter", 120, -240, 180, 400, 60, 400, M["white"], C["Utilitas"], bevel=3)
    L.cyl("tangki_air", "z", (430, 160), 130, 180, 500, M["white"], C["Utilitas"], verts=40)
    L.cyl("tutup_tangki", "z", (430, 160), 44, 500, 528, M["aqua"], C["Utilitas"], verts=24)
    L.pipe("selang", [(430, 160, 528), (380, 240, 700), (-100, 300, 1200), (-150, 200, 1500)], 12, M["dark"], C["Utilitas"])

    # ── Laci produk & spooler ────────────────────────────────────
    L.box("laci_produk", 260, Y0 - 190, 560, 620, Y0 - 10, 640, M["steel"], C["Kabinet"], bevel=3)
    L.box("produk", 300, Y0 - 165, 640, 580, Y0 - 45, 676, M["aqua"], C["Kabinet"], bevel=2)
    L.box("lengan_spool", X0 - 210, -60, 980, X0, 60, 1030, M["frame"], C["Spooler"], bevel=3)
    L.cyl("as_spool", "x", (0, 1080), 14, X0 - 250, X0 - 90, M["steel"], C["Spooler"], verts=20)
    L.cyl("spool_filamen", "x", (0, 1080), 105, X0 - 230, X0 - 150, M["filament"], C["Spooler"], verts=48)
    for xx in (X0 - 242, X0 - 162):
        L.cyl(f"flens_{xx}", "x", (0, 1080), 120, xx, xx + 12, M["dark"], C["Spooler"], verts=48)

    # ── Panel surya di atap ──────────────────────────────────────
    for (x, y) in ((X0 + 60, Y0 + 60), (X1 - 60, Y0 + 60), (X0 + 60, Y1 - 60), (X1 - 60, Y1 - 60)):
        top = Z1 + (430 if y < 0 else 610)
        L.box(f"tiang_pv_{x}_{y}", x - 26, y - 26, Z1 + 40, x + 26, y + 26, top, M["frame"], C["PanelSurya"], bevel=2)
    L.solar_panel("pv_kiri", -760, -430, -10, 430, Z1 + 430, 12, M, C["PanelSurya"], cells_x=4, cells_y=8)
    L.solar_panel("pv_kanan", 10, -430, 760, 430, Z1 + 430, 12, M, C["PanelSurya"], cells_x=4, cells_y=8)
    L.pipe("kabel_pv", [(600, 420, Z1 + 540), (640, 400, Z1), (640, 360, 700), (420, 300, 420)], 8, M["dark"], C["PanelSurya"])

    center = (-0.05, 0, 0.90)
    shots = [
        ("varian_c_hero", 36, 12, 5.0, center, 50),
        ("varian_c_kiri", -42, 10, 5.0, center, 50),
        ("varian_c_detail", 20, 6, 2.2, (0.30, -0.38, 1.10), 60),
        ("varian_c_dalam", 26, 10, 3.4, (-0.10, 0, 0.95), 52),
    ]
    explode = {"Pintu": (0, -0.85, 0), "Hopper": (0, 0, 0.55), "PanelSurya": (0, 0.20, 0.70),
               "Internal": (0, 0, 0.30), "Utilitas": (-0.30, 0, -0.45), "PanelKontrol": (0.35, -1.05, 0.10),
               "Spooler": (-0.75, 0, 0.05), "Kabinet": (0, 0.25, -0.05)}
    return C, center, shots, explode


# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    sc = L.reset()
    M = L.materials()
    if VARIANT.startswith("v"):
        C, center, shots, explode = build_vertikal(M)
        tag = "varian_b_vertikal"
    else:
        C, center, shots, explode = build_boks(M)
        tag = "varian_c_boks"

    cam, target = L.studio(sc, center)
    L.setup_render(sc, SAMPLES, RES_X, transparent=True)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(EXP, f"MEGURU_{tag}.blend"))
    try:
        bpy.ops.export_scene.gltf(filepath=os.path.join(EXP, f"MEGURU_{tag}.glb"), export_format="GLB", use_visible=True)
    except Exception as e:
        print("glb gagal:", e)

    for (name, az, el, dist, focus, lens) in shots:
        hidden = []
        if name.endswith("_dalam"):          # potongan: pintu dilepas
            hidden = [o for o in C["Pintu"].objects]
        for o in hidden:
            o.hide_render = True
        L.shot(sc, cam, target, REN, name, az, el, dist, focus, lens)
        for o in hidden:
            o.hide_render = False

    for cname, off in explode.items():
        for o in C[cname].objects:
            if o.parent:
                continue
            o.location = (o.location[0] + off[0], o.location[1] + off[1], o.location[2] + off[2])
    L.shot(sc, cam, target, REN, f"{tag}_exploded", 32, 12, 6.6 if VARIANT.startswith("v") else 6.0,
           (center[0], center[1], center[2] + 0.15), 50)
    print("SELESAI", tag)
