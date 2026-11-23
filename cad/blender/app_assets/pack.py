"""
MEGURU app2 — kemas frame Blender menjadi aset web ringan → public/assets/app2/

  python cad/blender/app_assets/pack.py            # semua
  python cad/blender/app_assets/pack.py icons anim # sebagian: icons anim machine spin bg pat brand

icons   build/still/*.png        → icons/<n>.webp      (256 px, potong rapat, alfa)
anim    build/anim/<n>/f_*.png   → anim/<n>.webp       (WebP animasi 168 px, loop mulus)
machine build/machine/b2_*.png   → machine/b2_*.webp   (tinggi 960 px) + hotspots.json
spin    build/machine/spin/      → machine/b2-spin.mp4/.webm + poster (di atas putih, dipakai mix-blend multiply)
bg      build/bg/                → bg/bg-loop.mp4/.webm + bg-poster.webp (ditempel di atas --bg #E9EFF7)
pat     build/pat/*.png          → pat/*.webp (tileable)
brand   icons/emblem             → brand/emblem.webp + public/assets/icons/icon-192/512 & maskable-512 (PNG)
"""
import json
import pathlib
import shutil
import subprocess
import sys

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BUILD = HERE / "build"
OUT = ROOT / "public" / "assets" / "app2"
FFMPEG = r"C:\Users\mosto\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0-full_build\bin\ffmpeg.exe"
if not pathlib.Path(FFMPEG).exists():
    FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
BG = (233, 239, 247)
FPS = 24


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit("ffmpeg gagal:\n" + p.stderr[-1500:])


def alpha_box(im, thr=6):
    return im.getchannel("A").point(lambda v: 255 if v > thr else 0).getbbox()


def square_box(box, pad=1.06, limit=None):
    l, t, r, b = box
    side = int(max(r - l, b - t) * pad)
    cx, cy = (l + r) // 2, (t + b) // 2
    return (cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)


def fit(im, m):
    im = im.copy()
    im.thumbnail((m, m), Image.LANCZOS)
    return im


def icons():
    d = OUT / "icons"
    d.mkdir(parents=True, exist_ok=True)
    for f in sorted((BUILD / "still").glob("*.png")):
        im = Image.open(f).convert("RGBA")
        box = alpha_box(im)
        if not box:
            continue
        im = fit(im.crop(square_box(box, 1.08)), 256)
        im.save(d / f"{f.stem}.webp", quality=84, method=6, alpha_quality=90)


def anim():
    d = OUT / "anim"
    d.mkdir(parents=True, exist_ok=True)
    for seq in sorted(p for p in (BUILD / "anim").iterdir() if p.is_dir()):
        frames = sorted(seq.glob("f_*.png"))
        if len(frames) < 8:
            continue
        ims = [Image.open(f).convert("RGBA") for f in frames]
        boxes = [b for b in (alpha_box(i) for i in ims) if b]
        u = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        box = square_box(u, 1.04)
        size = 200 if seq.name in ("loader",) else 168
        web = [fit(i.crop(box), size) for i in ims]
        web[0].save(d / f"{seq.name}.webp", save_all=True, append_images=web[1:], duration=int(1000 / FPS), loop=0,
                    quality=72, method=6, lossless=False, alpha_quality=80)


def machine():
    d = OUT / "machine"
    d.mkdir(parents=True, exist_ok=True)
    meta = {}
    for f in sorted((BUILD / "machine").glob("b2_*.png")):
        im = Image.open(f).convert("RGBA")
        l, t, r, b = alpha_box(im)
        pad = 16
        box = (max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad))
        c = im.crop(box)
        meta[f.stem] = dict(crop=box, src=im.size)
        c.thumbnail((960, 960), Image.LANCZOS)
        c.save(d / f"{f.stem}.webp", quality=84, method=6, alpha_quality=88)
    hs = BUILD / "machine" / "hotspots.json"
    if hs.exists() and "b2_ghost" in meta:
        # koordinat 0..1 bingkai render → koordinat 0..1 gambar terpotong
        raw = json.loads(hs.read_text())
        (l, t, r, b), (W, H) = meta["b2_ghost"]["crop"], meta["b2_ghost"]["src"]
        out = {k: [round((x * W - l) / (r - l), 4), round((y * H - t) / (b - t), 4)] for k, (x, y) in raw.items()}
        (d / "hotspots.json").write_text(json.dumps(out, indent=1))


