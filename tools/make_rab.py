"""
MEGURU -- Rencana Anggaran Biaya (RAB) mesin varian C (MGR-C, tipe BOKS).

Dua versi dokumen dari satu sumber data:
  * penuh : mesin lengkap sesuai model 3D dan BOM aplikasi
  * mini  : versi ringkas, minimalis tetapi tetap fungsional (kapasitas 2 kg/batch)
            dengan jasa teknisi & pendampingan dipatok Rp 10.000.000

Dasar penyusunan:
  * Daftar komponen (BOM) aplikasi : public/js/views/design.js
  * Komponen nyata pada model 3D   : cad/blender/meguru_variants.py -> build_boks()
  * Spesifikasi varian C           : public/js/views/_site.js -> VARIANTS[2]

Harga satuan adalah ESTIMASI pasar (Jawa Tengah, Oktober 2026) dengan toleransi
+-10%. Sebelum belanja, minta penawaran (quotation) ke vendor.

Keluaran: rab/RAB_MEGURU_Varian_C{,_Mini}.{html,pdf,docx,xlsx}
Jalankan: python tools/make_rab.py
"""
import html as H
import math
from datetime import date
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "rab"
OUT.mkdir(exist_ok=True)

TANGGAL = date(2026, 10, 5)
TGL_ID = f"{TANGGAL.day} Oktober {TANGGAL.year}"

VARIAN_PENUH = dict(
    kode="MGR-C",
    nama="Boks — kabinet tertutup",
    dimensi="1300 × 750 × 1900 mm",
    footprint="0,98 m²",
    bobot="± 195 kg",
    akses="2 daun pintu + panel belakang, panel kontrol menyatu di pintu",
    kapasitas="± 5 kg per batch, cacahan ± 5 mm, heater 160–230 °C (3 zona)",
)

VARIAN_MINI = dict(
    kode="MGR-C Mini",
    nama="Boks ringkas — rangka terbuka berpanel",
    dimensi="900 × 650 × 1700 mm",
    footprint="0,59 m²",
    bobot="± 120 kg",
    akses="1 pintu depan + panel samping yang dapat dibuka",
    kapasitas="± 2 kg per batch, cacahan ± 5 mm, heater 160–230 °C (2 zona), die filamen tunggal",
)

# Kelompok -> subtaksonomi -> [(uraian, spesifikasi, volume, satuan, harga satuan)]
SEKSI_PENUH = [
    ("A", "Bahan & Komponen", [
        ("A.1", "Rangka & kabinet", [
            ("Besi hollow galvanis 50 × 50 × 2 mm", "Panjang 6 m per batang — pilar, rangka atas & bawah kabinet", 10, "batang", 145000),
            ("Besi hollow galvanis 40 × 40 × 2 mm", "Panjang 6 m — rangka daun pintu, sekat, dudukan modul", 4, "batang", 115000),
            ("Plat besi SPCC 1,2 mm", "1220 × 2440 mm — penutup samping, alas, sekat, kick plate", 3, "lembar", 385000),
            ("Plat stainless 304 1,2 mm", "1220 × 2440 mm — panel pintu & sekat area panas", 1, "lembar", 1350000),
            ("Roda kastor PU 4 inci heavy duty", "4 titik; 2 unit dengan rem, beban ≥ 150 kg per roda", 4, "buah", 125000),
            ("Engsel, gagang, kunci & karet seal pintu", "Untuk 2 daun pintu + panel belakang yang dapat dilepas", 1, "set", 480000),
            ("Kaca akrilik 5 mm + bingkai aluminium", "Jendela inspeksi 340 × 230 mm pada pintu kiri", 1, "set", 320000),
            ("Kipas buang 4 inci 24 V + louvers", "Ventilasi kabinet, 8 baris louvers plastik", 1, "set", 340000),
        ]),
        ("A.2", "Sistem tenaga surya 600 Wp", [
            ("Panel surya monocrystalline 300 Wp", "Vmp ± 33 V; 2 unit diseri → ± 66 V, dudukan di atap kabinet", 2, "unit", 2150000),
            ("Solar charge controller MPPT 40 A", "24 V, pengisian baterai dengan pemantauan", 1, "unit", 1950000),
            ("Baterai LiFePO4 24 V 100 Ah", "2,4 kWh, BMS terpasang, siklus ≥ 2000", 1, "unit", 8400000),
            ("Inverter hybrid pure sine 2000 W", "24 V → 220 V, auto-switch ke PLN, charger terintegrasi", 1, "unit", 3250000),
            ("Kabel PV 4 mm², MCB DC 32 A, SPD, box", "Jalur & proteksi DC dari atap ke rak utilitas", 1, "set", 900000),
            ("Dudukan panel surya sudut 15 derajat", "Hollow + braket, 2 panel di atas top plate", 1, "set", 650000),
        ]),
        ("A.3", "Modul pencacah (shredder)", [
            ("Pisau shredder SKD-11 tebal 5 mm", "Laser cut + heat treatment; 5 pisau per poros", 10, "buah", 165000),
            ("Poros hex shredder", "Baja S45C, Ø 36 mm, panjang 520 mm", 2, "buah", 385000),
            ("Spacer & ring pengunci pisau", "Bubut presisi, pengatur jarak antar pisau", 10, "set", 45000),
            ("Saringan keluaran 5 mm", "Plat berlubang Ø 5 mm, bentuk lengkung", 1, "set", 285000),
            ("Gear motor 750 W, 60-75 RPM", "Penggerak dual shaft shredder", 1, "unit", 3350000),
            ("Pulley, belt, bearing pillow block UCP", "Transmisi & dudukan poros", 1, "set", 780000),
        ]),
        ("A.4", "Ekstruder & sistem pemanas", [
            ("Barrel stainless Ø 25 × 490 mm + screw", "SS 304, screw L/D 20, bahan siap bubut", 1, "set", 1950000),
            ("Heater band mika 300 W", "Zona 1-3 sepanjang barrel (160–230 °C)", 3, "buah", 135000),
            ("Solid state relay (SSR) 25 A + heatsink", "Pemutus daya heater per zona", 3, "buah", 115000),
            ("Termokopel tipe K + modul MAX6675", "Sensor suhu tiap zona, akurasi ± 2 C", 3, "set", 75000),
            ("Gear motor DC 370 W, 10-60 RPM", "Penggerak screw ekstruder, 24 V", 1, "unit", 1450000),
            ("Driver PWM motor DC 24 V 20 A", "Pengatur putaran motor ekstruder", 1, "unit", 385000),
            ("Die filamen 1,75 mm, lembaran 100 × 3 mm, batang Ø 20 mm", "3 die tukar cepat + rumah die", 1, "set", 950000),
            ("Bearing, kopling & feed throat", "Penghubung motor-barrel dan pemasukan bahan", 1, "set", 420000),
        ]),
        ("A.5", "Pra-pencucian & pendinginan", [
            ("Pompa DC 24 V 120 W", "Pompa air untuk pra-pencucian", 1, "unit", 480000),
            ("Spray bar 5 nozzle", "Semprotan air ke dalam bak cuci", 1, "set", 210000),
            ("Tangki air PE 60 L + filter sedimen", "Suplai air cuci & pendinginan", 1, "set", 720000),
            ("Bak pendingin air 180 × 70 mm + kipas 24 V", "Pendinginan keluaran ekstruder", 1, "set", 480000),
            ("Selang, fitting, keran & seal", "Jalur air dari tangki ke bak cuci dan bak pendingin", 1, "set", 320000),
        ]),
        ("A.6", "Kontrol, sensor & IoT", [
            ("Mikrokontroler ESP32-S3 + modul Wi-Fi", "Pusat kendali dan penghubung ke Firebase", 1, "unit", 165000),
            ("LCD TFT 4,3 inci 800 × 480 sentuh + bezel", "Antarmuka operator pada daun pintu kanan", 1, "unit", 460000),
            ("Emergency stop NC + kontaktor 25 A", "Pemutus daya utama saat kondisi darurat", 1, "set", 285000),
            ("Push button, selector & lampu indikator", "Kendali manual pada panel pintu", 1, "set", 240000),
            ("Box panel, rail DIN, duct & terminal", "Perapian instalasi listrik di rak utilitas", 1, "set", 390000),
            ("Sensor arus INA219/ACS712 + sensor tegangan PV", "Pemantauan energi surya, beban, dan PLN", 1, "set", 185000),
            ("Load cell 5 kg + HX711", "Timbangan hasil produksi di laci keluaran", 1, "set", 145000),
            ("Sensor ultrasonik JSN-SR04T", "Level hopper dan level air (2 titik)", 2, "buah", 72000),
            ("Kabel kontrol, shield, ferrule & cable tie", "Instalasi sinyal dan sensor", 1, "set", 380000),
        ]),
        ("A.7", "Penarik & penggulung keluaran", [
            ("Roller penarik + motor stepper NEMA17 + driver", "Penarik filamen/lembaran keluar dari die", 1, "set", 780000),
            ("Spool 1 kg + as dan flens", "Penggulung filamen di sisi kiri kabinet", 1, "set", 280000),
        ]),
        ("A.8", "Bahan habis pakai & pengencang", [
            ("Baut, mur, ring, rivet & sekrup", "Pengencang seluruh rangka dan modul", 1, "set", 480000),
            ("Cat dasar epoksi + bahan finishing", "Perlindungan rangka dan kabinet", 1, "set", 420000),
            ("Seal, gasket, isolasi termal & glasswool", "Isolasi panas barrel dan peredam suara kabinet", 1, "set", 380000),
            ("Cairan pembersih, sarung tangan & APD kerja", "Kebutuhan operasional perakitan", 1, "set", 350000),
        ]),
    ]),
    ("B", "Jasa, Upah & Pekerjaan Teknis", [
        ("B.1", "Fabrikasi & pengerjaan logam", [
            ("Jasa tukang las & fabrikasi rangka kabinet", "Potong, las, gerinda rangka dan badan kabinet", 10, "HOK", 275000),
            ("Jasa potong laser & bending plat", "Panel pintu, sekat, alas, dudukan modul", 1, "ls", 1450000),
            ("Jasa bubut & frais komponen presisi", "Poros, spacer, adapter motor, flange, rumah die", 1, "ls", 2600000),
            ("Jasa las tangki & bak pendingin", "Stainless 304, kedap air", 1, "ls", 850000),
            ("Jasa powder coating & finishing cat", "Kabinet, pintu, dan rangka", 1, "ls", 1150000),
        ]),
        ("B.2", "Perakitan & instalasi", [
            ("Jasa perakitan mekanik & pemasangan modul", "Perakitan shredder, ekstruder, penampung, penarik", 8, "HOK", 250000),
            ("Jasa instalasi listrik & panel kontrol", "Wiring, proteksi, grounding, penandaan kabel", 1, "ls", 1600000),
        ]),
        ("B.3", "Perangkat lunak & kalibrasi", [
            ("Pengembangan firmware ESP32 & integrasi Firebase", "Kendali suhu, motor, sensor; pengiriman data batch", 1, "ls", 2400000),
            ("Pengembangan aplikasi PWA & dashboard", "Monitoring, kontrol, riwayat batch, ekspor CSV, peran pengguna", 1, "ls", 3200000),
            ("Kalibrasi sensor & uji produksi", "Uji suhu, torsi, dan rendemen; 2 hari kerja", 2, "hari", 650000),
        ]),
        ("B.4", "Desain & dokumentasi", [
            ("Desain 3D CAD, gambar kerja DXF & dokumentasi", "Model 3D, gambar teknik, render, manual operasi", 1, "ls", 1800000),
        ]),
    ]),
    ("C", "Biaya Lain-lain", [
        ("C.1", "Penunjang kegiatan", [
            ("Transportasi & pengiriman komponen", "Pengambilan material dan komponen dari vendor", 1, "ls", 850000),
            ("Konsumsi, ATK & dokumentasi kegiatan", "Selama proses fabrikasi dan pengujian", 1, "ls", 650000),
            ("Sewa alat ukur", "Tachometer, thermogun, clamp meter, timbangan presisi", 1, "ls", 450000),
            ("Pendampingan tenaga ahli / konsultan teknis", "2 sesi konsultasi desain dan keselamatan kerja", 2, "sesi", 500000),
        ]),
    ]),
]

