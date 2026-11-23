"""
Overlay & musik untuk film use case MEGURU B2 (Python sistem: PIL + numpy + ffmpeg).

  python cad/blender/usecase/make_overlays.py [en|id]

Keluaran: out/film/overlay_<lang>/*.png (1920x1080, transparan) + timeline.json,
          out/film/musik.wav (synth sendiri, bebas lisensi, -17 LUFS).
"""
import glob
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
OUT = os.path.join(HERE, "out", "film")
OV = os.path.join(OUT, f"overlay_{LANG}")
os.makedirs(OV, exist_ok=True)
W, H = 1920, 1080

INK, INK2, BLUE, DEEP = (22, 35, 63), (74, 90, 122), (47, 123, 255), (22, 70, 214)


def font(w, s):
    return ImageFont.truetype(os.path.join(HERE, "fonts", f"PlusJakartaSans-{w}.ttf"), s)


TEXT = {
    "en": dict(
        title=("MEGURU", "Plastic waste in. New material out. Powered by the sun."),
        steps=[
            (12, 34, "01", "Collect and sort", "Sorted by resin: HDPE, LDPE and PP. PET goes to the waste bank"),
            (35, 54, "02", "Load the hopper", "About 5 kg per batch. The lid stays closed while running"),
            (55, 74, "03", "Start from the touchscreen", "One tap runs wash, shred, melt and extrude"),
            (75, 91, "04", "Wash and shred", "Spray pre-wash, then a dual-shaft shredder cuts 5 mm flakes"),
            (92, 109, "05", "Melt and extrude", "Three heater zones at 160 to 230 °C feed a vertical screw"),
            (110, 129, "06", "Running on solar power", "2 × 300 Wp panels charge a 24 V battery. Grid power is only a backup"),
            (130, 159, "07", "Collect the product", "1.75 mm filament, weighed and logged for every batch"),
        ],
        phone=(114, 128, "Every batch is monitored live in the MEGURU app"),
        end=("MEGURU", "Smart Solar-Powered Multi-Stage Plastic Recycling Machine",
             "SMA Negeri 4 Surakarta  ·  SMA Negeri 1 Surakarta"),
        credit="3D characters and props via Sketchfab: suzuart, kimmy.k, ZIFS, 3DTechDesign (CC BY 4.0), "
               "Console Art Cybernetic. Machine, scene and animation built with Blender CLI.",
    ),
    "id": dict(
        title=("MEGURU", "Sampah plastik masuk. Bahan baru keluar. Bertenaga matahari."),
        steps=[
            (12, 34, "01", "Kumpulkan dan pilah", "Dipilah per jenis: HDPE, LDPE, dan PP. PET disetor ke bank sampah"),
            (35, 54, "02", "Isi hopper", "Sekitar 5 kg per batch. Tutup terkunci selama mesin bekerja"),
            (55, 74, "03", "Mulai dari layar sentuh", "Satu sentuhan menjalankan cuci, cacah, leleh, dan ekstrusi"),
            (75, 91, "04", "Cuci dan cacah", "Semprot pra-cuci, lalu shredder dua poros memotong serpihan 5 mm"),
            (92, 109, "05", "Leleh dan ekstrusi", "Tiga zona pemanas 160 sampai 230 °C mengisi ulir vertikal"),
            (110, 129, "06", "Bertenaga surya", "Panel 2 × 300 Wp mengisi baterai 24 V. Listrik PLN hanya cadangan"),
            (130, 159, "07", "Ambil hasilnya", "Filamen 1,75 mm, ditimbang dan tercatat di setiap batch"),
        ],
        phone=(114, 128, "Setiap batch terpantau langsung di aplikasi MEGURU"),
        end=("MEGURU", "Mesin Daur Ulang Plastik Multi-Tahap Bertenaga Surya",
             "SMA Negeri 4 Surakarta  ·  SMA Negeri 1 Surakarta"),
        credit="Karakter dan properti 3D dari Sketchfab: suzuart, kimmy.k, ZIFS, 3DTechDesign (CC BY 4.0), "
               "Console Art Cybernetic. Mesin, set, dan animasi dibuat dengan Blender CLI.",
    ),
}[LANG]


