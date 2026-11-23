"""
Persiapan karakter siswa (laki-laki) & siswi (perempuan) untuk film use case MEGURU.

Hasil: assets/karakter.blend berisi koleksi "siswa" dan "siswi", masing-masing
rig Rigify (rig_siswa / rig_siswi) + mesh berkulit (siswa_body / siswi_body),
seragam SMA Indonesia (kemeja putih, celana/rok abu-abu), tekstur ter-pack.

Jalankan (headless, Blender 5.2):
  blender -b --factory-startup -P karakter_prep.py -- siswa   -> assets/_build/siswa.blend
  blender -b --factory-startup -P karakter_prep.py -- siswi   -> assets/_build/siswi.blend
  blender -b --factory-startup -P karakter_prep.py -- gabung  -> assets/karakter.blend
(atau "semua" untuk ketiganya berurutan dalam satu proses tidak didukung; jalankan terpisah)

Aset: Sketchfab CC-BY suzuart (lihat assets/siswa/CREDIT.txt, assets/siswi_bob/CREDIT.txt).
"""
import math
import os
import sys

import addon_utils
import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
BUILD = os.path.join(ASSETS, "_build")
BOY_GLB = os.path.join(ASSETS, "siswa", "source", "source", "gakuran_boy_1.glb")
GIRL_GLB = os.path.join(ASSETS, "siswi_bob", "model.glb")
OUT_BLEND = os.path.join(ASSETS, "karakter.blend")

addon_utils.enable("rigify", default_set=True)


# ───────────────────────────── util umum ─────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("rigify", default_set=True)


def set_active(o):
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def mode(m):
    if bpy.context.object and bpy.context.object.mode != m:
        bpy.ops.object.mode_set(mode=m)


def descendants(eb):
    out = []
    for c in eb.children:
        out.append(c)
        out += descendants(c)
    return out


def fresh_metarig(name, src_bones):
    """Metarig human Rigify baru (tanpa wajah), tulang diposisikan dari src_bones:
    dict nama -> (head, tail) dalam ruang armature. Roll disejajarkan dengan sumbu Z
    metarig standar agar arah tekuk IK tetap benar."""
    mode("OBJECT")
    bpy.ops.object.armature_human_metarig_add()
    mr = bpy.context.object
    mr.name = name
    mr.data.name = name
    set_active(mr)
    mode("EDIT")
    ebs = mr.data.edit_bones
    face = ebs.get("face")
    if face:
        for b in reversed(descendants(face)):
            ebs.remove(b)
        ebs.remove(face)
    # tulang sisa yang tidak ada di sumber -> hapus (mis. tulang wajah lain)
    for b in list(ebs):
        if b.name not in src_bones:
            print("[prep] hapus tulang metarig tanpa pasangan:", b.name)
            ebs.remove(b)
    missing = [n for n in src_bones if n not in ebs]
    if missing:
        print("[prep] tulang sumber tidak ada di metarig standar:", missing)
    zaxis = {b.name: b.z_axis.copy() for b in ebs}
    conn = {b.name: b.use_connect for b in ebs}
    touch = {b.name: bool(b.parent) and (b.parent.tail - b.head).length < 1e-4 for b in ebs}
    for b in ebs:
        b.use_connect = False
    for b in ebs:
        h, t = src_bones[b.name]
        b.head = h
        b.tail = t
    # sendi rantai: ekor parent = kepala anak yang semula tersambung
    for b in ebs:
        if touch[b.name]:
            b.parent.tail = b.head.copy()
    for b in ebs:
        b.align_roll(zaxis[b.name])
    for b in ebs:
        if conn[b.name] and b.parent:
            b.use_connect = True
    mode("OBJECT")
    return mr


def generate(metarig, rig_name):
    set_active(metarig)
    mode("OBJECT")
    bpy.ops.pose.rigify_generate()
    rig = metarig.data.rigify_target_rig
    rig.name = rig_name
    rig.data.name = rig_name
    # widget collection rapikan namanya
    wc = metarig.data.rigify_widgets_collection
    if wc:
        wc.name = "WGTS_" + rig_name
    # jangan stretch IK (kaki/lengan tidak memanjang saat target terlalu jauh)
    for pb in rig.pose.bones:
        if "IK_Stretch" in pb.keys():
            pb["IK_Stretch"] = 0.0
    return rig