CADANGAN_PERSEN = 5

CATATAN_PENUH = [
    "Harga satuan adalah estimasi pasar wilayah Surakarta/Jawa Tengah per " + TGL_ID +
    ", toleransi ± 10%. Wajib dikonfirmasi lewat penawaran vendor sebelum pembelian.",
    "Varian C memakai inti sistem yang sama dengan varian A dan B (tenaga surya, shredder, ekstruder, "
    "kontrol). Selisih biaya antarvarian terutama pada rangka, kabinet, dan pintu pengaman.",
    "1 HOK (hari orang kerja) = 7 jam kerja. Upah mengikuti tarif tukang las/bubut lokal.",
    "Jasa perangkat lunak mencakup firmware, aplikasi PWA, dan pemasangan ke Firebase proyek sekolah.",
    "Cadangan teknis " + str(CADANGAN_PERSEN) + "% disediakan untuk kenaikan harga dan penggantian komponen saat uji coba.",
]

TIDAK_TERMASUK_PENUH = [
    "PPN 11% dan biaya pengiriman dari luar kota (harga di atas harga loket vendor).",
    "Honorarium tim peneliti pelajar (dikerjakan sukarela sebagai bagian penelitian).",
    "Tempat kerja, listrik pengujian, dan peralatan bengkel sekolah yang sudah tersedia.",
    "Uji sertifikasi eksternal, merek dagang, dan pendaftaran HKI.",
]

CATATAN_MINI = [
    "Harga satuan adalah estimasi pasar wilayah Surakarta/Jawa Tengah per " + TGL_ID +
    ", toleransi ± 10%. Wajib dikonfirmasi lewat penawaran vendor sebelum pembelian.",
    "Semua pekerjaan fabrikasi, perakitan, wiring, firmware, kalibrasi, uji produksi, dan pendampingan "
    "dihitung borongan Rp 10.000.000 pada kelompok B (jasa teknisi & pendampingan).",
    "Yang dipangkas dari versi penuh: kapasitas 5 kg → 2 kg per batch; 2 × 300 Wp → 1 × 200 Wp; "
    "baterai 2,4 → 1,2 kWh; heater 3 zona → 2 zona; die 3 jenis → filamen 1,75 mm saja; "
    "pra-pencucian basah dihapus (plastik dicuci manual sebelum dicacah); kabinet plat penuh → "
    "rangka dengan panel polycarbonate.",
    "Konsekuensinya: laju produksi lebih rendah dan pengoperasian menuntut tenaga manusia lebih banyak "
    "(pencucian dan penggantian spool manual). Tujuh tahap proses tetap berjalan, enam di antaranya otomatis.",
    "Cadangan teknis " + str(CADANGAN_PERSEN) + "% disediakan untuk kenaikan harga dan penggantian komponen saat uji coba.",
]

TIDAK_TERMASUK_MINI = [
    "PPN 11% dan biaya pengiriman dari luar kota (harga di atas harga loket vendor).",
    "Honorarium tim peneliti pelajar (dikerjakan sukarela sebagai bagian penelitian).",
    "Tempat kerja, listrik pengujian, dan peralatan bengkel sekolah yang sudah tersedia.",
    "Bak pencuci air (pra-pencucian) dan dua die tambahan (lembaran serta batang).",
    "Uji sertifikasi eksternal, merek dagang, dan pendaftaran HKI.",
]

