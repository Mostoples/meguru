"""
MEGURU — surat permohonan izin (dispensasi) dari Mersif Academy untuk guru
SMA Negeri 1 dan SMA Negeri 4 Surakarta.

Templat: surat/CONTOH SURAT.docx (kop, logo, tata letak dipakai apa adanya).
TTD = True memakai tanda tangan pindaian mentor dari templat (atas persetujuan beliau);
False mengosongkan ruang tanda tangan untuk ttd basah.
Keluaran: surat/Dispensasi_MEGURU_SMAN{1,4}_<tanggal>.{docx,pdf}          (tim MEGURU)
          surat/Dispensasi_Siswa_Lain/Dispensasi_SMAN{1,4}_<tanggal>.*   (siswa lain)
          PDF lewat MS Word.

Jalankan: python tools/make_dispen.py
"""
import copy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "surat"
TEMPLAT = DIR / "CONTOH SURAT.docx"

# ---- isian (ubah di sini) ----------------------------------------------------
TANGGAL = "06 Oktober 2026"
HARI_TANGGAL = "Selasa, 06 Oktober 2026"
BERKAS_TGL = "2026-10-06"
TTD = True
def teks(konteks, kegiatan, harapan):
    pembuka = f"Dalam rangka {konteks}, siswa kami dengan informasi sebagai berikut :"
    isi = (f"Bermaksud untuk mengikuti {kegiatan}. Maka dari itu kami selaku mentor dan pimpinan "
           "lembaga Mersif Academy dengan surat ini meminta dukungan kepada Bapak/Ibu Guru untuk "
           "mengizinkan siswa kami melaksanakan kegiatan tersebut pada hari "
           f"{HARI_TANGGAL}. Demikian kami sampaikan, besar harapan kami Bapak/Ibu Guru dapat "
           f"mendukung kegiatan siswa yang bersangkutan agar {harapan}.")
    return pembuka, isi


PENUTUP = "Atas perhatian Bapak/Ibu Guru kami ucapkan terima kasih."

# tiap kelompok: folder keluaran, awalan berkas, teks, dan surat per sekolah (nomor, sekolah, siswa)
KELOMPOK = [
    dict(folder=DIR, awalan="Dispensasi_MEGURU",
         perihal="Permohonan Izin Kegiatan Diskusi di Solo Techno Park",
         teks=teks("pelaksanaan penelitian dan pengembangan purwarupa mesin daur ulang plastik "
                   "bertenaga surya “MEGURU” (Smart Solar-Powered Multi-Stage Plastic Recycling "
                   "Machine) yang didampingi oleh Mersif Academy",
                   "kegiatan diskusi bersama Solo Techno Park guna mendapatkan masukan teknis bagi "
                   "pengembangan purwarupa mesin MEGURU, yang akan dilaksanakan pada hari "
                   f"{HARI_TANGGAL} di Solo Techno Park",
                   "penelitian MEGURU memperoleh hasil yang maksimal"),
         surat={
             "SMAN4": ("08.0006/SI/2026", "SMA Negeri 4 Surakarta", [
                 ("Gisela Illyana Antonetta Putri", "XI.F1"),
                 ("Rachel Putri Donna Maheswari", "XI.F1"),
                 ("Danurdara Nunggal Widura", "XI.F6"),
                 ("Rashya Putra Daniata Alifianantangguh", "XI.F6"),
                 ("Febriano Cahya Immanuel", "XI.F1"),
             ]),
             "SMAN1": ("08.0007/SI/2026", "SMA Negeri 1 Surakarta", [("Maria Cinta Ekaristi W.A.", "XI.2/22")]),
         }),
    # siswa dampingan Mersif Academy di luar tim MEGURU
    dict(folder=DIR / "Dispensasi_Siswa_Lain", awalan="Dispensasi",
         perihal="Permohonan Izin Berkegiatan Persiapan Lomba I2ASPO",
         teks=teks("persiapan mengikuti kompetisi I2ASPO (Indonesia International Applied Science "
                   "Project Olympiad) yang didampingi oleh Mersif Academy",
                   "kegiatan persiapan lomba I2ASPO yang akan dilaksanakan pada hari "
                   f"{HARI_TANGGAL}",
                   "mendapat hasil dan prestasi yang maksimal dalam lomba I2ASPO"),
         surat={
             "SMAN1": ("08.0008/SI/2026", "SMA Negeri 1 Surakarta", [
                 ("Janeeta Fiorenza Ayu", "XI.6"),
                 ("Keanu Akbar Banyu Samudro", "XI.2"),
                 ("Sefrizal Refandika Muzhafar", "XI.1"),
             ]),
             "SMAN4": ("08.0009/SI/2026", "SMA Negeri 4 Surakarta", [
                 ("Aliffiya Putri Desiane", "XI.F7"),
                 ("Amellia Deshinta Putri", "XI.F5"),
                 ("Farel Tetrano Priandiga", "XI.F8"),
             ]),
         }),
    # tim NUTRICENSE (kelas belum diketahui -> kolom hanya berisi sekolah)
    dict(folder=DIR / "Dispensasi_NUTRICENSE", awalan="Dispensasi_NUTRICENSE",
         perihal="Permohonan Izin Berkegiatan Persiapan Lomba ISIF 2026",
         teks=teks("persiapan mengikuti kompetisi ISIF 2026 yang akan diselenggarakan di Universitas "
                   "Indonesia, Depok, dengan judul penelitian “NUTRICENSE: An AI-Powered Smart Food "
                   "Safety and Nutritional Assessment Box for School Feeding Programs” yang "
                   "didampingi oleh Mersif Academy",
                   "kegiatan persiapan lomba ISIF 2026 yang akan dilaksanakan pada hari "
                   f"{HARI_TANGGAL}",
                   "mendapat hasil dan prestasi yang maksimal dalam lomba ISIF 2026"),
         surat={
             "SMAN4": ("08.0010/SI/2026", "SMA Negeri 4 Surakarta", [
                 ("Azzahra Arsya Naura Yusron", ""),
                 ("Jihan Ufaira Nugrahani", ""),
                 ("Messiamela Atsirhaq", ""),
                 ("Muhammad Hayfa Raimondo", ""),
                 ("Shazia Ula Naira", ""),
                 ("William Feliciano Charin", ""),
             ]),
         }),
]


