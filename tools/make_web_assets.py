"""
MEGURU — menyiapkan aset web dari hasil render 3D & gambar teknik.

Keluaran ke public/assets/:
  mesin/*.webp      potongan render 3 varian (latar transparan, bayangan dilembutkan)
  mesin/*.mp4/.webm loop video turntable untuk hero
  blueprint/*.webp  gambar teknik bergaya cetak biru
  app/*.webp        mockup aplikasi

Jalankan:  python tools/make_web_assets.py
"""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
REN = ROOT / "cad" / "blender" / "render"
ANIM = ROOT / "cad" / "blender" / "anim"
CAD = ROOT / "cad"
MOCK = ROOT / "presentasi" / "assets" / "mockups"
OUT = ROOT / "public" / "assets"
FFMPEG = os.environ.get("FFMPEG", r"C:\Users\mosto\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0-full_build\bin\ffmpeg.exe")

for sub in ("mesin", "blueprint", "app"):
    (OUT / sub).mkdir(parents=True, exist_ok=True)


def cutout(src: Path, dst: Path, max_w=1500, shadow=0.38, pad=40):
    """Potong render ke batas objek, lembutkan bayangan lantai, simpan WebP transparan."""
    im = Image.open(src).convert("RGBA")
    a = np.array(im)
    solid = a[..., 3] > 128
    if not solid.any():
        print("  (lewati, kosong)", src.name)
        return None
    ys, xs = np.where(solid)
    im = im.crop((max(0, xs.min() - pad), max(0, ys.min() - pad),
                  min(im.width, xs.max() + pad), min(im.height, ys.max() + pad)))
    arr = np.array(im).astype(float)
    soft = arr[..., 3] <= 128
    arr[..., 3][soft] *= shadow
    im = Image.fromarray(arr.astype("uint8"), "RGBA")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    im.save(dst, "WEBP", quality=86, method=6)
    print(f"  {dst.name}  {im.width}×{im.height}  {dst.stat().st_size // 1024} KB")
    return dst


def blueprint(src: Path, dst: Path, max_w=1800):
    """Ubah gambar teknik (garis hitam di putih) jadi cetak biru gelap."""
    im = Image.open(src).convert("L")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    ink = np.array(ImageOps.invert(im)).astype(float) / 255.0     # 1 = garis
    h, w = ink.shape
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[..., 0] = np.clip(128 * ink, 0, 255)      # garis aqua #80DEE5
    out[..., 1] = np.clip(222 * ink, 0, 255)
    out[..., 2] = np.clip(229 * ink, 0, 255)
    out[..., 3] = np.clip(ink * 255 * 1.15, 0, 255)
    Image.fromarray(out, "RGBA").save(dst, "WEBP", quality=88, method=6)
    print(f"  {dst.name}  {w}×{h}  {dst.stat().st_size // 1024} KB")


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print("  GAGAL:", p.stderr[-600:])
        return False
    return True


def loop_video(frames_dir: Path, name: str, width=1100, fps=24):
    """Loop video dari urutan frame (mp4 + webm), tanpa audio."""
    n = len(list(frames_dir.glob("*.png")))
    if n < 24:
        print("  (frame belum lengkap)", frames_dir)
        return
    src = str(frames_dir / "f_%04d.png")
    vf = f"scale={width}:-2:flags=lanczos"
    mp4 = OUT / "mesin" / f"{name}.mp4"
    webm = OUT / "mesin" / f"{name}.webm"
    ok = run([FFMPEG, "-y", "-framerate", str(fps), "-i", src, "-vf", vf,
              "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-pix_fmt", "yuv420p",
              "-movflags", "+faststart", "-an", str(mp4)])
    ok &= run([FFMPEG, "-y", "-framerate", str(fps), "-i", src, "-vf", vf,
               "-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-row-mt", "1", "-an", str(webm)])
    if ok:
        print(f"  {name}: {n} frame · mp4 {mp4.stat().st_size // 1024} KB · webm {webm.stat().st_size // 1024} KB")


BG_GELAP = "0x071d23"          # hasil surface-2 di atas latar gelap, untuk fallback MP4


