"""
Template surat dispensasi Mersif Academy yang bisa diedit sendiri di Word.
Kop, logo, tata letak, dan tanda tangan sama dengan surat dari tools/make_dispen.py;
bagian yang perlu diganti berupa [isian] berstabilo kuning.

Keluaran: surat/Template_Surat_Dispensasi.docx (+ .pdf pratinjau)
Jalankan: python tools/make_dispen_template.py
"""
import copy
import importlib.util
import re
from pathlib import Path

from docx.enum.text import WD_COLOR_INDEX

spec = importlib.util.spec_from_file_location("dispen", Path(__file__).with_name("make_dispen.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

BARIS_SISWA = 5   # baris kosong di tabel siswa; tambah/hapus baris langsung di Word

D.TANGGAL = "[tanggal surat]"
D.HARI_TANGGAL = "[hari, tanggal kegiatan]"    # teks() menyisipkan HARI_TANGGAL ke kalimat isi
grup = dict(D.KELOMPOK[0], folder=D.DIR, awalan="Template_Surat_Dispensasi",
            perihal="Permohonan Izin Berkegiatan [nama kegiatan]",
            teks=D.teks("[tujuan kegiatan, mis. persiapan mengikuti kompetisi ...] yang didampingi "
                        "oleh Mersif Academy",
                        "kegiatan [nama kegiatan] di [lokasi]",
                        "[harapan, mis. mendapat hasil dan prestasi yang maksimal]"))
D.HARI_TANGGAL = "[hari, tanggal surat]"       # baris tanggal di atas tanda tangan
siswa = [("[nama siswa]", "[kelas]")] * BARIS_SISWA
dst = D.buat(grup, "x", "08.[nomor]/SI/[tahun]", "[nama sekolah]", siswa)
dst = dst.rename(D.DIR / "Template_Surat_Dispensasi.docx")

# stabilo kuning pada setiap [isian]: pecah run agar hanya isiannya yang ditandai
doc = D.Document(dst)
paras = list(doc.paragraphs) + [p for tb in doc.tables for r in tb.rows for c in r.cells for p in c.paragraphs]
for p in paras:
    if "[" not in p.text or not p.runs:
        continue
    r0 = p.runs[0]
    potong = [s for s in re.split(r"(\[[^\]]*\])", p.text) if s]
    D.tulis(p, potong[0])
    prev = r0
    for s in potong[1:]:
        r = copy.deepcopy(r0._r)
        prev._r.addnext(r)
        prev = p.runs[[x._r for x in p.runs].index(r)]
        prev.text = s
    for r in p.runs:
        r.font.highlight_color = WD_COLOR_INDEX.YELLOW if r.text.startswith("[") else None
doc.save(dst)
D.ke_pdf([dst])
print(" ", dst.relative_to(D.DIR), "+ .pdf")
