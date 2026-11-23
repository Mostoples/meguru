"""
MEGURU — Generator gambar teknik (DXF untuk LibreCAD)

Menghasilkan:
  cad/MEGURU_rancangan_mesin.dxf  (dibuka & diedit di LibreCAD)
  cad/MEGURU_rancangan_mesin.png  (pratinjau)
dan menyalin keduanya ke public/cad/ untuk halaman "Rancangan Mesin".

Satuan: mm (model space 1:1). Kertas A1 pada skala 1:10 → bingkai 8410 × 5940.
Jalankan:  python cad/meguru_dxf.py
"""
import math
import shutil
from datetime import date
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DXF_PATH = HERE / "MEGURU_rancangan_mesin.dxf"
PNG_PATH = HERE / "MEGURU_rancangan_mesin.png"

doc = ezdxf.new("R2010", setup=True)
doc.units = ezdxf.units.MM
msp = doc.modelspace()

LAYERS = {
    "BORDER": 7, "OUTLINE": 7, "FRAME": 8, "COMPONENT": 4, "HEATER": 1, "SOLAR": 2,
    "WATER": 5, "ELECTRIC": 6, "HIDDEN": 8, "CENTER": 3, "DIM": 3, "TEXT": 7, "LABEL": 140, "BLOCK": 4,
}
for name, color in LAYERS.items():
    layer = doc.layers.add(name, color=color)
    if name == "HIDDEN":
        layer.dxf.linetype = "DASHED"
    if name == "CENTER":
        layer.dxf.linetype = "CENTER"
doc.header["$LTSCALE"] = 10

doc.styles.add("MEGURU", font="arial.ttf")
dim = doc.dimstyles.duplicate_entry("EZDXF", "MEGURU")
dim.dxf.dimtxt = 38
dim.dxf.dimasz = 30
dim.dxf.dimexe = 20
dim.dxf.dimexo = 15
dim.dxf.dimgap = 12
dim.dxf.dimdec = 0
dim.dxf.dimlfac = 1
dim.dxf.dimpost = ""
dim.dxf.dimtxsty = "MEGURU"
dim.dxf.dimclrd = 3
dim.dxf.dimclre = 3


# ── Helper menggambar dengan offset tampak ──────────────────────
class View:
    def __init__(self, ox, oy):
        self.ox, self.oy = ox, oy

    def p(self, x, y):
        return (self.ox + x, self.oy + y)

    def rect(self, x, y, w, h, layer="COMPONENT"):
        pts = [self.p(x, y), self.p(x + w, y), self.p(x + w, y + h), self.p(x, y + h)]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})

    def poly(self, pts, layer="COMPONENT", close=True):
        msp.add_lwpolyline([self.p(*q) for q in pts], close=close, dxfattribs={"layer": layer})

    def line(self, x1, y1, x2, y2, layer="COMPONENT"):
        msp.add_line(self.p(x1, y1), self.p(x2, y2), dxfattribs={"layer": layer})

    def circle(self, x, y, r, layer="COMPONENT"):
        msp.add_circle(self.p(x, y), r, dxfattribs={"layer": layer})

    def text(self, s, x, y, h=35, layer="TEXT", align=TextEntityAlignment.MIDDLE_CENTER, rot=0):
        t = msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, "style": "MEGURU"})
        t.set_placement(self.p(x, y), align=align)

    def label(self, s, x1, y1, x2, y2, left=False):
        """Garis penunjuk + teks."""
        self.line(x1, y1, x2, y2, "LABEL")
        msp.add_circle(self.p(x1, y1), 8, dxfattribs={"layer": "LABEL"})
        end = -160 if left else 160
        self.line(x2, y2, x2 + end, y2, "LABEL")
        self.text(s, x2 + end + (-12 if left else 12), y2 + 8, 34, "LABEL",
                  TextEntityAlignment.BOTTOM_RIGHT if left else TextEntityAlignment.BOTTOM_LEFT)

    def hdim(self, x1, x2, y, base_y):
        msp.add_linear_dim(base=self.p(x1, base_y), p1=self.p(x1, y), p2=self.p(x2, y),
                           dimstyle="MEGURU", dxfattribs={"layer": "DIM"}).render()

    def vdim(self, y1, y2, x, base_x):
        msp.add_linear_dim(base=self.p(base_x, y1), p1=self.p(x, y1), p2=self.p(x, y2), angle=90,
                           dimstyle="MEGURU", dxfattribs={"layer": "DIM"}).render()

    def title(self, s, x, y, sub=None):
        self.text(s, x, y, 60, "TEXT")
        w = len(s) * 36
        self.line(x - w / 2, y - 50, x + w / 2, y - 50, "TEXT")
        if sub:
            self.text(sub, x, y - 110, 36, "TEXT")


