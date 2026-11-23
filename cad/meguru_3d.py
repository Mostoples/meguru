"""
MEGURU — Model 3D mesin + render + gambar isometrik (DXF untuk LibreCAD)

Model dibangun dari primitif (box, silinder, frustum, heksahedron miring) dalam satuan mm,
lalu:
  1. dirender dengan z-buffer (numpy) → PNG berwarna beresolusi tinggi (untuk presentasi)
  2. garis tepi terlihat (hidden-line removed) → DXF isometrik 3D (dibuka/diedit di LibreCAD)

Jalankan:  python cad/meguru_3d.py
Output:    cad/3d/*.png, cad/3d/anchors_*.json, cad/MEGURU_3D_isometrik.dxf
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE / "3d"
OUT.mkdir(exist_ok=True)


def hexcol(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


# ── Material ──────────────────────────────────────────────────────
MAT = {
    "frame": "#34464c", "steel": "#c6d0d3", "brand": "#13a9b7", "aqua": "#80dee5", "dark": "#1f2d33",
    "motor": "#56666c", "heater": "#e2701f", "barrel": "#a3aeb2", "pv": "#1d4478", "pvframe": "#d5dadc",
    "battery": "#26343c", "white": "#f3f7f8", "water": "#8cc4ea", "red": "#d63a44", "yellow": "#f2c230",
    "lcd": "#0e4a55", "green": "#2fbf86", "rubber": "#15191b", "filament": "#46c9d4",
}


class Part:
    def __init__(self, name, layer):
        self.name, self.layer = name, layer
        self.faces = []   # (verts Nx3, color, two_sided)
        self.lines = []   # (p1, p2, color) garis dekoratif

    def add_face(self, verts, color, two_sided=False):
        self.faces.append((np.array(verts, float), hexcol(MAT.get(color, color)), two_sided))


PARTS = []


def part(name, layer):
    p = Part(name, layer)
    PARTS.append(p)
    return p


def box(p, x0, y0, z0, x1, y1, z1, color):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    hexa(p, v, color)


def hexa(p, v, color):
    """8 titik: 0-3 bawah, 4-7 atas (urutan sama)."""
    idx = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for f in idx:
        p.add_face([v[i] for i in f], color)


def cylinder(p, axis, c, r, a, b, color, n=28, cap_color=None, r2=None):
    """Silinder/frustum sepanjang sumbu 'x'|'y'|'z'; c = koordinat pusat 2 sumbu lain; a..b rentang sumbu."""
    r2 = r if r2 is None else r2

    def pt(t, ang, rad):
        u, w = math.cos(ang) * rad, math.sin(ang) * rad
        if axis == "x": return (t, c[0] + u, c[1] + w)
        if axis == "y": return (c[0] + u, t, c[1] + w)
        return (c[0] + u, c[1] + w, t)

    angs = [2 * math.pi * i / n for i in range(n)]
    for i in range(n):
        a0, a1 = angs[i], angs[(i + 1) % n]
        p.add_face([pt(a, a0, r), pt(a, a1, r), pt(b, a1, r2), pt(b, a0, r2)], color)
    p.add_face([pt(a, ang, r) for ang in angs], cap_color or color)
    p.add_face([pt(b, ang, r2) for ang in reversed(angs)], cap_color or color)


def frustum_z(p, cx, cy, z0, w0, d0, z1, w1, d1, color, inner="#6d7c81"):
    b = [(cx - w0 / 2, cy - d0 / 2, z0), (cx + w0 / 2, cy - d0 / 2, z0), (cx + w0 / 2, cy + d0 / 2, z0), (cx - w0 / 2, cy + d0 / 2, z0)]
    t = [(cx - w1 / 2, cy - d1 / 2, z1), (cx + w1 / 2, cy - d1 / 2, z1), (cx + w1 / 2, cy + d1 / 2, z1), (cx - w1 / 2, cy + d1 / 2, z1)]
    for i in range(4):
        j = (i + 1) % 4
        p.add_face([b[i], b[j], t[j], t[i]], color)
    p.add_face(b, color)
    p.add_face(t, inner)  # bukaan atas (tampak gelap)


# ── MODEL ─────────────────────────────────────────────────────────
TAN = math.tan(math.radians(15))

fr = part("Rangka & kanopi", "RANGKA")
for (x, y, top) in ((0, 0, 2025), (1850, 0, 2025), (0, 750, 2226), (1850, 750, 2226)):
    box(fr, x, y, 60, x + 50, y + 50, top, "frame")
box(fr, 0, 0, 800, 1900, 800, 840, "steel")          # meja kerja
box(fr, 0, 0, 150, 1900, 800, 180, "frame")          # rak bawah
box(fr, 50, 0, 760, 1850, 40, 800, "frame")          # apron depan
box(fr, 50, 760, 760, 1850, 800, 800, "frame")       # apron belakang
box(fr, 50, 760, 470, 1850, 800, 500, "frame")       # rel belakang tengah
for x in (0, 1850):
    box(fr, x, 50, 470, x + 50, 750, 500, "frame")   # rel samping
for (x, y) in ((25, 25), (1875, 25), (25, 775), (1875, 775)):
    box(fr, x - 18, y - 12, 45, x + 18, y + 12, 60, "motor")
    cylinder(fr, "x", (y, 30), 30, x - 12, x + 12, "rubber")
# rel kanopi (purlin) mengikuti kemiringan panel
for y in (120, 640):
    z = 2000 + (y + 100) * TAN - 40
    hexa(fr, [(0, y, z), (1900, y, z), (1900, y + 40, z + 40 * TAN), (0, y + 40, z + 40 * TAN),
              (0, y, z + 30), (1900, y, z + 30), (1900, y + 40, z + 30 + 40 * TAN), (0, y + 40, z + 30 + 40 * TAN)], "frame")

pv = part("Panel surya 2 × 300 Wp", "PANEL_SURYA")
for (x0, x1) in ((-50, 930), (970, 1950)):
    y0, y1 = -100, 900
    z0, z1 = 2000, 2000 + (y1 - y0) * TAN
    hexa(pv, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1),
              (x0, y0, z0 + 35), (x1, y0, z0 + 35), (x1, y1, z1 + 35), (x0, y1, z1 + 35)], "pvframe")
    # permukaan sel (sedikit di atas bingkai)
    m = 22
    zc = lambda y: 2000 + (y - y0) * TAN + 36
    pv.add_face([(x0 + m, y0 + m, zc(y0 + m)), (x1 - m, y0 + m, zc(y0 + m)), (x1 - m, y1 - m, zc(y1 - m)), (x0 + m, y1 - m, zc(y1 - m))], "pv", two_sided=True)
    for k in range(1, 6):
        xx = x0 + m + k * (x1 - x0 - 2 * m) / 6
        pv.lines.append(((xx, y0 + m, zc(y0 + m) + 1), (xx, y1 - m, zc(y1 - m) + 1), "#8fb3d9"))
    for k in range(1, 10):
        yy = y0 + m + k * (y1 - y0 - 2 * m) / 10
        pv.lines.append(((x0 + m, yy, zc(yy) + 1), (x1 - m, yy, zc(yy) + 1), "#8fb3d9"))

bat = part("Baterai LiFePO4 24 V 100 Ah", "LISTRIK")
box(bat, 80, 250, 180, 480, 650, 430, "battery")
for x in (140, 420):
    cylinder(bat, "z", (x, 330), 16, 430, 455, "red" if x == 140 else "dark")
bat.add_face([(120, 249, 260), (440, 249, 260), (440, 249, 380), (120, 249, 380)], "brand", two_sided=True)

mppt = part("MPPT & inverter hybrid", "LISTRIK")
box(mppt, 530, 280, 180, 830, 420, 380, "white")
for i in range(7):
    box(mppt, 560 + i * 38, 262, 200, 572 + i * 38, 280, 360, "barrel")
box(mppt, 530, 460, 180, 830, 640, 420, "white")
mppt.add_face([(560, 459, 330), (700, 459, 330), (700, 459, 395), (560, 459, 395)], "lcd", two_sided=True)

tank = part("Tangki air 60 L", "AIR")
cylinder(tank, "z", (1100, 420), 170, 180, 520, "water", cap_color="#b9dcf4")
cylinder(tank, "z", (1100, 420), 45, 520, 560, "white")
cylinder(tank, "z", (1210, 330), 26, 520, 600, "motor")  # pompa

clean = part("Pre-cleaning (spray + tangki cuci)", "AIR")
box(clean, 60, 200, 840, 460, 600, 1260, "steel")
cylinder(clean, "x", (560, 1230), 14, 60, 460, "brand")          # spray bar
cylinder(clean, "z", (260, 640), 14, 520, 1230, "brand")          # pipa naik
cylinder(clean, "y", (260, 520), 14, 420, 640, "brand")
clean.add_face([(90, 199, 1150), (430, 199, 1150), (430, 199, 1230), (90, 199, 1230)], "#9fb0b5", two_sided=True)

hop = part("Hopper", "PROSES")
frustum_z(hop, 260, 400, 1260, 120, 120, 1500, 380, 380, "steel")
box(hop, 60, 180, 1500, 460, 200, 1520, "steel")                   # bibir hopper

shred = part("Shredder dual shaft ±5 mm", "PROSES")
box(shred, 520, 250, 1040, 860, 550, 1300, "brand")
frustum_z(shred, 690, 400, 1300, 180, 160, 1390, 280, 240, "brand")
hexa(shred, [(440, 360, 1330), (520, 360, 1300), (520, 440, 1300), (440, 440, 1330),
             (440, 360, 1360), (520, 360, 1330), (520, 440, 1330), (440, 440, 1360)], "steel")   # saluran dari cuci
for y in (330, 470):
    cylinder(shred, "y", (690, 1170), 10, y, y + 1, "dark")
for x in (600, 780):
    cylinder(shred, "y", (x, 1170), 34, 248, 250, "steel")                                          # bearing cap
box(shred, 560, 300, 860, 820, 500, 1000, "motor")
cylinder(shred, "x", (400, 930), 60, 820, 860, "motor", cap_color="dark")
cylinder(shred, "z", (690, 400), 22, 1000, 1040, "barrel")
hexa(shred, [(860, 370, 1220), (960, 370, 1250), (960, 430, 1250), (860, 430, 1220),
             (860, 370, 1250), (960, 370, 1280), (960, 430, 1280), (860, 430, 1250)], "steel")     # saluran ke ekstruder

ext = part("Heater 3 zona & ekstruder", "PROSES")
box(ext, 880, 350, 1030, 960, 450, 1130, "motor")
cylinder(ext, "y", (920, 1080), 44, 450, 640, "motor", cap_color="dark")
frustum_z(ext, 1030, 400, 1112, 70, 70, 1270, 160, 160, "steel")
cylinder(ext, "x", (400, 1080), 32, 960, 1450, "barrel")
for hx in (1010, 1160, 1310):
    cylinder(ext, "x", (400, 1080), 46, hx, hx + 100, "heater")
for hx in (1060, 1210, 1360):
    cylinder(ext, "z", (hx, 400), 6, 1126, 1175, "dark")                                           # termokopel

noz = part("Nozzle, die & cetakan", "PROSES")
cylinder(noz, "x", (400, 1080), 46, 1450, 1462, "steel")
cylinder(noz, "x", (400, 1080), 30, 1462, 1510, "barrel", r2=10)
cylinder(noz, "x", (400, 1080), 5, 1510, 1665, "filament", n=10)
for z in (1060, 1100):
    cylinder(noz, "y", (1600, z), 16, 340, 460, "dark")
box(noz, 1580, 330, 900, 1620, 470, 1045, "frame")
box(noz, 1540, 340, 900, 1720, 460, 970, "#bfe6f0")
noz.add_face([(1550, 350, 971), (1710, 350, 971), (1710, 450, 971), (1550, 450, 971)], "water", two_sided=True)

spool = part("Spool filamen & puller", "PROSES")
cylinder(spool, "y", (1760, 1170), 88, 372, 428, "filament")
for (a, b) in ((362, 372), (428, 438)):
    cylinder(spool, "y", (1760, 1170), 100, a, b, "dark")
cylinder(spool, "y", (1760, 1170), 20, 350, 450, "barrel")
box(spool, 1745, 385, 860, 1775, 415, 1150, "frame")
box(spool, 1700, 350, 840, 1820, 450, 860, "frame")

scale = part("Timbangan digital 5 kg", "PROSES")
box(scale, 1530, 540, 840, 1830, 780, 858, "white")
box(scale, 1545, 555, 858, 1815, 765, 874, "steel")
box(scale, 1560, 520, 845, 1700, 540, 900, "white")
scale.add_face([(1575, 519, 858), (1685, 519, 858), (1685, 519, 890), (1575, 519, 890)], "lcd", two_sided=True)

panel = part('Panel kontrol LCD 4,3" + E-stop', "KONTROL")
box(panel, 1120, 0, 860, 1410, 80, 1010, "white")
panel.add_face([(1145, -1, 890), (1265, -1, 890), (1265, -1, 966), (1145, -1, 966)], "lcd", two_sided=True)
cylinder(panel, "y", (1370, 950), 30, -6, 0, "yellow")
cylinder(panel, "y", (1370, 950), 22, -26, -6, "red")
for (x, z, col) in ((1310, 900, "green"), (1350, 900, "dark")):
    cylinder(panel, "y", (x, z), 11, -10, 0, col)
panel.lines += [((1155, -2, 950), (1210, -2, 950), "#80dee5"), ((1155, -2, 935), (1240, -2, 935), "#80dee5"), ((1155, -2, 920), (1195, -2, 920), "#80dee5")]

# Anchor callout (titik 3D untuk label bernomor)
ANCHORS = [
    ("Panel Surya 2×300 Wp", (700, 400, 2140)),
    ("Hopper", (260, 250, 1440)),
    ("Pre-Cleaning", (260, 200, 1000)),
    ("Shredder ±5 mm", (690, 250, 1170)),
    ("Heater & Ekstruder", (1210, 354, 1080)),
    ("Nozzle & Cetakan", (1500, 400, 1080)),
    ("Spool Filamen", (1760, 362, 1230)),
    ("Timbangan Digital", (1680, 540, 866)),
    ('Panel LCD 4,3" + E-stop', (1250, 0, 935)),
    ("Baterai 24 V", (280, 250, 330)),
    ("MPPT & Inverter", (680, 280, 300)),
    ("Tangki Air", (1100, 250, 380)),
]


# ── Kamera & render ───────────────────────────────────────────────
def camera(az_deg, el_deg):
    az, el = math.radians(az_deg), math.radians(el_deg)
    c = np.array([math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)])
    r = np.array([math.cos(az), math.sin(az), 0.0])
    u = np.cross(c, r)
    return c, r, u


def prepare(az, el):
    c, r, u = camera(az, el)
    light = np.array([-0.35, -0.6, 0.72])
    light /= np.linalg.norm(light)
    polys = []
    for pi, p in enumerate(PARTS):
        allv = np.concatenate([f[0] for f in p.faces])
        pc = allv.mean(axis=0)
        for fi, (v, col, two) in enumerate(p.faces):
            n = np.cross(v[1] - v[0], v[2] - v[0])
            if np.linalg.norm(n) < 1e-9 and len(v) > 3:
                n = np.cross(v[2] - v[0], v[3] - v[0])
            n = n / (np.linalg.norm(n) or 1)
            if two:
                if n @ c < 0: n = -n
            elif n @ (v.mean(axis=0) - pc) < 0:
                n = -n
            polys.append((pi, fi, v, col, n, two))
    return c, r, u, light, polys


def render(az, el, name, width=2400, height=1800, ss=2, transparent=False):
    c, r, u, light, polys = prepare(az, el)
    allv = np.concatenate([p[2] for p in polys])
    sx, sy = allv @ r, allv @ u
    W, H = width * ss, height * ss
    margin = 0.07
    scale = min(W * (1 - 2 * margin) / (sx.max() - sx.min()), H * (1 - 2 * margin) / (sy.max() - sy.min()))
    ox = (W - (sx.max() - sx.min()) * scale) / 2 - sx.min() * scale
    oy = (H - (sy.max() - sy.min()) * scale) / 2 + sy.max() * scale

    def proj(pts):
        pts = np.atleast_2d(pts)
        return np.stack([pts @ r * scale + ox, oy - pts @ u * scale], axis=1), pts @ c

    zb = np.full((H, W), -np.inf, dtype=np.float32)
    img = np.zeros((H, W, 3), dtype=np.float32)
    owner = np.full((H, W), -1, dtype=np.int32)

    face_front = {}
    for k, (pi, fi, v, col, n, two) in enumerate(polys):
        front = n @ c > 1e-6
        face_front[(pi, fi)] = front
        if not front:
            continue
        diff = max(0.0, n @ light)
        half = light + c
        half /= np.linalg.norm(half)
        spec = max(0.0, n @ half) ** 40 * 0.22
        shade = np.clip(col * (0.52 + 0.55 * diff) + 255 * spec, 0, 255)
        p2, d = proj(v)
        for t in range(1, len(v) - 1):
            tri = p2[[0, t, t + 1]]
            dd = d[[0, t, t + 1]]
            x0, x1 = int(max(0, np.floor(tri[:, 0].min()))), int(min(W, np.ceil(tri[:, 0].max()) + 1))
            y0, y1 = int(max(0, np.floor(tri[:, 1].min()))), int(min(H, np.ceil(tri[:, 1].max()) + 1))
            if x1 <= x0 or y1 <= y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            (ax, ay), (bx, by), (cx, cy) = tri
            area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if abs(area) < 1e-9:
                continue
            w0 = ((bx - xs) * (cy - ys) - (by - ys) * (cx - xs)) / area
            w1 = ((cx - xs) * (ay - ys) - (cy - ys) * (ax - xs)) / area
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            z = w0 * dd[0] + w1 * dd[1] + w2 * dd[2]
            sub = zb[y0:y1, x0:x1]
            m = inside & (z > sub)
            sub[m] = z[m]
            img[y0:y1, x0:x1][m] = shade
            owner[y0:y1, x0:x1][m] = k

    covered = zb > -np.inf

    # Garis tepi: batas, siluet, atau lipatan tajam
    segments = []  # (p2d_a, p2d_b, color, layer, 3D a, 3D b)
    for pi, p in enumerate(PARTS):
        edges = {}
        for fi, (v, col, two) in enumerate(p.faces):
            for i in range(len(v)):
                a, b = v[i], v[(i + 1) % len(v)]
                key = tuple(sorted((tuple(np.round(a, 3)), tuple(np.round(b, 3)))))
                edges.setdefault(key, []).append(fi)
        normals = {}
        for (qi, fi, v, col, n, two) in polys:
            if qi == pi:
                normals[fi] = n
        for key, fis in edges.items():
            fronts = [face_front[(pi, f)] for f in fis]
            if not any(fronts):
                continue
            draw = len(fis) == 1 or (any(fronts) and not all(fronts))
            if not draw and len(fis) >= 2:
                cosang = normals[fis[0]] @ normals[fis[1]]
                draw = cosang < math.cos(math.radians(32))
            if draw:
                segments.append((np.array(key[0]), np.array(key[1]), "#1b272b", p.layer))
        for (a, b, colr) in p.lines:
            segments.append((np.array(a, float), np.array(b, float), colr, p.layer))

    visible_runs = []
    for (a, b, colr, layer) in segments:
        pa, da = proj(a)
        pb, db = proj(b)
        length = np.linalg.norm(pb[0] - pa[0])
        nstep = max(2, int(length / 1.5))
        t = np.linspace(0, 1, nstep)
        pts3 = a[None, :] * (1 - t[:, None]) + b[None, :] * t[:, None]
        p2, d = proj(pts3)
        xi = np.clip(p2[:, 0].astype(int), 0, W - 1)
        yi = np.clip(p2[:, 1].astype(int), 0, H - 1)
        # sampel terlihat jika tidak tertutup permukaan lain (toleransi 6 mm, cek tetangga 1 px)
        best = zb[yi, xi]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            best = np.minimum(best, zb[np.clip(yi + dy, 0, H - 1), np.clip(xi + dx, 0, W - 1)])
        vis = d >= best - 6.0
        run = []
        for i in range(nstep):
            if vis[i]:
                run.append(i)
            elif run:
                if len(run) > 1:
                    visible_runs.append((p2[run[0]], p2[run[-1]], pts3[run[0]], pts3[run[-1]], colr, layer))
                run = []
        if len(run) > 1:
            visible_runs.append((p2[run[0]], p2[run[-1]], pts3[run[0]], pts3[run[-1]], colr, layer))

    # Komposisi gambar
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0) if transparent else (255, 255, 255, 255))
    # bayangan tanah lembut
    shadow = Image.new("L", (W, H), 0)
    foot = np.array([(-40, -40, 0), (1940, -40, 0), (1940, 840, 0), (-40, 840, 0)], float)
    shift = np.array([-0.25 * 900, 0.35 * 900, 0])
    fp, _ = proj(foot + shift * 0.4)
    ImageDraw.Draw(shadow).polygon([tuple(x) for x in fp], fill=110)
    shadow = shadow.filter(ImageFilter.GaussianBlur(40 * ss))
    shade_layer = Image.new("RGBA", (W, H), (11, 42, 48, 0))
    shade_layer.putalpha(shadow)
    base = Image.alpha_composite(base, shade_layer)

    obj = np.zeros((H, W, 4), dtype=np.uint8)
    obj[..., :3] = np.clip(img, 0, 255).astype(np.uint8)
    obj[..., 3] = np.where(covered, 255, 0)
    base = Image.alpha_composite(base, Image.fromarray(obj, "RGBA"))

    lines = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lines)
    for (p0, p1, _, _, colr, _) in visible_runs:
        rgb = tuple(int(x) for x in hexcol(colr))
        wdt = 2 if colr == "#1b272b" else 1
        ld.line([tuple(p0), tuple(p1)], fill=rgb + (200 if colr == "#1b272b" else 170,), width=wdt * ss)
    base = Image.alpha_composite(base, lines)

    final = base.convert("RGBa").resize((width, height), Image.LANCZOS).convert("RGBA")
    if not transparent:
        final = final.convert("RGB")
    final.save(OUT / f"{name}.png", optimize=True)

    anchors = []
    for label, pt in ANCHORS:
        p2, _ = proj(np.array(pt, float))
        anchors.append({"label": label, "x": float(p2[0, 0] / W), "y": float(p2[0, 1] / H)})
    json.dump(anchors, open(OUT / f"anchors_{name}.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)
    print("render ->", OUT / f"{name}.png", f"({len(visible_runs)} garis)")
    return visible_runs, (scale, ox, oy, W, H), anchors


# ── DXF isometrik ─────────────────────────────────────────────────
def build_dxf(views):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment

    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    colors = {"RANGKA": 8, "PANEL_SURYA": 5, "LISTRIK": 6, "AIR": 4, "PROSES": 3, "KONTROL": 1, "LABEL": 7, "BORDER": 7, "TEXT": 7}
    for n, col in colors.items():
        doc.layers.add(n, color=col)
    doc.styles.add("MEGURU", font="arial.ttf")

    SHEET_W, SHEET_H = 8410, 5940
    msp.add_lwpolyline([(0, 0), (SHEET_W, 0), (SHEET_W, SHEET_H), (0, SHEET_H)], close=True, dxfattribs={"layer": "BORDER"})
    msp.add_lwpolyline([(200, 100), (SHEET_W - 100, 100), (SHEET_W - 100, SHEET_H - 100), (200, SHEET_H - 100)], close=True, dxfattribs={"layer": "BORDER"})

    def text(s, x, y, h, align=TextEntityAlignment.MIDDLE_LEFT, layer="TEXT"):
        t = msp.add_text(s, height=h, dxfattribs={"layer": layer, "style": "MEGURU"})
        t.set_placement((x, y), align=align)

    slots = [(700, 1250, 3300, 4300), (4750, 1250, 3300, 4300)]
    for (runs, (scale, ox, oy, W, H), anchors, title), (sx0, sy0, sw, sh) in zip(views, slots):
        # piksel → mm lembar (y ke atas); pangkas margin kosong render
        xs = [c for r_ in runs for c in (r_[0][0], r_[1][0])]
        ys = [c for r_ in runs for c in (r_[0][1], r_[1][1])]
        bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
        k = min(sw / (bx1 - bx0), sh / (by1 - by0))
        tx = sx0 + (sw - (bx1 - bx0) * k) / 2 - bx0 * k
        ty = sy0 + (sh - (by1 - by0) * k) / 2 + by1 * k
        conv = lambda p: (tx + p[0] * k, ty - p[1] * k)
        for (p0, p1, _, _, colr, layer) in runs:
            lay = layer if colr == "#1b272b" else "PANEL_SURYA"
            msp.add_line(conv(p0), conv(p1), dxfattribs={"layer": lay})
        text(title, sx0 + sw / 2, sy0 + sh + 180, 80, TextEntityAlignment.MIDDLE_CENTER)
        pts = [(i, conv((a["x"] * W, a["y"] * H))) for i, a in enumerate(anchors)]
        mid = sx0 + sw / 2
        for side in ("L", "R"):
            group = sorted([q for q in pts if (q[1][0] < mid) == (side == "L")], key=lambda q: -q[1][1])
            if not group:
                continue
            lx = sx0 - 300 if side == "L" else sx0 + sw + 300
            top, bottom = sy0 + sh - 200, sy0 + 200
            step = (top - bottom) / max(1, len(group) - 1) if len(group) > 1 else 0
            for j, (i, (ax, ay)) in enumerate(group):
                ly = top - j * step if len(group) > 1 else (top + bottom) / 2
                msp.add_circle((ax, ay), 12, dxfattribs={"layer": "LABEL"})
                elbow = lx + (120 if side == "L" else -120)
                msp.add_lwpolyline([(ax, ay), (elbow, ly), (lx + (45 if side == "L" else -45), ly)], dxfattribs={"layer": "LABEL"})
                msp.add_circle((lx, ly), 45, dxfattribs={"layer": "LABEL"})
                text(str(i + 1), lx, ly, 48, TextEntityAlignment.MIDDLE_CENTER, "LABEL")

    # legenda + kop gambar
    lx, ly = 400, 900
    text("KETERANGAN KOMPONEN", lx, ly, 55)
    for i, (label, _) in enumerate(ANCHORS):
        col, row = divmod(i, 4)
        text(f"{i + 1}. {label}", lx + col * 1350, ly - 130 - row * 110, 42)
    tb = (5710, 100, 2600, 900)
    msp.add_lwpolyline([(tb[0], tb[1]), (tb[0] + tb[2], tb[1]), (tb[0] + tb[2], tb[1] + tb[3]), (tb[0], tb[1] + tb[3])], close=True, dxfattribs={"layer": "BORDER"})
    text("MEGURU — MODEL 3D ISOMETRIK", tb[0] + 40, tb[1] + 780, 70)
    text("Smart Solar-Powered Multi-Stage Plastic Recycling Machine", tb[0] + 40, tb[1] + 620, 42)
    text("Proyeksi aksonometri · hidden line removed · satuan mm", tb[0] + 40, tb[1] + 480, 38)
    text("No. Gambar MGR-3D-002  Rev. A", tb[0] + 40, tb[1] + 340, 38)
    text("Dimensi: 1900 × 800 × 2226 mm", tb[0] + 40, tb[1] + 200, 38)
    path = HERE / "MEGURU_3D_isometrik.dxf"
    doc.saveas(path)
    print("DXF  ->", path)


if __name__ == "__main__":
    runs_a, geo_a, anc_a = render(35, 24, "meguru_3d_depan_kanan", transparent=False)
    render(35, 24, "meguru_3d_depan_kanan_transparan", transparent=True)
    runs_b, geo_b, anc_b = render(-38, 20, "meguru_3d_depan_kiri", transparent=False)
    render(145, 28, "meguru_3d_belakang", width=1800, height=1400)
    build_dxf([(runs_a, geo_a, anc_a, "ISOMETRIK DEPAN-KANAN"), (runs_b, geo_b, anc_b, "ISOMETRIK DEPAN-KIRI")])
