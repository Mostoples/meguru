"""
Aplikasi pembuat surat dispensasi Mersif Academy (otomatis).

Isi nama siswa, sekolah, keperluan, lokasi, dan tanggal -> klik "Buat surat".
Siswa dari sekolah berbeda otomatis dibuatkan surat terpisah per sekolah.
Nomor surat otomatis melanjutkan nomor tertinggi di folder surat/ (bisa diubah manual).
Kop, logo, tata letak, dan tanda tangan sama dengan tools/make_dispen.py.

Keluaran: surat/Dispensasi_Otomatis/<tanggal>_<keperluan>_<sekolah>.docx + .pdf
Catatan:  surat/Dispensasi_Otomatis/log_dispensasi.csv

Jalankan: klik dua kali surat/Buat_Surat_Dispen.bat  (atau: python tools/dispen_app.py)
"""
import csv
import datetime as dt
import importlib.util
import os
import re
import sys
from pathlib import Path

from docx import Document

spec = importlib.util.spec_from_file_location("dispen", Path(__file__).with_name("make_dispen.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

OUT = D.DIR / "Dispensasi_Otomatis"
LOG = OUT / "log_dispensasi.csv"
SEKOLAH = ["SMA Negeri 4 Surakarta", "SMA Negeri 1 Surakarta"]
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]
HARAPAN = "kegiatan tersebut berjalan lancar dan memperoleh hasil yang maksimal"


# ───────────────────────────── logika ─────────────────────────────
def tgl(d):
    return f"{d.day:02d} {BULAN[d.month - 1]} {d.year}"


def hari_tgl(d):
    return f"{HARI[d.weekday()]}, {tgl(d)}"


def rentang(d0, d1):
    """'Kamis, 29 Oktober 2026' atau 'Senin sampai dengan Rabu, 02 sampai dengan 04 November 2026'."""
    if not d1 or d1 == d0:
        return hari_tgl(d0)
    hari = f"{HARI[d0.weekday()]} sampai dengan {HARI[d1.weekday()]}"
    if (d0.year, d0.month) == (d1.year, d1.month):
        return f"{hari}, {d0.day:02d} sampai dengan {tgl(d1)}"
    return f"{hari}, {tgl(d0)} sampai dengan {tgl(d1)}"


def baca_tanggal(s):
    """Terima 12-11-2026, 12/11/2026, 12.11.2026, atau 2026-11-12. Kosong -> None."""
    s = s.strip()
    if not s:
        return None
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s)
    if m:
        return dt.date(int(m[3]), int(m[2]), int(m[1]))
    raise ValueError(f"Format tanggal tidak dikenali: '{s}' (pakai DD-MM-YYYY)")


def nomor_terakhir(tahun):
    """Nomor urut tertinggi 08.NNNN/SI/<tahun> di semua surat .docx dan log."""
    n = 0
    for f in D.DIR.rglob("*.docx"):
        if f.name.startswith(("~$", "Template")):
            continue
        try:
            t = " ".join(c.text for tb in Document(f).tables for r in tb.rows for c in r.cells)
        except Exception:
            continue
        n = max([n] + [int(m) for m in re.findall(rf"08\.(\d{{4}})/SI/{tahun}", t)])
    if LOG.exists():
        for row in csv.DictReader(open(LOG, encoding="utf-8-sig")):
            m = re.fullmatch(rf"08\.(\d{{4}})/SI/{tahun}", row.get("nomor", ""))
            if m:
                n = max(n, int(m[1]))
    return n


def baca_siswa(teks, sekolah_default):
    """Satu siswa per baris: 'Nama ; Kelas ; Sekolah' (kelas & sekolah boleh kosong).
    Sekolah boleh disingkat: 'SMAN 4', 'SMA 1', '4', '1'."""
    hasil = []
    for baris in teks.splitlines():
        if not baris.strip():
            continue
        bag = [b.strip() for b in re.split(r"[;\t|]", baris)] + ["", ""]
        nama, kelas, sek = bag[0], bag[1], bag[2] or sekolah_default
        m = re.fullmatch(r"(?:sman?|sma\s*n(?:egeri)?)?\s*([0-9]+)", sek, re.I)
        if m:
            sek = f"SMA Negeri {m[1]} Surakarta"
        if not nama:
            continue
        hasil.append((nama, kelas, sek))
    return hasil


