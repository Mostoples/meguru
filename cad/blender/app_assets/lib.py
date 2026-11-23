"""
MEGURU app2 — pustaka bersama aset Blender gaya AQUENT (putih susu + biru brand, neumorph).

Dipakai oleh icons.py, machine.py, scenes.py. Satu sumber token warna: sama dengan
public/css/styles.css (--bg #E9EFF7, --blue #2F7BFF, --deep #1646D6, --sky #8CC6FF, --ice #DDEBFF).
Render: Cycles GPU (OptiX), denoise, film transparan, view transform Standard, exposure -0.35.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BUILD = os.path.join(HERE, "build")

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(flag, default):
    """--flag nilai → tipe sesuai default."""
    if flag in ARGS:
        v = ARGS[ARGS.index(flag) + 1]
        return type(default)(v)
    return default


def positional():
    out, skip = [], False
    for a in ARGS:
        if skip:
            skip = False
            continue
        if a.startswith("--"):
            skip = True
            continue
        out.append(a)
    return out


# ── palet (sRGB hex → linear) ─────────────────────────────────────
def lin(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


BG, WHITE, ICE, SKY, BLUE, DEEP = "#E9EFF7", "#F4F7FC", "#DDEBFF", "#8CC6FF", "#2F7BFF", "#1646D6"
INK, AQUA, OK, WARN, HOT, RED = "#16233F", "#2A9FCB", "#19B97A", "#F5A524", "#FF7A3D", "#FF5B6E"


# ── scene ──────────────────────────────────────────────────────────
_gpu = {"ok": False}


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras,
                 bpy.data.curves, bpy.data.worlds, bpy.data.images, bpy.data.collections):
        for b in list(coll):
            try:
                coll.remove(b)
            except Exception:
                pass


def gpu(sc):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if not _gpu["ok"]:
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                if [d for d in prefs.devices if d.type == dt]:
                    for d in prefs.devices:
                        d.use = d.type == dt
                    _gpu["ok"] = True
                    break
            except Exception:
                pass
    sc.cycles.device = "GPU" if _gpu["ok"] else "CPU"


def setup(res=(512, 512), samples=64, transparent=True, world_strength=0.9, lights=True):
    sc = bpy.context.scene
    gpu(sc)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.cycles.sample_clamp_indirect = 4.0
    sc.render.use_persistent_data = False
    sc.render.film_transparent = transparent
    sc.cycles.film_transparent_glass = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "Standard"
    try:
        sc.view_settings.look = "None"
    except Exception:
        pass
    sc.view_settings.exposure = -0.35

    w = bpy.data.worlds.new("world")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = lin("#B9CFEE")
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = lin("#FFFFFF")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = world_strength
    out = nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs[0])
    if lights:
        light("key", (4.5, -5, 7), 900, 6, "#FFFFFF")
        light("rim", (-6, 5, 4), 700, 5, "#BFD8FF")
        light("fill", (-5, -6, 1.5), 260, 7, "#FFFFFF")
        light("top", (0, 0, 9), 300, 8, "#FFFFFF")
    return sc


def light(name, loc, energy, size, color, target=(0, 0, 0)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, lin(color)[:3]
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


# ── material ───────────────────────────────────────────────────────
def _set(node, name, val):
    if name in node.inputs:
        node.inputs[name].default_value = val


def mat(name, color=WHITE, rough=0.3, metal=0.0, coat=0.0, trans=0.0, ior=1.45,
        emit=None, emit_str=0.0, grad=None, alpha=1.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    _set(b, "Base Color", lin(color))
    _set(b, "Roughness", rough)
    _set(b, "Metallic", metal)
    _set(b, "Coat Weight", coat)
    _set(b, "Coat Roughness", 0.05)
    _set(b, "Transmission Weight", trans)
    _set(b, "IOR", ior)
    if alpha < 1:
        _set(b, "Alpha", alpha)
    if emit:
        _set(b, "Emission Color", lin(emit))
        _set(b, "Emission Strength", emit_str)
    if grad:  # gradien vertikal (bawah, atas) di ruang objek
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = lin(grad[0])
        ramp.color_ramp.elements[1].color = lin(grad[1])
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        nt.links.new(sep.outputs["Z"], ramp.inputs[0])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def glass_mat(name="kaca", tint="#FFFFFF"):
    """Kaca tipis cepat: Transparent + Glossy dicampur Layer Weight (lebih bersih dari Glass BSDF)."""
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = lin(tint)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.04
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try:
        m.blend_method = "HASHED"
    except Exception:
        pass
    return m


def M():
    """Set material standar untuk adegan saat ini."""
    return dict(
        white=mat("putih", WHITE, 0.3, coat=0.5),
        ice=mat("es", ICE, 0.25, coat=0.6),
        blue=mat("biru", BLUE, 0.16, coat=1.0, grad=(DEEP, SKY)),
        blue_flat=mat("biru_rata", BLUE, 0.18, coat=1.0),
        deep=mat("biru_tua", DEEP, 0.2, coat=1.0),
        sky=mat("langit", SKY, 0.2, coat=1.0),
        chrome=mat("krom", "#E9EEF6", 0.12, metal=1.0),
        steel=mat("baja", "#B9C3D2", 0.28, metal=1.0),
        glass=glass_mat(),
        water=mat("air", "#6FB2FF", 0.03, trans=0.9, ior=1.33),
        navy=mat("navy", INK, 0.15, coat=1.0),
        glow=mat("pendar", "#38B6FF", 0.3, emit="#38B6FF", emit_str=5.0),
        hot=mat("panas", HOT, 0.25, coat=0.6, emit=HOT, emit_str=2.2),
        warn=mat("kuning", WARN, 0.2, coat=1.0),
        ok=mat("hijau", OK, 0.2, coat=1.0, grad=("#0F9A62", "#6FE3AE")),
        red=mat("merah", RED, 0.2, coat=1.0),
    )


# ── geometri ───────────────────────────────────────────────────────
def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mk(bm, name, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me))
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob.scale = scale
    if m:
        me.materials.append(m)
    if parent:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    ob = link(bpy.data.objects.new(name, None))
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    if parent:
        ob.parent = parent
    return ob


def subsurf(ob, lvl=2):
    md = ob.modifiers.new("sub", "SUBSURF")
    md.levels = md.render_levels = lvl
    return ob


def bev(ob, w, segs=8, angle=40):
    md = ob.modifiers.new("bev", "BEVEL")
    md.width, md.segments, md.limit_method = w, segs, "ANGLE"
    md.angle_limit = math.radians(angle)
    try:
        md.harden_normals = True
    except Exception:
        pass
    return ob


def sphere(r, m, loc=(0, 0, 0), scale=(1, 1, 1), seg=48, parent=None, name="bola"):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    return mk(bm, name, m, loc, scale=scale, parent=parent)


def cyl(r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), r2=None, seg=64, bevel=0.0, parent=None, name="silinder"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = mk(bm, name, m, loc, rot, parent=parent)
    if bevel:
        bev(ob, bevel)
    return ob


def rbox(sx, sy, sz, r, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, name="kotak", segs=8):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    ob = mk(bm, name, m, loc, rot, parent=parent)
    if r > 0:
        md = ob.modifiers.new("bev", "BEVEL")
        md.width, md.segments, md.limit_method = min(r, min(sx, sy, sz) * 0.49), segs, "NONE"
        try:
            md.harden_normals = True
        except Exception:
            pass
    return ob


def torus(R, r, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=72, rseg=24, parent=None, name="torus", arc=2 * math.pi):
    bm = bmesh.new()
    full = abs(arc - 2 * math.pi) < 1e-6
    n = seg if full else seg + 1
    rings = []
    for i in range(n):
        a = arc * i / seg
        ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a),
                                      (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        rings.append(ring)
    for i in range(seg):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(rseg):
            bm.faces.new((a[j], a[(j + 1) % rseg], b[(j + 1) % rseg], b[j]))
    if not full:
        for ring in (rings[0], rings[-1]):
            bm.faces.new(ring)
    bm.normal_update()
    return mk(bm, name, m, loc, rot, parent=parent)


def lathe(profile, m, loc=(0, 0, 0), rot=(0, 0, 0), steps=72, solid=0.0, sub=1, parent=None, name="putar"):
    """profile: daftar (radius, z) diputar mengelilingi sumbu Z."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in profile]
    for a, b in zip(vs, vs[1:]):
        bm.edges.new((a, b))
    ob = mk(bm, name, m, loc, rot, smooth=False, parent=parent)
    sc = ob.modifiers.new("screw", "SCREW")
    sc.axis, sc.steps, sc.render_steps = "Z", steps, steps
    sc.use_merge_vertices, sc.merge_threshold = True, 0.0005
    sc.use_normal_calculate = True
    sc.use_smooth_shade = True
    if solid:
        so = ob.modifiers.new("solid", "SOLIDIFY")
        so.thickness = solid
    if sub:
        subsurf(ob, sub)
    return ob


