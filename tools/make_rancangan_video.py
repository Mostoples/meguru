"""
MEGURU — rancangan (treatment + storyboard) film analisis kebutuhan.

Membaca daftar shot langsung dari tools/make_video_analisis.py agar dokumen
selalu sama dengan video yang benar-benar dirender.

Keluaran: video/Rancangan_Video_Analisis_Kebutuhan.pdf (+ .html)
Jalankan: python tools/make_rancangan_video.py
"""
import base64
import html
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_video_analisis as M      # noqa: E402

ROOT = M.ROOT
VID = M.VID
BUILD = M.BUILD
OUT_HTML = VID / "Rancangan_Video_Analisis_Kebutuhan.html"
OUT_PDF = VID / "Rancangan_Video_Analisis_Kebutuhan.pdf"

LOKASI = {"SMANSA": "SMA Negeri 1 Surakarta", "SMARA": "SMA Negeri 4 Surakarta",
          "DLH": "Dinas Lingkungan Hidup Kota Surakarta",
          "BRIDA": "Badan Riset dan Inovasi Daerah Kota Surakarta"}


def thumb(i):
    src = BUILD / f"shot_{i:02d}.mp4"
    dst = BUILD / f"thumb_{i:02d}.jpg"
    if src.exists() and not dst.exists():
        subprocess.run([M.FFMPEG, "-v", "error", "-y", "-ss", "0.8", "-i", str(src),
                        "-frames:v", "1", "-vf", "scale=360:-2", str(dst)], check=False)
    if dst.exists():
        return "data:image/jpeg;base64," + base64.b64encode(dst.read_bytes()).decode()
    return ""


def jenis(s):
    return {"card": "Kartu grafis", "photo": "Foto (gerak Ken Burns)", "video": "Rekaman video"}[s["kind"]]


def lokasi(s):
    if s["kind"] == "card":
        return "—"
    p = Path(s["src"])
    return LOKASI.get(p.parent.name, "Render 3D MEGURU")


def rows():
    M.fit_durations(M.SHOTS, M.TOTAL)
    t, out = 0.0, []
    for i, s in enumerate(M.SHOTS):
        d = s["dur"]
        teks = ""
        if s["kind"] == "card":
            teks = ("Judul: “ANALISIS KEBUTUHAN LAPANGAN” · daftar empat institusi · Surakarta, 18 September 2026"
                    if s["name"] == "judul" else
                    "Penutup: “Dari kebutuhan lapangan menuju purwarupa.” · identitas riset · meguru-id.web.app")
        elif "lt" in s:
            teks = f"Lower third: <b>{html.escape(s['lt'][0])}</b> — {html.escape(s['lt'][1])}"
        nama = s.get("name") or Path(s["src"]).name
        out.append(dict(no=i + 1, mulai=t, dur=d, jenis=jenis(s), lokasi=lokasi(s),
                        berkas=nama, teks=teks, gerak=s.get("zoom", ""), img=thumb(i)))
        t += d - M.XF
    return out


