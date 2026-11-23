"""
MEGURU — film dokumenter pendek (60 detik) hasil analisis kebutuhan lapangan.

Sumber foto & video: folder video/ (SMANSA, SMARA, DLH, BRIDA).
Keluaran:
  video/MEGURU_Analisis_Kebutuhan.mp4
  video/capcut_spec_analisis.json      ← spec untuk `capcut compile`

Jalankan:  python tools/make_video_analisis.py
"""
import json
import math
import os
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
VID = ROOT / "video"
BUILD = VID / "_build"
BUILD.mkdir(parents=True, exist_ok=True)

FFMPEG = os.environ.get("FFMPEG", r"C:\Users\mosto\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0-full_build\bin\ffmpeg.exe")
FFPROBE = FFMPEG.replace("ffmpeg.exe", "ffprobe.exe")

W, H, FPS = 1920, 1080, 30
XF = 0.45                      # durasi silang-larut antar shot
TOTAL = 60.0                   # panjang akhir film (detik)
SR = 48000

F_BOLD = "C:/Windows/Fonts/arialbd.ttf"
F_REG = "C:/Windows/Fonts/arial.ttf"
F_MONO = "C:/Windows/Fonts/consola.ttf"

AQUA = (128, 222, 229)
INK = (4, 22, 26)
WHITE = (255, 255, 255)

# ── Sumber ────────────────────────────────────────────────────────
SMANSA = VID / "SMANSA"
SMARA = VID / "SMARA"
DLH = VID / "DLH"
BRIDA = VID / "BRIDA"

LT_SMANSA = ("SMA Negeri 1 Surakarta", "Wawancara kebutuhan & demonstrasi aplikasi")
LT_SMARA = ("SMA Negeri 4 Surakarta", "Paparan konsep & diskusi kebutuhan")
LT_DLH = ("Dinas Lingkungan Hidup Kota Surakarta", "Audiensi tim peneliti MEGURU")
LT_BRIDA = ("Badan Riset dan Inovasi Daerah Kota Surakarta", "Konsultasi riset & inovasi daerah")

SHOTS = [
    dict(kind="card", name="judul", dur=3.6),

    dict(kind="video", src=SMANSA / "VID_20260918_132053483.mp4", ss=1.6, dur=3.4, lt=LT_SMANSA),
    dict(kind="video", src=SMANSA / "VID_20260918_132122156.mp4", ss=2.5, dur=3.2),
    dict(kind="video", src=SMANSA / "VID_20260918_132221550.mp4", ss=1.4, dur=3.2),
    dict(kind="video", src=SMANSA / "VID_20260918_132241470.mp4", ss=0.4, dur=3.0),
    dict(kind="photo", src=SMANSA / "IMG_20260918_132043823_HDR.jpg", dur=3.2, zoom="in"),

    dict(kind="video", src=SMARA / "WhatsApp Video 2026-09-18 at 08.09.03.mp4", ss=4.0, dur=3.4, lt=LT_SMARA),
    dict(kind="video", src=SMARA / "WhatsApp Video 2026-09-18 at 08.07.51.mp4", ss=5.0, dur=3.2),
    dict(kind="video", src=SMARA / "WhatsApp Video 2026-09-18 at 08.13.48.mp4", ss=3.0, dur=3.2),
    dict(kind="video", src=SMARA / "WhatsApp Video 2026-09-18 at 08.16.25.mp4", ss=2.5, dur=3.0),
    dict(kind="photo", src=SMARA / "WhatsApp Image 2026-09-18 at 09.23.50.jpeg", dur=3.0, zoom="out"),

    dict(kind="photo", src=DLH / "WhatsApp Image 2026-09-18 at 12.06.19.jpeg", dur=3.4, zoom="in", lt=LT_DLH),
    dict(kind="photo", src=DLH / "WhatsApp Image 2026-09-18 at 12.06.20.jpeg", dur=3.2, zoom="out"),

    dict(kind="photo", src=BRIDA / "WhatsApp Image 2026-09-18 at 12.06.16.jpeg", dur=3.2, zoom="in", lt=LT_BRIDA),
    dict(kind="photo", src=BRIDA / "WhatsApp Image 2026-09-18 at 12.06.18 (2).jpeg", dur=3.0, zoom="out"),
    dict(kind="photo", src=BRIDA / "WhatsApp Image 2026-09-18 at 12.06.17 (2).jpeg", dur=2.8, zoom="in"),

    dict(kind="video", src=ROOT / "public" / "assets" / "mesin" / "varian-a-loop.mp4", ss=0.0, dur=3.6,
         pad=True, mute=True, lt=("Purwarupa MEGURU", "Rancangan mesin daur ulang bertenaga surya")),
    dict(kind="card", name="penutup", dur=4.2),
]


