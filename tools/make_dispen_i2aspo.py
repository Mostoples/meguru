"""
MEGURU — surat dispensasi persiapan lomba I2ASPO 2026, terpisah untuk SMA Negeri 4 dan
SMA Negeri 1 Surakarta, tanpa menyebut judul penelitian.
Memakai templat, kop, tanda tangan, dan fungsi dari tools/make_dispen.py.
Nomor surat otomatis melanjutkan nomor tertinggi di folder surat/.

Jalankan: python tools/make_dispen_i2aspo.py [--kegiatan 2026-11-06] [--surat 2026-11-06]
                                            [--lokasi "Enuma Technology"]
  --kegiatan  tanggal kegiatan (default hari ini)
  --surat     tanggal surat (default hari ini)
Contoh lama: 29 Oktober 2026 -> 08.0022 (SMAN4), 08.0023 (SMAN1).
"""
import argparse
import datetime as dt
import importlib.util
import re
from pathlib import Path

from docx import Document

spec = importlib.util.spec_from_file_location("dispen", Path(__file__).with_name("make_dispen.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]


def tgl(d):
    return f"{d.day:02d} {BULAN[d.month - 1]} {d.year}"


def hari_tgl(d):
    return f"{HARI[d.weekday()]}, {tgl(d)}"


def nomor_berikut(tahun):
    """Nomor urut tertinggi 08.NNNN/SI/<tahun> di semua surat .docx + 1."""
    n = 0
    for f in D.DIR.rglob("*.docx"):
        t = " ".join(c.text for tb in Document(f).tables for r in tb.rows for c in r.cells)
        n = max([n] + [int(m) for m in re.findall(rf"08\.(\d{{4}})/SI/{tahun}", t)])
    return n + 1


ap = argparse.ArgumentParser()
ap.add_argument("--kegiatan", type=dt.date.fromisoformat, default=dt.date.today())
ap.add_argument("--surat", type=dt.date.fromisoformat, default=dt.date.today())
ap.add_argument("--lokasi", default="Enuma Technology")
a = ap.parse_args()

tim = next(g for g in D.KELOMPOK if g["awalan"] == "Dispensasi_MEGURU")
urut = nomor_berikut(a.surat.year)
NOMOR = {k: f"08.{urut + i:04d}/SI/{a.surat.year}" for i, k in enumerate(tim["surat"])}   # SMAN4, lalu SMAN1

D.HARI_TANGGAL = hari_tgl(a.kegiatan)          # teks() menyisipkan HARI_TANGGAL ke kalimat isi
grup = dict(tim, awalan="Dispensasi_MEGURU_I2ASPO",
            perihal="Permohonan Izin Berkegiatan Persiapan Lomba I2ASPO 2026",
            teks=D.teks("persiapan mengikuti kompetisi I2ASPO (Indonesia International Applied Science "
                        "Project Olympiad) 2026 yang didampingi oleh Mersif Academy",
                        f"kegiatan persiapan lomba I2ASPO 2026 di {a.lokasi}",
                        "mendapat hasil dan prestasi yang maksimal dalam lomba I2ASPO 2026"))
D.TANGGAL = tgl(a.surat)
D.HARI_TANGGAL = hari_tgl(a.surat)             # baris tanggal di atas tanda tangan
D.BERKAS_TGL = a.kegiatan.isoformat()

hasil = [D.buat(grup, kode, NOMOR[kode], sekolah, siswa) for kode, (_, sekolah, siswa) in tim["surat"].items()]
D.ke_pdf(hasil)
for p in hasil:
    for f in (p, p.with_suffix(".pdf")):
        print(f"  {f.relative_to(D.DIR)}  {f.stat().st_size // 1024} KB")
print("  nomor:", NOMOR, "| kegiatan:", hari_tgl(a.kegiatan), "| surat:", tgl(a.surat))
