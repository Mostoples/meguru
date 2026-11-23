"""
MEGURU — pustaka bersama pemodelan Blender (satuan mm, 1 unit = 1 m).

Dipakai oleh meguru_variants.py (varian B vertikal & varian C boks).
Varian A (horizontal) tetap memakai meguru_model.py yang lama.
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

MM = 0.001


# ── Scene ─────────────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.length_unit = "MILLIMETERS"
    return sc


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


def materials():
    return {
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
        "water": mat("Air", (0.28, 0.58, 0.78), 0.0, 0.1, alpha=0.55, transmission=0.8),
        "red": mat("Merah", (0.52, 0.02, 0.03), 0.0, 0.32),
        "yellow": mat("Kuning", (0.78, 0.55, 0.05), 0.0, 0.4),
        "green": mat("Hijau", (0.05, 0.45, 0.25), 0.0, 0.4),
        "rubber": mat("Karet", (0.022, 0.024, 0.026), 0.0, 0.75),
        "copper": mat("Tembaga", (0.55, 0.26, 0.10), 0.9, 0.3),
        "lcd": mat("Layar LCD", (0.02, 0.10, 0.12), 0.0, 0.15, emission=(0.10, 0.62, 0.66), emission_str=2.6),
        "filament": mat("Filamen", (0.06, 0.50, 0.56), 0.0, 0.40),
        "label": mat("Label", (0.93, 0.95, 0.96), 0.0, 0.45),
        "glass": mat("Kaca", (0.85, 0.9, 0.95), 0.0, 0.05, alpha=0.30, transmission=0.9),
    }


def put(obj, c, m=None, bevel=0.0, segments=2):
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
    return obj


# ── Primitif ──────────────────────────────────────────────────────
def box(name, x0, y0, z0, x1, y1, z1, m, c, bevel=1.2):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.location = ((x0 + x1) / 2 * MM, (y0 + y1) / 2 * MM, (z0 + z1) / 2 * MM)
    o.scale = (abs(x1 - x0) * MM, abs(y1 - y0) * MM, abs(z1 - z0) * MM)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return put(o, c, m, bevel)


def cyl(name, axis, cc, r, a, b, m, c, verts=48, r2=None, bevel=0.0, smooth=True):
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
    return o


def loft(name, ring_a, ring_b, m, c, thickness=0.0, cap_bottom=True, cap_top=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    va = [bm.verts.new((p[0] * MM, p[1] * MM, p[2] * MM)) for p in ring_a]
    vb = [bm.verts.new((p[0] * MM, p[1] * MM, p[2] * MM)) for p in ring_b]
    for i in range(len(ring_a)):
        j = (i + 1) % len(ring_a)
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
    return [(cx - w / 2, cy - d / 2, z), (cx + w / 2, cy - d / 2, z),
            (cx + w / 2, cy + d / 2, z), (cx - w / 2, cy + d / 2, z)]


def pipe(name, pts, r, m, c):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r * MM
    cu.bevel_resolution = 5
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


def solar_panel(name, x0, y0, x1, y1, z, tilt_deg, M, c, cells_x=6, cells_y=10):
    """Panel PV miring: bingkai + permukaan sel + busbar."""
    tan = math.tan(math.radians(tilt_deg))
    zc = lambda yy: z + (yy - y0) * tan
    loft(f"{name}_frame", [(x0, y0, zc(y0)), (x1, y0, zc(y0)), (x1, y1, zc(y1)), (x0, y1, zc(y1))],
         [(x0, y0, zc(y0) + 36), (x1, y0, zc(y0) + 36), (x1, y1, zc(y1) + 36), (x0, y1, zc(y1) + 36)],
         M["alu"], c, cap_top=True)
    m_ = 22
    loft(f"{name}_cells",
         [(x0 + m_, y0 + m_, zc(y0 + m_) + 32), (x1 - m_, y0 + m_, zc(y0 + m_) + 32),
          (x1 - m_, y1 - m_, zc(y1 - m_) + 32), (x0 + m_, y1 - m_, zc(y1 - m_) + 32)],
         [(x0 + m_, y0 + m_, zc(y0 + m_) + 38), (x1 - m_, y0 + m_, zc(y0 + m_) + 38),
          (x1 - m_, y1 - m_, zc(y1 - m_) + 38), (x0 + m_, y1 - m_, zc(y1 - m_) + 38)],
         M["pv"], c, cap_top=True)
    for k in range(1, cells_x):
        xx = x0 + m_ + k * (x1 - x0 - 2 * m_) / cells_x
        loft(f"{name}_bv{k}", [(xx - 3, y0 + m_, zc(y0 + m_) + 38), (xx + 3, y0 + m_, zc(y0 + m_) + 38),
                               (xx + 3, y1 - m_, zc(y1 - m_) + 38), (xx - 3, y1 - m_, zc(y1 - m_) + 38)],
             [(xx - 3, y0 + m_, zc(y0 + m_) + 39.5), (xx + 3, y0 + m_, zc(y0 + m_) + 39.5),
              (xx + 3, y1 - m_, zc(y1 - m_) + 39.5), (xx - 3, y1 - m_, zc(y1 - m_) + 39.5)],
             M["pvline"], c, cap_top=True)
    for k in range(1, cells_y):
        yy = y0 + m_ + k * (y1 - y0 - 2 * m_) / cells_y
        loft(f"{name}_bh{k}", [(x0 + m_, yy - 2.5, zc(yy) + 38), (x1 - m_, yy - 2.5, zc(yy) + 38),
                               (x1 - m_, yy + 2.5, zc(yy) + 38), (x0 + m_, yy + 2.5, zc(yy) + 38)],
             [(x0 + m_, yy - 2.5, zc(yy) + 39.2), (x1 - m_, yy - 2.5, zc(yy) + 39.2),
              (x1 - m_, yy + 2.5, zc(yy) + 39.2), (x0 + m_, yy + 2.5, zc(yy) + 39.2)],
             M["pvline"], c, cap_top=True)


def caster(name, x, y, M, c, plate=40, z_top=120):
    box(f"{name}_plate", x - 45, y - 45, z_top - 10, x + 45, y + 45, z_top, M["motor"], c, bevel=1)
    box(f"{name}_fork", x - 24, y - 16, 34, x + 24, y + 16, z_top - 10, M["motor"], c, bevel=2)
    cyl(f"{name}_wheel", "x", (y, 34), 34, x - 14, x + 14, M["rubber"], c, verts=36)
    cyl(f"{name}_hub", "x", (y, 34), 12, x - 16, x + 16, M["alu"], c, verts=20)


def louvers(name, x0, x1, y, z_top, M, c, n=6, step=26, depth=6):
    for k in range(n):
        box(f"{name}_{k}", x0, y - depth, z_top - k * step, x1, y, z_top - k * step + 8, M["dark"], c, bevel=0.5)


# ── Panggung, cahaya, kamera, render ─────────────────────────────
def studio(sc, center, floor_size=16):
    bpy.ops.mesh.primitive_plane_add(size=floor_size, location=(center[0], center[1], 0))
    floor = bpy.context.object
    floor.name = "lantai"
    floor.is_shadow_catcher = True

    world = bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.72, 0.80, 0.84, 1)
    bg.inputs[1].default_value = 0.42

    def light(name, kind, loc, energy, size=4.0, rot=(0, 0, 0)):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        if kind == "AREA":
            ld.size = size
        if kind == "SUN":
            ld.angle = math.radians(3)
        o = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = rot
        return o

    light("key", "AREA", (center[0] - 2.4, center[1] - 3.0, 3.6), 330, 4.5, (math.radians(52), 0, math.radians(-35)))
    light("fill", "AREA", (center[0] + 3.4, center[1] - 2.6, 2.4), 130, 4.5, (math.radians(70), 0, math.radians(58)))
    light("rim", "AREA", (center[0] + 1.6, center[1] + 3.4, 3.2), 170, 3.5, (math.radians(-55), 0, math.radians(20)))
    light("sun", "SUN", (center[0], center[1], 6), 0.9, rot=(math.radians(35), math.radians(12), math.radians(-40)))

    target = bpy.data.objects.new("target", None)
    sc.collection.objects.link(target)
    target.location = center

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 55
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = target
    sc.camera = cam
    return cam, target


def setup_render(sc, samples=110, res_x=2000, transparent=True):
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.cycles.sample_clamp_direct = 8.0
    sc.cycles.sample_clamp_indirect = 3.0
    sc.cycles.blur_glossy = 1.5
    sc.render.resolution_x = res_x
    sc.render.resolution_y = int(res_x * 0.75)
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = -0.55
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dtype in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dtype
            prefs.get_devices()
            if [d for d in prefs.devices if d.type == dtype]:
                for d in prefs.devices:
                    d.use = d.type in (dtype, "CPU")
                sc.cycles.device = "GPU"
                print("GPU:", dtype)
                break
        except TypeError:
            pass


def shot(sc, cam, target, out_dir, name, az, el, dist, focus, lens=55):
    target.location = Vector(focus)
    cam.data.lens = lens
    a, e = math.radians(az), math.radians(el)
    cam.location = (focus[0] + dist * math.cos(e) * math.sin(a),
                    focus[1] - dist * math.cos(e) * math.cos(a),
                    focus[2] + dist * math.sin(e))
    os.makedirs(out_dir, exist_ok=True)
    sc.render.filepath = os.path.join(out_dir, name)
    bpy.ops.render.render(write_still=True)
    print("render ->", name)
