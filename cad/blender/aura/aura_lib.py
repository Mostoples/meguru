"""
MEGURU · pustaka "aura stage" untuk render Blender CLI.

Panggung gelap berkilap dengan lingkar cahaya di lantai, halo di belakang objek,
lampu tepi aqua/indigo, dan bloom compositor — pengganti bayangan klasik
dengan pendar yang elegan.
"""
import math
import os

import bpy
from mathutils import Vector

AQUA = (0.50, 0.87, 0.90)       # #80DEE5
TEAL = (0.07, 0.66, 0.72)       # #13A9B7
INDIGO = (0.42, 0.49, 1.00)     # #6B7CFF
INK = (0.006, 0.018, 0.024)     # latar hampir hitam kebiruan


# ── Render ────────────────────────────────────────────────────────
def gpu(sc):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dtype in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dtype
            prefs.get_devices()
            if [d for d in prefs.devices if d.type == dtype]:
                for d in prefs.devices:
                    d.use = d.type in (dtype, "CPU")
                sc.cycles.device = "GPU"
                return dtype
        except TypeError:
            pass
    return "CPU"


def setup(sc, res_x, res_y, samples=64, transparent=False, glass=False, look="AgX - Punchy", exposure=0.0):
    sc.render.engine = "CYCLES"
    gpu(sc)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPTIX" if sc.cycles.device == "GPU" else "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.cycles.glossy_bounces = 4
    sc.cycles.sample_clamp_direct = 12.0
    sc.cycles.sample_clamp_indirect = 4.0
    sc.cycles.blur_glossy = 1.0
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.cycles.film_transparent_glass = glass
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = look
    except TypeError:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = exposure


def bloom(sc, threshold=0.9, size=8, mix=-0.35, dispersion=0.012):
    """Bloom Fog Glow + dispersi lensa halus."""
    sc.use_nodes = True
    nt = sc.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new("CompositorNodeRLayers")
    gl = nt.nodes.new("CompositorNodeGlare")
    gl.glare_type = "FOG_GLOW"
    gl.quality = "HIGH"
    gl.threshold = threshold
    gl.size = size
    gl.mix = mix
    ld = nt.nodes.new("CompositorNodeLensdist")
    ld.use_fit = True
    ld.inputs["Dispersion"].default_value = dispersion
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    nt.links.new(gl.outputs["Image"], ld.inputs["Image"])
    if sc.render.film_transparent:
        sa = nt.nodes.new("CompositorNodeSetAlpha")
        sa.mode = "REPLACE_ALPHA"
        nt.links.new(ld.outputs["Image"], sa.inputs["Image"])
        nt.links.new(rl.outputs["Alpha"], sa.inputs["Alpha"])
        nt.links.new(sa.outputs["Image"], comp.inputs["Image"])
    else:
        nt.links.new(ld.outputs["Image"], comp.inputs["Image"])


# ── Material ──────────────────────────────────────────────────────
def emission_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def radial_emission_mat(name, color, strength, power=2.2):
    """Emisi dengan jatuh-off radial dari pusat UV, tepinya transparan — untuk halo & kolam cahaya."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.blend_method = "BLEND"
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0)
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.5
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"
    pw.inputs[1].default_value = power
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = strength
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["UV"], sub.inputs[0])
    nt.links.new(sub.outputs[0], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], pw.inputs[0])
    nt.links.new(pw.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], em.inputs["Strength"])
    nt.links.new(pw.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def floor_mat(name="lantai_aura", fade_r=(1.6, 4.2), ring_scale=3.2):
    """Lantai hitam berkilap; kilap memudar ke tepi; garis cincin tipis bercahaya di dekat pusat."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (0.004, 0.009, 0.012, 1)
    bs.inputs["Metallic"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = fade_r[0]
    fade.inputs["From Max"].default_value = fade_r[1]
    fade.inputs["To Min"].default_value = 0.0
    fade.inputs["To Max"].default_value = 1.0
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.14
    rough.inputs["To Max"].default_value = 0.9
    spec = nt.nodes.new("ShaderNodeMapRange")
    spec.inputs["To Min"].default_value = 0.55
    spec.inputs["To Max"].default_value = 0.0
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.rings_direction = "SPHERICAL"
    wave.inputs["Scale"].default_value = ring_scale
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    ramp.color_ramp.elements[0].position = 0.982
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    ringmul = nt.nodes.new("ShaderNodeMath"); ringmul.operation = "MULTIPLY"
    ringstr = nt.nodes.new("ShaderNodeMath"); ringstr.operation = "MULTIPLY"
    ringstr.inputs[1].default_value = 0.16
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], fade.inputs["Value"])
    nt.links.new(fade.outputs["Result"], rough.inputs["Value"])
    nt.links.new(fade.outputs["Result"], spec.inputs["Value"])
    nt.links.new(rough.outputs["Result"], bs.inputs["Roughness"])
    nt.links.new(spec.outputs["Result"], bs.inputs["Specular IOR Level"])
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(fade.outputs["Result"], inv.inputs[1])
    nt.links.new(ramp.outputs["Color"], ringmul.inputs[0])
    nt.links.new(inv.outputs[0], ringmul.inputs[1])
    nt.links.new(ringmul.outputs[0], ringstr.inputs[0])
    bs.inputs["Emission Color"].default_value = (*AQUA, 1)
    nt.links.new(ringstr.outputs[0], bs.inputs["Emission Strength"])
    nt.links.new(bs.outputs[0], out.inputs[0])
    return m