def bind_existing(mesh, rig):
    """Arahkan modifier armature mesh ke rig baru; buang vertex group non-DEF."""
    for m in list(mesh.modifiers):
        if m.type == "ARMATURE":
            mesh.modifiers.remove(m)
    for vg in list(mesh.vertex_groups):
        base = vg.name
        # buang akhiran angka hasil ekspor (mis. DEF-spine_75)
        if "_" in base and base.rsplit("_", 1)[1].isdigit():
            base = base.rsplit("_", 1)[0]
        if base.startswith("DEF-") and base in rig.data.bones:
            if vg.name != base:
                vg.name = base
        else:
            mesh.vertex_groups.remove(vg)
    mw = mesh.matrix_world.copy()
    mesh.parent = rig
    mesh.matrix_parent_inverse = rig.matrix_world.inverted()
    mesh.matrix_world = mw
    m = mesh.modifiers.new("Armature", "ARMATURE")
    m.object = rig
    m.use_deform_preserve_volume = True
    mesh.modifiers.move(len(mesh.modifiers) - 1, 0)


def to_collection(objs, cname):
    col = bpy.data.collections.get(cname) or bpy.data.collections.new(cname)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return col


# ───────────────────────────── recolour ─────────────────────────────
def recolour_material(mat, region_attr, rules):
    """Sisipkan jaringan node recolour antara tekstur base color dan BSDF.

    region_attr: nama color attribute (per-vertex) berisi kelas region di kanal R:
      0 = biarkan, 0.25 = atasan (jadi putih), 0.5 = bawahan (jadi abu-abu),
      0.75 = aksesori (pita/kaos kaki) -> rules['acc'].
    rules: dict 'top','bottom','acc' -> (rgb target, kekuatan pelestarian shading).
    Piksel yang terlihat seperti kulit (terang, R>G>B, B cukup tinggi) tidak diubah.
    """
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = bsdf.inputs["Base Color"].links[0]
    src = link.from_socket
    N = nt.nodes
    L = nt.links

    def node(t, **kw):
        n = N.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    attr = node("ShaderNodeAttribute", attribute_name=region_attr, attribute_type="GEOMETRY")
    sep = node("ShaderNodeSeparateColor")
    L.new(src, sep.inputs[0])
    # luminansi tekstur -> faktor shading (kain gelap dinormalisasi ke sekitar 1)
    lum = node("ShaderNodeRGBToBW")
    L.new(src, lum.inputs[0])

    def region_mask(center):
        # pita tanpa celah: [center-0.125, center+0.125)
        ge = node("ShaderNodeMath", operation="GREATER_THAN")
        L.new(attr.outputs["Fac"], ge.inputs[0]); ge.inputs[1].default_value = center - 0.125
        lt = node("ShaderNodeMath", operation="LESS_THAN")
        L.new(attr.outputs["Fac"], lt.inputs[0]); lt.inputs[1].default_value = center + 0.125
        m = node("ShaderNodeMath", operation="MULTIPLY")
        L.new(ge.outputs[0], m.inputs[0]); L.new(lt.outputs[0], m.inputs[1])
        return m.outputs[0]

    # skin test: B > 0.38 dan R > 0.55 dan R > B + 0.08  -> kulit/kemeja putih asli -> jangan ubah
    gt_b = node("ShaderNodeMath", operation="GREATER_THAN")
    L.new(sep.outputs["Blue"], gt_b.inputs[0]); gt_b.inputs[1].default_value = 0.38
    gt_r = node("ShaderNodeMath", operation="GREATER_THAN")
    L.new(sep.outputs["Red"], gt_r.inputs[0]); gt_r.inputs[1].default_value = 0.55
    rb = node("ShaderNodeMath", operation="SUBTRACT")
    L.new(sep.outputs["Red"], rb.inputs[0]); L.new(sep.outputs["Blue"], rb.inputs[1])
    warm = node("ShaderNodeMath", operation="GREATER_THAN")
    L.new(rb.outputs[0], warm.inputs[0]); warm.inputs[1].default_value = 0.08
    skin0 = node("ShaderNodeMath", operation="MULTIPLY")
    L.new(gt_b.outputs[0], skin0.inputs[0]); L.new(gt_r.outputs[0], skin0.inputs[1])
    skin = node("ShaderNodeMath", operation="MULTIPLY")
    L.new(skin0.outputs[0], skin.inputs[0]); L.new(warm.outputs[0], skin.inputs[1])
    not_skin = node("ShaderNodeMath", operation="SUBTRACT")
    not_skin.inputs[0].default_value = 1.0
    L.new(skin.outputs[0], not_skin.inputs[1])

    cur = src
    for key, center in (("top", 0.25), ("bottom", 0.5), ("acc", 0.75)):
        if key not in rules:
            continue
        rgb, keep, ref = rules[key]
        # shade = clamp(lum / ref) ^ keep  -> lipatan kain tetap terlihat
        div = node("ShaderNodeMath", operation="DIVIDE", use_clamp=False)
        L.new(lum.outputs[0], div.inputs[0]); div.inputs[1].default_value = ref
        pw = node("ShaderNodeMath", operation="POWER")
        L.new(div.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = keep
        mn = node("ShaderNodeMath", operation="MINIMUM")
        L.new(pw.outputs[0], mn.inputs[0]); mn.inputs[1].default_value = 1.15
        tint = node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        tint.inputs["Factor"].default_value = 1.0
        tint.inputs[6].default_value = (*rgb, 1)
        L.new(mn.outputs[0], tint.inputs[7])
        m = region_mask(center)
        if key == "top" or key == "acc":
            f = node("ShaderNodeMath", operation="MULTIPLY")
            L.new(m, f.inputs[0]); L.new(not_skin.outputs[0], f.inputs[1])
            m = f.outputs[0]
        mix = node("ShaderNodeMix", data_type="RGBA", blend_type="MIX")
        L.new(m, mix.inputs["Factor"])
        L.new(cur, mix.inputs[6])
        L.new(tint.outputs[2], mix.inputs[7])
        cur = mix.outputs[2]
    L.new(cur, bsdf.inputs["Base Color"])


def welded_bmesh(mesh):
    """BMesh dengan vertex kembar (jahitan UV glTF) dilas; layer int 'fi' = indeks face asli."""
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    lay = bm.faces.layers.int.new("fi")
    for f in bm.faces:
        f[lay] = f.index
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    return bm, lay


def flood_faces(mesh, seed_fn, allow_fn, max_angle_deg=70.0):
    """Indeks face (asli) yang terjangkau dari seed melalui edge tidak tajam (sudut normal < max)."""
    bm, lay = welded_bmesh(mesh)
    lim = math.radians(max_angle_deg)
    reached = set()
    stack = [f.index for f in bm.faces if seed_fn(f)]
    reached.update(stack)
    while stack:
        f = bm.faces[stack.pop()]
        for e in f.edges:
            for g in e.link_faces:
                if g.index in reached or not allow_fn(g):
                    continue
                a = f.normal.angle(g.normal, 0.0)
                if min(a, math.pi - a) < lim:  # toleran terhadap normal terbalik
                    reached.add(g.index)
                    stack.append(g.index)
    out = {bm.faces[i][lay] for i in reached}
    bm.free()
    return out


def grow_faces(mesh, faces, rings, allow_fn):
    bm, lay = welded_bmesh(mesh)
    back = {f[lay]: f.index for f in bm.faces}
    cur = {back[i] for i in faces if i in back}
    for _ in range(rings):
        add = set()
        for i in cur:
            for v in bm.faces[i].verts:
                for g in v.link_faces:
                    if g.index not in cur and allow_fn(g):
                        add.add(g.index)
        cur |= add
    out = {bm.faces[i][lay] for i in cur}
    bm.free()
    return out


def write_region_attr(mesh, name, classify):
    """classify(pusat_face, groups_rata2) -> nilai region. Disimpan per face-corner
    (nilai seragam per face) supaya batas region tajam, tidak tercampur interpolasi."""
    me = mesh.data
    if name in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[name])
    ca = me.color_attributes.new(name, "FLOAT_COLOR", "CORNER")
    gnames = {vg.index: vg.name for vg in mesh.vertex_groups}
    vg_of = []
    for v in me.vertices:
        vg_of.append({gnames[x.group]: x.weight for x in v.groups if x.weight > 0.0 and x.group in gnames})
    vals = [0.0] * (len(me.loops) * 4)
    for p in me.polygons:
        g = {}
        for vi in p.vertices:
            for k, wv in vg_of[vi].items():
                g[k] = g.get(k, 0.0) + wv / len(p.vertices)
        r = classify(p.center, g, p.index) if classify.__code__.co_argcount == 3 else classify(p.center, g)
        for li in p.loop_indices:
            vals[li * 4:li * 4 + 4] = (r, r, r, 1.0)
    ca.data.foreach_set("color", vals)
    return ca