def card(w, h, r=34):
    """Kartu putih 94% dengan bayangan biru lembut (gaya AQUENT)."""
    pad = 60
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad + 6, pad + 16, pad + w + 6, pad + h + 16), r, fill=(40, 90, 200, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=(255, 255, 255, 240),
                                         outline=(255, 255, 255, 255), width=2)
    return im, pad


def save(im, name):
    im.save(os.path.join(OV, name))
    return name


def caption(num, title, sub):
    f1, f2, fb = font("ExtraBold", 46), font("Medium", 27), font("ExtraBold", 30)
    tw = max(f1.getlength(title), f2.getlength(sub))
    w, h = int(tw) + 190, 150
    c, pad = card(w, h)
    d = ImageDraw.Draw(c)
    cx, cy = pad + 64, pad + h // 2
    d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=BLUE)
    d.text((cx, cy + 1), num, font=fb, fill="white", anchor="mm")
    d.text((pad + 124, pad + 32), title, font=f1, fill=INK)
    d.text((pad + 126, pad + 94), sub, font=f2, fill=INK2)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(c, (80 - pad, H - 110 - h - pad))
    return im


def logo_corner():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c, pad = card(250, 70, r=35)
    d = ImageDraw.Draw(c)
    d.ellipse((pad + 22, pad + 22, pad + 48, pad + 48), fill=BLUE)
    d.text((pad + 62, pad + 35), "MEGURU", font=font("ExtraBold", 32), fill=INK, anchor="lm")
    im.alpha_composite(c, (W - 300 - pad, 50 - pad))
    return im


