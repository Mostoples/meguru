"""
MEGURU — ekspor GLB ringan untuk penampil 3D web (three.js).

Membuang lantai studio, kamera, lampu, dan empty bantu; menyalakan aksen emisi
(layar, garis aqua, heater, filamen) agar model tampak "hidup" di panggung aura.

  blender -b -P cad/blender/aura/export_web_glb.py

Keluaran: public/assets/3d/varian-{a,b,c}.glb (terkompresi Draco; dekoder di public/vendor/three/draco/)
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aura_lib as L  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
EXPORT = os.path.join(ROOT, "cad", "blender", "export")
OUT = os.path.join(ROOT, "public", "assets", "3d")
os.makedirs(OUT, exist_ok=True)

SUMBER = {"a": "MEGURU.blend", "b": "MEGURU_varian_b_vertikal.blend", "c": "MEGURU_varian_c_boks.blend"}

for v, blend in SUMBER.items():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(EXPORT, blend))
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA") or o.name in ("lantai", "target"):
            bpy.data.objects.remove(o, do_unlink=True)
    L.glow_accents(0.6)
    dst = os.path.join(OUT, f"varian-{v}.glb")
    bpy.ops.export_scene.gltf(
        filepath=dst, export_format="GLB", use_selection=False,
        export_apply=True, export_cameras=False, export_lights=False,
        export_yup=True, export_texcoords=True, export_normals=True,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
        export_draco_position_quantization=14, export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
    )
    print("GLB ->", dst, os.path.getsize(dst) // 1024, "KB")

print("SELESAI ekspor web")
