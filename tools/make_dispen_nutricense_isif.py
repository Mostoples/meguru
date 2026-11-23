"""
NUTRICENSE — surat dispensasi mengikuti lomba ISIF 2026 (Senin–Sabtu, 12–17 Oktober 2026).
Memakai templat, kop, tanda tangan, dan fungsi dari tools/make_dispen.py;
hanya tanggal, nomor, perihal, dan kalimat kegiatan yang berbeda.

Jalankan: python tools/make_dispen_nutricense_isif.py
"""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("dispen", Path(__file__).with_name("make_dispen.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

NOMOR = "08.0021/SI/2026"
TANGGAL_SURAT = "09 Oktober 2026"
HARI_SURAT = "Jumat, 09 Oktober 2026"          # baris tanggal di atas tanda tangan
HARI_KEGIATAN = "Senin sampai dengan Sabtu, 12 sampai dengan 17 Oktober 2026"

grup = next(g for g in D.KELOMPOK if g["awalan"] == "Dispensasi_NUTRICENSE")
_, sekolah, siswa = grup["surat"]["SMAN4"]

D.HARI_TANGGAL = HARI_KEGIATAN                 # teks() menyisipkan HARI_TANGGAL ke kalimat isi
grup = dict(grup, perihal="Permohonan Izin Berkegiatan Lomba ISIF 2026", teks=D.teks(
    "mengikuti kompetisi International Science and Invention Fair (ISIF) 2026 yang diselenggarakan "
    "di Universitas Indonesia, Depok, dengan judul penelitian “NUTRICENSE: An AI-Powered Smart Food "
    "Safety and Nutritional Assessment Box for School Feeding Programs” yang "
    "didampingi oleh Mersif Academy",
    f"kegiatan lomba ISIF 2026 yang akan dilaksanakan pada hari {HARI_KEGIATAN}",
    "mendapat hasil dan prestasi yang maksimal dalam lomba ISIF 2026"))
D.TANGGAL = TANGGAL_SURAT
D.HARI_TANGGAL = HARI_SURAT
D.BERKAS_TGL = "2026-10-12_17"

dst = D.buat(grup, "SMAN4", NOMOR, sekolah, siswa)
D.ke_pdf([dst])
for f in (dst, dst.with_suffix(".pdf")):
    print(f"  {f.relative_to(D.DIR)}  {f.stat().st_size // 1024} KB")