def arrow(x1, y1, x2, y2, layer="BLOCK", size=40):
    msp.add_line((x1, y1), (x2, y2), dxfattribs={"layer": layer})
    a = math.atan2(y2 - y1, x2 - x1)
    left = (x2 - size * math.cos(a) + size * 0.4 * math.sin(a), y2 - size * math.sin(a) - size * 0.4 * math.cos(a))
    right = (x2 - size * math.cos(a) - size * 0.4 * math.sin(a), y2 - size * math.sin(a) + size * 0.4 * math.cos(a))
    msp.add_solid([(x2, y2), left, right, right], dxfattribs={"layer": layer})


def box(x, y, w, h, title, sub="", layer="BLOCK"):
    v = View(0, 0)
    v.rect(x, y, w, h, layer)
    v.text(title, x + w / 2, y + h / 2 + (25 if sub else 0), 40, "TEXT")
    if sub:
        v.text(sub, x + w / 2, y + h / 2 - 40, 28, "TEXT")


# ── Bingkai & kop gambar ─────────────────────────────────────────
SHEET_W, SHEET_H = 8410, 5940
B = View(0, 0)
B.rect(0, 0, SHEET_W, SHEET_H, "BORDER")
B.rect(200, 100, SHEET_W - 300, SHEET_H - 200, "BORDER")

tb_x, tb_y, tb_w, tb_h = 5710, 100, 2400, 900
B.rect(tb_x, tb_y, tb_w, tb_h, "BORDER")
for yy in (tb_y + 300, tb_y + 450, tb_y + 600, tb_y + 750):
    B.line(tb_x, yy, tb_x + tb_w, yy, "BORDER")
B.line(tb_x + 1200, tb_y, tb_x + 1200, tb_y + 600, "BORDER")
B.text("MEGURU", tb_x + 30, tb_y + 825, 70, align=TextEntityAlignment.MIDDLE_LEFT)
B.text("Smart Solar-Powered Multi-Stage Plastic Recycling Machine", tb_x + 30, tb_y + 675, 40, align=TextEntityAlignment.MIDDLE_LEFT)
B.text("RANCANGAN UMUM MESIN (GENERAL ARRANGEMENT)", tb_x + 30, tb_y + 525, 40, align=TextEntityAlignment.MIDDLE_LEFT)
B.text("Skala  1 : 10  (A1)", tb_x + 30, tb_y + 375, 34, align=TextEntityAlignment.MIDDLE_LEFT)
B.text("Satuan  mm", tb_x + 1230, tb_y + 375, 34, align=TextEntityAlignment.MIDDLE_LEFT)
B.text(f"Tanggal  {date.today().isoformat()}", tb_x + 30, tb_y + 225, 34, align=TextEntityAlignment.MIDDLE_LEFT)
B.text("No. Gambar  MGR-GA-001   Rev. A", tb_x + 1230, tb_y + 225, 34, align=TextEntityAlignment.MIDDLE_LEFT)
B.text("Digambar  Tim Peneliti MEGURU", tb_x + 30, tb_y + 150 - 60, 34, align=TextEntityAlignment.MIDDLE_LEFT)
B.text("Circular Economy 5.0 Framework", tb_x + 1230, tb_y + 150 - 60, 34, align=TextEntityAlignment.MIDDLE_LEFT)


# ── TAMPAK DEPAN ─────────────────────────────────────────────────
F = View(620, 2950)
# rangka & kanopi
F.rect(0, 60, 50, 1940, "FRAME")
F.rect(1850, 60, 50, 1940, "FRAME")
F.rect(0, 800, 1900, 40, "FRAME")
F.rect(0, 150, 1900, 30, "FRAME")
F.circle(25, 30, 30, "FRAME")
F.circle(1875, 30, 30, "FRAME")
F.line(-150, 0, 2050, 0, "OUTLINE")
# panel surya
for px in (-50, 980):
    F.rect(px, 2000, 970, 40, "SOLAR")
    for k in range(1, 6):
        F.line(px + k * 970 / 6, 2000, px + k * 970 / 6, 2040, "SOLAR")
