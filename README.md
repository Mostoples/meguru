# MEGURU

**Smart Solar-Powered Multi-Stage Plastic Recycling Machine for Upcycled Products Based on a Circular Economy 5.0 Framework**

Aplikasi web PWA + SPA (HTML, CSS, JS native, tanpa framework) untuk monitoring dan kontrol mesin MEGURU, dengan Firebase Auth, Firestore, dan Hosting.

## Struktur

```
public/                  ← root Firebase Hosting
  index.html             shell SPA
  manifest.webmanifest   PWA manifest
  sw.js                  service worker (cache app shell + offline)
  css/styles.css         tema (token warna dari logo di :root)
  js/firebase.js         konfigurasi Firebase
  js/config.js           konstanta: tahap, output, plastik, faktor dampak, resep default
  js/store.js            state global + listener Firestore + perintah
  js/simulator.js        digital twin (pengganti firmware ESP32 untuk demo)
  js/machine-svg.js      ilustrasi mesin (tampak depan)
  js/views/*.js          halaman
  assets/logo.png        ← simpan logo di sini
  cad/                   DXF + PNG rancangan (disalin otomatis)
cad/meguru_dxf.py        generator gambar teknik DXF (LibreCAD)
tools/make_icons.py      generator ikon PWA
tools/serve.py           server lokal
firestore.rules          aturan keamanan berbasis peran
```

## Menjalankan secara lokal

```bash
python tools/serve.py        # buka http://localhost:5173
```

## Setup Firebase (sekali saja)

1. Firebase Console → **Authentication → Sign-in method**: aktifkan **Email/Password** dan **Google**.
2. **Firestore Database** → Create database (mode production, region `asia-southeast2`).
3. Deploy rules dan hosting:
   ```bash
   firebase login               # akun yang memiliki proyek meguru-id
   firebase deploy --only firestore:rules,hosting
   ```
4. Daftar akun di aplikasi. Akun baru otomatis berperan **operator**. Untuk menjadi **admin**, ubah field `role` pada `users/{uid}` menjadi `admin` di Firestore Console (cukup sekali; admin berikutnya bisa diatur dari menu **Pengguna**).

## Model data Firestore

| Path | Isi |
|---|---|
| `users/{uid}` | name, email, institution, role (`admin`/`operator`/`viewer`) |
| `machines/meguru-01` | status live: status, stage, temps, solar, gridPower, hopperLevel, weight, totals, `control` (perintah terakhir) |
| `machines/meguru-01/telemetry` | sampel tiap 15 dtk: t1–t3, solarW, gridW, loadW, battery, rpm |
| `machines/meguru-01/batches` | riwayat batch: mode, plasticType, inputKg, outputKg, yieldPct, energi |
| `machines/meguru-01/alerts` | peringatan: level, message, ack |
| `machines/meguru-01/events` | log perintah |
| `machines/meguru-01/maintenance` | jadwal perawatan berbasis jam operasi |
| `recipes` | resep proses |

## Integrasi mesin asli (ESP32)

Aplikasi menulis perintah ke `machines/meguru-01.control` = `{ cmd, at, ...params }`
(`start`, `pause`, `resume`, `stop`, `estop`, `reset`, `refill`, `setTemp`).
Firmware cukup:
1. Mendengarkan dokumen mesin, lalu mengeksekusi `control` bila `control.at > controlAppliedAt`, kemudian menulis `controlAppliedAt`.
2. Menulis field status live + `updatedAt` (server timestamp) tiap 2–5 detik. Mesin dianggap offline jika `updatedAt` lebih dari 30 detik.
3. Menambah dokumen ke `telemetry`, `batches`, dan `alerts` dengan format seperti di `js/simulator.js`.

Setelah firmware aktif, matikan toggle **Simulasi** di kanan atas.

## Rancangan mesin (LibreCAD)

```bash
python cad/meguru_dxf.py     # butuh: pip install ezdxf matplotlib
```
Menghasilkan `cad/MEGURU_rancangan_mesin.dxf` (tampak depan/samping/atas, diagram alir material, diagram energi & IoT, catatan teknis, kop gambar; skala 1:10 A1, satuan mm, berlayer) beserta pratinjau PNG.

## Tampilan ponsel "AQUENT" & aset 3D (app2)
- UI mobile-first (shell lebar ponsel, navigasi bawah, lembar menu), tema neumorphism putih-biru: `public/css/styles.css` (aplikasi) + `public/css/site.css` (halaman publik).
- **Mode demo** tanpa Firebase: buka `/?demo#/dashboard` (masuk otomatis sebagai admin demo, data contoh di memori) atau `/?demo=guest#/` (belum masuk). Keluar dari demo: `/?demo=0`. Implementasi: `public/js/firebase-demo.js`.
- Semua ikon 3D, dekorasi, pola, latar bergerak, dan citra mesin **MEGURU B2** dibuat Blender CLI di `cad/blender/app_assets/` → `public/assets/app2/`:
  ```bash
  B="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
  "$B" -b --factory-startup -P cad/blender/app_assets/icons.py   -- still      # ikon & dekorasi (still)
  "$B" -b --factory-startup -P cad/blender/app_assets/icons.py   -- anim       # loop animasi ikon
  "$B" -b --factory-startup -P cad/blender/app_assets/machine.py -- still      # B2 hero/depan/terbuka/tembus pandang
  "$B" -b --factory-startup -P cad/blender/app_assets/machine.py -- spin       # turntable B2 (96 frame)
  "$B" -b --factory-startup -P cad/blender/app_assets/machine.py -- hotspots   # titik digital twin
  "$B" -b --factory-startup -P cad/blender/app_assets/machine.py -- glb        # public/assets/3d/varian-b2.glb (Draco)
  "$B" -b --factory-startup -P cad/blender/app_assets/scenes.py  -- bg         # latar bergerak (loop)
  "$B" -b --factory-startup -P cad/blender/app_assets/scenes.py  -- pat        # pola tileable
  python cad/blender/app_assets/pack.py                                        # → WebP/MP4/WebM + ikon PWA
  ```
- QA ponsel (Playwright 390×844 @3x, mode demo): `python tools/qa_mobile.py [--screens] [--desktop]` → `qa/mobile/`.