def tulis(par, teks):
    """Ganti teks paragraf/sel tetapi pertahankan format run pertama."""
    runs = par.runs
    runs[0].text = teks
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def cari(doc, awal):
    return next(p for p in doc.paragraphs if p.text.strip().startswith(awal))


def buat(grup, kode, nomor, sekolah, siswa):
    pembuka, isi = grup["teks"]
    doc = Document(TEMPLAT)

    kop = doc.tables[0]
    tulis(kop.cell(0, 1).paragraphs[0], f": {nomor}")
    tulis(kop.cell(0, 2).paragraphs[0], TANGGAL)
    tulis(kop.cell(2, 1).paragraphs[0], f": {grup['perihal']}")
    tulis(kop.cell(3, 1).paragraphs[0], f": Yth. Bapak/Ibu Guru {sekolah}")

    tulis(cari(doc, "Dalam rangka"), pembuka)
    tulis(cari(doc, "Bermaksud"), isi)
    tulis(cari(doc, "Atas perhatian"), PENUTUP)
    tulis(cari(doc, "Senin, 01 September"), HARI_TANGGAL)

    # tabel siswa: sisakan baris sebanyak siswa, isi ulang
    tb = doc.tables[1]
    ada_kelas = any(k for _, k in siswa)
    tulis(tb.cell(0, 2).paragraphs[0], "Kelas / Sekolah" if ada_kelas else "Sekolah")
    contoh = copy.deepcopy(tb.rows[1]._tr)
    for row in list(tb.rows)[1:]:
        tb._tbl.remove(row._tr)
    for i, (nama, kelas) in enumerate(siswa, 1):
        tr = copy.deepcopy(contoh)
        tb._tbl.append(tr)
        cells = tb.rows[-1].cells
        for c, v in zip(cells, (f"{i}.", f" {nama}", f"{kelas} / {sekolah}" if kelas else sekolah)):
            tulis(c.paragraphs[0], v)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT   # nama panjang tidak diregang

    # tanpa TTD: buang tanda tangan pindaian (gambar kedua), ruangnya tetap ada
    body = doc.element.body
    for d in ([] if TTD else body.xpath(".//w:drawing")):
        if d.xpath(".//wp:docPr[@name='Gambar 1']"):
            d.getparent().remove(d)

    # paragraf kosong sisa templat di bawah nama mentor bisa mendorong halaman kedua kosong
    paras = doc.paragraphs
    akhir = max(i for i, p in enumerate(paras) if p.text.strip())
    for p in paras[akhir + 1:]:
        if not p.text.strip() and not p._p.xpath(".//w:drawing|.//w:sectPr"):
            p._p.getparent().remove(p._p)

    grup["folder"].mkdir(exist_ok=True)
    dst = grup["folder"] / f"{grup['awalan']}_{kode}_{BERKAS_TGL}.docx"
    doc.save(dst)
    return dst


def ke_pdf(docs):
    import win32com.client
    w = win32com.client.DispatchEx("Word.Application")
    w.Visible = False
    try:
        for p in docs:
            d = w.Documents.Open(str(p), ReadOnly=True)
            d.SaveAs2(str(p.with_suffix(".pdf")), FileFormat=17)
            d.Close(False)
    finally:
        w.Quit()


if __name__ == "__main__":
    hasil = [buat(g, k, *v) for g in KELOMPOK for k, v in g["surat"].items()]
    ke_pdf(hasil)
    for p in hasil:
        for f in (p, p.with_suffix(".pdf")):
            print(f"  {f.relative_to(DIR)}  {f.stat().st_size // 1024} KB")