# rak bawah: baterai, MPPT/inverter, tangki air
F.rect(80, 180, 400, 250, "ELECTRIC")
F.rect(120, 430, 60, 30, "ELECTRIC")
F.rect(380, 430, 60, 30, "ELECTRIC")
F.text("BATERAI 24V 100Ah", 280, 305, 30)
F.rect(520, 180, 300, 200, "ELECTRIC")
F.text("MPPT + INVERTER", 670, 280, 28)
F.rect(900, 180, 350, 340, "WATER")
F.text("TANGKI AIR 60L", 1075, 350, 30)
# hopper + pre-cleaning
F.poly([(80, 1500), (440, 1500), (320, 1260), (200, 1260)])
F.rect(60, 840, 400, 420, "WATER")
F.line(100, 1210, 420, 1210, "WATER")
for x in (140, 200, 260, 320, 380):
    F.line(x, 1205, x - 12, 1150, "WATER")
F.poly([(260, 840), (260, 520), (900, 520)], "WATER", close=False)
# shredder
F.poly([(440, 1200), (440, 1250), (600, 1320), (600, 1270)])
F.rect(520, 1040, 340, 260)
for cx in (640, 760):
    F.circle(cx, 1170, 55)
    F.circle(cx, 1170, 12)
    for i in range(10):
        a = i * math.pi / 5
        F.line(cx + math.cos(a) * 37, 1170 + math.sin(a) * 37, cx + math.cos(a) * 61, 1170 + math.sin(a) * 61)
F.rect(560, 860, 260, 140, "ELECTRIC")
F.line(690, 1000, 690, 1040, "CENTER")
F.poly([(830, 1060), (860, 1100), (990, 1250), (960, 1200)])
# ekstruder
F.rect(880, 1030, 80, 100, "ELECTRIC")
F.poly([(960, 1260), (1100, 1260), (1065, 1110), (995, 1110)])
F.rect(960, 1050, 490, 60)
F.poly([(975 + i * 20, 1060 if i % 2 else 1100) for i in range(24)], "HIDDEN", close=False)
F.line(930, 1080, 1540, 1080, "CENTER")
for hx, zn in ((1010, "Z1"), (1160, "Z2"), (1310, "Z3")):
    F.rect(hx, 1036, 100, 88, "HEATER")
    F.text(zn, hx + 50, 1150, 28, "HEATER")
# nozzle, puller, spool, pendingin, timbangan
F.poly([(1450, 1045), (1450, 1115), (1505, 1095), (1505, 1065)])
F.line(1505, 1080, 1700, 1080, "COMPONENT")
F.circle(1600, 1100, 16)
F.circle(1600, 1060, 16)
F.circle(1760, 1170, 95)
F.circle(1760, 1170, 22)
F.rect(1745, 880, 30, 200, "FRAME")
F.rect(1540, 900, 180, 70, "WATER")
F.rect(1530, 840, 300, 34)
F.rect(1545, 874, 150, 20)
# panel kontrol
F.rect(1120, 860, 290, 150, "ELECTRIC")
F.rect(1145, 890, 120, 76, "ELECTRIC")
F.circle(1370, 950, 22, "HEATER")
F.circle(1310, 910, 12, "ELECTRIC")
F.circle(1350, 895, 12, "ELECTRIC")
# label
F.label("1. HOPPER", 260, 1440, 60, 1700, left=True)
F.label("2. PRE-CLEANING", 110, 1000, -40, 1120, left=True)
F.label("3. SHREDDER ±5 mm + MOTOR 750 W", 700, 1260, 560, 1620)
F.label("4. HEATER BAND 3 ZONA 160-230°C", 1210, 1124, 1100, 1520)
F.label("5. EKSTRUDER SCREW L/D 20", 1000, 1250, 880, 1760)
F.label("6. NOZZLE & DIE (TUKAR CEPAT)", 1480, 1100, 1500, 1360)
F.label("7. SPOOL FILAMEN", 1760, 1265, 1720, 1860)
F.label("8. TIMBANGAN DIGITAL", 1680, 860, 1700, 700)
F.label('9. PANEL LCD 4.3" + E-STOP', 1205, 930, 1150, 600)
F.label("10. PANEL SURYA 2 x 300 Wp", 700, 2040, 600, 2180)
# dimensi
F.hdim(0, 1900, 0, -170)
F.vdim(0, 2040, 1950, 2130)
F.vdim(0, 840, 0, -260)
F.title("TAMPAK DEPAN", 950, -420, "Skala 1:10")


