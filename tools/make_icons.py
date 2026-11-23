"""Generate ikon PWA MEGURU (warna logo: aqua #80DEE5 + putih).
Jika public/assets/logo.png tersedia, logo itu dipakai sebagai dasar ikon."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "assets" / "icons"
OUT.mkdir(parents=True, exist_ok=True)
AQUA = (128, 222, 229)
DEEP = (14, 143, 156)
LOGO = ROOT / "public" / "assets" / "logo.png"


def font(size):
    for f in ["C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf"]:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def make(size, maskable=False):
    img = Image.new("RGBA", (size, size), AQUA + (255,))
    if LOGO.exists():
        logo = Image.open(LOGO).convert("RGBA")
        pad = 0.2 if maskable else 0.06
        box = int(size * (1 - 2 * pad))
        logo.thumbnail((box, box), Image.LANCZOS)
        img.paste(logo, ((size - logo.width) // 2, (size - logo.height) // 2), logo)
        return img
    d = ImageDraw.Draw(img)
    scale = 0.55 if maskable else 0.78
    f = font(int(size * scale))
    text = "m"
    bbox = d.textbbox((0, 0), text, font=f, stroke_width=int(size * 0.045))
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - w) / 2 - bbox[0]
    y = (size - h) / 2 - bbox[1]
    d.text((x, y), text, font=f, fill=AQUA, stroke_width=int(size * 0.045), stroke_fill="white")
    return img


def rounded(img, radius_ratio=0.22):
    size = img.width
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size, size], radius=int(size * radius_ratio), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


rounded(make(192)).save(OUT / "icon-192.png")
rounded(make(512)).save(OUT / "icon-512.png")
make(512, maskable=True).save(OUT / "maskable-512.png")
print("icons ->", OUT)