# ── data versi mini ──────────────────────────────────────────────────────
# Prinsip: pertahankan seluruh tahap proses dan kendali otomatis, pangkas
# kapasitas, jumlah zona panas, dan jenis keluaran; ganti kabinet plat penuh
# dengan rangka berpanel transparan.
SEKSI_MINI = [
    ("A", "Bahan & Komponen", [
        ("A.1", "Rangka & panel pelindung", [
            ("Besi hollow galvanis 40 × 40 × 2 mm", "Panjang 6 m — pilar dan rangka atas/bawah", 6, "batang", 115000),
            ("Besi hollow galvanis 25 × 25 × 2 mm", "Panjang 6 m — rangka pintu dan sekat ringan", 3, "batang", 85000),
            ("Plat besi 1,2 mm", "1220 × 2440 mm — alas dan dudukan modul", 1, "lembar", 385000),
            ("Panel polycarbonate 3 mm bening", "1220 × 2440 mm — penutup kabinet transparan", 1, "lembar", 850000),
            ("Roda kastor PU 3 inci", "4 titik; 2 unit dengan rem", 4, "buah", 95000),
            ("Engsel, gagang, magnet & seal pintu", "Satu daun pintu depan", 1, "set", 180000),
            ("Kipas pendingin 24 V 4 inci", "Sirkulasi udara kabinet", 1, "buah", 180000),
        ]),
        ("A.2", "Sistem tenaga surya 200 Wp", [
            ("Panel surya monocrystalline 200 Wp", "Vmp ± 20 V, dudukan di atas rangka", 1, "unit", 1500000),
            ("Solar charge controller MPPT 20 A", "24 V", 1, "unit", 850000),
            ("Baterai LiFePO4 24 V 50 Ah", "1,2 kWh, BMS terpasang", 1, "unit", 4500000),
            ("Inverter pure sine 1500 W", "24 V → 220 V, auto-switch ke PLN", 1, "unit", 1900000),
            ("Kabel PV, MCB DC 20 A & box", "Jalur dan proteksi DC", 1, "set", 450000),
            ("Dudukan panel surya sudut 15 derajat", "Hollow + braket", 1, "set", 300000),
        ]),
        ("A.3", "Modul pencacah (shredder mini)", [
            ("Pisau shredder SKD-11 tebal 5 mm", "Laser cut + heat treatment, poros tunggal", 4, "buah", 165000),
            ("Poros hex tunggal", "Baja S45C, Ø 32 mm, panjang 420 mm", 1, "buah", 350000),
            ("Spacer & ring pengunci pisau", "Bubut presisi", 4, "set", 45000),
            ("Saringan keluaran 5 mm", "Plat berlubang Ø 5 mm", 1, "set", 285000),
            ("Gear motor 500 W, 60-75 RPM", "Penggerak poros pencacah", 1, "unit", 2100000),
            ("Pulley, belt & bearing pillow block", "Transmisi dan dudukan poros", 1, "set", 520000),
        ]),
        ("A.4", "Ekstruder & sistem pemanas (ringkas)", [
            ("Barrel stainless Ø 20 mm × 400 mm + screw", "SS 304, screw L/D 20, bahan siap bubut", 1, "set", 1450000),
            ("Heater band mika 250 W", "2 zona (zona 1-2), 160-230 °C", 2, "buah", 120000),
            ("Solid state relay (SSR) 25 A + heatsink", "Pemutus daya heater per zona", 2, "buah", 115000),
            ("Termokopel tipe K + modul MAX6675", "Sensor suhu tiap zona", 2, "set", 75000),
            ("Gear motor DC 250 W, 10-60 RPM", "Penggerak screw ekstruder, 24 V", 1, "unit", 1100000),
            ("Driver PWM motor DC 15 A", "Pengatur putaran ekstruder", 1, "unit", 320000),
            ("Die filamen 1,75 mm + rumah die", "Die tunggal dengan pengunci cepat", 1, "set", 480000),
            ("Bearing, kopling & feed throat", "Penghubung motor-barrel dan pemasukan bahan", 1, "set", 320000),
        ]),
        ("A.5", "Pendinginan keluaran", [
            ("Bak pendingin air + kipas 24 V", "Pendinginan filamen setelah die", 1, "set", 280000),
            ("Selang, fitting & keran", "Jalur air pendingin", 1, "set", 150000),
        ]),
        ("A.6", "Kontrol, sensor & IoT", [
            ("Mikrokontroler ESP32-S3 + modul Wi-Fi", "Pusat kendali dan penghubung ke Firebase", 1, "unit", 165000),
            ("LCD TFT 3,5 inci + bezel", "Antarmuka operator (tanpa sentuh)", 1, "unit", 240000),
            ("Emergency stop NC", "Pemutus daya saat kondisi darurat", 1, "buah", 65000),
            ("Push button & lampu indikator", "Kendali manual pada panel", 1, "set", 120000),
            ("Box panel, terminal & duct", "Perapian instalasi listrik", 1, "set", 220000),
            ("Sensor arus + sensor tegangan PV", "Pemantauan energi surya dan beban", 1, "set", 140000),
            ("Load cell 5 kg + HX711", "Timbangan hasil produksi", 1, "set", 145000),
            ("Sensor level ultrasonik", "Level bahan pada hopper", 1, "buah", 72000),
            ("Kabel kontrol & aksesori", "Instalasi sinyal dan sensor", 1, "set", 250000),
        ]),
        ("A.7", "Penarik & penggulung keluaran", [
            ("Roller penarik + motor DC gear kecil", "Penarik filamen keluar dari die", 1, "set", 420000),
            ("Spool 1 kg + as penggulung manual", "Penggulung filamen", 1, "set", 180000),
        ]),
        ("A.8", "Bahan habis pakai & pengencang", [
            ("Baut, mur, ring & rivet", "Pengencang seluruh rangka dan modul", 1, "set", 300000),
            ("Cat dasar & bahan finishing", "Perlindungan rangka", 1, "set", 260000),
            ("Seal & isolasi termal", "Isolasi panas barrel", 1, "set", 220000),
            ("APD & cairan pembersih", "Kebutuhan operasional perakitan", 1, "set", 200000),
        ]),
    ]),
    ("B", "Jasa Teknisi & Pendampingan", [
        ("B.1", "Borongan teknisi", [
            ("Jasa teknisi & pendampingan", "Fabrikasi rangka, perakitan mekanik, wiring panel, firmware ESP32, "
             "integrasi Firebase, kalibrasi sensor, uji produksi, dan 2 sesi pendampingan operasi", 1, "ls", 10000000),
        ]),
    ]),
    ("C", "Biaya Lain-lain", [
        ("C.1", "Penunjang kegiatan", [
            ("Transportasi & pengiriman komponen", "Pengambilan material dan komponen dari vendor", 1, "ls", 600000),
            ("Konsumsi, ATK & dokumentasi kegiatan", "Selama proses fabrikasi dan pengujian", 1, "ls", 400000),
            ("Sewa alat ukur", "Tachometer, thermogun, clamp meter, timbangan presisi", 1, "ls", 300000),
        ]),
    ]),
]

# ── data anggaran iuran tim (6 anggota x Rp 4.000.000) ───────────────────
# Asumsi kunci: perakitan, wiring, firmware, dan kalibrasi dikerjakan tim
# sendiri, jadi jasa hanya untuk pekerjaan yang tak bisa dikerjakan siswa
# (las dan bubut). Karena itu subtotalnya jauh di bawah versi mini.
VARIAN_IURAN = dict(
    kode="MGR-C Tim",
    nama="Boks ringkas — dibangun bertahap oleh tim",
    dimensi="900 × 650 × 1700 mm",
    footprint="0,59 m²",
    bobot="± 120 kg",
    akses="1 pintu depan + panel samping yang dapat dibuka",
    kapasitas="± 2 kg per batch, cacahan ± 5 mm, heater 160–230 °C (2 zona), die filamen tunggal; "
              "surya 200 Wp + aki 1,2 kWh (mode hibrida PLN)",
)

SEKSI_IURAN = [
    ("A", "Bahan & Komponen", [
        ("A.1", "Rangka & panel pelindung", [
            ("Besi hollow galvanis 40 × 40 × 2 mm", "Panjang 6 m — pilar dan rangka atas/bawah", 5, "batang", 115000),
            ("Besi hollow galvanis 25 × 25 × 2 mm", "Panjang 6 m — rangka pintu dan sekat ringan", 3, "batang", 85000),
            ("Plat besi 1,2 mm", "1220 × 2440 mm — alas dan dudukan modul", 1, "lembar", 385000),
            ("Panel polycarbonate 3 mm bening", "1220 × 2440 mm — penutup kabinet transparan", 1, "lembar", 850000),
            ("Roda kastor PU 3 inci", "4 titik; 2 unit dengan rem", 4, "buah", 95000),
            ("Engsel, gagang, magnet & seal pintu", "Satu daun pintu depan", 1, "set", 180000),
            ("Kipas pendingin 24 V 4 inci", "Sirkulasi udara kabinet", 1, "buah", 180000),
        ]),
        ("A.2", "Energi surya 200 Wp + aki", [
            ("Panel surya monocrystalline 200 Wp", "Vmp ± 20 V, dudukan di atas rangka", 1, "unit", 1500000),
            ("Solar charge controller MPPT 20 A", "12/24 V", 1, "unit", 850000),
            ("Aki VRLA deep cycle 12 V 100 Ah", "1,2 kWh — penekan biaya, ± 300-500 siklus", 1, "unit", 1750000),
            ("Inverter pure sine 1000 W", "12 V → 220 V", 1, "unit", 950000),
            ("Kabel PV, MCB DC & box", "Jalur dan proteksi DC", 1, "set", 350000),
            ("Dudukan panel surya sudut 15 derajat", "Hollow + braket", 1, "set", 250000),
        ]),
        ("A.3", "Modul pencacah", [
            ("Pisau shredder SKD-11 tebal 5 mm", "Laser cut + heat treatment, poros tunggal", 4, "buah", 165000),
            ("Poros hex tunggal", "Baja S45C, Ø 32 mm, panjang 420 mm", 1, "buah", 350000),
            ("Spacer & ring pengunci pisau", "Bubut presisi", 4, "set", 45000),
            ("Saringan keluaran 5 mm", "Plat berlubang Ø 5 mm", 1, "set", 285000),
            ("Motor listrik 0,5 HP + gearbox worm 1:40", "Alternatif hemat dari gear motor komersial", 1, "set", 1650000),
            ("Pulley, belt & bearing pillow block", "Transmisi dan dudukan poros", 1, "set", 520000),
        ]),
        ("A.4", "Ekstruder & sistem pemanas", [
            ("Barrel stainless Ø 20 mm × 400 mm + screw", "SS 304, screw L/D 20, bahan siap bubut", 1, "set", 1450000),
            ("Heater band mika 250 W", "2 zona (zona 1-2), 160-230 °C", 2, "buah", 120000),
            ("Solid state relay (SSR) 25 A + heatsink", "Pemutus daya heater per zona", 2, "buah", 115000),
            ("Termokopel tipe K + modul MAX6675", "Sensor suhu tiap zona", 2, "set", 75000),
            ("Gear motor DC 250 W, 10-60 RPM", "Penggerak screw ekstruder, 24 V", 1, "unit", 1100000),
            ("Driver PWM motor DC 15 A", "Pengatur putaran ekstruder", 1, "unit", 320000),
            ("Die filamen 1,75 mm + rumah die", "Die tunggal dengan pengunci cepat", 1, "set", 480000),
            ("Bearing, kopling & feed throat", "Penghubung motor-barrel dan pemasukan bahan", 1, "set", 320000),
        ]),
        ("A.5", "Pendinginan keluaran", [
            ("Bak pendingin air + kipas 24 V", "Pendinginan filamen setelah die", 1, "set", 280000),
            ("Selang, fitting & keran", "Jalur air pendingin", 1, "set", 150000),
        ]),
        ("A.6", "Kontrol, sensor & IoT", [
            ("Mikrokontroler ESP32-S3 + modul Wi-Fi", "Pusat kendali dan penghubung ke Firebase", 1, "unit", 165000),
            ("LCD TFT 3,5 inci + bezel", "Antarmuka operator (tanpa sentuh)", 1, "unit", 240000),
            ("Emergency stop NC", "Pemutus daya saat kondisi darurat", 1, "buah", 65000),
            ("Push button & lampu indikator", "Kendali manual pada panel", 1, "set", 120000),
            ("Box panel, terminal & duct", "Perapian instalasi listrik", 1, "set", 220000),
            ("Sensor arus + sensor tegangan PV", "Pemantauan energi surya dan beban", 1, "set", 140000),
            ("Load cell 5 kg + HX711", "Timbangan hasil produksi", 1, "set", 145000),
            ("Sensor level ultrasonik", "Level bahan pada hopper", 1, "buah", 72000),
            ("Kabel kontrol & aksesori", "Instalasi sinyal dan sensor", 1, "set", 250000),
        ]),
        ("A.7", "Penarik & penggulung keluaran", [
            ("Roller penarik + motor DC gear kecil", "Penarik filamen keluar dari die", 1, "set", 420000),
            ("Spool 1 kg + as penggulung manual", "Penggulung filamen", 1, "set", 180000),
        ]),
        ("A.8", "Bahan habis pakai & pengencang", [
            ("Baut, mur, ring & rivet", "Pengencang seluruh rangka dan modul", 1, "set", 300000),
            ("Cat dasar & bahan finishing", "Perlindungan rangka", 1, "set", 260000),
            ("Seal & isolasi termal", "Isolasi panas barrel", 1, "set", 120000),
            ("APD & cairan pembersih", "Keselamatan kerja tim saat perakitan", 1, "set", 100000),
        ]),
    ]),
    ("B", "Jasa Bengkel (pekerjaan yang tak bisa dikerjakan tim)", [
        ("B.1", "Jasa luar", [
            ("Jasa las rangka & kabinet", "Sambungan struktural dan pintu; tim membantu pemotongan dan finishing", 1, "ls", 1200000),
            ("Jasa bubut & frais komponen presisi", "Poros, spacer, flange, dan rumah die", 1, "ls", 1500000),
        ]),
    ]),
    ("C", "Biaya Lain-lain", [
        ("C.1", "Penunjang kegiatan", [
            ("Transportasi & pengiriman komponen", "Pengambilan material dan komponen", 1, "ls", 400000),
            ("ATK, konsumsi & dokumentasi uji", "Selama perakitan dan pengujian", 1, "ls", 300000),
        ]),
    ]),
]