def pipe(points, r, m, parent=None, name="pipa", kind="BEZIER"):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 8
    cu.use_fill_caps = True
    sp = cu.splines.new(kind)
    if kind == "BEZIER":
        sp.bezier_points.add(len(points) - 1)
        for bp, p in zip(sp.bezier_points, points):
            bp.co = p
            bp.handle_left_type = bp.handle_right_type = "AUTO"
    else:
        sp.points.add(len(points) - 1)
        for pt, p in zip(sp.points, points):
            pt.co = (*p, 1)
    cu.materials.append(m)
    ob = link(bpy.data.objects.new(name, cu))
    if parent:
        ob.parent = parent
    return ob


def helix(r, pitch, turns, tube, m, z0=0.0, parent=None, name="ulir", axis="Z"):
    pts = []
    n = int(turns * 24)
    for i in range(n + 1):
        a = 2 * math.pi * turns * i / n
        z = z0 + pitch * turns * i / n
        p = (r * math.cos(a), r * math.sin(a), z)
        if axis == "X":
            p = (z, r * math.cos(a), r * math.sin(a))
        pts.append(p)
    return pipe(pts, tube, m, parent=parent, name=name, kind="POLY")


def gear(teeth, r, depth, m, loc=(0, 0, 0), rot=(0, 0, 0), tooth=0.18, parent=None, name="gir"):
    bm = bmesh.new()
    n = teeth * 4
    top, bot = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r + (tooth if (i % 4) in (1, 2) else 0)
        top.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), depth / 2)))
        bot.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), -depth / 2)))
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    bm.normal_update()
    ob = mk(bm, name, m, loc, rot, smooth=False, parent=parent)
    bev(ob, min(0.05, depth * 0.2), 3, angle=30)
    return ob


