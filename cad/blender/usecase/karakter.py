"""
karakter.py — muat siswa & siswi (Rigify) dari assets/karakter.blend ke scene film.

  import karakter
  tokoh = karakter.load_characters(sc)      # {"siswa": Aktor, "siswi": Aktor}

Hasil karakter_prep.py (jalankan dulu: siswa, siswi, gabung). Rig sudah dalam pose rest
menghadap -Y di titik asal; posisi & animasi diatur lewat API aktor.py.
"""
import os

import bpy

import aktor

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, "assets", "karakter.blend")
NAMES = ("siswa", "siswi")


def load_characters(scene=None, names=NAMES):
    sc = scene or bpy.context.scene
    if not os.path.exists(BLEND):
        raise ImportError("assets/karakter.blend belum ada — jalankan karakter_prep.py")
    todo = [n for n in names if n not in bpy.data.collections]
    if todo:
        with bpy.data.libraries.load(BLEND, link=False) as (src, dst):
            dst.collections = [c for c in src.collections if c in todo]
    out = {}
    for n in names:
        col = bpy.data.collections[n]
        if col.name not in sc.collection.children:
            sc.collection.children.link(col)
        rig = bpy.data.objects["rig_" + n]
        for o in col.objects:
            if o.name.startswith("metarig"):
                o.hide_render = o.hide_viewport = True
            if o.type == "MESH":
                o.visible_shadow = True
        out[n] = aktor.Aktor(n, rig)
    return out