CSS = """
@page { size: A4; margin: 14mm 13mm; }
* { box-sizing: border-box; }
body { font: 10.5pt/1.5 "Segoe UI", Arial, sans-serif; color: #0B2A30; margin: 0; }
h1 { font-size: 21pt; margin: 0 0 2mm; letter-spacing: -.01em; }
h2 { font-size: 12pt; margin: 8mm 0 3mm; color: #0B7F8A;
     border-bottom: 1.6pt solid #0B7F8A; padding-bottom: 1.5mm; }
.eyebrow { font: 700 8pt/1.4 Consolas, monospace; color: #0B7F8A; letter-spacing: .18em; }
.lead { color: #4F6F75; margin: 0 0 4mm; }
.meta { display: flex; gap: 4mm; flex-wrap: wrap; margin: 3mm 0 0; }
.meta div { background: #EEF8F9; border: .6pt solid #D5EBEE; border-radius: 3pt; padding: 2mm 3.5mm; }
.meta b { display: block; font: 700 8pt Consolas, monospace; color: #0B7F8A; letter-spacing: .1em; }
table { width: 100%; border-collapse: collapse; font-size: 9pt; }
th { background: #0B7F8A; color: #fff; text-align: left; padding: 2mm; font-size: 8.5pt;
     letter-spacing: .04em; }
td { border-bottom: .6pt solid #D5EBEE; padding: 2mm; vertical-align: top; }
tbody tr:nth-child(even) td { background: #F7FCFD; }
tr { page-break-inside: avoid; }
thead { display: table-header-group; }
td.n { font: 700 9pt Consolas, monospace; color: #0B7F8A; white-space: nowrap; }
td img { width: 34mm; border-radius: 2pt; display: block; }
.tag { display: inline-block; font: 700 7.5pt Consolas, monospace; color: #0B7F8A;
       background: #D9F6F8; border-radius: 2pt; padding: .6mm 1.6mm; }
ul { margin: 0 0 0 4mm; padding: 0; }
li { margin-bottom: 1.4mm; }
.note { background: #FBF1DA; border-left: 2.4pt solid #E0A020; padding: 3mm 4mm;
        border-radius: 0 3pt 3pt 0; font-size: 9.5pt; }
.foot { margin-top: 6mm; font: 8pt Consolas, monospace; color: #77969C; }
"""


def build_html(data):
    tr = "".join(f"""
      <tr>
        <td class="n">{r['no']:02d}<br><span style="color:#4F6F75">{r['mulai']:05.2f}s</span><br>
            <span style="color:#4F6F75;font-weight:400">{r['dur']:.2f} dtk</span></td>
        <td>{f'<img src="{r["img"]}" alt="">' if r['img'] else ''}</td>
        <td><b>{html.escape(r['lokasi'])}</b><br>
            <span class="tag">{html.escape(r['jenis'])}</span>
            {f'<span class="tag">zoom {r["gerak"]}</span>' if r['gerak'] else ''}<br>
            <span style="font:8pt Consolas,monospace;color:#4F6F75">{html.escape(r['berkas'])}</span></td>
        <td>{r['teks']}</td>
      </tr>""" for r in data)

    return f"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<title>Rancangan Video — Analisis Kebutuhan MEGURU</title><style>{CSS}</style></head><body>
<div class="eyebrow">MEGURU · DOKUMENTASI PENELITIAN</div>
<h1>Rancangan Video Hasil Analisis Kebutuhan</h1>
<p class="lead">Film dokumenter pendek atas kegiatan analisis kebutuhan di empat institusi,
Surakarta, 18 September 2026.</p>
<div class="meta">
  <div><b>DURASI</b>60,0 detik</div>
  <div><b>FORMAT</b>1920 × 1080 · 30 fps · H.264</div>
  <div><b>AUDIO</b>Skor ambient + suara ruangan asli</div>
  <div><b>JUMLAH SHOT</b>{len(data)}</div>
  <div><b>BERKAS</b>MEGURU_Analisis_Kebutuhan.mp4</div>
</div>

<h2>1 · Tujuan &amp; sasaran</h2>
<ul>
  <li><b>Tujuan:</b> mendokumentasikan pelaksanaan analisis kebutuhan sebagai bukti tahap pendahuluan
      penelitian, sekaligus bahan presentasi kepada sekolah, DLH, dan BRIDA.</li>
  <li><b>Sasaran penonton:</b> dewan juri/pembimbing, pimpinan sekolah, dan pemangku kepentingan daerah.</li>
  <li><b>Pesan utama:</b> rancangan MEGURU disusun dari kebutuhan nyata di lapangan, bukan asumsi tim.</li>
</ul>