def drop(scale, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    pts = []
    n = 24
    for i in range(n + 1):
        a = math.pi * 0.6 * i / n
        pts.append((math.sin(a), -math.cos(a)))
    x0, z0 = pts[-1]
    for i in range(1, n + 1):
        t = i / n
        pts.append((x0 * (1 - t) ** 1.35, z0 + (1.9 - z0) * t))
    pts[-1] = (0.0, 1.9)
    return lathe([(r * scale, z * scale) for r, z in pts], m, loc, rot, steps=48, sub=1, parent=parent, name="tetes")


def pellet(m, loc, rot=(0, 0, 0), s=0.16, parent=None):
    """Butir plastik (pelet) — silinder pendek membulat."""
    ob = cyl(s, s * 1.1, m, loc, rot, seg=24, parent=parent, name="pelet")
    bev(ob, s * 0.45, 4, angle=30)
    return ob


# ── kamera ─────────────────────────────────────────────────────────
def bbox(objs=None):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in (objs or bpy.context.scene.objects):
        if o.type in ("MESH", "CURVE", "FONT") and not o.get("noframe"):
            oe = o.evaluated_get(dg)
            pts += [oe.matrix_world @ Vector(c) for c in oe.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi, pts


def frame(az=32, el=22, pad=1.16, objs=None):
    """Kamera ortho otomatis ke bounding box adegan."""
    lo, hi, pts = bbox(objs)
    center = (lo + hi) / 2
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    rot = (-d).to_track_quat("-Z", "Y")
    cd = bpy.data.cameras.new("kamera")
    cam = link(bpy.data.objects.new("kamera", cd))
    bpy.context.scene.camera = cam
    loc = center + d * 40
    mw = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    local = [mw.inverted() @ p for p in pts]
    xs, ys = [p.x for p in local], [p.y for p in local]
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    rx, ry = bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y
    aspect = rx / ry
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    cd.type = "ORTHO"
    cd.ortho_scale = (max(w, h * aspect) if aspect >= 1 else max(h, w / aspect)) * pad
    cd.clip_end = 400
    cam.location = loc + rot @ Vector((cx, cy, 0))
    cam.rotation_euler = rot.to_euler()
    return cam


def render(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDER", path, flush=True)


def wrap_root():
    """Jadikan semua objek teratas anak satu pivot di tengah bbox (untuk loop animasi)."""
    lo, hi, _ = bbox()
    center = (lo + hi) / 2
    tops = [o for o in bpy.context.scene.objects if o.parent is None and o.type in ("MESH", "CURVE", "EMPTY", "FONT")]
    root = empty("anim_root", center)
    root.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    inv = root.matrix_world.inverted()
    for o in tops:
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_parent_inverse = inv
        o.matrix_world = mw
    return root, hi - lo