# ── Utilitas ──────────────────────────────────────────────────────
def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit("ffmpeg gagal:\n" + p.stderr[-1800:])
    return p


def probe_dur(path):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip()
    return float(out) if out else 0.0


def fit_durations(shots, target):
    """Skala seluruh durasi agar panjang akhir tepat `target` detik."""
    raw = sum(s["dur"] for s in shots)
    k = (target + XF * (len(shots) - 1)) / raw
    for s in shots:
        s["dur"] = round(s["dur"] * k, 3)
    return k


def font(path, size):
    return ImageFont.truetype(path, size)


def grain_bg(im):
    """Latar gelap bergradasi + kisi halus, senada dengan identitas MEGURU."""
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(4 + 8 * (1 - t)), int(22 + 16 * (1 - t)), int(26 + 18 * (1 - t))))
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(10, 34, 40))
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(10, 34, 40))
    return im


# ── Kartu judul & penutup ─────────────────────────────────────────
def card_judul(path):
    im = grain_bg(Image.new("RGB", (W, H), INK))
    d = ImageDraw.Draw(im)
    d.rectangle([160, 372, 166, 372 + 210], fill=AQUA)
    d.text((206, 300), "M E G U R U", font=font(F_MONO, 30), fill=AQUA)
    d.text((204, 372), "ANALISIS KEBUTUHAN", font=font(F_BOLD, 96), fill=WHITE)
    d.text((204, 476), "LAPANGAN", font=font(F_BOLD, 96), fill=WHITE)
    d.text((206, 612), "SMA Negeri 1 Surakarta · SMA Negeri 4 Surakarta", font=font(F_REG, 34), fill=(190, 226, 232))
    d.text((206, 658), "Dinas Lingkungan Hidup · Badan Riset dan Inovasi Daerah Kota Surakarta",
           font=font(F_REG, 34), fill=(190, 226, 232))
    d.text((206, 742), "SURAKARTA · 18 SEPTEMBER 2026", font=font(F_MONO, 26), fill=AQUA)
    im.save(path)
    return path


def card_penutup(path):
    im = grain_bg(Image.new("RGB", (W, H), INK))
    d = ImageDraw.Draw(im)
    d.text((204, 356), "Dari kebutuhan lapangan", font=font(F_BOLD, 82), fill=WHITE)
    d.text((204, 452), "menuju purwarupa.", font=font(F_BOLD, 82), fill=AQUA)
    d.rectangle([206, 586, 470, 589], fill=(20, 70, 80))
    d.text((206, 626), "MEGURU — Smart Solar-Powered Multi-Stage", font=font(F_REG, 32), fill=(190, 226, 232))
    d.text((206, 668), "Plastic Recycling Machine", font=font(F_REG, 32), fill=(190, 226, 232))
    d.text((206, 742), "Tim Peneliti SMA Negeri 4 Surakarta · SMA Negeri 1 Surakarta",
           font=font(F_MONO, 24), fill=(120, 164, 172))
    d.text((206, 782), "meguru-id.web.app", font=font(F_MONO, 26), fill=AQUA)
    im.save(path)
    return path


# ── Lower third ───────────────────────────────────────────────────
def lower_third(path, judul, sub):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fj, fs = font(F_BOLD, 46), font(F_MONO, 25)
    wj = d.textlength(judul, font=fj)
    ws = d.textlength(sub, font=fs)
    bw = int(max(wj, ws)) + 104
    x, y, bh = 132, H - 268, 152
    d.rounded_rectangle([x, y, x + bw, y + bh], radius=16, fill=(4, 22, 26, 186))
    d.rectangle([x + 26, y + 30, x + 32, y + bh - 30], fill=AQUA + (255,))
    d.text((x + 58, y + 30), judul, font=fj, fill=WHITE + (255,))
    d.text((x + 58, y + 94), sub, font=fs, fill=AQUA + (235,))
    im.save(path)
    return path


# ── Encode per shot ───────────────────────────────────────────────
GRADE = "eq=contrast=1.05:saturation=0.93:gamma=0.99,vignette=PI/5,noise=alls=3:allf=t"


