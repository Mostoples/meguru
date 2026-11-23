# MEGURU — catatan serah terima (8 Okt 2026)

Lanjutkan dari sini di **sesi baru** (konteks sesi lama sangat besar dan boros limit Claude).
Disarankan mode hemat: `~/.claude/tools/ds-head.cmd` (DeepSeek = kepala, Claude hanya di gerbang
review/keputusan via `claude_ask.py`). Atau sesi Claude baru, 1 tugas per sesi, pekerja `ds.py`.

## Aturan tetap
- Firebase project **meguru-id**. Jangan deploy tanpa persetujuan user:
  `firebase deploy --only hosting --project meguru-id`.
- Desain mesin final: **MEGURU B2** = varian B (menara vertikal) + kasing putih, konsep **A1**
  (putih gloss, garis cahaya biru #2F7BFF). Model: `cad/blender/usecase/meguru_b2.py` → `build("A1")`.
  Render konsep: `cad/blender/usecase/out/konsep/`.
- **PET tidak diproses** (leleh ±250 °C > batas 230 °C; alarm 235 °C). Yang diproses: HDPE, LDPE, PP (PS terbatas).
- Gaya visual: playbook skill `neumorph-showcase` (AQUENT). Font Plus Jakarta Sans: `cad/blender/usecase/fonts/`.
- Token Sketchfab user ada di scratchpad sesi lama (`sf_token`), JANGAN ditulis ke file proyek
  maupun dikirim ke DeepSeek. Sarankan user me-regenerate token.
- Blender 5.2: `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P <skrip> -- <arg>`.

## 1. PPT bahasa Inggris — SELESAI
`presentasi/MEGURU_Deck_EN.pptx` + `.pdf`, skrip `presentasi/build/make_deck_en.py` (+ `render_en.py`).
Placeholder kuning `[DATA NEEDED]` di slide 9–11 menunggu data uji lapangan. QA DeepSeek + cek sumber: tidak ada cacat.
Opsional: install font Plus Jakarta Sans di Windows lalu jalankan ulang skrip.

## 2. Video use case 3 menit — SET SIAP, KARAKTER BELUM
Folder `cad/blender/usecase/`:
- `film.py` — adegan lengkap (B2, properti Sketchfab, tong HDPE/LDPE/PP, botol HDPE & gelas PP,
  animasi tutup/pintu, shredder, semprot, serpihan, heater, filamen, aliran energi surya, kasing ghost,
  13 shot kamera, EEVEE). Uji: `film.py -- --res 960 --nochar --stills 145,1081,1561`
  (±5 s/frame di 1080p → render penuh 4320 frame ±6 jam).
  Memanggil `koreografi.jalankan(sc, R, T, F)` bila ada (kembalikan dict, mis. `{"f_tuang": frame}`),
  lalu `tuang_botol()`.
- `make_overlays.py en|id` — kartu caption, logo, mockup ponsel, penutup + kredit, musik synth `out/film/musik.wav`. SUDAH dijalankan.
- `edit_film.py -- --lang en` — VSE: frame + overlay + musik → `out/film/MEGURU_B2_UseCase_EN.mp4`. Belum diuji end-to-end.
- Linimasa (detik): intro 0–12, datang 12–35, isi hopper 35–55, start 55–75, proses 75–110, surya 110–130, panen 130–160, outro 160–180.
  Posisi penting (m): layar sentuh (-0.03, -0.35, 1.28); pegangan tutup (0, -0.32, 2.0); pintu engsel kiri x=-0.30;
  meja + keranjang (-1.25, -0.55, 0.62); ponsel (1.10, -0.70, 0.62); muka depan mesin y=-0.34.

### Karakter (Rigify) — BELUM SELESAI
- Aset (CC-BY suzuart): `assets/siswa/source/source/gakuran_boy_1.glb` berisi metarig asli + mesh ber-vertex-group DEF-*
  → rencana: hapus rig lama, `rigify_generate` dari metarig, arahkan modifier armature mesh ke rig baru.
  Siswi: `assets/siswi_bob/` (uid a9e85317…, tanpa rig) → pasang metarig (salin dari siswa, skala), bobot otomatis.
  Warna ulang: atasan putih, bawahan abu-abu (seragam SMA).
- `karakter_prep.py` (persiapan, status belum diverifikasi) dan `aktor.py` (API animasi 988 baris: place, walk, turn,
  reach, press, wave, talk, carry, hold, handover, high_five, look_at, nod, idle) — belum ada `karakter.py`,
  `assets/karakter.blend`, maupun render uji `out/karakter_test/`.
- Langkah berikut: jalankan/perbaiki `karakter_prep.py` → simpan `assets/karakter.blend` → `karakter.py`
  (`load_characters(scene)`) → render uji 6 detik → tulis `koreografi.py` sesuai linimasa
  (siswa bawa keranjang, buka tutup, tuang, tekan Start; siswi melambai, cek ponsel, buka pintu ambil gulungan, tos)
  → pratinjau 640p (`--res 640 --step 2`?) → render 1080p → `edit_film.py` en & id.
- Kredit di video: suzuart, kimmy.k, ZIFS, 3DTechDesign (CC BY 4.0), Console Art Cybernetic (lisensi Free Standard).

## 3. Aplikasi mobile gaya AQUENT — SEBAGIAN, BELUM DIVERIFIKASI
- Aset Blender CLI sudah ada: `public/assets/app2/{anim,bg,brand,icons,machine,pat}`, skrip `cad/blender/app_assets/`
  (lib.py, icons.py, machine.py, scenes.py; log di `build/`).
- Beberapa view sudah ditulis ulang (mesin, platform, production, profile, recipes, users, dll.), sisanya mungkin belum
  → aplikasi bisa dalam keadaan campuran lama/baru. **Cek dulu** dengan `python tools/serve.py` + Playwright 390×844
  di semua layar; pastikan login/Firebase, simulator, peran, offline tetap jalan; naikkan VERSION `public/sw.js`.
- Jangan deploy sebelum user setuju.

## Pemakaian DeepSeek (wajib, hemat Claude)
`python ~/.claude/tools/ds.py "<brief lengkap>" -f file -i gambar -o out` — untuk membaca/meringkas file besar,
draf kode berpola (mis. koreografi dari API aktor.py), QA tahap pertama frame/screenshot. Claude hanya review singkat.
