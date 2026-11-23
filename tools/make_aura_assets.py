"""
MEGURU — olah render Blender "aura" menjadi aset web.

Sumber : cad/blender/aura/out/{mesin,ikon,emblem,plat}
Keluaran: public/assets/aura/   (webp, mp4/webm loop, poster)
          public/assets/3d/     (glb untuk penampil three.js)
          public/assets/og.jpg  (pratinjau tautan)

Jalankan: python tools/make_aura_assets.py
"""
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "cad" / "blender" / "aura" / "out"
OUT = ROOT / "public" / "assets" / "aura"
OUT3D = ROOT / "public" / "assets" / "3d"
FFMPEG = r"C:\Users\mosto\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0-full_build\bin\ffmpeg.exe"

for d in (OUT, OUT / "ikon", OUT3D):
    d.mkdir(parents=True, exist_ok=True)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit("ffmpeg gagal:\n" + p.stderr[-1500:])


def webp(im, dst, q=82):
    im.save(dst, "WEBP", quality=q, method=6)
    print(f"  {dst.relative_to(ROOT)}  {im.size[0]}×{im.size[1]}  {dst.stat().st_size // 1024} KB")


def resize_w(im, w):
    return im if im.width <= w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


def trim_alpha(im, thr=6, pad=12):
    a = im.split()[3].point(lambda v: 255 if v > thr else 0)
    bb = a.getbbox()
    if not bb:
        return im
    x0, y0, x1, y1 = bb
    return im.crop((max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, im.width), min(y1 + pad, im.height)))


def mesin():
    print("Mesin di panggung aura:")
    for v in "abc":
        hero = SRC / "mesin" / f"{v}_hero.png"
        if hero.exists():
            im = Image.open(hero).convert("RGB")
            webp(resize_w(im, 2400), OUT / f"varian-{v}-hero.webp", 80)
            webp(resize_w(im, 1280), OUT / f"varian-{v}-hero-sm.webp", 80)
        kartu = SRC / "mesin" / f"{v}_kartu.png"
        if kartu.exists():
            im = Image.open(kartu).convert("RGB")
            # render kartu memberi ruang lantai berlebih: potong 72% tengah (sedikit ke atas)
            w, h = im.size
            cw, ch = int(w * 0.74), int(h * 0.74)
            x0, y0 = (w - cw) // 2, int((h - ch) * 0.46)
            webp(im.crop((x0, y0, x0 + cw, y0 + ch)).resize((720, 900), Image.LANCZOS), OUT / f"varian-{v}-kartu.webp", 82)
        kiri = SRC / "mesin" / f"{v}_kiri.png"
        if kiri.exists():
            webp(resize_w(Image.open(kiri).convert("RGB"), 1600), OUT / f"varian-{v}-kiri.webp", 80)


def loop_mesin():
    frames = SRC / "mesin" / "a_loop"
    n = len(list(frames.glob("f_*.png"))) if frames.exists() else 0
    if n < 24:
        print("  (loop hero belum lengkap:", n, "frame)")
        return
    print(f"Loop hero ({n} frame):")
    src = str(frames / "f_%04d.png")
    run([FFMPEG, "-y", "-framerate", "24", "-i", src, "-vf", "scale=1600:-2:flags=lanczos",
         "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
         str(OUT / "hero-loop.mp4")])
    run([FFMPEG, "-y", "-framerate", "24", "-i", src, "-vf", "scale=1600:-2:flags=lanczos",
         "-c:v", "libvpx-vp9", "-crf", "33", "-b:v", "0", "-row-mt", "1", "-an", str(OUT / "hero-loop.webm")])
    run([FFMPEG, "-y", "-framerate", "24", "-i", src, "-vf", "scale=960:-2:flags=lanczos",
         "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
         str(OUT / "hero-loop-sm.mp4")])
    webp(resize_w(Image.open(frames / "f_0001.png").convert("RGB"), 1600), OUT / "hero-loop-poster.webp", 78)
    for f in ("hero-loop.mp4", "hero-loop.webm", "hero-loop-sm.mp4"):
        print(f"  {f}  {(OUT / f).stat().st_size // 1024} KB")


def ikon():
    print("Ikon 3D:")
    for p in sorted((SRC / "ikon").glob("*.png")):
        im = trim_alpha(Image.open(p).convert("RGBA"), pad=16)
        side = max(im.size)
        sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
        webp(sq.resize((320, 320), Image.LANCZOS), OUT / "ikon" / f"{p.stem}.webp", 88)


def emblem():
    print("Emblem:")
    p = SRC / "emblem" / "emblem.png"
    if p.exists():
        im = trim_alpha(Image.open(p).convert("RGBA"), pad=24)
        webp(resize_w(im, 720), OUT / "emblem.webp", 88)
        webp(resize_w(im, 240), OUT / "emblem-sm.webp", 88)
    frames = SRC / "emblem" / "loop"
    n = len(list(frames.glob("f_*.png"))) if frames.exists() else 0
    if n >= 24:
        run([FFMPEG, "-y", "-framerate", "24", "-i", str(frames / "f_%04d.png"),
             "-vf", "scale=640:-2:flags=lanczos,format=yuva420p",
             "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "30", "-b:v", "0", "-row-mt", "1",
             "-auto-alt-ref", "0", "-an", str(OUT / "emblem-loop.webm")])
        print(f"  emblem-loop.webm  {n} frame  {(OUT / 'emblem-loop.webm').stat().st_size // 1024} KB")


def plat():
    print("Plat latar:")
    for n in ("pita", "butir", "cincin"):
        p = SRC / "plat" / f"{n}.png"
        if p.exists():
            im = Image.open(p).convert("RGB")
            webp(resize_w(im, 2560), OUT / f"plat-{n}.webp", 76)
            webp(resize_w(im, 1100), OUT / f"plat-{n}-sm.webp", 74)


def model3d():
    """GLB web diekspor langsung oleh Blender (tanpa lantai studio, terkompresi Draco)."""
    print("Model 3D (GLB):")
    blender = "C:/Program Files/Blender Foundation/Blender 4.0/blender.exe"
    subprocess.run([blender, "-b", "-P", str(ROOT / "cad" / "blender" / "aura" / "export_web_glb.py")],
                   capture_output=True, text=True)
    for v in "abc":
        f = OUT3D / f"varian-{v}.glb"
        if f.exists():
            print(f"  assets/3d/{f.name}  {f.stat().st_size // 1024} KB")


def og():
    p = SRC / "mesin" / "a_hero.png"
    if p.exists():
        im = Image.open(p).convert("RGB")
        w, h = im.size
        ch = int(w * 630 / 1200)
        im = im.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch)).resize((1200, 630), Image.LANCZOS)
        dst = ROOT / "public" / "assets" / "og.jpg"
        im.save(dst, "JPEG", quality=84, optimize=True, progressive=True)
        print(f"  assets/og.jpg  {dst.stat().st_size // 1024} KB")


if __name__ == "__main__":
    mesin()
    loop_mesin()
    ikon()
    emblem()
    plat()
    model3d()
    og()
    print("selesai.")