def buat_surat(siswa, keperluan, lokasi, mulai, selesai=None, tgl_surat=None, nomor_awal=None,
               harapan=HARAPAN, ttd=True, pdf=True, out=OUT):
    """Buat satu surat per sekolah. Kembalikan daftar (nomor, sekolah, path docx)."""
    if not siswa:
        raise ValueError("Isi minimal satu nama siswa.")
    if not keperluan.strip():
        raise ValueError("Isi keperluan.")
    tgl_surat = tgl_surat or dt.date.today()
    keperluan, lokasi = keperluan.strip(), lokasi.strip()
    per_sekolah = {}
    for nama, kelas, sek in siswa:
        per_sekolah.setdefault(sek, []).append((nama, kelas))
    urut = nomor_awal or nomor_terakhir(tgl_surat.year) + 1

    kegiatan = f"kegiatan {keperluan}" + (f" di {lokasi}" if lokasi else "")
    grup = dict(folder=out, awalan="", perihal=f"Permohonan Izin Berkegiatan {keperluan[:1].upper() + keperluan[1:]}")
    D.TTD = ttd
    D.TANGGAL = tgl(tgl_surat)
    out.mkdir(parents=True, exist_ok=True)
    nama_aman = re.sub(r"[^\w]+", "_", keperluan)[:40].strip("_")
    hasil = []
    for i, (sek, daftar) in enumerate(per_sekolah.items()):
        nomor = f"08.{urut + i:04d}/SI/{tgl_surat.year}"
        D.HARI_TANGGAL = rentang(mulai, selesai)          # dipakai teks() di kalimat isi
        grup["teks"] = D.teks(f"{keperluan} yang didampingi oleh Mersif Academy", kegiatan, harapan)
        D.HARI_TANGGAL = hari_tgl(tgl_surat)              # baris tanggal di atas tanda tangan
        D.BERKAS_TGL = mulai.isoformat()
        kode = re.sub(r"[^\w]+", "", sek.replace("SMA Negeri", "SMAN").replace("Surakarta", ""))
        dst = D.buat(dict(grup, awalan=f"{nama_aman}"), kode, nomor, sek, daftar)
        akhir = out / f"{mulai.isoformat()}_{nama_aman}_{kode}.docx"
        if akhir.exists():
            akhir.unlink()
        dst = dst.rename(akhir)
        hasil.append((nomor, sek, dst))
    if pdf:
        D.ke_pdf([p for _, _, p in hasil])
    baru = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if baru:
            w.writerow(["dibuat", "nomor", "tanggal_surat", "tanggal_kegiatan", "sekolah", "keperluan", "lokasi", "siswa", "berkas"])
        for nomor, sek, p in hasil:
            w.writerow([dt.datetime.now().strftime("%Y-%m-%d %H:%M"), nomor, tgl_surat.isoformat(),
                        rentang(mulai, selesai), sek, keperluan, lokasi,
                        "; ".join(n for n, _ in per_sekolah[sek]), p.name])
    return hasil