def stage_bg(w, h, floor_y):
    """Latar panggung hero (dipanggang ke video): --bg rata + halo putih + podium elips bercincin biru."""
    from PIL import ImageDraw, ImageFilter
    base = Image.new("RGBA", (w, h), BG + (255,))
    halo = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(halo)
    r = int(w * 0.36)
    cx, cy = w // 2, int(h * 0.48)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    halo = halo.filter(ImageFilter.GaussianBlur(r * 0.35))
    base.paste(Image.new("RGBA", (w, h), (255, 255, 255, 255)), (0, 0), halo.point(lambda v: int(v * .85)))
    # podium: bayangan lembut, cakram, cincin biru
    pw, ph = int(w * 0.62), int(w * 0.13)
    sh = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sh).ellipse((cx - pw // 2, floor_y - ph // 2 + 14, cx + pw // 2, floor_y + ph // 2 + 14), fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    base.paste(Image.new("RGBA", (w, h), (120, 140, 180, 255)), (0, 0), sh)
    disc = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(disc)
    dd.ellipse((cx - pw // 2, floor_y - ph // 2, cx + pw // 2, floor_y + ph // 2), fill=(244, 247, 252, 255))
    dd.ellipse((cx - pw // 2 + 18, floor_y - ph // 2 + 7, cx + pw // 2 - 18, floor_y + ph // 2 - 7), outline=(47, 123, 255, 255), width=3)
    glow = disc.filter(ImageFilter.GaussianBlur(3))
    base.alpha_composite(glow)
    base.alpha_composite(disc)
    return base


def spin():
    src = BUILD / "machine" / "spin"
    frames = sorted(src.glob("f_*.png"))
    if not frames:
        return
    tmp = BUILD / "spin_flat"
    tmp.mkdir(exist_ok=True)
    ims = [Image.open(f).convert("RGBA") for f in frames]
    boxes = [alpha_box(i) for i in ims]
    u = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
    # bingkai potret 4:5 di sekitar mesin + ruang untuk podium
    H = int((u[3] - u[1]) * 1.16)
    W = int(H * 0.8)
    cx = (u[0] + u[2]) // 2
    top = u[1] - int(H * 0.05)
    box = (cx - W // 2, top, cx - W // 2 + W, top + H)
    floor_y = u[3] - box[1] - 6
    bg_im = stage_bg(W, H, floor_y)
    d = OUT / "machine"
    for k, im in enumerate(ims):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        c.paste(im.crop(box), (0, 0))
        f = bg_im.copy()
        f.alpha_composite(c)
        f = f.convert("RGB").resize((W // 2 * 2, H // 2 * 2), Image.LANCZOS)
        f.save(tmp / f"f_{k:04d}.png")
        if k == 0:
            f.save(d / "b2-spin-poster.webp", quality=82, method=6)
    vf = "scale=-2:720:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p"
    tag = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
    run([FFMPEG, "-y", "-framerate", str(FPS), "-i", str(tmp / "f_%04d.png"), "-vf", vf, "-c:v", "libx264", "-crf", "26",
         "-preset", "slow", *tag, "-movflags", "+faststart", "-an", str(d / "b2-spin.mp4")])
    run([FFMPEG, "-y", "-framerate", str(FPS), "-i", str(tmp / "f_%04d.png"), "-vf", vf, "-c:v", "libvpx-vp9", "-crf", "38",
         "-b:v", "0", "-row-mt", "1", *tag, "-an", str(d / "b2-spin.webm")])


def bg():
    src = BUILD / "bg"
    frames = sorted(src.glob("f_*.png"))
    if not frames:
        return
    tmp = BUILD / "bg_flat"
    tmp.mkdir(exist_ok=True)
    d = OUT / "bg"
    d.mkdir(parents=True, exist_ok=True)
    for k, f in enumerate(frames):
        im = Image.open(f).convert("RGBA")
        base = Image.new("RGBA", im.size, BG + (255,))
        base.alpha_composite(im)
        base.convert("RGB").save(tmp / f"f_{k:04d}.png")
        if k == 0:
            base.convert("RGB").save(d / "bg-poster.webp", quality=70, method=6)
    vf = "scale=540:-2:flags=lanczos:out_color_matrix=bt709:out_range=tv,gblur=sigma=0.6,format=yuv420p"
    run([FFMPEG, "-y", "-framerate", str(FPS), "-i", str(tmp / "f_%04d.png"), "-vf", vf, "-c:v", "libx264", "-crf", "30",
         "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(d / "bg-loop.mp4")])
    run([FFMPEG, "-y", "-framerate", str(FPS), "-i", str(tmp / "f_%04d.png"), "-vf", vf, "-c:v", "libvpx-vp9", "-crf", "44",
         "-b:v", "0", "-row-mt", "1", "-pix_fmt", "yuv420p", "-an", str(d / "bg-loop.webm")])


def pat():
    d = OUT / "pat"
    d.mkdir(parents=True, exist_ok=True)
    for f in sorted((BUILD / "pat").glob("*.png")):
        im = Image.open(f).convert("RGBA")
        im.thumbnail((360, 360), Image.LANCZOS)
        im.save(d / f"{f.stem}.webp", quality=80, method=6, alpha_quality=80)


def brand():
    f = BUILD / "still" / "emblem.png"
    if not f.exists():
        return
    d = OUT / "brand"
    d.mkdir(parents=True, exist_ok=True)
    im = Image.open(f).convert("RGBA")
    im = im.crop(square_box(alpha_box(im), 1.04))
    fit(im, 192).save(d / "emblem.webp", quality=88, method=6, alpha_quality=92)
    icons_dir = ROOT / "public" / "assets" / "icons"
    for size, name, scale in ((192, "icon-192.png", .86), (512, "icon-512.png", .86), (512, "maskable-512.png", .62)):
        can = Image.new("RGBA", (size, size), BG + (255,))
        e = fit(im, int(size * scale))
        can.alpha_composite(e, ((size - e.width) // 2, (size - e.height) // 2))
        can.convert("RGB").save(icons_dir / name, optimize=True)


def report():
    rows, total = [], 0
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            n = p.stat().st_size
            total += n
            rows.append((str(p.relative_to(OUT)).replace("\\", "/"), n))
    (HERE / "build" / "sizes.json").write_text(json.dumps(dict(total=total, files=rows), indent=1))
    by = {}
    for r, n in rows:
        by[r.split("/")[0]] = by.get(r.split("/")[0], 0) + n
    for k, v in by.items():
        print(f"{k:10s} {v / 1024:8.0f} KB")
    print(f"TOTAL      {total / 1024 / 1024:8.2f} MB  ({len(rows)} file)")


STEPS = dict(icons=icons, anim=anim, machine=machine, spin=spin, bg=bg, pat=pat, brand=brand)
if __name__ == "__main__":
    todo = sys.argv[1:] or list(STEPS)
    for s in todo:
        print("->", s, flush=True)
        STEPS[s]()
    report()