def tidy_material(mat, emission_scale=0.0, rough=None):
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    # emisi bawaan Sketchfab (bake) membuat karakter 'menyala' di studio putih
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission_scale
    for l in list(bsdf.inputs["Metallic"].links):
        nt.links.remove(l)
    bsdf.inputs["Metallic"].default_value = 0.0
    if rough is not None:
        for l in list(bsdf.inputs["Roughness"].links):
            nt.links.remove(l)
        bsdf.inputs["Roughness"].default_value = rough


def pack_all():
    for im in bpy.data.images:
        if im.source == "FILE" and not im.packed_file and im.has_data:
            try:
                im.pack()
            except Exception as e:  # noqa
                print("[prep] gagal pack", im.name, e)


# ───────────────────────────── SISWA ─────────────────────────────
def build_siswa():
    reset()
    bpy.ops.import_scene.gltf(filepath=BOY_GLB)
    mesh = bpy.data.objects["mesh_node"]
    src = bpy.data.objects["metarig"]
    old = bpy.data.objects["rig"]
    src.name = "metarig_src"
    src_bones = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in src.data.bones}
    # lepas mesh dari rig lama
    mw = mesh.matrix_world.copy()
    mesh.parent = None
    mesh.matrix_world = mw
    for o in list(bpy.data.objects):
        if o.name.startswith(("WGT-", "Icosphere")) or o in (old, src):
            bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.armatures):
        if a.users == 0:
            bpy.data.armatures.remove(a)
    mr = fresh_metarig("metarig_siswa", src_bones)
    rig = generate(mr, "rig_siswa")
    mesh.name = "siswa_body"
    mesh.data.name = "siswa_body"
    bind_existing(mesh, rig)

    # ── recolour seragam: gakuran hitam -> kemeja putih, celana -> abu-abu
    TOP = ("DEF-spine", "DEF-spine.001", "DEF-spine.002", "DEF-spine.003", "DEF-spine.004",
           "DEF-shoulder", "DEF-upper_arm", "DEF-forearm", "DEF-breast")
    LEG = ("DEF-thigh", "DEF-shin", "DEF-pelvis")

    # jas (gakuran) & celana menyatu dalam satu mesh. Pada pita pinggang, face celana adalah
    # yang "tertutup" keliman jas: sinar ke atas dari sedikit di luar permukaannya menabrak jas
    # dalam jarak pendek. Face jas tidak (kecuali di bawah tutup saku, kecil & tersembunyi).
    from mathutils.bvhtree import BVHTree
    bm, lay = welded_bmesh(mesh)
    bvh = BVHTree.FromBMesh(bm)
    celana = set()
    up = Vector((0, 0, 1))
    for f in bm.faces:
        c = f.calc_center_median()
        if min(v.co.z for v in f.verts) < 0.768:
            celana.add(f[lay])
            continue
        if c.z > 0.86:
            continue
        n = f.normal.copy()
        radial = Vector((c.x, c.y - 0.03, 0))
        if n.dot(radial) < 0:
            n.negate()
        hit = bvh.ray_cast(c + n * 0.004, up, 0.10)
        if hit[0] is not None:
            celana.add(f[lay])
    bm.free()
    print("[prep] face celana (pita):", len(celana))

    def cls(co, g, fi):
        def w(prefixes):
            return sum(v for k, v in g.items() if k.startswith(prefixes))
        head = w(("DEF-spine.006",))
        hand = w(("DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm"))
        foot = w(("DEF-foot", "DEF-toe"))
        if head > 0.5 or co.z > 1.50 or hand > 0.5:
            return 0.0              # rambut, wajah, tangan
        if co.z < 0.075 or (foot > 0.7 and co.z < 0.11):
            return 0.75             # sepatu -> hitam
        if fi not in celana:
            return 0.25             # kemeja (bekas gakuran, kerah dipertahankan)
        return 0.5                  # celana abu-abu

    write_region_attr(mesh, "seragam", cls)
    mat = mesh.data.materials[0]
    mat.name = "siswa_seragam"
    tidy_material(mat, emission_scale=0.0)
    recolour_material(mat, "seragam", {
        "top": ((0.90, 0.90, 0.89), 0.14, 0.03),
        "bottom": ((0.34, 0.35, 0.37), 0.25, 0.03),
        "acc": ((0.035, 0.033, 0.032), 0.6, 0.12),
    })
    mesh.data.materials[0] = mat
    mr.hide_render = True
    mr.hide_viewport = True
    col = to_collection([rig, mesh, mr], "siswa")
    wc = bpy.data.collections.get("WGTS_rig_siswa")
    finish_build("siswa", rig, mesh)