def glass_mat(name, tint=AQUA, rough=0.22, ior=1.45, coat=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*[0.72 + 0.28 * c for c in tint], 1)
    bs.inputs["Transmission Weight"].default_value = 1.0
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["IOR"].default_value = ior
    bs.inputs["Coat Weight"].default_value = coat
    bs.inputs["Coat Roughness"].default_value = 0.05
    return m


def metal_mat(name, color=(0.04, 0.06, 0.07), rough=0.28):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = 1.0
    bs.inputs["Roughness"].default_value = rough
    return m


def glow_accents(strength=1.0):
    """Nyalakan aksen mesin: layar, garis aqua, heater, filamen — mesin tampak 'hidup'."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        bs = m.node_tree.nodes.get("Principled BSDF")
        if not bs:
            continue
        n = m.name.lower()
        if "layar" in n:
            bs.inputs["Emission Color"].default_value = (0.45, 1.0, 0.85, 1)
            bs.inputs["Emission Strength"].default_value = 3.0 * strength
        elif n.startswith("aqua") or n == "catteal":
            col = bs.inputs["Base Color"].default_value
            bs.inputs["Emission Color"].default_value = (col[0], col[1], col[2], 1)
            bs.inputs["Emission Strength"].default_value = (0.35 if n == "catteal" else 1.2) * strength
        elif "heater" in n:
            bs.inputs["Emission Color"].default_value = (1.0, 0.42, 0.12, 1)
            bs.inputs["Emission Strength"].default_value = 1.6 * strength
        elif "filamen" in n:
            bs.inputs["Emission Color"].default_value = (*AQUA, 1)
            bs.inputs["Emission Strength"].default_value = 1.5 * strength
        elif "sel surya" in n:
            bs.inputs["Roughness"].default_value = 0.08


# ── Panggung ──────────────────────────────────────────────────────
def clear_studio():
    for o in list(bpy.data.objects):
        if o.type == "LIGHT" or o.name == "lantai":
            bpy.data.objects.remove(o, do_unlink=True)


def world(sc, color=INK, strength=1.0):
    w = bpy.data.worlds.new("aura_world")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength
    return w


def area(name, loc, target, energy, size, color=(1, 1, 1), shape="DISK"):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.shape = shape
    if shape == "RECTANGLE":
        ld.size_y = size * 0.35
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


def stage(center, radius=1.4, scale=1.0, rings=True, pool_strength=1.4):
    """Lantai berkilap + cincin aura + kolam pendar di bawah objek (pengganti bayangan kontak)."""
    cx, cy = center[0], center[1]
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=40 * scale, fill_type="NGON", location=(cx, cy, 0))
    fl = bpy.context.object
    fl.name = "aura_lantai"
    fl.data.materials.append(floor_mat(fade_r=(radius * 0.8, radius * 2.3), ring_scale=1.4 / scale))

    bpy.ops.mesh.primitive_plane_add(size=radius * 3.4, location=(cx, cy, 0.002))
    pool = bpy.context.object
    pool.name = "aura_kolam"
    pool.data.materials.append(radial_emission_mat("kolam", TEAL, pool_strength, power=2.6))
    pool.visible_shadow = False

    if rings:
        for r, w, col, s in ((radius * 1.04, 0.012 * scale, AQUA, 7.0), (radius * 1.22, 0.006 * scale, INDIGO, 4.0)):
            bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=w, major_segments=192, minor_segments=12,
                                             location=(cx, cy, w))
            t = bpy.context.object
            t.name = f"aura_cincin_{r:.2f}"
            t.data.materials.append(emission_mat(t.name, col, s))
            t.visible_shadow = False
    return fl


def halo(cam_loc, center, dist_behind=3.0, size=5.5, color=TEAL, strength=0.9, z_scale=0.9, power=2.4):
    """Bidang halo di belakang objek, menghadap posisi kamera."""
    bpy.ops.mesh.primitive_plane_add(size=size)
    h = bpy.context.object
    h.name = "aura_halo"
    h.data.materials.append(radial_emission_mat("halo", color, strength, power=power))
    h.visible_shadow = False
    h.visible_diffuse = False
    c = Vector(center)
    d = c - Vector(cam_loc)
    d.z = 0
    d.normalize()
    h.location = c + d * dist_behind
    h.location.z = c.z * z_scale
    h.rotation_euler = (-d).to_track_quat("Z", "Y").to_euler()
    return h


def lights(center, span=1.0, key=380, rim=900, top=160):
    cx, cy, cz = center
    area("aura_key", (cx - 3.4 * span, cy - 2.2 * span, cz + 4.6 * span), center, key * 1.5, 3.5 * span, (0.94, 0.98, 1.0))
    area("aura_rim_aqua", (cx - 2.8 * span, cy + 2.6 * span, cz + 1.2 * span), center, rim, 2.2 * span, AQUA, "RECTANGLE")
    area("aura_rim_indigo", (cx + 3.0 * span, cy + 2.2 * span, cz + 0.8 * span), center, rim * 0.8, 2.2 * span, INDIGO, "RECTANGLE")
    area("aura_top", (cx, cy, cz + 3.4 * span), center, top, 4.0 * span, (0.8, 0.95, 1.0))


def camera_on(cam, target, az_deg, el_deg, dist, lens=50):
    cam.data.lens = lens
    a, e = math.radians(az_deg), math.radians(el_deg)
    tx, ty, tz = target
    cam.location = (tx + dist * math.cos(e) * math.sin(a), ty - dist * math.cos(e) * math.cos(a), tz + dist * math.sin(e))
    for c in list(cam.constraints):
        cam.constraints.remove(c)
    d = Vector(target) - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.use_dof = False
    return cam


def new_camera(name="aura_cam"):
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def render_still(sc, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("render ->", path)