def overlay_lt(filters, dur, has_lt):
    """Tempel lower third dengan muncul & hilang perlahan."""
    if not has_lt:
        return f"[0:v]{filters}[vout]"
    fo = max(dur - 1.35, 0.9)
    return (f"[0:v]{filters}[base];"
            f"[1:v]format=rgba,fade=t=in:st=0.35:d=0.5:alpha=1,fade=t=out:st={fo:.2f}:d=0.5:alpha=1[lt];"
            f"[base][lt]overlay=0:0[vout]")


def encode_shot(i, s):
    out = BUILD / f"shot_{i:02d}.mp4"
    dur = s["dur"]
    ins, has_lt = [], "lt" in s
    if s["kind"] == "photo":
        z = "1.0+0.0011*on" if s.get("zoom") == "in" else "1.18-0.0011*on"
        base = (f"scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,"
                f"zoompan=z='{z}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},"
                f"{GRADE},format=yuv420p")
        ins = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur}", "-i", str(s["src"])]
    elif s["kind"] == "card":
        png = card_judul(BUILD / "kartu_judul.png") if s["name"] == "judul" else card_penutup(BUILD / "kartu_penutup.png")
        base = f"scale={W}:{H},{GRADE},format=yuv420p"
        ins = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur}", "-i", str(png)]
    else:
        src_dur = probe_dur(s["src"])
        ss = max(0.0, min(s.get("ss", 0.0), max(src_dur - dur - 0.05, 0.0)))
        if s.get("pad"):                       # render mesin: pas-kan ke bingkai gelap
            base = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                    f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x071d23,{GRADE},format=yuv420p")
        else:
            sharp = ",unsharp=5:5:0.7" if True else ""
            base = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
                    f"crop={W}:{H}{sharp},{GRADE},format=yuv420p")
        ins = ["-ss", f"{ss:.3f}", "-t", f"{dur}", "-i", str(s["src"])]
        s["_ss"] = ss
    if has_lt:
        ltp = lower_third(BUILD / f"lt_{i:02d}.png", *s["lt"])
        ins += ["-loop", "1", "-t", f"{dur}", "-i", str(ltp)]
    run([FFMPEG, "-y", *ins, "-filter_complex", overlay_lt(base, dur, has_lt), "-map", "[vout]",
         "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
         "-r", str(FPS), "-t", f"{dur}", str(out)])
    return out


# ── Rakit video ───────────────────────────────────────────────────
def assemble(clips, durs, out):
    inputs = []
    for c in clips:
        inputs += ["-i", str(c)]
    filt, prev, offset = [], "[0:v]", durs[0] - XF
    for i in range(1, len(clips)):
        lbl = f"[v{i}]"
        filt.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={offset:.3f}{lbl}")
        prev = lbl
        offset += durs[i] - XF
    total = sum(durs) - XF * (len(durs) - 1)
    filt.append(f"{prev}fade=t=in:st=0:d=0.8,fade=t=out:st={total - 1.2:.2f}:d=1.2[vout]")
    run([FFMPEG, "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[vout]",
         "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", "-r", str(FPS), str(out)])
    return total


# ── Musik latar & ambience ────────────────────────────────────────
def pad_chord(freqs, n, amp):
    """Satu akord pad: sinus lembut dengan sedikit detune dan amplop landai."""
    t = np.arange(n) / SR
    env = np.minimum(np.minimum(t / 1.3, 1.0), np.maximum((n / SR - t) / 1.6, 0.0))
    env = np.clip(env, 0, 1) ** 1.4
    sig = np.zeros(n)
    for k, f in enumerate(freqs):
        for det in (-0.25, 0.25):
            sig += np.sin(2 * np.pi * (f + det) * t + k) / (len(freqs) * 2)
    return sig * env * amp


