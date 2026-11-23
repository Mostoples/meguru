"""
MEGURU app2 — latar bergerak (loop mulus) & pola tileable.

  blender -b --factory-startup -P cad/blender/app_assets/scenes.py -- bg   [--frames 144] [--res 540]
  blender -b --factory-startup -P cad/blender/app_assets/scenes.py -- pat

bg  → build/bg/f_0000.png …  (transparan; pack.py menempelkannya di atas --bg lalu encode MP4/WebM + poster)
pat → build/pat/pat_pellets.png, pat_hex.png (tileable: objek di tepi digandakan ke ±periode)
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L  # noqa: E402
from lib import M, cyl, rbox, sphere, torus, pellet, empty  # noqa: E402


# ── latar bergerak ────────────────────────────────────────────────
def bg():
    frames = L.arg("--frames", 144)
    res = L.arg("--res", 540)
    L.reset()
    sc = L.setup((res, int(res * 16 / 9)), L.arg("--samples", 20), transparent=True)
    m = M()
    soft = dict(white=m["white"], ice=m["ice"], sky=m["sky"], blue=m["blue"])
    rnd = random.Random(21)
    items = []
    # bidang pandang ortho: lebar 9, tinggi 16 (unit), objek tersebar + kedalaman
    kinds = ["pellet", "pellet", "pellet", "torus", "sphere", "pill", "pellet", "cube"]
    for i in range(22):
        k = kinds[i % len(kinds)]
        mat_ = [soft["white"], soft["ice"], soft["sky"], soft["white"], soft["blue"]][rnd.randrange(5) if k != "sphere" else 4]
        s = rnd.uniform(0.35, 0.9)
        e = empty(f"apung_{i}")
        if k == "pellet":
            pellet(mat_, (0, 0, 0), s=s * 0.55, parent=e)
        elif k == "torus":
            torus(s * 0.8, s * 0.24, mat_, parent=e)
        elif k == "sphere":
            sphere(s * 0.45, mat_, parent=e)
        elif k == "pill":
            cyl(s * 0.3, s * 1.0, mat_, parent=e)
            sphere(s * 0.3, mat_, (0, 0, s * 0.5), parent=e)
            sphere(s * 0.3, mat_, (0, 0, -s * 0.5), parent=e)
        else:
            rbox(s, s, s, s * 0.25, mat_, parent=e)
        base = Vector((rnd.uniform(-4.6, 4.6), rnd.uniform(-3, 3), rnd.uniform(-8.4, 8.4)))
        items.append(dict(e=e, base=base, amp=Vector((rnd.uniform(0.15, 0.5), 0, rnd.uniform(0.25, 0.7))),
                          ph=rnd.uniform(0, 6.28), cyc=rnd.choice((1, 1, 2)),
                          rot0=Vector((rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))),
                          spin=Vector((rnd.choice((-1, 0, 1)), rnd.choice((-1, 1)), 0)) * (2 * math.pi)))
    cd = bpy.data.cameras.new("kamera")
    cam = L.link(bpy.data.objects.new("kamera", cd))
    cd.type = "ORTHO"
    cd.ortho_scale = 16
    cam.location = (0, -20, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = cam
    seq = os.path.join(L.BUILD, "bg")
    os.makedirs(seq, exist_ok=True)
    for f in range(frames):
        p = os.path.join(seq, "f_%04d.png" % f)
        if os.path.exists(p):
            continue
        t = f / frames
        for it in items:
            a = 2 * math.pi * it["cyc"] * t + it["ph"]
            it["e"].location = it["base"] + Vector((it["amp"].x * math.cos(a), 0, it["amp"].z * math.sin(a)))
            it["e"].rotation_euler = it["rot0"] + it["spin"] * t
        L.render(p)


# ── pola tileable ─────────────────────────────────────────────────
def tile_camera(sc, w, h):
    cd = bpy.data.cameras.new("kamera")
    cam = L.link(bpy.data.objects.new("kamera", cd))
    cd.type = "ORTHO"
    cd.ortho_scale = max(w, h)
    cam.location = (w / 2, h / 2, 20)
    cam.rotation_euler = (0, 0, 0)
    sc.camera = cam


def sun(sc):
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    ld = bpy.data.lights.new("matahari", "SUN")
    ld.energy, ld.angle = 3.2, math.radians(12)
    ob = L.link(bpy.data.objects.new("matahari", ld))
    ob.rotation_euler = (math.radians(35), math.radians(-25), 0)


def wrapped(place, w, h, x, y):
    for dx in (-w, 0, w):
        for dy in (-h, 0, h):
            place(x + dx, y + dy)


def pat_pellets():
    L.reset()
    T = 10.0
    sc = L.setup((512, 512), 48, transparent=True, lights=False)
    sun(sc)
    m = M()
    rnd = random.Random(5)
    for i in range(16):
        x, y = rnd.uniform(0, T), rnd.uniform(0, T)
        mm = [m["white"], m["ice"], m["sky"], m["white"]][i % 4]
        s, rot = rnd.uniform(0.22, 0.34), (rnd.uniform(0, 70), rnd.uniform(0, 70), rnd.uniform(0, 180))
        wrapped(lambda X, Y: pellet(mm, (X, Y, 0), rot, s=s), T, T, x, y)
    tile_camera(sc, T, T)
    L.render(os.path.join(L.BUILD, "pat", "pat_pellets.png"))


def pat_hex():
    L.reset()
    r = 1.0
    W, H = 4 * math.sqrt(3) * r, 6 * r
    sc = L.setup((554, 480), 48, transparent=True, lights=False)
    sun(sc)
    m = M()
    for row in range(4):
        for col in range(4):
            x = col * math.sqrt(3) * r + (row % 2) * math.sqrt(3) * r / 2
            y = row * 1.5 * r
            def place(X, Y):
                ob = cyl(r * 0.8, 0.12, m["white"], (X, Y, 0), (0, 0, 0), seg=6)
                L.bev(ob, 0.08, 4, angle=20)
            wrapped(place, W, H, x, y)
    tile_camera(sc, W, H)
    L.render(os.path.join(L.BUILD, "pat", "pat_hex.png"))


if __name__ == "__main__":
    mode = (L.positional() or ["bg"])[0]
    if mode == "pat":
        pat_pellets()
        pat_hex()
    else:
        bg()
    print("DONE")
