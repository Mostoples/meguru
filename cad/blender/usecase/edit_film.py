"""
Susun film use case di Video Sequencer Blender: frame render + overlay + musik -> MP4.

  python cad/blender/usecase/make_overlays.py en
  blender -b --factory-startup -P cad/blender/usecase/edit_film.py -- --lang en [--frames frames] [--step 1]

Keluaran: out/film/MEGURU_B2_UseCase_<LANG>.mp4
"""
import glob
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "film")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d):
    return type(d)(argv[argv.index(n) + 1]) if n in argv else d

LANG = arg("--lang", "en")
FRDIR = os.path.join(OUT, arg("--frames", "frames"))
FPS = 24
FADE = 10  # frame

frames = sorted(glob.glob(os.path.join(FRDIR, "f_*.png")))
assert frames, f"tidak ada frame di {FRDIR}"
img = bpy.data.images.load(frames[0])
RW, RH = img.size
bpy.data.images.remove(img)

sc = bpy.context.scene
sc.render.fps = FPS
sc.render.resolution_x, sc.render.resolution_y = RW, RH
sc.render.resolution_percentage = 100
first = int(os.path.basename(frames[0])[2:6])
last = int(os.path.basename(frames[-1])[2:6])
sc.frame_start, sc.frame_end = first, last
se = sc.sequence_editor_create()
S = se.strips if hasattr(se, "strips") else se.sequences

# 1) frame render sebagai satu strip sekuens gambar
# --step N: frame pratinjau dirender tiap N frame -> tiap gambar diulang N kali (tempo tetap)
STEP = arg("--step", 1)
v = S.new_image("render", frames[0], 1, first)
for i, f in enumerate(frames):
    for _ in range(STEP if i else STEP - 1):
        v.elements.append(os.path.basename(f))
v.frame_final_end = last + 1

# 2) overlay PNG dengan fade alfa
OV = os.path.join(OUT, f"overlay_{LANG}")
tl = json.load(open(os.path.join(OV, "timeline.json")))
for i, it in enumerate(tl):
    f0 = int(it["start"] * FPS) + 1
    f1 = min(int(it["end"] * FPS) + 1, last)
    if f0 >= last:
        continue
    s = S.new_image(it["file"], os.path.join(OV, it["file"]), 2 + i, f0)
    s.frame_final_end = f1
    s.blend_type = "ALPHA_OVER"
    if hasattr(s, "transform"):
        s.transform.offset_x = 0
        # overlay dibuat 1920x1080: skalakan ke ukuran frame (pratinjau 640p/960p)
        ow = s.elements[0].orig_width or 1920
        s.transform.scale_x = s.transform.scale_y = RW / ow
    for f, a in ((f0, 0.0), (f0 + FADE, 1.0), (f1 - FADE, 1.0), (f1, 0.0)):
        s.blend_alpha = a
        s.keyframe_insert("blend_alpha", frame=f)

# 3) musik
wav = os.path.join(OUT, "musik.wav")
if os.path.exists(wav):
    a = S.new_sound("musik", wav, 30, first)
    a.frame_final_end = last + 1
    for f, vol in ((first, 0.0), (first + 24, 0.8), (last - 72, 0.8), (last, 0.0)):
        a.volume = vol
        a.keyframe_insert("volume", frame=f)

# 4) encode
r = sc.render
if hasattr(r.image_settings, "media_type"):
    r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"
r.ffmpeg.codec = "H264"
r.ffmpeg.constant_rate_factor = "HIGH"
r.ffmpeg.ffmpeg_preset = "GOOD"
r.ffmpeg.audio_codec = "AAC"
r.ffmpeg.audio_bitrate = 192
r.ffmpeg.audio_channels = "STEREO"
sc.view_settings.view_transform = "Standard"
suffix = "" if RW >= 1920 else f"_{RW}p"
r.filepath = os.path.join(OUT, f"MEGURU_B2_UseCase_{LANG.upper()}{suffix}.mp4")
bpy.ops.render.render(animation=True)
print("selesai ->", r.filepath)