# ── TAMPAK SAMPING KANAN ─────────────────────────────────────────
S = View(3200, 2950)
S.rect(0, 60, 50, 740, "FRAME")
S.rect(750, 60, 50, 740, "FRAME")
S.rect(0, 840, 50, 1140, "FRAME")
S.rect(750, 840, 50, 1340, "FRAME")
S.rect(0, 800, 800, 40, "FRAME")
S.rect(0, 150, 800, 30, "FRAME")
S.circle(25, 30, 30, "FRAME")
S.circle(775, 30, 30, "FRAME")
S.line(-150, 0, 950, 0, "OUTLINE")
tilt = math.radians(15)
x0, y0, L, T = -100, 1960, 1035, 40
p1 = (x0, y0)
p2 = (x0 + L * math.cos(tilt), y0 + L * math.sin(tilt))
p3 = (p2[0] - T * math.sin(tilt), p2[1] + T * math.cos(tilt))
p4 = (x0 - T * math.sin(tilt), y0 + T * math.cos(tilt))
S.poly([p1, p2, p3, p4], "SOLAR")
S.text("15°", 180, 1930, 32, "DIM")
S.poly([(220, 1500), (580, 1500), (460, 1260), (340, 1260)])
S.rect(200, 840, 400, 420, "WATER")
S.circle(400, 1080, 30)
S.circle(400, 1080, 44, "HEATER")
S.rect(370, 1075, 60, 190)
S.rect(-20, 860, 20, 150, "ELECTRIC")
S.rect(100, 180, 400, 250, "ELECTRIC")
S.rect(520, 180, 250, 340, "WATER")
S.hdim(0, 800, 0, -170)
S.vdim(0, 2180, 800, 1000)
S.title("TAMPAK SAMPING KANAN", 400, -420, "Skala 1:10")


# ── TAMPAK ATAS ──────────────────────────────────────────────────
A = View(620, 1350)
A.rect(0, 0, 1900, 800, "FRAME")
for (lx, ly) in ((0, 0), (1850, 0), (0, 750), (1850, 750)):
    A.rect(lx, ly, 50, 50, "FRAME")
A.rect(-50, -100, 970, 1000, "HIDDEN")
A.rect(980, -100, 970, 1000, "HIDDEN")
A.rect(60, 200, 400, 400, "WATER")
A.rect(80, 220, 360, 360)
A.rect(200, 340, 120, 120)
for (ax, ay), (bx, by) in (((80, 220), (200, 340)), ((440, 220), (320, 340)), ((80, 580), (200, 460)), ((440, 580), (320, 460))):
    A.line(ax, ay, bx, by)
A.rect(520, 250, 340, 300)
A.line(640, 230, 640, 570, "CENTER")
A.line(760, 230, 760, 570, "CENTER")
A.rect(560, 300, 260, 200, "HIDDEN")
A.rect(880, 350, 80, 100, "ELECTRIC")
A.rect(960, 370, 490, 60)
A.rect(995, 365, 70, 70)
for hx in (1010, 1160, 1310):
    A.rect(hx, 356, 100, 88, "HEATER")
A.poly([(1450, 380), (1505, 390), (1505, 410), (1450, 420)])
A.line(930, 400, 1540, 400, "CENTER")
A.rect(1665, 370, 190, 60)
A.rect(1540, 340, 180, 120, "WATER")
A.rect(1530, 560, 300, 200)
A.rect(1120, 0, 290, 60, "ELECTRIC")
A.text("HOPPER", 260, 650, 30)
A.text("SHREDDER", 690, 600, 30)
A.text("EKSTRUDER + HEATER", 1205, 520, 30)
A.text("TIMBANGAN", 1680, 660, 30)
A.text("PANEL", 1265, 110, 26)
A.text("OUTLINE PANEL SURYA (DI ATAS)", 950, 850, 28, "HIDDEN")
A.hdim(0, 1900, 0, -250)
A.vdim(0, 800, 1900, 2080)
A.title("TAMPAK ATAS", 950, -470, "Skala 1:10")


# ── DIAGRAM ALIR MATERIAL ────────────────────────────────────────
bw, bh, gap, bx0, by0 = 520, 230, 100, 4450, 4900
steps = [("HOPPER", "Input plastik"), ("PRE-CLEANING", "Cuci & bilas"), ("SHREDDER", "Cacah ±5 mm"),
         ("HEATER+EKSTRUDER", "160-230 °C"), ("NOZZLE & CETAK", "Filamen/Lembar/PVC"), ("TIMBANGAN", "Berat otomatis")]
for i, (t, s) in enumerate(steps):
    x = bx0 + i * (bw + gap)
    box(x, by0, bw, bh, t, s)
    if i:
        arrow(x - gap, by0 + bh / 2, x, by0 + bh / 2)