# Iuran 6 anggota tim (data anggota: public/js/views/landing.js)
SUMBER_DANA = [
    dict(nama="Gisela Illyana Antonetta Putri", kelas="XI.F1", sekolah="SMA Negeri 4 Surakarta", jumlah=4000000),
    dict(nama="Rachel Putri Donna Maheswari", kelas="XI.F1", sekolah="SMA Negeri 4 Surakarta", jumlah=4000000),
    dict(nama="Danurdara Nunggal Widura", kelas="XI.F6", sekolah="SMA Negeri 4 Surakarta", jumlah=4000000),
    dict(nama="Rashya Putra Daniata Alifianantangguh", kelas="XI.F6", sekolah="SMA Negeri 4 Surakarta", jumlah=4000000),
    dict(nama="Febriano Cahya Immanuel", kelas="XI.F1", sekolah="SMA Negeri 4 Surakarta", jumlah=4000000),
    dict(nama="Maria Cinta Ekaristi W.A.", kelas="XI.2/22", sekolah="SMA Negeri 1 Surakarta", jumlah=4000000),
]

# Belum terdanai iuran — diusulkan lewat sponsor/sekolah/lomba
TAHAP2 = [
    ("Panel surya tambahan 300 Wp", "Menambah daya surya menjadi 500 Wp", 2150000),
    ("Baterai LiFePO4 24 V 100 Ah + BMS", "2,4 kWh, ± 2000 siklus — menggantikan aki VRLA", 8400000),
    ("MPPT 40 A + inverter hybrid 2000 W", "Auto-switch ke PLN dan pengisian baterai lebih cepat", 5200000),
    ("Pra-pencucian basah", "Tangki stainless, pompa DC 120 W, dan spray bar 5 nozzle", 1410000),
    ("Die lembaran 100 × 3 mm & die batang Ø 20 mm", "Dua die tambahan + rumah die tukar cepat", 700000),
    ("Upgrade motor pencacah", "Ganti ke gear motor 500 W pabrikan", 450000),
]

CATATAN_IURAN = [
    "Harga satuan adalah estimasi pasar wilayah Surakarta/Jawa Tengah per " + TGL_ID +
    ", toleransi ± 10%. Wajib dikonfirmasi lewat penawaran vendor sebelum pembelian.",
    "Dana bersumber dari iuran 6 anggota tim × Rp 4.000.000 = Rp 24.000.000. Dokumen ini tidak "
    "menghitung dana sponsor, sekolah, atau lomba.",
    "Perakitan, wiring, firmware, dan kalibrasi dikerjakan sendiri oleh tim, sehingga jasa hanya dibayar "
    "untuk las dan bubut (kelompok B). Ini yang membedakannya dari RAB versi penuh/mini yang "
    "memborongkan seluruh pekerjaan (Rp 10.000.000 jasa teknisi).",
    "Penekan biaya: baterai memakai aki VRLA 12 V 100 Ah (± 300-500 siklus) dan pencacah memakai motor "
    "0,5 HP + gearbox worm. Keduanya dapat ditingkatkan pada Tahap 2.",
    "Surya 200 Wp + aki 1,2 kWh cukup untuk kontrol, pemantauan, dan demonstrasi batch pendek; produksi "
    "panjang berjalan dengan bantuan PLN (mode hibrida).",
    "Selama Tahap 2 belum terdanai, spesifikasi mesin ini berada di bawah angka yang ditampilkan aplikasi "
    "(600 Wp, baterai 2,4 kWh). Angka aplikasi diperlakukan sebagai target rancangan, bukan kondisi terpasang.",
    "Sisa dana Rp 983.000 ditahan sebagai cadangan teknis untuk komponen pengganti saat uji coba.",
]

TIDAK_TERMASUK_IURAN = [
    "Seluruh butir Tahap 2 (panel surya tambahan, baterai LiFePO4, MPPT 40 A, inverter hybrid, "
    "pra-pencucian basah, dua die tambahan).",
    "PPN 11% dan biaya pengiriman dari luar kota.",
    "Honorarium tim peneliti — pekerjaan dilakukan sendiri oleh anggota tim.",
    "Tempat kerja, listrik pengujian, dan peralatan bengkel sekolah yang sudah tersedia.",
]

# ── versi dokumen ────────────────────────────────────────────────────────
VERSI = {
    "penuh": dict(
        berkas="RAB_MEGURU_Varian_C",
        judul="Rencana Anggaran Biaya — Mesin Varian C",
        judul_kap="RENCANA ANGGARAN BIAYA (RAB) — MESIN VARIAN C (BOKS)",
        nomor=f"RAB/MGR-C/{TANGGAL.year}",
        varian=VARIAN_PENUH,
        seksi=SEKSI_PENUH,
        cadangan=CADANGAN_PERSEN,
        catatan=CATATAN_PENUH,
        tidak_termasuk=TIDAK_TERMASUK_PENUH,
    ),
    "mini": dict(
        berkas="RAB_MEGURU_Varian_C_Mini",
        judul="Rencana Anggaran Biaya — Mesin Varian C (Mini)",
        judul_kap="RENCANA ANGGARAN BIAYA (RAB) — MESIN VARIAN C, VERSI MINI",
        nomor=f"RAB/MGR-C-MINI/{TANGGAL.year}",
        varian=VARIAN_MINI,
        seksi=SEKSI_MINI,
        cadangan=CADANGAN_PERSEN,
        catatan=CATATAN_MINI,
        tidak_termasuk=TIDAK_TERMASUK_MINI,
    ),
    "iuran": dict(
        berkas="Anggaran_MEGURU_Iuran_Tim",
        judul="Anggaran Mesin MEGURU — Pendanaan Iuran Tim",
        judul_kap="ANGGARAN BIAYA MESIN MEGURU — PENDANAAN IURAN TIM",
        nomor=f"RAB/MGR-TIM/{TANGGAL.year}",
        varian=VARIAN_IURAN,
        seksi=SEKSI_IURAN,
        cadangan=None,
        dana=24000000,
        sumber=SUMBER_DANA,
        tahap2=TAHAP2,
        label_cadangan="Sisa dana — cadangan teknis",
        label_total="TOTAL DANA IURAN",
        catatan=CATATAN_IURAN,
        tidak_termasuk=TIDAK_TERMASUK_IURAN,
    ),
}


# ── utilitas ─────────────────────────────────────────────────────────────
def rupiah(n, prefix=True):
    s = f"{int(round(n)):,}".replace(",", ".")
    return ("Rp " + s) if prefix else s