# ───────────────────────────── tampilan ─────────────────────────────
def app():
    import tkinter as tk
    from tkinter import messagebox, ttk

    root = tk.Tk()
    root.title("Surat Dispensasi — Mersif Academy")
    root.geometry("720x720")
    pad = dict(padx=10, pady=4)
    f = ttk.Frame(root, padding=12)
    f.pack(fill="both", expand=True)
    f.columnconfigure(1, weight=1)

    def baris(r, label, w):
        ttk.Label(f, text=label).grid(row=r, column=0, sticky="nw", **pad)
        w.grid(row=r, column=1, sticky="ew", **pad)
        return w

    v_sek = tk.StringVar(value=SEKOLAH[0])
    baris(0, "Sekolah (default)", ttk.Combobox(f, textvariable=v_sek, values=SEKOLAH))
    ttk.Label(f, text="Siswa\n(satu per baris)").grid(row=1, column=0, sticky="nw", **pad)
    t_siswa = tk.Text(f, height=10, font=("Segoe UI", 10))
    t_siswa.grid(row=1, column=1, sticky="nsew", **pad)
    f.rowconfigure(1, weight=1)
    ttk.Label(f, foreground="#555", justify="left",
              text="Format: Nama ; Kelas ; Sekolah   — kelas & sekolah boleh dikosongkan.\n"
                   "Sekolah boleh disingkat: SMAN 4, SMAN 1. Beda sekolah = surat terpisah otomatis.\n"
                   "Contoh:  Maria Cinta Ekaristi W.A. ; XI.2/22 ; SMAN 1").grid(row=2, column=1, sticky="w", padx=10)
    v_kep = tk.StringVar()
    baris(3, "Keperluan", ttk.Entry(f, textvariable=v_kep))
    ttk.Label(f, foreground="#555", text="mis. persiapan lomba I2ASPO 2026 · diskusi teknis purwarupa MEGURU"
              ).grid(row=4, column=1, sticky="w", padx=10)
    v_lok = tk.StringVar()
    baris(5, "Lokasi", ttk.Entry(f, textvariable=v_lok))
    hari_ini = dt.date.today().strftime("%d-%m-%Y")
    v_mulai, v_selesai, v_surat = tk.StringVar(value=hari_ini), tk.StringVar(), tk.StringVar(value=hari_ini)
    baris(6, "Tanggal kegiatan", ttk.Entry(f, textvariable=v_mulai, width=14))
    baris(7, "s.d. (opsional)", ttk.Entry(f, textvariable=v_selesai, width=14))
    baris(8, "Tanggal surat", ttk.Entry(f, textvariable=v_surat, width=14))
    v_nomor = tk.StringVar()
    e_nomor = baris(9, "Nomor awal", ttk.Entry(f, textvariable=v_nomor, width=14))
    v_har = tk.StringVar(value=HARAPAN)
    baris(10, "Harapan", ttk.Entry(f, textvariable=v_har))
    v_ttd, v_pdf = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
    ops = ttk.Frame(f)
    ttk.Checkbutton(ops, text="Pakai tanda tangan pindaian", variable=v_ttd).pack(side="left")
    ttk.Checkbutton(ops, text="Buat PDF juga (perlu MS Word)", variable=v_pdf).pack(side="left", padx=16)
    baris(11, "", ops)
    status = tk.StringVar(value="Menghitung nomor terakhir…")
    ttk.Label(f, textvariable=status, foreground="#1a5fd0").grid(row=13, column=0, columnspan=2, sticky="w", **pad)

    def isi_nomor():
        try:
            th = (baca_tanggal(v_surat.get()) or dt.date.today()).year
            v_nomor.set(f"{nomor_terakhir(th) + 1:04d}")
            status.set(f"Nomor terakhir tahun {th}: 08.{int(v_nomor.get()) - 1:04d}. Nomor awal bisa diubah manual.")
        except Exception as e:
            status.set(f"Gagal membaca nomor: {e}")

    def buat():
        try:
            siswa = baca_siswa(t_siswa.get("1.0", "end"), v_sek.get().strip())
            mulai = baca_tanggal(v_mulai.get())
            if not mulai:
                raise ValueError("Isi tanggal kegiatan.")
            selesai = baca_tanggal(v_selesai.get())
            if selesai and selesai < mulai:
                raise ValueError("Tanggal 's.d.' lebih awal dari tanggal kegiatan.")
            nomor = int(v_nomor.get()) if v_nomor.get().strip() else None
            status.set("Membuat surat…")
            root.update()
            hasil = buat_surat(siswa, v_kep.get(), v_lok.get(), mulai, selesai,
                               baca_tanggal(v_surat.get()), nomor, v_har.get().strip() or HARAPAN,
                               v_ttd.get(), v_pdf.get())
        except Exception as e:
            status.set("")
            messagebox.showerror("Gagal", str(e))
            return
        ringkas = "\n".join(f"{n}  ·  {s}  ·  {p.name}" for n, s, p in hasil)
        status.set(f"Selesai: {len(hasil)} surat di {OUT.relative_to(D.DIR.parent)}")
        isi_nomor()
        if messagebox.askyesno("Selesai", f"{ringkas}\n\nBuka foldernya?"):
            os.startfile(OUT)

    tombol = ttk.Frame(f)
    ttk.Button(tombol, text="Buat surat", command=buat).pack(side="left")
    ttk.Button(tombol, text="Buka folder", command=lambda: (OUT.mkdir(parents=True, exist_ok=True), os.startfile(OUT))
               ).pack(side="left", padx=8)
    ttk.Button(tombol, text="Kosongkan siswa", command=lambda: t_siswa.delete("1.0", "end")).pack(side="left")
    tombol.grid(row=12, column=1, sticky="w", **pad)
    root.after(100, isi_nomor)
    root.mainloop()


if __name__ == "__main__":
    app()