View(0, 0).title("DIAGRAM ALIR MATERIAL", bx0 + (6 * bw + 5 * gap) / 2, by0 + bh + 180)

# ── DIAGRAM ENERGI & IoT ─────────────────────────────────────────
ey = 3950
box(4450, ey, 520, 230, "PANEL SURYA", "2 x 300 Wp")
box(5070, ey, 520, 230, "MPPT 40A", "Charge controller")
box(5690, ey, 520, 230, "BATERAI", "24V 100Ah LiFePO4")
box(6310, ey, 520, 230, "INVERTER HYBRID", "2 kW, auto PLN")
box(6930, ey, 1100, 230, "BEBAN MESIN", "Heater 900W · Motor 1.1kW · Pompa")
arrow(4970, ey + 115, 5070, ey + 115)
arrow(5590, ey + 115, 5690, ey + 115)
arrow(6210, ey + 115, 6310, ey + 115)
arrow(6830, ey + 115, 6930, ey + 115)
box(6310, ey - 420, 520, 200, "PLN (CADANGAN)", "220 V AC")
arrow(6570, ey - 220, 6570, ey)

iy = 3050
box(4450, iy, 620, 260, "SENSOR", "Termokopel K · Load cell · Level · Arus")
box(5270, iy, 620, 260, "ESP32-S3", 'LCD 4.3" + E-STOP')
box(6090, iy, 620, 260, "AKTUATOR", "SSR heater · Driver motor")
box(6910, iy, 520, 260, "FIREBASE", "Firestore + Auth")
box(7530, iy - 400, 500, 260, "APLIKASI PWA", "Monitoring & kontrol")
arrow(5070, iy + 130, 5270, iy + 130)
arrow(5890, iy + 130, 6090, iy + 130)
msp.add_lwpolyline([(5580, iy), (5580, iy - 150), (7170, iy - 150)], dxfattribs={"layer": "BLOCK"})
arrow(7170, iy - 150, 7170, iy)
arrow(7430, iy + 130, 7780, iy + 130)
arrow(7780, iy + 130, 7780, iy - 140)
View(0, 0).title("DIAGRAM ENERGI & IoT", 6240, ey + 420)
View(0, 0).text("Wi-Fi", 6380, iy - 110, 30, "TEXT")

# ── CATATAN ──────────────────────────────────────────────────────
notes = [
    "CATATAN TEKNIS:",
    "1. Rangka besi hollow 50x50 mm tebal 2 mm, finishing cat epoxy.",
    "2. Bagian kontak plastik (hopper, tangki cuci) stainless steel 304.",
    "3. Heater band dilengkapi SSR + termokopel tipe K per zona (PID).",
    "4. Shredder dilengkapi saklar interlock tutup & E-STOP tipe NC.",
    "5. Die ekstruder tukar cepat: filamen 1.75 mm / lembar 100x3 mm / batang 20 mm.",
    "6. Kanopi panel surya tilt 15° menghadap utara (belahan bumi selatan).",
    "7. Semua dimensi dalam mm, toleransi umum ±1 mm.",
    "8. PVC (kode resin 3) tidak dilelehkan — gas HCl berbahaya;",
    "   output 'PVC' = profil pipa/batang dari HDPE/PP/LDPE.",
]
for i, n in enumerate(notes):
    B.text(n, 4450, 2400 - i * 75, 36 if i == 0 else 30, align=TextEntityAlignment.MIDDLE_LEFT)

doc.saveas(DXF_PATH)
print("DXF  ->", DXF_PATH)

# ── Pratinjau PNG ────────────────────────────────────────────────
try:
    import matplotlib
    matplotlib.use("Agg")
    from ezdxf.addons.drawing import matplotlib as dxfplot
    from ezdxf.addons.drawing.config import Configuration, ColorPolicy
    dxfplot.qsave(msp, PNG_PATH, bg="#FFFFFF", dpi=120, size_inches=(28.03, 19.8),
                  config=Configuration(color_policy=ColorPolicy.BLACK))
    print("PNG  ->", PNG_PATH)
except Exception as e:  # pratinjau opsional
    print("PNG dilewati:", e)

# Salin ke folder hosting
pub = ROOT / "public" / "cad"
pub.mkdir(parents=True, exist_ok=True)
for f in (DXF_PATH, PNG_PATH):
    if f.exists():
        shutil.copy2(f, pub / f.name)
print("Disalin ke", pub)