def terbilang(n):
    sat = ["", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan",
           "sepuluh", "sebelas"]

    def t(x):
        if x < 12:
            return sat[x]
        if x < 20:
            return t(x - 10) + " belas"
        if x < 100:
            return t(x // 10) + " puluh" + (" " + t(x % 10) if x % 10 else "")
        if x < 200:
            return "seratus" + (" " + t(x % 100) if x % 100 else "")
        if x < 1000:
            return t(x // 100) + " ratus" + (" " + t(x % 100) if x % 100 else "")
        if x < 2000:
            return "seribu" + (" " + t(x % 1000) if x % 1000 else "")
        if x < 10 ** 6:
            return t(x // 1000) + " ribu" + (" " + t(x % 1000) if x % 1000 else "")
        if x < 10 ** 9:
            return t(x // 10 ** 6) + " juta" + (" " + t(x % 10 ** 6) if x % 10 ** 6 else "")
        return t(x // 10 ** 9) + " miliar" + (" " + t(x % 10 ** 9) if x % 10 ** 9 else "")

    return t(int(n)).strip()


def hitung(cfg):
    """Kembalikan struktur terhitung: kelompok, subtotal, rekap, total."""
    hasil, rekap = [], []
    for kode, judul, subs in cfg["seksi"]:
        sub_out, sub_total = [], 0
        for sub_kode, sub_judul, items in subs:
            rows, subtotal = [], 0
            for nama, spec, vol, sat, harga in items:
                jml = int(round(vol * harga))
                subtotal += jml
                rows.append(dict(nama=nama, spec=spec, vol=vol, sat=sat, harga=harga, jumlah=jml))
            sub_total += subtotal
            sub_out.append(dict(kode=sub_kode, judul=sub_judul, rows=rows, subtotal=subtotal))
        hasil.append(dict(kode=kode, judul=judul, subs=sub_out, subtotal=sub_total))
        rekap.append(dict(kode=kode, judul=judul, subtotal=sub_total))

    subtotal = sum(r["subtotal"] for r in rekap)
    if cfg.get("dana"):                       # anggaran berbasis sumber dana (iuran tim)
        total = cfg["dana"]
        cadangan = total - subtotal           # sisa dana yang ditahan
        pembulatan = 0
    else:
        cadangan = int(round(subtotal * cfg["cadangan"] / 100))
        total_mentah = subtotal + cadangan
        total = int(math.ceil(total_mentah / 100000.0) * 100000)   # bulat ke atas Rp 100.000
        pembulatan = total - total_mentah
    for r in rekap:
        r["persen"] = r["subtotal"] / subtotal * 100
    return dict(hasil=hasil, rekap=rekap, subtotal=subtotal, cadangan=cadangan,
                pembulatan=pembulatan, total=total, terbilang=terbilang(total),
                mundur=subtotal > (cfg.get("dana") or 0))          # rencana melampaui dana


def emblem_file(px=220):
    """Emblem Blender dikecilkan untuk kop dokumen (docx butuh PNG berkas nyata)."""
    src = ROOT / "cad" / "blender" / "aura" / "out" / "emblem" / "emblem.png"
    if not src.exists():
        return None
    dst = OUT / "_emblem.png"
    im = Image.open(src).convert("RGBA")
    bb = im.split()[3].point(lambda v: 255 if v > 6 else 0).getbbox()
    if bb:
        im = im.crop(bb)
    im.thumbnail((px, px), Image.LANCZOS)
    im.save(dst)
    return dst


# ── HTML + PDF ───────────────────────────────────────────────────────────
CSS = """
:root{--aqua:#13a9b7;--aqua-l:#57cfd9;--ink:#0c2226;--muted:#5b7679;--line:#d8e8ea;--bg:#f4fafb}
*{box-sizing:border-box}
body{margin:0;font:11.5px/1.5 "Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:#fff}
.sheet{max-width:186mm;margin:0 auto;padding:0 0 10mm}
h1,h2,h3{margin:0;font-weight:700;letter-spacing:-.01em}
.kop{display:flex;gap:14px;align-items:center;border-bottom:2.5px solid var(--aqua);padding-bottom:12px;margin-bottom:14px}
.kop img{width:74px;height:74px;object-fit:contain}
.kop .t{flex:1}
.kop .t b{display:block;font-size:20px;letter-spacing:.10em}
.kop .t span{color:var(--muted);font-size:11px}
.kop .t h1{font-size:16px;margin-top:6px;color:var(--aqua)}
.kop .meta{text-align:right;font-size:10.5px;color:var(--muted)}
.kop .meta b{color:var(--ink);display:block;font-size:12px}
.meta-grid{display:grid;grid-template-columns:1fr 1fr;gap:0 18px;margin:0 0 14px;
  border:1px solid var(--line);border-radius:10px;padding:10px 14px;background:var(--bg)}
.meta-grid div{display:flex;justify-content:space-between;gap:10px;padding:2.5px 0;border-bottom:1px dotted var(--line)}
.meta-grid div:nth-last-child(-n+2){border-bottom:0}
.meta-grid dt{color:var(--muted)}
.meta-grid dd{margin:0;font-weight:600;text-align:right}
h2.sec{margin:16px 0 7px;font-size:13px;background:linear-gradient(90deg,var(--aqua),#0e7f8a);color:#fff;
  padding:6px 10px;border-radius:7px;display:flex;justify-content:space-between}
h3.sub{margin:12px 0 4px;font-size:11.5px;color:#0e7f8a;text-transform:uppercase;letter-spacing:.06em}
table{width:100%;border-collapse:collapse;margin-bottom:4px}
th,td{border:1px solid var(--line);padding:4.5px 6px;vertical-align:top;text-align:left}
thead th{background:var(--bg);font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:#0e7f8a}
td.n,th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
td.c,th.c{text-align:center}
tr.sub td{background:#eef8f9;font-weight:700}
td .sp{display:block;color:var(--muted);font-size:10px;margin-top:1px}
tr.tot td{background:#0c2226;color:#fff;font-weight:700;font-size:12.5px}
.rekap td .bar{height:7px;border-radius:4px;background:linear-gradient(90deg,var(--aqua-l),var(--aqua));display:block;min-width:3px}
.rekap td.pct{width:34%;padding-top:8px}
.notes{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}
.notes section{border:1px solid var(--line);border-radius:10px;padding:10px 13px;background:var(--bg)}
.notes h4{margin:0 0 6px;font-size:11px;color:#0e7f8a;text-transform:uppercase;letter-spacing:.06em}
.notes ol,.notes ul{margin:0;padding-left:16px}
.notes li{margin-bottom:4px}
.tanda{display:flex;justify-content:space-between;margin-top:22px;text-align:center;font-size:11px}
.tanda div{width:44%}
.tanda .sp{height:52px}
.foot{margin-top:14px;border-top:1px solid var(--line);padding-top:7px;color:var(--muted);font-size:10px;text-align:center}
.page{break-inside:avoid}
@page{size:A4;margin:14mm 12mm}
"""


def build_html(d, cfg, emblem_b64):
    VARIAN = cfg["varian"]
    CATATAN, TIDAK_TERMASUK = cfg["catatan"], cfg["tidak_termasuk"]
    cadangan_label = cfg.get("label_cadangan") or f"Cadangan teknis {cfg['cadangan']}%"
    total_label = cfg.get("label_total", "JUMLAH TOTAL")
    e = lambda s: H.escape(str(s))
    out = [f"<!doctype html><html lang=id><head><meta charset=utf-8>"
           f"<title>RAB MEGURU {VARIAN['kode']}</title><style>{CSS}</style></head><body><div class=sheet>"]
    img = f'<img src="data:image/png;base64,{emblem_b64}" alt="">' if emblem_b64 else ""
    out.append(f"""<div class="kop">{img}
      <div class="t"><b>MEGURU</b><span>Smart Solar-Powered Multi-Stage Plastic Recycling Machine</span>
      <h1>{e(cfg['judul'])}</h1></div>
      <div class="meta"><b>{e(cfg['nomor'])}</b>Revisi 0<br>{TGL_ID}</div></div>""")

    out.append(f"""<dl class="meta-grid">
      <div><dt>Varian</dt><dd>{e(VARIAN['kode'])} — {e(VARIAN['nama'])}</dd></div>
      <div><dt>Dimensi kabinet</dt><dd>{e(VARIAN['dimensi'])}</dd></div>
      <div><dt>Kapasitas</dt><dd>{e(VARIAN['kapasitas'])}</dd></div>
      <div><dt>Footprint / bobot</dt><dd>{e(VARIAN['footprint'])} · {e(VARIAN['bobot'])}</dd></div>
      <div><dt>Akses servis</dt><dd>{e(VARIAN['akses'])}</dd></div>
      <div><dt>Mata uang</dt><dd>Rupiah (IDR), belum termasuk PPN</dd></div>
    </dl>""")

    # sumber dana (khusus anggaran iuran)
    if cfg.get("sumber"):
        n = len(cfg["sumber"])
        out.append(f'<h2 class="sec" style="margin-top:0"><span>Sumber dana — iuran anggota tim</span>'
                   f'<span>{rupiah(cfg["dana"])}</span></h2>')
        out.append('<table><thead><tr><th class="c" style="width:6%">No</th><th>Nama anggota</th>'
                   '<th class="c" style="width:12%">Kelas</th><th style="width:30%">Asal sekolah</th>'
                   '<th class="n" style="width:17%">Iuran</th></tr></thead><tbody>')
        for i, s in enumerate(cfg["sumber"], 1):
            out.append(f'<tr><td class="c">{i}</td><td>{e(s["nama"])}</td>'
                       f'<td class="c">{e(s["kelas"])}</td><td>{e(s["sekolah"])}</td>'
                       f'<td class="n">{rupiah(s["jumlah"])}</td></tr>')
        out.append(f'<tr class="sub"><td colspan="4">Jumlah dana terkumpul — '
                   f'{n} anggota × {rupiah(cfg["dana"] // n)}</td>'
                   f'<td class="n">{rupiah(cfg["dana"])}</td></tr></tbody></table>')

    # rekapitulasi
    out.append('<h2 class="sec"><span>Rencana penggunaan dana</span><span>'
               + rupiah(d["subtotal"]) + '</span></h2>')
    out.append('<table class="rekap"><thead><tr><th class="c">Kode</th><th>Kelompok pekerjaan</th>'
               '<th class="n">Jumlah</th><th class="c">Porsi</th></tr></thead><tbody>')
    for r in d["rekap"]:
        out.append(f'<tr><td class="c">{e(r["kode"])}</td><td>{e(r["judul"])}</td>'
                   f'<td class="n">{rupiah(r["subtotal"])}</td>'
                   f'<td class="pct"><span class="bar" style="width:{r["persen"]:.1f}%"></span>'
                   f'<span style="font-size:10px;color:var(--muted)">{r["persen"]:.1f}%</span></td></tr>')
    out.append(f'<tr class="sub"><td class="c"></td><td>Subtotal (A + B + C)</td>'
               f'<td class="n">{rupiah(d["subtotal"])}</td><td class="c">100%</td></tr>')
    out.append(f'<tr><td class="c"></td><td>{e(cadangan_label)}</td>'
               f'<td class="n">{rupiah(d["cadangan"])}</td><td></td></tr>')
    if d["pembulatan"]:
        out.append(f'<tr><td class="c"></td><td>Pembulatan</td>'
                   f'<td class="n">{rupiah(d["pembulatan"])}</td><td></td></tr>')
    out.append(f'<tr class="tot"><td class="c"></td><td>{e(total_label)}</td>'
               f'<td class="n">{rupiah(d["total"])}</td><td></td></tr>')
    out.append('</tbody></table>')
    out.append(f'<p style="margin:6px 0 0;font-size:11px"><b>Terbilang:</b> '
               f'{e(d["terbilang"])} rupiah.</p>')

    # rincian
    for g in d["hasil"]:
        out.append('<div class="page">')
        out.append(f'<h2 class="sec"><span>{e(g["kode"])}. {e(g["judul"])}</span>'
                   f'<span>{rupiah(g["subtotal"])}</span></h2>')
        for s in g["subs"]:
            out.append(f'<h3 class="sub">{e(s["kode"])} {e(s["judul"])}</h3>')
            out.append('<table><thead><tr><th style="width:5%">No</th><th style="width:38%">Uraian</th>'
                       '<th class="c" style="width:6%">Vol</th><th class="c" style="width:6%">Sat</th>'
                       '<th class="n" style="width:22%">Harga satuan</th>'
                       '<th class="n" style="width:23%">Jumlah</th></tr></thead><tbody>')
            for i, r in enumerate(s["rows"], 1):
                vol = f'{r["vol"]:g}'.replace(".", ",")
                out.append(f'<tr><td class="c">{i}</td>'
                           f'<td>{e(r["nama"])}<span class="sp">{e(r["spec"])}</span></td>'
                           f'<td class="c">{vol}</td><td class="c">{e(r["sat"])}</td>'
                           f'<td class="n">{rupiah(r["harga"])}</td>'
                           f'<td class="n">{rupiah(r["jumlah"])}</td></tr>')
            out.append(f'<tr class="sub"><td colspan="5">Subtotal {e(s["kode"])} {e(s["judul"])}</td>'
                       f'<td class="n">{rupiah(s["subtotal"])}</td></tr></tbody></table>')
        out.append(f'<table><tr class="sub"><td>Jumlah kelompok {e(g["kode"])} — {e(g["judul"])}</td>'
                   f'<td class="n" style="width:23%">{rupiah(g["subtotal"])}</td></tr></table>')
        out.append('</div>')

    if cfg.get("tahap2"):
        t2 = cfg["tahap2"]
        out.append('<div class="page"><h2 class="sec">'
                   '<span>Tahap 2 — usulan lanjutan di luar dana iuran</span>'
                   f'<span>{rupiah(sum(t[2] for t in t2))}</span></h2>'
                   '<p style="margin:2px 0 9px;color:var(--muted);font-size:11px">Butir di bawah ini belum '
                   'terdanai oleh iuran. Diusulkan lewat sponsor, sekolah, atau dana lomba agar mesin '
                   'mencapai spesifikasi rancangan penuh (600 Wp, baterai 2,4 kWh, tiga jenis keluaran).</p>'
                   '<table><thead><tr><th class="c" style="width:6%">No</th><th>Uraian</th>'
                   '<th class="n" style="width:20%">Estimasi</th></tr></thead><tbody>')
        for i, (nama, spec, jml) in enumerate(t2, 1):
            out.append(f'<tr><td class="c">{i}</td><td>{e(nama)}<span class="sp">{e(spec)}</span></td>'
                       f'<td class="n">{rupiah(jml)}</td></tr>')
        out.append(f'<tr class="sub"><td colspan="2">Jumlah kebutuhan Tahap 2</td>'
                   f'<td class="n">{rupiah(sum(t[2] for t in t2))}</td></tr></tbody></table></div>')

    out.append('<div class="page"><h2 class="sec"><span>Catatan, asumsi & pengecualian</span></h2>'
               '<div class="notes"><section><h4>Asumsi & catatan harga</h4><ol>'
               + "".join(f'<li>{e(c)}</li>' for c in CATATAN)
               + '</ol></section><section><h4>Belum termasuk</h4><ul>'
               + "".join(f'<li>{e(c)}</li>' for c in TIDAK_TERMASUK)
               + '</ul></section></div>')

    out.append(f"""<div class="tanda"><div>Surakarta, {TGL_ID}<br>Ketua Tim Peneliti<div class="sp"></div>
      <b>………………………………</b></div>
      <div>Mengetahui,<br>Kepala Sekolah<div class="sp"></div><b>………………………………</b></div></div>
      <p class="foot">MEGURU · RAB {e(VARIAN['kode'])} · disusun dari BOM aplikasi dan model 3D mesin ·
      dibangun ulang dengan <code>python tools/make_rab.py</code></p></div></div></body></html>""")
    return "".join(out)


# ── DOCX ─────────────────────────────────────────────────────────────────
def build_docx(d, cfg, emblem):
    VARIAN = cfg["varian"]
    CATATAN, TIDAK_TERMASUK = cfg["catatan"], cfg["tidak_termasuk"]
    cadangan_label = cfg.get("label_cadangan") or f"Cadangan teknis {cfg['cadangan']}%"
    total_label = cfg.get("label_total", "JUMLAH TOTAL")
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm, Pt, RGBColor

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(9.5)
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Cm(1.6)
        s.left_margin = s.right_margin = Cm(1.6)

    if emblem and emblem.exists():
        doc.add_picture(str(emblem), width=Cm(2.1))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    def para(text, size=9.5, bold=False, align=None, color=None, space=2, italic=False):
        p = doc.add_paragraph()
        r = p.add_run(text)
        r.bold, r.italic, r.font.size = bold, italic, Pt(size)
        if color:
            r.font.color.rgb = RGBColor(*color)
        p.paragraph_format.space_after = Pt(space)
        p.paragraph_format.space_before = Pt(0)
        if align:
            p.alignment = align
        return p

    aqua = (19, 169, 183)
    para("MEGURU — Smart Solar-Powered Multi-Stage Plastic Recycling Machine", 9, True, WD_ALIGN_PARAGRAPH.CENTER, aqua)
    para(cfg["judul_kap"], 13, True, WD_ALIGN_PARAGRAPH.CENTER)
    para(f"Nomor: {cfg['nomor']} · Revisi 0 · {TGL_ID}", 9, False, WD_ALIGN_PARAGRAPH.CENTER, (91, 118, 121))
    doc.add_paragraph()

    info = [("Varian", f"{VARIAN['kode']} — {VARIAN['nama']}"),
            ("Dimensi kabinet", VARIAN["dimensi"]),
            ("Kapasitas", VARIAN["kapasitas"]),
            ("Footprint / bobot", f"{VARIAN['footprint']} · {VARIAN['bobot']}"),
            ("Akses servis", VARIAN["akses"]),
            ("Mata uang", "Rupiah (IDR), belum termasuk PPN")]
    t = doc.add_table(rows=0, cols=2)
    t.style = "Table Grid"
    for k, v in info:
        c = t.add_row().cells
        c[0].text, c[1].text = k, v
        c[0].paragraphs[0].runs[0].bold = True
        c[0].width, c[1].width = Cm(4.6), Cm(13.0)
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(1)
                for r in p.runs:
                    r.font.size = Pt(9)
    doc.add_paragraph()

    widths = [Cm(1.0), Cm(6.1), Cm(1.2), Cm(1.3), Cm(3.4), Cm(3.6)]

    def fixed_layout(tb):
        """Word hanya menuruti lebar kolom bila tata letaknya dipatok."""
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        el = OxmlElement("w:tblLayout")
        el.set(qn("w:type"), "fixed")
        tb._tbl.tblPr.append(el)

    def head(cols):
        tb = doc.add_table(rows=1, cols=len(cols))
        tb.style = "Table Grid"
        tb.autofit = False
        fixed_layout(tb)
        for i, (txt, w) in enumerate(zip(cols, widths)):
            cell = tb.rows[0].cells[i]
            cell.text = txt
            cell.width = w
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.runs[0]
            r.bold = True
            r.font.size = Pt(8)
            r.font.color.rgb = RGBColor(*aqua)
            if i in (2, 3, 4, 5):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i < 4 else WD_ALIGN_PARAGRAPH.RIGHT
        return tb

    def row(tb, vals, bold=False, shade=None):
        cells = tb.add_row().cells
        for i, (v, w) in enumerate(zip(vals, widths)):
            cells[i].width = w
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(v))
            r.bold = bold
            r.font.size = Pt(8.5)
            if i in (2, 3):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif i >= 4:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if shade:
                from docx.oxml.ns import qn
                from docx.oxml import OxmlElement
                sh = OxmlElement("w:shd")
                sh.set(qn("w:val"), "clear")
                sh.set(qn("w:fill"), shade)
                cells[i]._tc.get_or_add_tcPr().append(sh)
        return cells

    def simple(cols, rows, lebar, rata_kanan=()):
        tb = doc.add_table(rows=1, cols=len(cols))
        tb.style = "Table Grid"
        tb.autofit = False
        fixed_layout(tb)
        for i, (txt, w) in enumerate(zip(cols, lebar)):
            cell = tb.rows[0].cells[i]
            cell.text, cell.width = txt, Cm(w)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.runs[0].bold = True
            p.runs[0].font.size = Pt(8)
            p.runs[0].font.color.rgb = RGBColor(*aqua)
            if i in rata_kanan:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        for vals, bold, shade in rows:
            cells = tb.add_row().cells
            for i, (v, w) in enumerate(zip(vals, lebar)):
                cells[i].width = Cm(w)
                p = cells[i].paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(str(v))
                r.bold, r.font.size = bold, Pt(8.5)
                if i in rata_kanan:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                if shade:
                    from docx.oxml import OxmlElement
                    from docx.oxml.ns import qn
                    sh = OxmlElement("w:shd")
                    sh.set(qn("w:val"), "clear")
                    sh.set(qn("w:fill"), shade)
                    cells[i]._tc.get_or_add_tcPr().append(sh)
        return tb

    if cfg.get("sumber"):
        n = len(cfg["sumber"])
        para(f"SUMBER DANA — IURAN ANGGOTA TIM ({rupiah(cfg['dana'])})", 11, True, color=aqua)
        rows = [( [i, s["nama"], s["kelas"], s["sekolah"], rupiah(s["jumlah"], False)], False, None)
                for i, s in enumerate(cfg["sumber"], 1)]
        rows.append((["", f"Jumlah dana terkumpul — {n} anggota × {rupiah(cfg['dana'] // n)}",
                      "", "", rupiah(cfg["dana"], False)], True, "EEF8F9"))
        simple(["No", "Nama anggota", "Kelas", "Asal sekolah", "Iuran"],
               rows, [1.0, 5.6, 1.7, 5.4, 3.3], rata_kanan=(4,))
        doc.add_paragraph()

    para("REKAPITULASI PENGELUARAN", 11, True, color=aqua)
    tb = head(["Kode", "Kelompok pekerjaan", "", "", "Jumlah", "Porsi"])
    for r in d["rekap"]:
        row(tb, [r["kode"], r["judul"], "", "", rupiah(r["subtotal"], False), f'{r["persen"]:.1f}%'])
    row(tb, ["", "Subtotal (A + B + C)", "", "", rupiah(d["subtotal"], False), "100%"], bold=True, shade="EEF8F9")
    row(tb, ["", cadangan_label, "", "", rupiah(d["cadangan"], False), ""], shade="EEF8F9")
    if d["pembulatan"]:
        row(tb, ["", "Pembulatan", "", "", rupiah(d["pembulatan"], False), ""], shade="EEF8F9")
    row(tb, ["", total_label, "", "", rupiah(d["total"], False), ""], bold=True, shade="0C2226")
    para(f"Terbilang: {d['terbilang']} rupiah.", 9, italic=True)

    for g in d["hasil"]:
        para(f"{g['kode']}. {g['judul']} — {rupiah(g['subtotal'])}", 11, True, color=aqua)
        for s in g["subs"]:
            para(f"{s['kode']}  {s['judul']}", 9, True, color=(14, 127, 138))
            tb = head(["No", "Uraian & spesifikasi", "Vol", "Sat", "Harga satuan", "Jumlah"])
            for i, r in enumerate(s["rows"], 1):
                vol = f'{r["vol"]:g}'.replace(".", ",")
                cells = row(tb, [i, f'{r["nama"]}\n{r["spec"]}', vol, r["sat"],
                                 rupiah(r["harga"], False), rupiah(r["jumlah"], False)])
                p = cells[1].paragraphs[0]
                p.runs[0].font.size = Pt(8.5)
            row(tb, ["", f"Subtotal {s['kode']} {s['judul']}", "", "", "", rupiah(s["subtotal"], False)],
                bold=True, shade="EEF8F9")
        doc.add_paragraph()

    if cfg.get("tahap2"):
        t2 = cfg["tahap2"]
        total2 = sum(t[2] for t in t2)
        para(f"TAHAP 2 — USULAN LANJUTAN DI LUAR DANA IURAN ({rupiah(total2)})", 11, True, color=aqua)
        para("Belum terdanai. Diusulkan lewat sponsor, sekolah, atau dana lomba agar mesin mencapai "
             "spesifikasi rancangan penuh.", 9, italic=True)
        rows = [([i, f"{nama} — {spec}", rupiah(jml, False)], False, None)
                for i, (nama, spec, jml) in enumerate(t2, 1)]
        rows.append((["", "Jumlah kebutuhan Tahap 2", rupiah(total2, False)], True, "EEF8F9"))
        simple(["No", "Uraian", "Estimasi"], rows, [1.0, 12.6, 3.4], rata_kanan=(2,))
        doc.add_paragraph()

    para("CATATAN & ASUMSI", 11, True, color=aqua)
    for i, c in enumerate(CATATAN, 1):
        para(f"{i}. {c}", 9)
    para("BELUM TERMASUK", 11, True, color=aqua)
    for c in TIDAK_TERMASUK:
        para("•  " + c, 9)

    doc.add_paragraph()
    t = doc.add_table(rows=1, cols=2)
    t.autofit = True
    c = t.rows[0].cells
    c[0].text = f"Surakarta, {TGL_ID}\nKetua Tim Peneliti\n\n\n\n………………………………"
    c[1].text = "Mengetahui,\nKepala Sekolah\n\n\n\n………………………………"
    for cell in c:
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.font.size = Pt(9)

    dst = OUT / f"{cfg['berkas']}.docx"
    doc.save(dst)
    return dst


# ── XLSX ─────────────────────────────────────────────────────────────────
def build_xlsx(d, cfg):
    VARIAN = cfg["varian"]
    CATATAN, TIDAK_TERMASUK = cfg["catatan"], cfg["tidak_termasuk"]
    CADANGAN_PERSEN = cfg["cadangan"]
    cadangan_label = cfg.get("label_cadangan") or f"Cadangan teknis {CADANGAN_PERSEN}%"
    total_label = cfg.get("label_total", "JUMLAH TOTAL")
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, Reference
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    aqua, ink = "13A9B7", "0C2226"
    thin = Side(style="thin", color="D8E8EA")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    money = '#,##0'
    wb = Workbook()
    ws = wb.active
    ws.title = "RAB"

    ws.merge_cells("A1:G1")
    ws["A1"] = f"RAB MEGURU — {VARIAN['kode']} — {VARIAN['nama']}"
    ws["A1"].font = Font(size=14, bold=True, color=aqua)
    ws.merge_cells("A2:G2")
    ws["A2"] = (f"{VARIAN['dimensi']} · {VARIAN['kapasitas']} · {VARIAN['footprint']} · {VARIAN['bobot']}"
                f" · harga estimasi {TGL_ID}, toleransi ± 10%")
    ws["A2"].font = Font(size=9, italic=True, color="5B7679")

    for col, w in zip("ABCDEFG", (6, 44, 48, 7, 7, 16, 17)):
        ws.column_dimensions[col].width = w

    heads = ["No", "Uraian pekerjaan", "Spesifikasi", "Vol", "Sat", "Harga satuan", "Jumlah"]
    r = 4
    for i, h in enumerate(heads, 1):
        c = ws.cell(r, i, h)
        c.font = Font(bold=True, size=9, color=aqua)
        c.fill = PatternFill("solid", fgColor="F4FAFB")
        c.border = box
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = "A5"

    sub_cells, rekap_rows = [], []
    for g in d["hasil"]:
        r += 1
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
        c = ws.cell(r, 1, f"{g['kode']}. {g['judul']}")
        c.font = Font(bold=True, size=11, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=ink)
        first = r
        for s in g["subs"]:
            r += 1
            ws.cell(r, 2, f"{s['kode']}  {s['judul']}").font = Font(bold=True, size=9, color="0E7F8A")
            for cell in ws[r]:
                cell.fill = PatternFill("solid", fgColor="EEF8F9")
                cell.border = box
            start = r + 1
            for i, it in enumerate(s["rows"], 1):
                r += 1
                ws.cell(r, 1, i).alignment = Alignment(horizontal="center")
                ws.cell(r, 2, it["nama"])
                ws.cell(r, 3, it["spec"]).font = Font(size=8.5, color="5B7679")
                ws.cell(r, 4, it["vol"])
                ws.cell(r, 5, it["sat"]).alignment = Alignment(horizontal="center")
                ws.cell(r, 6, it["harga"]).number_format = money
                ws.cell(r, 7, f"=D{r}*F{r}").number_format = money
                for col in range(1, 8):
                    ws.cell(r, col).border = box
            end = r
            r += 1
            ws.cell(r, 2, f"Subtotal {s['kode']}").font = Font(bold=True)
            ws.cell(r, 7, f"=SUM(G{start}:G{end})").font = Font(bold=True)
            ws.cell(r, 6).number_format = ws.cell(r, 7).number_format = money
            for col in range(1, 8):
                ws.cell(r, col).fill = PatternFill("solid", fgColor="EEF8F9")
                ws.cell(r, col).border = box
        r += 1
        ws.cell(r, 2, f"JUMLAH KELOMPOK {g['kode']}").font = Font(bold=True, color="FFFFFF")
        ws.cell(r, 7, f"=SUMIF(B{first}:B{r-1},\"Subtotal*\",G{first}:G{r-1})")
        ws.cell(r, 7).font = Font(bold=True, color="FFFFFF")
        ws.cell(r, 7).number_format = money
        for col in range(1, 8):
            ws.cell(r, col).fill = PatternFill("solid", fgColor="0E7F8A")
            ws.cell(r, col).border = box
        sub_cells.append(r)

    # sumber dana (khusus anggaran iuran)
    if cfg.get("sumber"):
        n = len(cfg["sumber"])
        r += 2
        ws.cell(r, 2, f"SUMBER DANA — IURAN ANGGOTA TIM ({rupiah(cfg['dana'])})").font = \
            Font(bold=True, size=12, color=aqua)
        for i, s in enumerate(cfg["sumber"], 1):
            rr = r + i
            ws.cell(rr, 1, i).alignment = Alignment(horizontal="center")
            ws.cell(rr, 2, s["nama"])
            ws.cell(rr, 3, f"Kelas {s['kelas']} — {s['sekolah']}")
            ws.cell(rr, 7, s["jumlah"]).number_format = money
            for col in range(1, 8):
                ws.cell(rr, col).border = box
        rr = r + n + 1
        ws.cell(rr, 2, f"Jumlah dana terkumpul — {n} anggota × {rupiah(cfg['dana'] // n)}").font = Font(bold=True)
        ws.cell(rr, 7, f"=SUM(G{r+1}:G{r+n})").font = Font(bold=True)
        ws.cell(rr, 7).number_format = money
        for col in range(1, 8):
            ws.cell(rr, col).fill = PatternFill("solid", fgColor="EEF8F9")
            ws.cell(rr, col).border = box
        dana_cell = f"G{rr}"
        r = rr

    # rekap
    r += 2
    ws.cell(r, 2, "REKAPITULASI PENGELUARAN").font = Font(bold=True, size=12, color=aqua)
    rekap_start = r + 1
    for i, g in enumerate(d["hasil"]):
        rr = rekap_start + i
        ws.cell(rr, 2, f"{g['kode']}. {g['judul']}").font = Font(bold=True, size=9.5)
        ws.cell(rr, 7, f"=G{sub_cells[i]}").number_format = money
        ws.cell(rr, 6, f"=G{rr}/$G${rekap_start + len(d['hasil'])}").number_format = "0.0%"
        for col in range(1, 8):
            ws.cell(rr, col).border = box
    rs = rekap_start + len(d["hasil"])
    iuran = bool(cfg.get("dana"))
    ws.cell(rs, 2, "Subtotal (A + B + C)").font = Font(bold=True)
    ws.cell(rs, 7, f"=SUM(G{rekap_start}:G{rs-1})").number_format = money
    ws.cell(rs + 1, 2, cadangan_label)
    if iuran:                                   # sisa = dana - rencana pengeluaran
        ws.cell(rs + 1, 7, f"={dana_cell}-G{rs}").number_format = money
    else:
        ws.cell(rs + 1, 7, f"=ROUND(G{rs}*{CADANGAN_PERSEN}/100,0)").number_format = money
        ws.cell(rs + 2, 2, "Pembulatan")
        ws.cell(rs + 2, 7, f"=ROUND((G{rs}+G{rs+1})/100000,0)*100000-(G{rs}+G{rs+1})").number_format = money
    n_baris = 3 if iuran else 4
    tr = rs + n_baris - 1
    ws.cell(tr, 2, total_label).font = Font(bold=True, size=11, color="FFFFFF")
    ws.cell(tr, 7, f"=G{rs}+G{rs+1}" + ("" if iuran else f"+G{rs+2}"))
    ws.cell(tr, 7).font = Font(bold=True, size=11, color="FFFFFF")
    ws.cell(tr, 7).number_format = money
    for col in range(1, 8):
        for k in range(n_baris):
            ws.cell(rs + k, col).border = box
        ws.cell(tr, col).fill = PatternFill("solid", fgColor=ink)
    for k in range(n_baris - 1):
        ws.cell(rs + k, 7).fill = PatternFill("solid", fgColor="EEF8F9")

    ch = BarChart()
    ch.type, ch.style, ch.title = "bar", 10, "Komposisi biaya per kelompok"
    ch.height, ch.width = 7, 12
    ch.y_axis.title = "Rupiah"
    data = Reference(ws, min_col=7, min_row=rekap_start, max_row=rs - 1)
    cats = Reference(ws, min_col=2, min_row=rekap_start, max_row=rs - 1)
    ch.add_data(data, titles_from_data=False)
    ch.set_categories(cats)
    ch.legend = None
    ws.add_chart(ch, f"A{rs + 6}")

    # catatan
    r = rs + 6 + 16
    ws.cell(r, 2, "CATATAN & ASUMSI").font = Font(bold=True, size=11, color=aqua)
    for i, c in enumerate(CATATAN, 1):
        ws.cell(r + i, 2, f"{i}. {c}").font = Font(size=9)
    rr = r + len(CATATAN) + 2
    ws.cell(rr, 2, "BELUM TERMASUK").font = Font(bold=True, size=11, color=aqua)
    for i, c in enumerate(TIDAK_TERMASUK, 1):
        ws.cell(rr + i, 2, "• " + c).font = Font(size=9)

    if cfg.get("tahap2"):
        t2 = cfg["tahap2"]
        total2 = sum(t[2] for t in t2)
        rr += len(TIDAK_TERMASUK) + 3
        ws.cell(rr, 2, f"TAHAP 2 — USULAN LANJUTAN ({rupiah(total2)})").font = \
            Font(bold=True, size=11, color=aqua)
        ws.cell(rr + 1, 2, "Belum terdanai iuran; diusulkan lewat sponsor, sekolah, atau dana lomba.").font = \
            Font(size=9, italic=True)
        for i, (nama, spec, jml) in enumerate(t2, 1):
            k = rr + 1 + i
            ws.cell(k, 1, i).alignment = Alignment(horizontal="center")
            ws.cell(k, 2, nama)
            ws.cell(k, 3, spec).font = Font(size=8.5, color="5B7679")
            ws.cell(k, 7, jml).number_format = money
            for col in range(1, 8):
                ws.cell(k, col).border = box
        k = rr + 2 + len(t2)
        ws.cell(k, 2, "Jumlah kebutuhan Tahap 2").font = Font(bold=True)
        ws.cell(k, 7, f"=SUM(G{rr+2}:G{k-1})").font = Font(bold=True)
        ws.cell(k, 7).number_format = money
        for col in range(1, 8):
            ws.cell(k, col).fill = PatternFill("solid", fgColor="EEF8F9")
            ws.cell(k, col).border = box
    ws.sheet_view.showGridLines = False

    dst = OUT / f"{cfg['berkas']}.xlsx"
    wb.save(dst)
    return dst


# ── jalan ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import base64

    emblem = emblem_file()
    b64 = base64.b64encode(emblem.read_bytes()).decode() if emblem else ""
    ringkas = {}

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        for nama, cfg in VERSI.items():
            d = hitung(cfg)
            ringkas[nama] = d
            p_html = OUT / f"{cfg['berkas']}.html"
            p_html.write_text(build_html(d, cfg, b64), encoding="utf8")
            p_pdf = OUT / f"{cfg['berkas']}.pdf"
            page.goto(p_html.resolve().as_uri(), wait_until="networkidle")
            page.pdf(path=str(p_pdf), format="A4", print_background=True)
            p_docx = build_docx(d, cfg, emblem)
            p_xlsx = build_xlsx(d, cfg)
        browser.close()
    if emblem and (OUT / "_emblem.png").exists():
        (OUT / "_emblem.png").unlink()          # hanya dipakai sementara oleh docx

    for nama, cfg in VERSI.items():
        d = ringkas[nama]
        print(f"\nRAB {cfg['varian']['kode']} - versi {nama}")
        for r in d["rekap"]:
            print(f"  {r['kode']}. {r['judul']:<34} {rupiah(r['subtotal'])}  ({r['persen']:.1f}%)")
        print(f"  Subtotal {rupiah(d['subtotal'])}")
        label = cfg.get("label_cadangan") or f"Cadangan {cfg['cadangan']}%"
        print(f"  {label} {rupiah(d['cadangan'])}")
        print(f"  TOTAL {rupiah(d['total'])}  ({d['terbilang']} rupiah)")
        for ext in ("pdf", "docx", "xlsx", "html"):
            f = OUT / f"{cfg['berkas']}.{ext}"
            print(f"  -> {f.relative_to(ROOT)}  {f.stat().st_size // 1024} KB")

    penuh, mini, iuran = (ringkas[k]["total"] for k in ("penuh", "mini", "iuran"))
    print(f"\nPenuh {rupiah(penuh)} | mini {rupiah(mini)} ({mini / penuh * 100:.0f}%) | "
          f"iuran {rupiah(iuran)} ({iuran / penuh * 100:.0f}% dari penuh)")
    print(f"Rencana iuran {rupiah(ringkas['iuran']['subtotal'])} vs dana {rupiah(iuran)} -> "
          f"sisa {rupiah(ringkas['iuran']['cadangan'])}")