<h2>2 · Pendekatan visual</h2>
<ul>
  <li><b>Nuansa dokumenter:</b> tanpa narasi sulih suara, tanpa musik menonjol; peristiwa dibiarkan
      berbicara lewat gambar apa adanya.</li>
  <li><b>Gradasi warna:</b> kontras +5%, saturasi −7%, vinyet halus, dan butiran film tipis agar
      rekaman ponsel dari beberapa sumber terlihat menyatu.</li>
  <li><b>Gerak:</b> foto diberi dorongan kamera lambat (Ken Burns) ±18%; seluruh perpindahan memakai
      silang-larut 0,45 detik.</li>
  <li><b>Tipografi:</b> lower third memakai palet identitas MEGURU (aqua #80DEE5 di atas tinta #04161A),
      muncul sekali di tiap babak lalu menghilang.</li>
</ul>

<h2>3 · Struktur babak</h2>
<ul>
  <li><b>00:00–00:04</b> Kartu judul — menyebut empat institusi dan tanggal kegiatan.</li>
  <li><b>00:04–00:20</b> SMA Negeri 1 Surakarta — wawancara kebutuhan dan demonstrasi aplikasi.</li>
  <li><b>00:20–00:36</b> SMA Negeri 4 Surakarta — paparan konsep dan diskusi kebutuhan.</li>
  <li><b>00:36–00:43</b> Dinas Lingkungan Hidup Kota Surakarta — audiensi tim peneliti.</li>
  <li><b>00:43–00:53</b> Badan Riset dan Inovasi Daerah Kota Surakarta — konsultasi riset dan inovasi.</li>
  <li><b>00:53–01:00</b> Purwarupa MEGURU dan kartu penutup.</li>
</ul>

<h2>4 · Daftar shot</h2>
<table>
  <thead><tr><th style="width:15mm">No / waktu</th><th style="width:36mm">Bingkai</th>
      <th style="width:52mm">Lokasi &amp; sumber</th><th>Teks pada layar</th></tr></thead>
  <tbody>{tr}</tbody>
</table>

<h2>5 · Audio</h2>
<ul>
  <li><b>Skor:</b> pad ambient empat akord (Am–F–C–G) yang disintesis sendiri untuk proyek ini,
      sehingga tidak ada persoalan hak cipta musik.</li>
  <li><b>Suara ruangan:</b> audio asli tiap klip video dipertahankan pada tingkat rendah
      (tapis 140 Hz–6,5 kHz) agar suasana diskusi terasa tanpa membuat percakapan terdengar utuh
      di luar konteks.</li>
  <li><b>Tingkat akhir:</b> −13,4 LUFS terintegrasi, puncak sejati −1,4 dBFS.</li>
</ul>

<h2>6 · Catatan untuk revisi</h2>
<div class="note">
  <b>Bagian temuan belum dimasukkan.</b> Video ini baru menampilkan <i>pelaksanaan</i> analisis kebutuhan;
  ringkasan <i>hasilnya</i> sengaja tidak dibuat karena datanya belum tercatat di repositori penelitian.
  Begitu tim menetapkan 3–4 butir temuan (misalnya kebutuhan sekolah atas sarana pemilahan, volume
  sampah plastik harian, atau masukan DLH/BRIDA), butir tersebut dapat disisipkan sebagai kartu teks
  sekitar detik 53 tanpa mengubah struktur film.
</div>

<p class="foot">Dibangun ulang dengan: python tools/make_video_analisis.py · rancangan ini:
python tools/make_rancangan_video.py · draft CapCut: MEGURU_Analisis_Kebutuhan</p>
</body></html>"""


if __name__ == "__main__":
    data = rows()
    OUT_HTML.write_text(build_html(data), encoding="utf8")
    print("HTML:", OUT_HTML)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(OUT_HTML.resolve().as_uri(), wait_until="networkidle")
        pg.pdf(path=str(OUT_PDF), format="A4", print_background=True)
        b.close()
    print("PDF :", OUT_PDF, f"({OUT_PDF.stat().st_size // 1024} KB)")