def title_card(big, sub, extra=None, credit=None):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fb, fs = font("ExtraBold", 150), font("SemiBold", 40)
    w = int(max(fb.getlength(big), fs.getlength(sub))) + 160
    h = 330 if extra else 290
    c, pad = card(w, h, r=48)
    d = ImageDraw.Draw(c)
    # judul gradien biru
    g = Image.new("RGBA", c.size, (0, 0, 0, 0))
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).text((pad + w // 2, pad + 100), big, font=fb, fill=255, anchor="mm")
    grad = Image.linear_gradient("L").rotate(90).resize(c.size)
    col = Image.composite(Image.new("RGBA", c.size, BLUE + (255,)), Image.new("RGBA", c.size, DEEP + (255,)), grad)
    g.paste(col, (0, 0), m)
    c.alpha_composite(g)
    d.text((pad + w // 2, pad + 205), sub, font=fs, fill=INK, anchor="mm")
    if extra:
        d.text((pad + w // 2, pad + 268), extra, font=font("Medium", 30), fill=INK2, anchor="mm")
    im.alpha_composite(c, ((W - w) // 2 - pad, 300 - pad))
    if credit:
        fc = font("Medium", 22)
        words, lines, cur = credit.split(), [], ""
        for wd in words:
            if fc.getlength(cur + " " + wd) > 1500:
                lines.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        dd = ImageDraw.Draw(im)
        for i, ln in enumerate(lines):
            dd.text((W // 2, 900 + i * 34), ln, font=fc, fill=INK2, anchor="mm")
    return im


def phone_overlay(label):
    """Mockup ponsel berisi tangkapan layar aplikasi (versi baru jika tersedia)."""
    cand = sorted(glob.glob(os.path.join(ROOT, "public", "assets", "app2", "shots", "*energ*.png"))) + \
        sorted(glob.glob(os.path.join(ROOT, "public", "assets", "app", "08-energi.webp")))
    shot = Image.open(cand[0]).convert("RGB")
    sw, shh = 360, 780
    k = max(sw / shot.width, shh / shot.height)          # isi penuh layar (cover)
    shot = shot.resize((int(shot.width * k + 1), int(shot.height * k + 1)))
    shot = shot.crop(((shot.width - sw) // 2, 0, (shot.width - sw) // 2 + sw, shh))
    ph = Image.new("RGBA", (sw + 36, shh + 36), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle((0, 0, sw + 35, shh + 35), 56, fill=(18, 24, 38, 255))
    mask = Image.new("L", (sw, shh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw - 1, shh - 1), 42, fill=255)
    scr = Image.new("RGBA", (sw, shh), (233, 239, 247, 255))
    scr.paste(shot, (0, 0))
    ph.paste(scr, (18, 18), mask)
    d.rounded_rectangle((sw // 2 - 50, 26, sw // 2 + 68, 50), 12, fill=(18, 24, 38, 255))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((W - 580, 120, W - 170, 960), 70, fill=(70, 150, 255, 90))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
    im.alpha_composite(ph, (W - 560, 140))
    c, pad = card(int(font("SemiBold", 26).getlength(label)) + 60, 64, r=32)
    ImageDraw.Draw(c).text((pad + 30, pad + 32), label, font=font("SemiBold", 26), fill=INK, anchor="lm")
    im.alpha_composite(c, (min(W - 362 - c.width // 2, W - 40 - c.width), 965 - pad))
    return im


def musik(path, dur=180, sr=44100):
    """Pad lembut + pluck arpeggio, progresi I–V–vi–IV di D mayor, 96 bpm."""
    t = np.arange(int(dur * sr)) / sr
    out = np.zeros_like(t)
    beat = 60 / 96
    prog = [[62, 66, 69], [69, 73, 76], [71, 74, 78], [67, 71, 74]]  # D A Bm G
    hz = lambda n: 440 * 2 ** ((n - 69) / 12)
    bar = beat * 4
    for i in range(int(dur / bar) + 1):
        ch = prog[i % 4]
        s0, s1 = int(i * bar * sr), int(min((i + 1) * bar + 0.6, dur) * sr)
        tt = t[s0:s1] - i * bar
        env = np.minimum(1, tt / 1.2) * np.exp(-np.maximum(0, tt - bar) * 3)
        for n in ch:
            for det in (-0.08, 0.08):
                out[s0:s1] += 0.045 * env * np.sin(2 * np.pi * hz(n - 12) * (1 + det / 100) * tt)
        # bas
        out[s0:s1] += 0.07 * env * np.sin(2 * np.pi * hz(ch[0] - 24) * tt)
        # pluck seperdelapan
        for k in range(8):
            if dur < 12 or i * bar < 8:
                break
            n = ch[[0, 1, 2, 1, 2, 0, 2, 1][k]] + 12
            p0 = int((i * bar + k * beat / 2) * sr)
            p1 = min(p0 + int(0.6 * sr), len(t))
            pt = (np.arange(p1 - p0)) / sr
            out[p0:p1] += 0.05 * np.exp(-pt * 7) * (np.sin(2 * np.pi * hz(n) * pt) + 0.3 * np.sin(4 * np.pi * hz(n) * pt))
    fade = np.minimum(1, t / 3) * np.minimum(1, (dur - t) / 5)
    out *= fade
    # reverb sederhana
    for d_, g in ((0.11, 0.3), (0.23, 0.2), (0.37, 0.12)):
        k = int(d_ * sr)
        out[k:] += g * out[:-k]
    out /= np.max(np.abs(out)) * 1.05
    st = np.stack([out, np.roll(out, 220)], axis=1)
    raw = path.replace(".wav", "_raw.wav")
    with wave.open(raw, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    ff = glob.glob(os.path.join(os.environ["LOCALAPPDATA"], "Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"))[0]
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-17:TP=-1.5", "-ar", "44100", path], check=True)
    os.remove(raw)


if __name__ == "__main__":
    tl = []
    save(logo_corner(), "logo.png")
    tl.append(dict(file="logo.png", start=13, end=158))
    big, sub = TEXT["title"]
    save(title_card(big, sub), "judul.png")
    tl.append(dict(file="judul.png", start=2.5, end=10.5))
    for (s, e, n, ti, su) in TEXT["steps"]:
        name = save(caption(n, ti, su), f"langkah_{n}.png")
        tl.append(dict(file=name, start=s + 1.0, end=e - 0.6))
    s, e, lab = TEXT["phone"]
    save(phone_overlay(lab), "ponsel.png")
    tl.append(dict(file="ponsel.png", start=s, end=e))
    a, b, c = TEXT["end"]
    save(title_card(a, b, c, TEXT["credit"]), "penutup.png")
    tl.append(dict(file="penutup.png", start=168, end=180))
    json.dump(tl, open(os.path.join(OV, "timeline.json"), "w"), indent=1)
    wav = os.path.join(OUT, "musik.wav")
    if not os.path.exists(wav):
        musik(wav)
    print("overlay:", len(tl), "->", OV)