def finish_build(name, rig, mesh):
    mesh.data.materials[0]["karakter"] = name
    rig["karakter"] = name
    rig.data.pose_position = "POSE"
    pack_all()
    os.makedirs(BUILD, exist_ok=True)
    p = os.path.join(BUILD, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
    print("[prep] tersimpan", p)


# ───────────────────────────── SISWI ─────────────────────────────
def boy_src_bones():
    """Tulang metarig asli siswa (ruang armature) sebagai acuan proporsi siswi."""
    bpy.ops.import_scene.gltf(filepath=BOY_GLB)
    src = bpy.data.objects["metarig"]
    bones = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in src.data.bones}
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.images):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
    return bones


def _rotate_chain(bones, names, pivot, angle, scale=1.0):
    """Putar (sumbu Y dunia, bidang XZ) & skala sekumpulan tulang terhadap pivot."""
    R = Matrix.Rotation(angle, 3, "Y")
    for n in names:
        h, t = bones[n]
        bones[n] = (pivot + R @ ((h - pivot) * scale), pivot + R @ ((t - pivot) * scale))


def _xz_angle(a, b):
    """Sudut (rad, putaran sumbu Y) yang membawa arah a ke arah b di bidang XZ."""
    return math.atan2(a.z, a.x) - math.atan2(b.z, b.x)


