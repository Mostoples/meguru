"""
NUTRICENSE — surat dispensasi dua hari (Rabu–Kamis, 07–08 Oktober 2026).
Memakai templat, kop, tanda tangan, dan fungsi dari tools/make_dispen.py;
hanya tanggal, nomor, dan kalimat hari yang berbeda.

Jalankan: python tools/make_dispen_nutricense.py
"""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("dispen", Path(__file__).with_name("make_dispen.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

NOMOR = "08.0011/SI/2026"
TANGGAL_SURAT = "07 Oktober 2026"
HARI_SURAT = "Rabu, 07 Oktober 2026"           # baris tanggal di atas tanda tangan
HARI_KEGIATAN = "Rabu dan Kamis, 07 dan 08 Oktober 2026"

grup = next(g for g in D.KELOMPOK if g["awalan"] == "Dispensasi_NUTRICENSE")
_, sekolah, siswa = grup["surat"]["SMAN4"]

D.HARI_TANGGAL = HARI_KEGIATAN                 # teks() menyisipkan HARI_TANGGAL ke kalimat isi
grup = dict(grup, teks=D.teks(
    "persiapan mengikuti kompetisi ISIF 2026 yang akan diselenggarakan di Universitas "
    "Indonesia, Depok, dengan judul penelitian “NUTRICENSE: An AI-Powered Smart Food "
    "Safety and Nutritional Assessment Box for School Feeding Programs” yang "
    "didampingi oleh Mersif Academy",
    f"kegiatan persiapan lomba ISIF 2026 yang akan dilaksanakan pada hari {HARI_KEGIATAN}",
    "mendapat hasil dan prestasi yang maksimal dalam lomba ISIF 2026"))
D.TANGGAL = TANGGAL_SURAT
D.HARI_TANGGAL = HARI_SURAT
D.BERKAS_TGL = "2026-10-07_08"

dst = D.buat(grup, "SMAN4", NOMOR, sekolah, siswa)
D.ke_pdf([dst])
for f in (dst, dst.with_suffix(".pdf")):
    print(f"  {f.relative_to(D.DIR)}  {f.stat().st_size // 1024} KB")