def musik(total):
    n_total = int(total * SR)
    mix = np.zeros(n_total)
    prog = [(110.00, 130.81, 164.81, 220.00),   # Am
            (87.31, 130.81, 174.61, 220.00),    # F
            (130.81, 164.81, 196.00, 261.63),   # C
            (98.00, 146.83, 196.00, 246.94)]    # G
    bar = total / 8
    for i in range(8):
        st = int(i * bar * SR)
        n = min(int(bar * SR * 1.25), n_total - st)
        if n <= 0:
            break
        mix[st:st + n] += pad_chord(prog[i % 4], n, 0.30)
        # denyut bas lembut di awal tiap bagian
        t = np.arange(min(int(1.8 * SR), n)) / SR
        mix[st:st + len(t)] += np.sin(2 * np.pi * 55 * t) * np.exp(-t * 2.2) * 0.16
    # lapisan udara: derau tersaring
    noise = np.random.default_rng(7).normal(0, 1, n_total)
    k = np.ones(600) / 600
    mix += np.convolve(noise, k, mode="same") * 0.5
    return mix


def ambience(shots, durs, total):
    """Suara ruangan asli dari klip video, ditempatkan sesuai posisi di linimasa."""
    amb = np.zeros(int(total * SR))
    start = 0.0
    for i, (s, d) in enumerate(zip(shots, durs)):
        if s["kind"] == "video" and not s.get("mute"):
            raw = BUILD / f"amb_{i:02d}.raw"
            run([FFMPEG, "-y", "-ss", f"{s.get('_ss', 0):.3f}", "-t", f"{d:.3f}", "-i", str(s["src"]),
                 "-vn", "-af", f"highpass=f=140,lowpass=f=6500,afade=t=in:d=0.4,afade=t=out:st={max(d-0.5,0.1):.2f}:d=0.5",
                 "-ac", "1", "-ar", str(SR), "-f", "s16le", str(raw)])
            a = np.frombuffer(raw.read_bytes(), dtype=np.int16).astype(np.float64) / 32768.0
            st = int(start * SR)
            n = min(len(a), len(amb) - st)
            if n > 0:
                amb[st:st + n] += a[:n]
        start += d - XF
    return amb * 0.17


def build_audio(shots, durs, total, path):
    mix = musik(total) + ambience(shots, durs, total)
    t = np.arange(len(mix)) / SR
    mix *= np.clip(t / 1.4, 0, 1) * np.clip((total - t) / 2.6, 0, 1)
    peak = np.max(np.abs(mix)) or 1.0
    mix = (mix / peak * 0.85 * 32767).astype(np.int16)
    with wave.open(str(path), "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.repeat(mix, 2).tobytes())
    return path


# ── Main ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    k = fit_durations(SHOTS, TOTAL)
    print(f"skala durasi ×{k:.3f} agar film tepat {TOTAL:.0f} detik")

    clips, durs = [], []
    for i, s in enumerate(SHOTS):
        if s["kind"] != "card" and not Path(s["src"]).exists():
            raise SystemExit(f"berkas tidak ditemukan: {s['src']}")
        clips.append(encode_shot(i, s))
        durs.append(s["dur"])
        label = s.get("name") or Path(s["src"]).name
        print(f"  shot {i:02d}  {s['kind']:5s}  {s['dur']:5.2f} dtk  {label[:46]}")

    senyap = BUILD / "video_only.mp4"
    total = assemble(clips, durs, senyap)
    wav = build_audio(SHOTS, durs, total, BUILD / "audio.wav")

    out = VID / "MEGURU_Analisis_Kebutuhan.mp4"
    run([FFMPEG, "-y", "-i", str(senyap), "-i", str(wav),
         "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)])
    print(f"\nvideo: {out}  ({total:.2f} detik · {out.stat().st_size // 1024} KB)")

    # salinan ringan untuk dibagikan lewat WhatsApp / disisipkan ke presentasi
    kecil = VID / "MEGURU_Analisis_Kebutuhan_ringkas.mp4"
    run([FFMPEG, "-y", "-i", str(out), "-c:v", "libx264", "-preset", "slow", "-crf", "25",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(kecil)])
    print(f"ringkas: {kecil}  ({kecil.stat().st_size // 1024} KB)")

    # spec CapCut agar bisa disunting ulang
    items, t = [], 0.0
    for c, d in zip(clips, durs):
        d = math.floor(min(d, probe_dur(c)) * FPS) / FPS
        items.append({"path": str(c), "start": round(t, 3), "duration": round(d, 3), "width": W, "height": H})
        t += d
    spec = {"name": "MEGURU_Analisis_Kebutuhan", "width": W, "height": H, "fps": FPS, "ratio": "16:9",
            "tracks": [{"type": "video", "items": items}]}
    sp = VID / "capcut_spec_analisis.json"
    sp.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf8")
    print(f"spec CapCut: {sp} · {len(items)} klip")
