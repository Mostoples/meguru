"""
MEGURU — plat latar beraura, dirender di atas hitam murni (dipadukan di web lewat
mix-blend-mode: screen sehingga hitamnya "hilang").

  blender -b -P cad/blender/aura/aura_plat.py -- --only pita,butir [--samples 96]

  pita  : untaian cahaya aurora aqua→indigo yang meliuk
  butir : serpihan & pelet plastik melayang dengan kedalaman bidang (bahan baku MEGURU)
  cincin: cincin cahaya perspektif (pembatas bagian)

Keluaran: cad/blender/aura/out/plat/
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aura_lib as L  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default

ONLY = [s for s in arg("--only", "pita,butir,cincin").split(",") if s]
SAMPLES = arg("--samples", 96)
OUT = os.path.join(HERE, "out", "plat")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    L.world(sc, color=(0, 0, 0), strength=0.0)
    return sc


def gradient_emission(name, c0, c1, strength, axis="X", span=(-6, 6)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = span[0]
    mr.inputs["From Max"].default_value = span[1]
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c0, 1)
    ramp.color_ramp.elements[1].color = (*c1, 1)
    e0 = ramp.color_ramp.elements.new(0.5)
    e0.color = (0.3, 0.75, 0.95, 1)
    # redup di kedua ujung agar untaian 'muncul dari gelap'
    fade = nt.nodes.new("ShaderNodeFloatCurve")
    cm = fade.mapping
    cm.curves[0].points[0].location = (0.0, 0.0)
    cm.curves[0].points[1].location = (1.0, 0.0)
    cm.curves[0].points.new(0.3, 1.0)
    cm.curves[0].points.new(0.72, 1.0)
    cm.update()
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = strength
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs[axis], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(mr.outputs["Result"], fade.inputs["Value"])
    nt.links.new(fade.outputs["Value"], mul.inputs[0])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(mul.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def strand(name, pts, r, mat):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = r
    cd.bevel_resolution = 3
    sp = cd.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    sp.order_u = 4
    sp.use_endpoint_u = True
    sp.resolution_u = 24
    o = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(o)
    cd.materials.append(mat)
    return o


def plat_pita():
    sc = reset()
    rnd = random.Random(11)
    mat = gradient_emission("pita", L.AQUA, L.INDIGO, 3.2)
    mat_tipis = gradient_emission("pita_t", (0.6, 0.95, 1.0), (0.55, 0.45, 1.0), 1.4)
    for band in range(3):
        base_z = (-0.6, 0.15, 0.9)[band]
        ph = rnd.uniform(0, math.tau)
        amp = (0.85, 0.6, 0.45)[band]
        for k in range(22):
            off = (k - 11) * 0.018
            pts = []
            for i in range(18):
                x = -6.5 + 13 * i / 17
                z = base_z + amp * math.sin(x * 0.55 + ph + k * 0.035) + 0.25 * math.sin(x * 1.3 + ph * 2) + off
                y = 1.2 * math.sin(x * 0.4 + band) + k * 0.012
                pts.append((x, y, z))
            strand(f"u{band}_{k}", pts, 0.006 if k % 4 else 0.011, mat if k % 5 == 0 else mat_tipis)
    cam = L.new_camera()
    L.camera_on(cam, (0, 0, 0.1), 0, 3, 9.5, 42)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 9.3
    cam.data.dof.aperture_fstop = 1.6
    L.setup(sc, 2560, 1440, samples=SAMPLES, transparent=False, look="AgX - Punchy")
    L.bloom(sc, threshold=0.6, size=9, mix=-0.2, dispersion=0.01)
    L.render_still(sc, os.path.join(OUT, "pita.png"))


def plastik_mat(name, color, rough=0.38):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Subsurface Weight"].default_value = 0.35
    bs.inputs["Subsurface Radius"].default_value = (0.2, 0.2, 0.2)
    bs.inputs["Coat Weight"].default_value = 0.4
    return m


def plat_butir():
    sc = reset()
    rnd = random.Random(5)
    warna = [(0.85, 0.92, 0.94), (0.20, 0.55, 0.95), (0.15, 0.78, 0.62), (0.95, 0.55, 0.20),
             (0.90, 0.85, 0.30), (0.50, 0.87, 0.90), (0.95, 0.35, 0.45)]
    mats = [plastik_mat(f"pl{i}", c) for i, c in enumerate(warna)]
    kaca = L.glass_mat("pl_kaca", tint=L.AQUA, rough=0.1)
    for i in range(170):
        x = rnd.uniform(-6.0, 6.0)
        y = rnd.uniform(-2.5, 5.5)
        z = rnd.uniform(-2.6, 2.6)
        s = rnd.uniform(0.07, 0.2) * (1 + y * 0.06)
        if rnd.random() < 0.45:     # pelet silinder
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=s * 0.55, depth=s * 0.7, location=(x, y, z))
        else:                        # serpihan hasil cacah
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
            o = bpy.context.object
            o.scale = (s * rnd.uniform(0.9, 1.9), s * rnd.uniform(0.9, 1.6), s * rnd.uniform(0.12, 0.25))
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o = bpy.context.object
        o.rotation_euler = (rnd.uniform(0, math.tau), rnd.uniform(0, math.tau), rnd.uniform(0, math.tau))
        bev = o.modifiers.new("b", "BEVEL"); bev.width = s * 0.06; bev.segments = 2
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.materials.append(kaca if rnd.random() < 0.12 else rnd.choice(mats))
    cam = L.new_camera()
    L.camera_on(cam, (0, 0.8, 0), 0, 2, 8.0, 40)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 7.6
    cam.data.dof.aperture_fstop = 1.4
    L.area("key", (-4, -5, 5), (0, 1, 0), 2600, 5.0, (0.95, 0.98, 1.0))
    L.area("rim_aqua", (5, 6, 2), (0, 1, 0), 4200, 4.0, L.AQUA)
    L.area("rim_indigo", (-6, 6, -1), (0, 1, 0), 3600, 4.0, L.INDIGO)
    L.setup(sc, 2560, 1440, samples=SAMPLES, transparent=False, look="AgX - Punchy")
    L.bloom(sc, threshold=0.9, size=8, mix=-0.45, dispersion=0.008)
    L.render_still(sc, os.path.join(OUT, "butir.png"))


def plat_cincin():
    sc = reset()
    for r, w, col, s in ((2.2, 0.012, L.AQUA, 9.0), (2.6, 0.006, L.INDIGO, 5.0), (3.4, 0.004, L.AQUA, 2.0)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=w, major_segments=256, minor_segments=12)
        t = bpy.context.object
        t.data.materials.append(L.emission_mat(f"c{r}", col, s))
    bpy.ops.mesh.primitive_plane_add(size=9)
    pl = bpy.context.object
    pl.data.materials.append(L.radial_emission_mat("kolam", L.TEAL, 1.2, power=2.4))
    cam = L.new_camera()
    L.camera_on(cam, (0, 0, 0), 0, 11, 9.0, 50)
    L.setup(sc, 2560, 900, samples=SAMPLES, transparent=False)
    L.bloom(sc, threshold=0.6, size=9, mix=-0.2, dispersion=0.012)
    L.render_still(sc, os.path.join(OUT, "cincin.png"))


for nama in ONLY:
    {"pita": plat_pita, "butir": plat_butir, "cincin": plat_cincin}[nama]()
print("SELESAI plat")