def loop_alpha(frames_dir: Path, name: str, width=1100, fps=24):
    """Loop dari frame PNG beralpha: WebM VP9 transparan + MP4 di atas latar gelap."""
    n = len(list(frames_dir.glob("*.png")))
    if n < 24:
        print("  (frame belum lengkap)", frames_dir)
        return False
    src = str(frames_dir / "f_%04d.png")
    scale = f"scale={width}:-2:flags=lanczos"
    webm = OUT / "mesin" / f"{name}.webm"
    mp4 = OUT / "mesin" / f"{name}.mp4"
    ok = run([FFMPEG, "-y", "-framerate", str(fps), "-i", src,
              "-vf", f"{scale},format=yuva420p",
              "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "34", "-b:v", "0",
              "-row-mt", "1", "-auto-alt-ref", "0", "-an", str(webm)])
    ok &= run([FFMPEG, "-y", "-framerate", str(fps), "-i", src,
               "-vf", f"{scale},split[a][b];[a]drawbox=c={BG_GELAP}:t=fill[bg];[bg][b]overlay,format=yuv420p",
               "-c:v", "libx264", "-preset", "slow", "-crf", "26",
               "-movflags", "+faststart", "-an", str(mp4)])
    if ok:
        print(f"  {name}: {n} frame alpha · webm {webm.stat().st_size // 1024} KB · mp4 {mp4.stat().st_size // 1024} KB")
    return ok


def poster_alpha(frames_dir: Path, dst: Path, frame=1, width=1100):
    p = frames_dir / f"f_{frame:04d}.png"
    if not p.exists():
        return
    im = Image.open(p).convert("RGBA")
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(dst, "WEBP", quality=82, method=6)
    print(f"  {dst.name} (alpha)")


def poster(frames_dir: Path, dst: Path, frame=1, width=1100):
    p = frames_dir / f"f_{frame:04d}.png"
    if not p.exists():
        return
    im = Image.open(p).convert("RGB")
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(dst, "WEBP", quality=82, method=6)
    print(f"  {dst.name}")


if __name__ == "__main__":
    print("Potongan render mesin:")
    jobs = [
        ("meguru_hero_kanan.png", "varian-a-hero.webp"),
        ("meguru_depan_kiri.png", "varian-a-kiri.webp"),
        ("meguru_detail_ekstruder.png", "varian-a-ekstruder.webp"),
        ("meguru_detail_panel.png", "varian-a-panel.webp"),
        ("meguru_potongan_shredder.png", "varian-a-shredder.webp"),
        ("meguru_exploded.png", "varian-a-exploded.webp"),
        ("varian_b_hero.png", "varian-b-hero.webp"),
        ("varian_b_kiri.png", "varian-b-kiri.webp"),
        ("varian_b_detail.png", "varian-b-panel.webp"),
        ("varian_b_shredder.png", "varian-b-shredder.webp"),
        ("varian_b_vertikal_exploded.png", "varian-b-exploded.webp"),
        ("varian_c_hero.png", "varian-c-hero.webp"),
        ("varian_c_kiri.png", "varian-c-kiri.webp"),
        ("varian_c_detail.png", "varian-c-panel.webp"),
        ("varian_c_dalam.png", "varian-c-dalam.webp"),
        ("varian_c_boks_exploded.png", "varian-c-exploded.webp"),
    ]
    for srcname, dstname in jobs:
        src = REN / srcname
        if src.exists():
            cutout(src, OUT / "mesin" / dstname)
        else:
            print("  (belum ada)", srcname)

    print("Cetak biru:")
    for srcname, dstname in (("MEGURU_3D_isometrik.png", "isometrik.webp"),
                             ("MEGURU_rancangan_mesin.png", "ga-2d.webp")):
        if (CAD / srcname).exists():
            blueprint(CAD / srcname, OUT / "blueprint" / dstname)

    print("Video loop:")
    for key, folder in (("a", ANIM / "01_turntable"),
                        ("b", ANIM / "varian_b_vertikal" / "01_turntable"),
                        ("c", ANIM / "varian_c_boks" / "01_turntable")):
        name = f"varian-{key}-loop"
        alpha = ANIM / "loop_alpha" / key
        if alpha.exists() and loop_alpha(alpha, name):        # utamakan loop berlatar transparan
            poster_alpha(alpha, OUT / "mesin" / f"{name}-poster.webp")
        elif folder.exists():
            loop_video(folder, name)
            poster(folder, OUT / "mesin" / f"{name}-poster.webp")

    print("Mockup aplikasi:")
    for src in sorted(MOCK.glob("*.png")):
        im = Image.open(src).convert("RGBA")
        w = 620 if src.stem == "trio" else 420
        if im.width > w:
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        dst = OUT / "app" / f"{src.stem.replace('_', '-')}.webp"
        im.save(dst, "WEBP", quality=88, method=6)
        print(f"  {dst.name}  {im.width}×{im.height}")
    print("selesai.")