def build_siswi():
    reset()
    boy = boy_src_bones()
    # ── mesh: 5 potongan glTF -> 1 objek, transform diterapkan, jahitan dilas
    bpy.ops.import_scene.gltf(filepath=GIRL_GLB)
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in bpy.data.objects:
        o.select_set(o in ms)
    bpy.context.view_layer.objects.active = ms[0]
    bpy.ops.object.join()
    mesh = bpy.context.object
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in list(bpy.data.objects):
        if o is not mesh:
            bpy.data.objects.remove(o, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(mesh.data)
    bm.free()
    mesh.name = mesh.data.name = "siswi_body"
    V = [v.co.copy() for v in mesh.data.vertices]
    height = max(v.z for v in V)

    # ── proporsi: skala seragam dari siswa, lalu lengan (A-pose) & kaki dicocokkan ke mesh
    boy_h = 1.75
    k = height / boy_h
    bones = {n: (h * k, t * k) for n, (h, t) in boy.items()}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        # lengan: ujung jari = vertex terendah di luar badan
        tip = min((v for v in V if v.x * sx > 0.26), key=lambda v: v.z)
        piv = bones["upper_arm." + s][0].copy()
        cur = bones["f_middle.03." + s][1] - piv
        tgt = tip - piv
        arm = [n for n in bones if n.endswith("." + s) and n.split(".")[0] in ARM_PARTS]
        _rotate_chain(bones, arm, piv, _xz_angle(cur, tgt), Vector(tgt.xz).length / Vector(cur.xz).length)
        # kaki: pusat telapak (z < 4 cm) menentukan lebar kuda-kuda
        foot = [v for v in V if v.z < 0.04 and v.x * sx > 0.0]
        fc = sum(foot, Vector()) / len(foot)
        piv = bones["thigh." + s][0].copy()
        cur = bones["foot." + s][0] - piv
        tgt = Vector((fc.x, 0, bones["foot." + s][0].z)) - piv
        leg = [n for n in bones if n.endswith("." + s) and n.split(".")[0] in LEG_PARTS]
        _rotate_chain(bones, leg, piv, _xz_angle(cur, tgt))
        print(f"[prep] siswi {s}: ujung jari {tuple(round(x, 3) for x in tip)}, telapak x={fc.x:.3f}")

    mr = fresh_metarig("metarig_siswi", bones)
    rig = generate(mr, "rig_siswi")

    # ── bobot: otomatis (bone heat) pada proxy ringan, lalu ditransfer ke mesh penuh
    set_active(mesh)
    bpy.ops.object.duplicate()
    proxy = bpy.context.object
    proxy.name = "siswi_proxy"
    dec = proxy.modifiers.new("dec", "DECIMATE")
    dec.ratio = 0.12
    bpy.ops.object.modifier_apply(modifier="dec")
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    proxy.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    print("[prep] vertex group proxy:", len(proxy.vertex_groups))
    for vg in proxy.vertex_groups:
        mesh.vertex_groups.new(name=vg.name)
    dt = mesh.modifiers.new("dt", "DATA_TRANSFER")
    dt.object = proxy
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    set_active(mesh)
    bpy.ops.object.modifier_apply(modifier="dt")
    bpy.data.objects.remove(proxy, do_unlink=True)

    # rok menyatu dengan paha: separuh bobot paha di pita rok dipindah ke pinggul
    # supaya rok tidak robek/tertarik di antara kaki saat berjalan
    gi = {vg.name: vg for vg in mesh.vertex_groups}
    hips = gi.get("DEF-spine") or mesh.vertex_groups.new(name="DEF-spine")
    thighs = [gi[n] for n in ("DEF-thigh.L", "DEF-thigh.R") if n in gi]
    tidx = {vg.index for vg in thighs}
    for v in mesh.data.vertices:
        if not (SKIRT_Z[0] < v.co.z < SKIRT_Z[1]):
            continue
        t = min(1.0, (v.co.z - SKIRT_Z[0]) / 0.06) * 0.5
        moved = 0.0
        for g in v.groups:
            if g.group in tidx and g.weight > 0:
                d = g.weight * t
                g.weight -= d
                moved += d
        if moved > 0:
            hips.add([v.index], moved, "ADD")

    bind_existing(mesh, rig)

    # ── recolour: blazer biru tua -> kemeja putih, rok kotak -> abu-abu, kaos kaki putih, sepatu hitam
    def cls(co, g, fi):
        def w(prefixes):
            return sum(v for kk, v in g.items() if kk.startswith(prefixes))
        head = w(("DEF-spine.006", "DEF-spine.005"))
        hand = w(("DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm"))
        if head > 0.5 or co.z > TOP_Z[1] or hand > 0.4:
            return 0.0              # rambut, wajah, tangan
        if co.z < 0.075:
            return 0.75             # sepatu -> hitam
        if co.z > TOP_Z[0]:
            return 0.25             # blazer -> kemeja putih
        if co.z > SKIRT_Z[0]:
            return 0.5              # rok -> abu-abu
        return 0.25 if co.z < 0.47 else 0.0   # kaos kaki -> putih (kulit dilindungi uji warna)

    write_region_attr(mesh, "seragam", cls)
    mat = mesh.data.materials[0]
    mat.name = "siswi_seragam"
    tidy_material(mat, emission_scale=0.0)
    recolour_material(mat, "seragam", {
        "top": ((0.90, 0.90, 0.89), 0.14, 0.05),
        "bottom": ((0.34, 0.35, 0.37), 0.25, 0.05),
        "acc": ((0.035, 0.033, 0.032), 0.6, 0.12),
    })
    mr.hide_render = True
    mr.hide_viewport = True
    to_collection([rig, mesh, mr], "siswi")
    finish_build("siswi", rig, mesh)


ARM_PARTS = {"upper_arm", "forearm", "hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky"}
LEG_PARTS = {"thigh", "shin", "foot", "toe", "heel"}
TOP_Z = (0.835, 1.40)     # blazer: dari keliman sampai bahu (m, mesh siswi)
SKIRT_Z = (0.64, 0.835)   # rok kotak-kotak


# ───────────────────────────── GABUNG ─────────────────────────────
def gabung():
    reset()
    sc = bpy.context.scene
    for name in ("siswa", "siswi"):
        p = os.path.join(BUILD, name + ".blend")
        with bpy.data.libraries.load(p, link=False) as (src, dst):
            dst.collections = [c for c in src.collections if c in (name, "WGTS_rig_" + name)]
        for c in dst.collections:
            if c.name == name:
                sc.collection.children.link(c)
    pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    print("[prep] tersimpan", OUT_BLEND, [c.name for c in bpy.data.collections])


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    what = argv[0] if argv else "siswa"
    if what == "siswa":
        build_siswa()
    elif what == "siswi":
        build_siswi()  # noqa: F821  (didefinisikan di bawah)
    elif what == "gabung":
        gabung()  # noqa: F821
