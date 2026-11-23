// MEGURU AR — game edukasi 7 tahap mesin MEGURU (konsep siswa).
// Kamera + pelacakan tangan (MediaPipe): ujung telunjuk = kursor, cubit jempol+telunjuk = ambil/klik.
// Tanpa kamera: mouse / sentuh. Semua tahap dijalankan MANUAL oleh pemain (bukan otomatis) supaya
// pemain tahu fungsi tiap bagian mesin.
import { FilesetResolver, HandLandmarker } from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs";

const cv = document.getElementById("kanvas");
const ctx = cv.getContext("2d");
const video = document.getElementById("cam");
const bubble = document.getElementById("bubble");
const megu = document.getElementById("megu");
let W = 0, H = 0;
function ukur() {
  const d = Math.min(window.devicePixelRatio || 1, 2);
  W = innerWidth; H = innerHeight;
  cv.width = W * d; cv.height = H * d;
  ctx.setTransform(d, 0, 0, d, 0, 0);
}
addEventListener("resize", () => { ukur(); adegan?.tata?.(); });
ukur();

const gambar = (src) => { const i = new Image(); i.src = src; return i; };
const IMG = { mesin: gambar("aset/mesin.png"), dalam: gambar("aset/mesin_dalam.png") };

// ───────────────────────── data plastik ─────────────────────────
// Titik leleh pendekatan; aturan game: suhu proses = titik leleh + 60 °C (masih di rentang pemanas MEGURU 160–230 °C).
const JENIS = {
  HDPE: { kode: 2, warna: "#2f9e6e", leleh: 130, contoh: "botol sampo, galon kecil" },
  LDPE: { kode: 4, warna: "#d98b1f", leleh: 110, contoh: "kantong plastik, plastik kemasan" },
  PP:   { kode: 5, warna: "#2f7bff", leleh: 165, contoh: "gelas plastik, tutup botol" },
  PET:  { kode: 1, warna: "#8a94a6", leleh: 250, contoh: "botol air mineral" },
};
const SAMPAH = [
  ["botol", "HDPE", "Botol sampo"], ["botol", "HDPE", "Botol susu"], ["kantong", "LDPE", "Kantong plastik"],
  ["kantong", "LDPE", "Plastik kemasan"], ["gelas", "PP", "Gelas plastik"], ["tutup", "PP", "Tutup botol"],
  ["botolpet", "PET", "Botol air mineral"], ["botolpet", "PET", "Botol minuman"],
];
const TAHAP = ["Pilah & muat", "Pra-cuci", "Pencacahan", "Pemanasan", "Ekstrusi", "Pencetakan", "Penimbangan"];
const G = { pesan: "", skor: 0, pilihan: "PP", suhu: 0, bentuk: "bintang", warna: "#2f7bff", berat: 0, retak: 0, terkumpul: [] };

// ───────────────────────── input (tangan / mouse) ─────────────────────────
const P = { x: -99, y: -99, down: false, tekan: false, lepas: false, mode: "mouse", ada: true };
let tekanRaw = false;
cv.addEventListener("pointermove", (e) => { if (P.mode === "mouse") { P.x = e.clientX; P.y = e.clientY; } });
cv.addEventListener("pointerdown", (e) => { if (P.mode === "mouse") { P.x = e.clientX; P.y = e.clientY; tekanRaw = true; } });
addEventListener("pointerup", () => { if (P.mode === "mouse") tekanRaw = false; });

let tangan = null, kamera = false, terakhirVideo = -1, cubit = false;
async function mulaiKamera() {
  say("Menyalakan kamera dan memuat pelacak tangan…");
  const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: 1280, height: 720 }, audio: false });
  video.srcObject = stream;
  await video.play();
  const vision = await FilesetResolver.forVisionTasks("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm");
  const opsi = (delegate) => ({
    baseOptions: { modelAssetPath: "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task", delegate },
    runningMode: "VIDEO", numHands: 1,
  });
  // GPU lebih cepat; sebagian laptop/HP tidak mendukung -> CPU
  tangan = await HandLandmarker.createFromOptions(vision, opsi("GPU")).catch(() => HandLandmarker.createFromOptions(vision, opsi("CPU")));
  kamera = true; P.mode = "tangan";
}
function sampulVideo() {   // video "cover" penuh layar, dicerminkan
  const vw = video.videoWidth || 1280, vh = video.videoHeight || 720;
  const s = Math.max(W / vw, H / vh);
  return { dw: vw * s, dh: vh * s, ox: (W - vw * s) / 2, oy: (H - vh * s) / 2 };
}
function bacaTangan() {
  if (!tangan || video.readyState < 2 || video.currentTime === terakhirVideo) return;
  terakhirVideo = video.currentTime;
  const r = tangan.detectForVideo(video, performance.now());
  const lm = r.landmarks?.[0];
  if (!lm) { P.ada = false; cubit = false; return; }
  P.ada = true;
  const c = sampulVideo();
  const ke = (p) => ({ x: c.ox + (1 - p.x) * c.dw, y: c.oy + p.y * c.dh });
  const ujung = ke(lm[8]), jempol = ke(lm[4]);
  const tx = (ujung.x + jempol.x) / 2, ty = (ujung.y + jempol.y) / 2;
  P.x += (tx - P.x) * 0.55; P.y += (ty - P.y) * 0.55;
  const ukuranTangan = Math.hypot(lm[0].x - lm[9].x, lm[0].y - lm[9].y) || 0.1;
  const rasio = Math.hypot(lm[4].x - lm[8].x, lm[4].y - lm[8].y) / ukuranTangan;
  if (!cubit && rasio < 0.32) cubit = true;
  else if (cubit && rasio > 0.48) cubit = false;
}
function inputFrame() {
  if (P.mode === "tangan") bacaTangan();
  const now = P.mode === "tangan" ? cubit && P.ada : tekanRaw;
  P.tekan = now && !P.down; P.lepas = !now && P.down; P.down = now;
}

// ───────────────────────── suara & ucapan ─────────────────────────
let audio;
function bunyi(jenis) {
  try {
    audio = audio || new AudioContext();
    const o = audio.createOscillator(), g = audio.createGain();
    const nada = { benar: [660, 990], salah: [220, 160], klik: [520, 520], selesai: [523, 1046] }[jenis] || [440, 440];
    o.frequency.setValueAtTime(nada[0], audio.currentTime);
    o.frequency.linearRampToValueAtTime(nada[1], audio.currentTime + 0.18);
    g.gain.setValueAtTime(0.12, audio.currentTime); g.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.3);
    o.connect(g).connect(audio.destination); o.start(); o.stop(audio.currentTime + 0.32);
  } catch { /* audio tidak wajib */ }
}
function say(t) { G.pesan = t; bubble.textContent = t; }

// ───────────────────────── gambar dasar ─────────────────────────
const BIRU = "#2f7bff", TINTA = "#14213d", PUTIH = "#ffffff";
function kotak(x, y, w, h, r = 16, isi = "rgba(255,255,255,.92)", garis = null) {
  ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fillStyle = isi; ctx.fill();
  if (garis) { ctx.strokeStyle = garis; ctx.lineWidth = 2; ctx.stroke(); }
}
function tulis(t, x, y, { u = 16, w = TINTA, b = 400, a = "left", maks = 0, lh = 1.3 } = {}) {
  ctx.font = `${b} ${u}px "Segoe UI", system-ui, sans-serif`; ctx.fillStyle = w; ctx.textAlign = a; ctx.textBaseline = "top";
  if (!maks) { ctx.fillText(t, x, y); return y + u * lh; }
  let baris = "";
  for (const kata of t.split(" ")) {
    const coba = baris ? baris + " " + kata : kata;
    if (ctx.measureText(coba).width > maks && baris) { ctx.fillText(baris, x, y); y += u * lh; baris = kata; } else baris = coba;
  }
  ctx.fillText(baris, x, y); return y + u * lh;
}
const dalam = (x, y, w, h) => P.x >= x && P.x <= x + w && P.y >= y && P.y <= y + h;
function tombol(x, y, w, h, label, { utama = true, u = 18 } = {}) {
  const hover = dalam(x, y, w, h);
  kotak(x, y, w, h, h / 2, utama ? (hover ? "#1f5fe0" : BIRU) : (hover ? "#eef3ff" : "rgba(255,255,255,.95)"), utama ? null : BIRU);
  tulis(label, x + w / 2, y + h / 2 - u * 0.62, { u, w: utama ? PUTIH : BIRU, b: 600, a: "center" });
  if (hover && P.tekan) { bunyi("klik"); return true; }
  return false;
}
function segitiga(x, y, s, kode) {   // simbol kode resin
  ctx.save(); ctx.translate(x, y); ctx.strokeStyle = TINTA; ctx.lineWidth = Math.max(1.5, s * 0.09);
  ctx.beginPath(); ctx.moveTo(0, -s * 0.55); ctx.lineTo(s * 0.55, s * 0.4); ctx.lineTo(-s * 0.55, s * 0.4); ctx.closePath(); ctx.stroke();
  ctx.restore(); tulis(String(kode), x, y - s * 0.22, { u: s * 0.5, b: 700, a: "center" });
}
function barang(jenis, kode, x, y, s, kotor = 0) {
  ctx.save(); ctx.translate(x, y);
  const J = JENIS[kode];
  ctx.lineWidth = 2; ctx.strokeStyle = "rgba(20,33,61,.35)";
  if (jenis === "botol") {
    ctx.fillStyle = "#f4f7fb"; ctx.beginPath(); ctx.roundRect(-s * 0.35, -s * 0.35, s * 0.7, s * 0.85, s * 0.14); ctx.fill(); ctx.stroke();
    ctx.fillStyle = J.warna; ctx.fillRect(-s * 0.12, -s * 0.55, s * 0.24, s * 0.2);
    ctx.fillStyle = J.warna + "55"; ctx.fillRect(-s * 0.35, -s * 0.05, s * 0.7, s * 0.25);
  } else if (jenis === "botolpet") {
    ctx.fillStyle = "rgba(170,215,255,.55)"; ctx.beginPath();
    ctx.moveTo(-s * 0.1, -s * 0.5); ctx.lineTo(s * 0.1, -s * 0.5); ctx.lineTo(s * 0.28, -s * 0.25); ctx.lineTo(s * 0.28, s * 0.5);
    ctx.lineTo(-s * 0.28, s * 0.5); ctx.lineTo(-s * 0.28, -s * 0.25); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#3b82f6"; ctx.fillRect(-s * 0.11, -s * 0.62, s * 0.22, s * 0.13);
    ctx.fillStyle = "rgba(255,255,255,.8)"; ctx.fillRect(-s * 0.28, s * 0.0, s * 0.56, s * 0.2);
  } else if (jenis === "kantong") {
    ctx.fillStyle = "rgba(255,246,225,.95)"; ctx.beginPath();
    ctx.moveTo(-s * 0.42, -s * 0.2); ctx.quadraticCurveTo(-s * 0.5, s * 0.5, -s * 0.3, s * 0.5); ctx.lineTo(s * 0.3, s * 0.5);
    ctx.quadraticCurveTo(s * 0.5, s * 0.5, s * 0.42, -s * 0.2); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(-s * 0.22, -s * 0.2, s * 0.14, Math.PI, 0); ctx.arc(s * 0.22, -s * 0.2, s * 0.14, Math.PI, 0); ctx.stroke();
  } else if (jenis === "gelas") {
    ctx.fillStyle = "rgba(235,242,255,.95)"; ctx.beginPath();
    ctx.moveTo(-s * 0.4, -s * 0.4); ctx.lineTo(s * 0.4, -s * 0.4); ctx.lineTo(s * 0.28, s * 0.5); ctx.lineTo(-s * 0.28, s * 0.5); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = J.warna + "66"; ctx.fillRect(-s * 0.44, -s * 0.47, s * 0.88, s * 0.1);
  } else if (jenis === "tutup") {
    ctx.fillStyle = J.warna; ctx.beginPath(); ctx.arc(0, 0, s * 0.32, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = "rgba(255,255,255,.6)"; for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; ctx.beginPath(); ctx.moveTo(Math.cos(a) * s * 0.22, Math.sin(a) * s * 0.22); ctx.lineTo(Math.cos(a) * s * 0.3, Math.sin(a) * s * 0.3); ctx.stroke(); }
  }
  if (kotor > 0) {
    ctx.fillStyle = `rgba(110,80,40,${0.55 * kotor})`;
    for (const [dx, dy, r] of [[-0.15, 0.1, 0.12], [0.18, -0.05, 0.1], [0.05, 0.3, 0.09], [-0.2, -0.25, 0.07]]) { ctx.beginPath(); ctx.arc(dx * s, dy * s, r * s, 0, 7); ctx.fill(); }
  }
  ctx.restore();
  if (jenis !== "tutup") segitiga(x, y + s * 0.32, s * 0.26, J.kode);
}
function gambarMesin(img, x, y, h, alpha = 1) {
  if (!img.complete || !img.naturalWidth) return { w: 0 };
  const w = img.naturalWidth / img.naturalHeight * h;
  ctx.globalAlpha = alpha; ctx.drawImage(img, x, y, w, h); ctx.globalAlpha = 1;
  return { w };
}

// ───────────────────────── kerangka adegan ─────────────────────────
let adegan = null, idx = 0, waktu = 0;
const ADEGAN = [];
function ke(i) { idx = i; adegan = ADEGAN[i]; waktu = 0; seret.pegang = null; bubble.hidden = megu.hidden = i > 0 && i < ADEGAN.length - 1; megu.classList.remove("lambai"); adegan.masuk?.(); adegan.tata?.(); }
const lanjut = () => ke(idx + 1);

function latar() {
  if (kamera && video.readyState >= 2) {
    const c = sampulVideo();
    ctx.save(); ctx.translate(W, 0); ctx.scale(-1, 1);
    ctx.drawImage(video, W - c.ox - c.dw, c.oy, c.dw, c.dh); ctx.restore();
    ctx.fillStyle = "rgba(10,22,48,.38)"; ctx.fillRect(0, 0, W, H);
  } else {
    const g = ctx.createLinearGradient(0, 0, W, H); g.addColorStop(0, "#dfe9fb"); g.addColorStop(1, "#b9cff5");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  }
}
function kepala(judul, sub, tahap) {
  kotak(16, 12, W - 32, 74, 18, "rgba(255,255,255,.94)");
  tulis(judul, 34, 22, { u: 22, b: 700 });
  tulis(sub, 34, 52, { u: 14, w: "#51607a", maks: W - 300 });
  tulis(`Skor ${G.skor}`, W - 34, 26, { u: 18, b: 700, w: BIRU, a: "right" });
  const n = TAHAP.length, lebar = Math.min(W - 32, 940), x0 = (W - lebar) / 2, lw = lebar / n;
  for (let i = 0; i < n; i++) {
    const x = x0 + i * lw, aktif = i === tahap, lewat = i < tahap;
    kotak(x + 3, 94, lw - 6, 26, 13, aktif ? BIRU : lewat ? "#cfe0ff" : "rgba(255,255,255,.7)");
    tulis(`${i + 1}. ${TAHAP[i]}`, x + lw / 2, 99, { u: 12, b: 600, w: aktif ? PUTIH : TINTA, a: "center" });
  }
  if (G.pesan) {   // ucapan Megu
    const pw = Math.min(900, W - 32), px = (W - pw) / 2;
    kotak(px, 128, pw, 46, 23, "rgba(20,33,61,.88)");
    ctx.beginPath(); ctx.arc(px + 23, 151, 15, 0, 7); ctx.fillStyle = BIRU; ctx.fill();
    tulis("M", px + 23, 142, { u: 15, b: 800, a: "center", w: "#fff" });
    ctx.save(); ctx.beginPath(); ctx.rect(px + 46, 128, pw - 60, 46); ctx.clip();
    tulis(G.pesan, px + 48, G.pesan.length * 8 > pw - 60 ? 133 : 141, { u: 14, w: "#fff", maks: pw - 64, lh: 1.25 });
    ctx.restore();
  }
}
const ATAS = 196;   // batas atas area main (di bawah kepala + ucapan)
function kursor() {
  if (P.mode === "tangan" && !P.ada) {
    kotak(W / 2 - 170, H - 64, 340, 40, 20, "rgba(255,255,255,.9)");
    tulis("Tunjukkan tanganmu ke kamera ✋", W / 2, H - 54, { u: 16, a: "center", b: 600 });
    return;
  }
  ctx.beginPath(); ctx.arc(P.x, P.y, P.down ? 12 : 16, 0, 7);
  ctx.fillStyle = P.down ? "rgba(47,123,255,.85)" : "rgba(255,255,255,.35)"; ctx.fill();
  ctx.lineWidth = 3; ctx.strokeStyle = "#fff"; ctx.stroke();
}
function bilahProgres(x, y, w, nilai, label) {
  kotak(x, y, w, 18, 9, "rgba(255,255,255,.8)");
  kotak(x, y, Math.max(18, w * Math.min(1, nilai)), 18, 9, "#22b573");
  if (label) tulis(label, x + w / 2, y + 24, { u: 14, a: "center", w: kamera ? "#fff" : TINTA, b: 600 });
}

// item yang bisa diseret
function seret(items, r) {
  if (P.tekan && !seret.pegang) seret.pegang = [...items].reverse().find((it) => !it.selesai && Math.hypot(P.x - it.x, P.y - it.y) < r);
  if (seret.pegang && P.down) { seret.pegang.x = P.x; seret.pegang.y = P.y; }
  if (P.lepas && seret.pegang) { const it = seret.pegang; seret.pegang = null; return it; }
  return null;
}

// ───────────────────────── 0 · menu ─────────────────────────
ADEGAN.push({
  masuk() { say("Halo, aku Megu! Ayo bantu aku mengubah sampah plastik jadi barang berguna dengan mesin MEGURU."); megu.classList.add("lambai"); },
  gambar() {
    latar();
    const w = Math.min(560, W - 40), x = (W - w) / 2, y = Math.max(40, H / 2 - 220);
    kotak(x, y, w, 360, 26);
    tulis("MEGURU AR", W / 2, y + 30, { u: 40, b: 800, a: "center", w: BIRU });
    tulis("Petualangan daur ulang plastik — 7 tahap mesin MEGURU", W / 2, y + 84, { u: 16, a: "center", w: "#51607a" });
    tulis("Arahkan ujung telunjuk ke kamera. Cubit (jempol + telunjuk) untuk mengambil dan menekan tombol.", W / 2, y + 120, { u: 14, a: "center", maks: w - 60, w: "#51607a" });
    if (tombol(x + 40, y + 190, w - 80, 56, "Main dengan kamera (tangan)")) {
      mulaiKamera().then(lanjut).catch((e) => { console.warn(e); say("Kamera tidak bisa dibuka, kita pakai mouse/sentuh saja ya."); P.mode = "mouse"; lanjut(); });
    }
    if (tombol(x + 40, y + 262, w - 80, 50, "Main dengan mouse / sentuh", { utama: false })) lanjut();
  },
});

// ───────────────────────── 1 · ambil sampah ─────────────────────────
ADEGAN.push({
  masuk() {
    G.terkumpul = []; G.skor = 0;
    this.items = SAMPAH.map(([jenis, kode, nama], i) => ({ jenis, kode, nama, x: 0, y: 0, selesai: false, i }));
    say("Lihat sekelilingmu! Ambil semua sampah plastik lalu masukkan ke keranjang di bawah.");
  },
  tata() {
    const area = { x0: 60, x1: W - 60, y0: ATAS + 20, y1: H - 200 };
    this.items.forEach((it, i) => {
      if (it.selesai) return;
      const kol = i % 4, bar = Math.floor(i / 4);
      it.x = area.x0 + (kol + 0.5) * (area.x1 - area.x0) / 4 + Math.sin(i * 7.3) * 30;
      it.y = area.y0 + (bar + 0.5) * (area.y1 - area.y0) / 2 + Math.cos(i * 3.1) * 20;
    });
    this.k = { x: W / 2 - 110, y: H - 150, w: 220, h: 110 };
  },
  gambar(dt) {
    latar(); kepala("Ambil sampah di sekitarmu", "Cubit sampah untuk mengambil, seret ke keranjang, lalu lepaskan.", -1);
    const k = this.k;
    kotak(k.x, k.y, k.w, k.h, 22, "rgba(255,255,255,.9)", BIRU);
    tulis(`Keranjang ${G.terkumpul.length}/${this.items.length}`, k.x + k.w / 2, k.y + 40, { u: 18, b: 700, a: "center", w: BIRU });
    const lepas = seret(this.items, 50);
    if (lepas) {
      if (dalam(k.x, k.y - 30, k.w, k.h + 30)) { lepas.selesai = true; G.terkumpul.push(lepas); G.skor += 2; bunyi("benar"); }
      else this.tata();
    }
    for (const it of this.items) if (!it.selesai) barang(it.jenis, it.kode, it.x, it.y, 70);
    if (G.terkumpul.length === this.items.length) { say("Semua sampah terkumpul! Sekarang kita bawa ke mesin MEGURU."); if (tombol(W / 2 - 120, H / 2 - 30, 240, 60, "Ke mesin MEGURU →")) lanjut(); }
  },
});

// ───────────────────────── 2 · pilah & muat ─────────────────────────
ADEGAN.push({
  masuk() {
    this.antre = [...G.terkumpul].sort(() => Math.random() - 0.5).map((it) => ({ ...it, selesai: false }));
    this.terpilah = { HDPE: 0, LDPE: 0, PP: 0, PET: 0 }; this.goyang = 0; this.pilihMode = false;
    say("Tahap 1: pilah dulu! Lihat angka di segitiga daur ulang, lalu masukkan ke wadah yang sesuai.");
  },
  tata() {
    const kode = ["HDPE", "LDPE", "PP", "PET"], w = Math.min(190, (W - 80) / 4 - 12), x0 = (W - (w + 12) * 4 + 12) / 2;
    this.wadah = kode.map((k, i) => ({ k, x: x0 + i * (w + 12), y: H - 190, w, h: 150 }));
    if (this.antre[0]) { this.antre[0].x = W / 2; this.antre[0].y = H / 2 - 40; }
  },
  gambar(dt) {
    latar(); kepala("Pilah jenis plastik", "Angka 2 = HDPE · 4 = LDPE · 5 = PP · 1 = PET (tidak diproses MEGURU, setor ke bank sampah).", 0);
    { const h = Math.min(H - ATAS - 230, 420), w = IMG.mesin.naturalWidth / IMG.mesin.naturalHeight * h || 0; gambarMesin(IMG.mesin, W - w - 20, ATAS, h, 0.95); }
    for (const b of this.wadah) {
      const J = JENIS[b.k], pet = b.k === "PET";
      kotak(b.x, b.y, b.w, b.h, 18, pet ? "rgba(235,238,244,.95)" : "rgba(255,255,255,.95)", J.warna);
      segitiga(b.x + b.w / 2, b.y + 34, 40, J.kode);
      tulis(b.k, b.x + b.w / 2, b.y + 64, { u: 20, b: 800, a: "center", w: J.warna });
      tulis(pet ? "Bank sampah" : `${this.terpilah[b.k]} terpilah`, b.x + b.w / 2, b.y + 92, { u: 13, a: "center", w: "#51607a" });
      if (pet) tulis(`${this.terpilah.PET} disetor`, b.x + b.w / 2, b.y + 112, { u: 13, a: "center", w: "#51607a" });
    }
    if (this.pilihMode) return this.pilih();
    const it = this.antre[0];
    if (!it) { this.pilihMode = true; say("Plastik sudah terpilah! Pilih satu jenis plastik yang mau kita olah di MEGURU."); bunyi("selesai"); return; }
    this.goyang = Math.max(0, this.goyang - dt * 3);
    const lepas = seret([it], 60);
    if (lepas) {
      const b = this.wadah.find((b) => dalam(b.x, b.y - 20, b.w, b.h + 20));
      if (b && b.k === it.kode) { this.terpilah[b.k]++; G.skor += 10; bunyi("benar"); this.antre.shift(); say(b.k === "PET" ? "Betul! PET meleleh di sekitar 250 °C, di atas batas MEGURU 230 °C, jadi disetor ke bank sampah." : `Betul! ${it.nama} termasuk ${b.k}.`); }
      else if (b) { G.skor = Math.max(0, G.skor - 2); bunyi("salah"); this.goyang = 1; say(`Kurang tepat. Lihat angka di segitiga ${it.nama}: ${JENIS[it.kode].kode}.`); }
      this.tata();
    }
    if (this.antre[0]) {
      const a = this.antre[0];
      barang(a.jenis, a.kode, a.x + Math.sin(waktu * 40) * 10 * this.goyang, a.y, 110);
      tulis(a.nama, a.x, a.y + 76, { u: 16, b: 700, a: "center", w: kamera ? "#fff" : TINTA });
    }
  },
  pilih() {
    const opsi = ["HDPE", "LDPE", "PP"].filter((k) => this.terpilah[k] > 0);
    const w = 220, x0 = (W - opsi.length * (w + 16) + 16) / 2, y = H / 2 - 110;
    opsi.forEach((k, i) => {
      const x = x0 + i * (w + 16), J = JENIS[k];
      kotak(x, y, w, 150, 20, "rgba(255,255,255,.96)", J.warna);
      tulis(k, x + w / 2, y + 16, { u: 26, b: 800, a: "center", w: J.warna });
      tulis(J.contoh, x + w / 2, y + 52, { u: 13, a: "center", maks: w - 24, w: "#51607a" });
      if (tombol(x + 30, y + 98, w - 60, 40, "Olah ini")) { G.pilihan = k; lanjut(); }
    });
  },
});

// ───────────────────────── 3 · pra-cuci ─────────────────────────
ADEGAN.push({
  masuk() {
    const J = G.pilihan, jenis = { HDPE: "botol", LDPE: "kantong", PP: "gelas" }[J];
    this.items = [0, 1, 2].map((i) => ({ jenis, kotor: 1, i }));
    this.gelembung = [];
    say("Tahap 2: pra-cuci. Cubit lalu gosok-gosok plastiknya seperti mencuci, sampai kotorannya hilang!");
  },
  tata() { this.items.forEach((it, i) => { it.x = W / 2 + (i - 1) * Math.min(220, W / 3.6); it.y = H / 2 + 30; }); },
  gambar(dt) {
    latar(); kepala("Pra-cuci", "Semprotan air membersihkan kotoran awal sebelum dicacah.", 1);
    const bw = Math.min(760, W - 60), bx = (W - bw) / 2, by = H / 2 - 110;
    kotak(bx, by, bw, 260, 40, "rgba(150,200,255,.45)", "#7fb2ff");
    let sisa = 0;
    for (const it of this.items) {
      if (P.down && Math.hypot(P.x - it.x, P.y - it.y) < 80) {
        const gerak = Math.hypot(P.x - (this.px ?? P.x), P.y - (this.py ?? P.y));
        it.kotor = Math.max(0, it.kotor - gerak * 0.0035);
        if (gerak > 2 && Math.random() < 0.5) this.gelembung.push({ x: P.x + (Math.random() - 0.5) * 50, y: P.y, r: 4 + Math.random() * 8, t: 1 });
      }
      barang(it.jenis, G.pilihan, it.x, it.y, 120, it.kotor);
      sisa += it.kotor;
    }
    this.px = P.x; this.py = P.y;
    this.gelembung = this.gelembung.filter((g) => (g.t -= dt) > 0);
    for (const g of this.gelembung) { g.y -= dt * 60; ctx.beginPath(); ctx.arc(g.x, g.y, g.r, 0, 7); ctx.strokeStyle = `rgba(255,255,255,${g.t})`; ctx.lineWidth = 2; ctx.stroke(); }
    const bersih = 1 - sisa / this.items.length;
    bilahProgres(bx + 40, by + 220, bw - 80, bersih, `Bersih ${Math.round(bersih * 100)}%`);
    if (bersih > 0.97) { if (!this.done) { this.done = true; G.skor += 10; bunyi("selesai"); say("Bersih! Plastik siap dicacah."); } if (tombol(W / 2 - 110, by - 70, 220, 54, "Lanjut ke pencacah →")) lanjut(); }
  },
});

// ───────────────────────── 4 · pencacahan ─────────────────────────
ADEGAN.push({
  masuk() {
    const jenis = { HDPE: "botol", LDPE: "kantong", PP: "gelas" }[G.pilihan];
    this.items = [0, 1, 2].map((i) => ({ jenis, selesai: false, i }));
    this.masukJml = 0; this.putar = 0; this.serpih = [];
    say("Tahap 3: pencacahan. Masukkan plastik bersih ke corong pencacah, lalu tunggu pisaunya bekerja.");
  },
  tata() {
    this.corong = { x: W / 2 - 110, y: ATAS, w: 220, h: 70 };
    this.items.forEach((it, i) => { if (!it.selesai) { it.x = Math.max(220, W * 0.2) + i * 130; it.y = H - 120; } });
  },
  gambar(dt) {
    latar(); kepala("Pencacahan", "Pencacah dua poros dengan pisau baja memotong plastik menjadi serpihan ±5 mm.", 2);
    { const h = Math.min(H - ATAS - 40, 440), w = IMG.dalam.naturalWidth / IMG.dalam.naturalHeight * h || 0; gambarMesin(IMG.dalam, W - w - 20, ATAS, h, 0.9); }
    const c = this.corong, cx = W / 2, gy = c.y + c.h + 70;
    ctx.fillStyle = "rgba(255,255,255,.9)"; ctx.beginPath(); ctx.moveTo(c.x, c.y); ctx.lineTo(c.x + c.w, c.y); ctx.lineTo(cx + 50, c.y + c.h); ctx.lineTo(cx - 50, c.y + c.h); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = BIRU; ctx.lineWidth = 3; ctx.stroke();
    tulis("Corong", cx, c.y + 18, { u: 15, b: 700, a: "center", w: BIRU });
    // dua poros pisau
    const aktif = this.masukJml === this.items.length && this.putar < 4;
    if (aktif) this.putar += dt;
    for (const [dx, arah] of [[-42, 1], [42, -1]]) {
      ctx.save(); ctx.translate(cx + dx, gy); ctx.rotate(arah * (aktif ? waktu * 6 : 0));
      ctx.fillStyle = "#c4cddb"; ctx.beginPath();
      for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2, r = i % 2 ? 30 : 42; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
      ctx.closePath(); ctx.fill(); ctx.strokeStyle = "#6b778d"; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = "#6b778d"; ctx.beginPath(); ctx.arc(0, 0, 9, 0, 7); ctx.fill(); ctx.restore();
    }
    if (aktif && Math.random() < 0.7) this.serpih.push({ x: cx + (Math.random() - 0.5) * 60, y: gy + 40, vy: 60 + Math.random() * 60, a: Math.random() * 6 });
    const wadahY = Math.min(gy + 150, H - 190);
    for (const s of this.serpih) { if (s.y < wadahY - 8) s.y += s.vy * dt; ctx.save(); ctx.translate(s.x, s.y); ctx.rotate(s.a); ctx.fillStyle = JENIS[G.pilihan].warna; ctx.fillRect(-5, -3, 10, 6); ctx.restore(); }
    kotak(cx - 120, wadahY, 240, 30, 10, "rgba(255,255,255,.8)", BIRU);
    tulis("Penampung serpihan", cx, wadahY + 6, { u: 13, a: "center", b: 600 });
    const lepas = seret(this.items, 60);
    if (lepas) { if (dalam(c.x - 20, c.y - 40, c.w + 40, c.h + 80)) { lepas.selesai = true; this.masukJml++; bunyi("benar"); } else this.tata(); }
    for (const it of this.items) if (!it.selesai) barang(it.jenis, G.pilihan, it.x, it.y, 90);
    if (this.masukJml === this.items.length) {
      bilahProgres(W / 2 - 160, wadahY + 50, 320, this.putar / 4, this.putar < 4 ? "Mencacah…" : "Serpihan siap!");
      if (this.putar >= 4) { if (!this.done) { this.done = true; G.skor += 10; bunyi("selesai"); say("Plastik sudah jadi serpihan kecil. Berikutnya: pemanasan!"); } if (tombol(W / 2 - 110, H - 80, 220, 54, "Lanjut ke pemanas →")) lanjut(); }
    }
  },
});

// ───────────────────────── 5 · pemanasan ─────────────────────────
ADEGAN.push({
  masuk() { G.suhu = 150; this.hasil = ""; this.benar = false; say(`Tahap 4: pemanasan. Hitung suhu yang tepat untuk ${G.pilihan}, lalu atur termometernya.`); },
  gambar(dt) {
    latar(); kepala("Pemanasan", "Tiga zona pemanas melelehkan serpihan sebelum masuk ekstruder (rentang MEGURU 160–230 °C).", 3);
    const J = JENIS[G.pilihan], target = J.leleh + 60;
    const kx = Math.max(20, W / 2 - 400), ky = ATAS, kw = Math.min(420, W - 260);
    kotak(kx, ky, kw, 300, 20);
    let y = tulis(`Plastik: ${G.pilihan}`, kx + 24, ky + 20, { u: 22, b: 800, w: J.warna });
    y = tulis(`Titik leleh ${G.pilihan} ≈ ${J.leleh} °C`, kx + 24, y + 6, { u: 17 });
    y = tulis("Aturan game: suhu proses = titik leleh + 60 °C", kx + 24, y + 6, { u: 15, w: "#51607a", maks: kw - 48 });
    y = tulis(`${J.leleh} + 60 = ?`, kx + 24, y + 10, { u: 26, b: 800, w: BIRU });
    y = tulis("Batas aman MEGURU 230 °C (alarm 235 °C). PET meleleh ≈ 250 °C, itulah sebabnya PET tidak diproses.", kx + 24, y + 12, { u: 14, w: "#51607a", maks: kw - 48 });
    if (this.hasil) tulis(this.hasil, kx + 24, ky + 250, { u: 16, b: 700, w: this.benar ? "#1a8f57" : "#c23b3b", maks: kw - 48 });
    // termometer
    const tx = kx + kw + 70, ty = ATAS, th = Math.min(H - ATAS - 110, 380), min = 100, max = 260;
    const ySuhu = (t) => ty + th - (t - min) / (max - min) * th;
    kotak(tx - 18, ty - 10, 36, th + 20, 18, "rgba(255,255,255,.95)");
    kotak(tx - 8, ySuhu(G.suhu), 16, ty + th - ySuhu(G.suhu), 8, G.suhu > 230 ? "#e5484d" : "#ff8a3d");
    ctx.fillStyle = "rgba(229,72,77,.18)"; ctx.fillRect(tx - 18, ty - 10, 36, ySuhu(230) - ty + 10);
    for (let t = min; t <= max; t += 20) tulis(`${t}°`, tx + 26, ySuhu(t) - 8, { u: 12, w: kamera ? "#fff" : TINTA });
    const kenop = { x: tx, y: ySuhu(G.suhu) };
    if (P.down && Math.abs(P.x - tx) < 70 && P.y > ty - 30 && P.y < ty + th + 30) G.suhu = Math.round(Math.min(max, Math.max(min, min + (ty + th - P.y) / th * (max - min))));
    ctx.beginPath(); ctx.arc(kenop.x, kenop.y, 18, 0, 7); ctx.fillStyle = BIRU; ctx.fill(); ctx.strokeStyle = "#fff"; ctx.lineWidth = 3; ctx.stroke();
    tulis(`${G.suhu} °C`, tx, ty + th + 22, { u: 22, b: 800, a: "center", w: kamera ? "#fff" : TINTA });
    if (!this.benar && tombol(kx, ky + 320, kw, 54, `Panaskan ke ${G.suhu} °C`)) {
      if (G.suhu > 230) { this.hasil = "Terlalu panas! Melebihi batas aman 230 °C — alarm akan berbunyi."; bunyi("salah"); }
      else if (Math.abs(G.suhu - target) <= 5) { this.benar = true; G.skor += 15; this.hasil = `Tepat! ${target} °C pas untuk ${G.pilihan}.`; bunyi("selesai"); say("Zona pemanas menyala. Serpihan mulai meleleh!"); }
      else { this.hasil = G.suhu < target ? "Masih terlalu dingin, plastik belum leleh sempurna." : "Terlalu panas untuk plastik ini, bisa gosong."; G.skor = Math.max(0, G.skor - 2); bunyi("salah"); }
    }
    if (this.benar && tombol(kx, ky + 320, kw, 54, "Lanjut ke ekstruder →")) lanjut();
  },
});

// ───────────────────────── 6 · ekstrusi ─────────────────────────
const INFO_EKS = {
  corong: ["Corong (feed)", "Serpihan dari pencacah turun ke sini lalu masuk ke ulir."],
  ulir: ["Ulir (screw)", "Ulir berputar, mendorong dan mengaduk plastik leleh ke bawah menuju die."],
  pemanas: ["Pemanas 3 zona", "Tiga pita pemanas menjaga suhu 160–230 °C sepanjang tabung (barrel)."],
  die: ["Die / nozzle", "Lubang cetak di ujung ekstruder: membentuk filamen, lembaran, atau batang."],
};
ADEGAN.push({
  masuk() { this.lihat = new Set(); this.buka = null; this.kuis = false; this.jawab = null; say("Tahap 5: ekstrusi. Sentuh tanda ? di setiap bagian ekstruder untuk mempelajarinya."); },
  gambar(dt) {
    latar(); kepala("Ekstrusi", "Plastik leleh didorong ulir melalui tabung panas menuju die.", 4);
    const cx = Math.min(W * 0.35, 360), top = ATAS, h = Math.min(H - ATAS - 110, 420), bw = 90;
    // corong
    ctx.fillStyle = "rgba(255,255,255,.9)"; ctx.beginPath(); ctx.moveTo(cx - 80, top); ctx.lineTo(cx + 80, top); ctx.lineTo(cx + bw / 2, top + 60); ctx.lineTo(cx - bw / 2, top + 60); ctx.closePath(); ctx.fill();
    // tabung
    kotak(cx - bw / 2, top + 60, bw, h - 100, 10, "rgba(230,236,246,.95)", "#8fa3c4");
    // pemanas
    for (let i = 0; i < 3; i++) { const y = top + 90 + i * ((h - 150) / 3); kotak(cx - bw / 2 - 10, y, bw + 20, 22, 6, `rgba(255,${120 + 40 * Math.sin(waktu * 4 + i)},40,.85)`); }
    // ulir bergerak
    ctx.save(); ctx.beginPath(); ctx.rect(cx - bw / 2 + 6, top + 60, bw - 12, h - 100); ctx.clip();
    ctx.strokeStyle = "#5a6b88"; ctx.lineWidth = 5;
    for (let y = top + 40 - ((waktu * 40) % 30); y < top + h; y += 30) { ctx.beginPath(); ctx.moveTo(cx - bw / 2 + 8, y); ctx.lineTo(cx + bw / 2 - 8, y + 16); ctx.stroke(); }
    const lel = ctx.createLinearGradient(0, top + 60, 0, top + h - 40); lel.addColorStop(0, "rgba(0,0,0,0)"); lel.addColorStop(1, JENIS[G.pilihan].warna + "aa");
    ctx.fillStyle = lel; ctx.fillRect(cx - bw / 2, top + 60, bw, h - 100); ctx.restore();
    // die + untaian
    ctx.fillStyle = "#6b778d"; ctx.beginPath(); ctx.moveTo(cx - bw / 2, top + h - 40); ctx.lineTo(cx + bw / 2, top + h - 40); ctx.lineTo(cx + 12, top + h); ctx.lineTo(cx - 12, top + h); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = JENIS[G.pilihan].warna; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(cx, top + h); ctx.quadraticCurveTo(cx + 30 * Math.sin(waktu * 2), top + h + 50, cx + 60, top + h + 70); ctx.stroke();
    const titik = { corong: [cx + 100, top + 20], ulir: [cx + bw / 2 + 50, top + h / 2 - 40], pemanas: [cx - bw / 2 - 60, top + h / 2], die: [cx + 70, top + h - 20] };
    for (const [k, [x, y]] of Object.entries(titik)) {
      const sudah = this.lihat.has(k), hover = Math.hypot(P.x - x, P.y - y) < 26;
      ctx.beginPath(); ctx.arc(x, y, 22 + (hover ? 4 : 0) + Math.sin(waktu * 5) * 2, 0, 7); ctx.fillStyle = sudah ? "#22b573" : BIRU; ctx.fill();
      tulis(sudah ? "✓" : "?", x, y - 12, { u: 22, b: 800, a: "center", w: "#fff" });
      if (hover && P.tekan) { this.buka = k; this.lihat.add(k); bunyi("klik"); }
    }
    const px = cx + 170, pw = Math.min(460, W - px - 30);
    if (this.buka && !this.kuis) {
      kotak(px, top, pw, 150, 18);
      tulis(INFO_EKS[this.buka][0], px + 22, top + 18, { u: 20, b: 800, w: BIRU });
      tulis(INFO_EKS[this.buka][1], px + 22, top + 54, { u: 16, maks: pw - 44 });
    }
    tulis(`${this.lihat.size}/4 bagian dipelajari`, px, top + 170, { u: 15, b: 600, w: kamera ? "#fff" : TINTA });
    if (this.lihat.size === 4 && !this.kuis && tombol(px, top + 200, Math.min(pw, 300), 50, "Kuis singkat →")) { this.kuis = true; say("Satu pertanyaan dulu sebelum mencetak!"); }
    if (this.kuis) {
      kotak(px, top, pw, 330, 18);
      tulis("Apa tugas ulir (screw) di ekstruder?", px + 22, top + 18, { u: 18, b: 700, maks: pw - 44 });
      const opsi = [["Mendorong dan mengaduk plastik leleh menuju die", true], ["Mencuci plastik dari kotoran", false], ["Menimbang produk akhir", false]];
      opsi.forEach(([t, b], i) => {
        if (this.jawab === true) return;
        if (tombol(px + 22, top + 80 + i * 66, pw - 44, 54, t, { utama: false, u: 15 })) {
          if (b) { this.jawab = true; G.skor += 10; bunyi("selesai"); say("Betul! Ulir mendorong plastik leleh ke die."); } else { this.jawab = false; G.skor = Math.max(0, G.skor - 2); bunyi("salah"); say("Belum tepat, coba lagi!"); }
        }
      });
      if (this.jawab === true && tombol(px + 22, top + 120, pw - 44, 56, "Lanjut ke pencetakan →")) lanjut();
    }
  },
});

// ───────────────────────── 7 · pencetakan (dalgona) ─────────────────────────
function bentukTitik(nama, n, r) {
  const t = [];
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2;
    let x, y;
    if (nama === "bintang") {   // poligon 10 sudut, titik dibagi rata per sisi
      const sisi = Math.floor(i / (n / 10)), k = (i % (n / 10)) / (n / 10);
      const sudut = (j) => -Math.PI / 2 + j * Math.PI / 5, rad = (j) => (j % 2 ? r * 0.45 : r);
      const ax = Math.cos(sudut(sisi)) * rad(sisi), ay = Math.sin(sudut(sisi)) * rad(sisi);
      const bx = Math.cos(sudut(sisi + 1)) * rad(sisi + 1), by = Math.sin(sudut(sisi + 1)) * rad(sisi + 1);
      x = ax + (bx - ax) * k; y = ay + (by - ay) * k;
    }
    else if (nama === "hati") { const s = a; x = r * 0.06 * 16 * Math.sin(s) ** 3; y = -r * 0.06 * (13 * Math.cos(s) - 5 * Math.cos(2 * s) - 2 * Math.cos(3 * s) - Math.cos(4 * s)); }
    else if (nama === "daun") { x = r * 0.55 * Math.sin(a) * Math.abs(Math.sin(a)) ** 0.2; y = -r * Math.cos(a); }
    else { x = r * Math.cos(a); y = r * 0.8 * Math.sin(a); }   // oval
    t.push({ x, y, kena: false });
  }
  return t;
}
const BENTUK = [["bintang", "Bintang"], ["hati", "Hati"], ["daun", "Daun"], ["oval", "Oval"]];
const WARNA = [["#2f7bff", "Biru"], ["#22b573", "Hijau"], ["#ff8a3d", "Oranye"], ["#ff6fa3", "Merah muda"]];
ADEGAN.push({
  masuk() { this.fase = "pilih"; G.warna = JENIS[G.pilihan].warna; this.isi = 0; G.retak = 0; say("Tahap 6: pencetakan. Pilih bentuk dan warna gantungan kunci yang mau dicetak!"); },
  gambar(dt) {
    latar(); kepala("Pencetakan", "Plastik leleh keluar dari die dan dibentuk. Di game ini kita mencetak gantungan kunci ala dalgona.", 5);
    const cx = W / 2, cy = Math.max(ATAS + 170, H / 2 + 50), r = Math.min(150, H / 4);
    if (this.fase === "pilih") {
      const w = 130, x0 = cx - (w + 12) * 2 + 6;
      tulis("Bentuk", cx, ATAS, { u: 18, b: 700, a: "center", w: kamera ? "#fff" : TINTA });
      BENTUK.forEach(([k, n], i) => { if (tombol(x0 + i * (w + 12), ATAS + 30, w, 50, n, { utama: G.bentuk === k })) G.bentuk = k; });
      tulis("Warna", cx, ATAS + 100, { u: 18, b: 700, a: "center", w: kamera ? "#fff" : TINTA });
      WARNA.forEach(([c, n], i) => {
        const x = x0 + i * (w + 12) + w / 2, y = ATAS + 155, pilih = G.warna === c;
        ctx.beginPath(); ctx.arc(x, y, pilih ? 30 : 24, 0, 7); ctx.fillStyle = c; ctx.fill(); if (pilih) { ctx.strokeStyle = "#fff"; ctx.lineWidth = 4; ctx.stroke(); }
        tulis(n, x, y + 36, { u: 13, a: "center", w: kamera ? "#fff" : TINTA });
        if (Math.hypot(P.x - x, P.y - y) < 30 && P.tekan) { G.warna = c; bunyi("klik"); }
      });
      if (tombol(cx - 120, ATAS + 250, 240, 56, "Tuang plastik leleh →")) { this.fase = "tuang"; this.titik = bentukTitik(G.bentuk, 120, r * 0.72); say("Plastik leleh dituang ke cetakan…"); }
      return;
    }
    // cakram dalgona
    if (this.fase === "tuang") { this.isi = Math.min(1, this.isi + dt * 0.6); if (this.isi >= 1) { this.fase = "keruk"; say("Sekarang cubit dan telusuri garis putus-putus pelan-pelan untuk mengeruk bentuknya!"); } }
    ctx.beginPath(); ctx.arc(cx, cy, r * this.isi, 0, 7); ctx.fillStyle = G.warna; ctx.fill();
    ctx.beginPath(); ctx.arc(cx, cy, r * this.isi, 0, 7); ctx.strokeStyle = "rgba(255,255,255,.5)"; ctx.lineWidth = 4; ctx.stroke();
    ctx.strokeStyle = JENIS[G.pilihan].warna; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(cx, ATAS); ctx.lineTo(cx, cy - r * this.isi); if (this.fase === "tuang") ctx.stroke();
    if (this.fase === "tuang") return;
    let kena = 0;
    for (const t of this.titik) {
      const x = cx + t.x, y = cy + t.y;
      if (P.down && !t.kena && Math.hypot(P.x - x, P.y - y) < 18) { t.kena = true; }
      if (t.kena) kena++;
      ctx.beginPath(); ctx.arc(x, y, t.kena ? 4 : 2.5, 0, 7); ctx.fillStyle = t.kena ? "#ffffff" : "rgba(255,255,255,.75)"; ctx.fill();
    }
    if (this.fase === "keruk" && P.down && Math.hypot(P.x - cx, P.y - cy) < r) {
      const dekat = Math.min(...this.titik.map((t) => Math.hypot(P.x - cx - t.x, P.y - cy - t.y)));
      if (dekat > 40 && waktu - (this.tRetak || 0) > 0.6) { this.tRetak = waktu; G.retak++; bunyi("salah"); say("Hati-hati, jangan keluar dari garis — cetakannya bisa retak!"); }
    }
    const progres = kena / this.titik.length;
    bilahProgres(cx - 160, cy + r + 24, 320, progres, `Kerukan ${Math.round(progres * 100)}% · retak ${G.retak}`);
    if (progres > 0.9 && this.fase === "keruk") { this.fase = "jadi"; G.skor += Math.max(5, 20 - G.retak * 3); bunyi("selesai"); say("Gantungan kunci jadi! Ayo timbang hasilnya."); }
    if (this.fase === "jadi" && tombol(cx - 120, cy + r + 70, 240, 54, "Timbang hasilnya →")) lanjut();
  },
});

// ───────────────────────── 8 · penimbangan ─────────────────────────
function gantungan(x, y, r, s = 1) {
  const t = bentukTitik(G.bentuk, 120, r);
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.beginPath(); t.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y))); ctx.closePath();
  ctx.fillStyle = G.warna; ctx.fill(); ctx.strokeStyle = "rgba(255,255,255,.7)"; ctx.lineWidth = 3; ctx.stroke();
  const atas = t.reduce((m, p) => (p.y < m.y ? p : m), t[0]);
  ctx.beginPath(); ctx.arc(atas.x, atas.y - 14, 12, 0, 7); ctx.strokeStyle = "#c0c8d6"; ctx.lineWidth = 5; ctx.stroke();
  ctx.restore();
}
ADEGAN.push({
  masuk() { this.item = { x: 160, y: H / 2 }; this.taruh = false; G.berat = { bintang: 9, hati: 12, daun: 10, oval: 13 }[G.bentuk] + Math.round(Math.random() * 2); say("Tahap 7: penimbangan. Seret gantungan kunci ke atas timbangan."); },
  gambar(dt) {
    latar(); kepala("Penimbangan", "Hasil ditimbang (load cell) dan beratnya tercatat di aplikasi MEGURU untuk setiap batch.", 6);
    const tx = W / 2 + 120, ty = H / 2 + 60;
    kotak(tx - 130, ty, 260, 90, 18, "rgba(255,255,255,.95)", BIRU);
    kotak(tx - 100, ty + 18, 200, 50, 10, "#0d1f3d");
    tulis(this.taruh ? `${G.berat} g` : "0 g", tx, ty + 26, { u: 28, b: 800, a: "center", w: "#7fd0ff" });
    kotak(tx - 150, ty - 14, 300, 14, 7, "#c4cddb");
    if (!this.taruh) {
      const lepas = seret([this.item], 70);
      if (lepas) { if (Math.abs(P.x - tx) < 160 && P.y < ty + 20 && P.y > ty - 160) { this.taruh = true; bunyi("benar"); G.skor += 5; say(`Beratnya ${G.berat} gram. Data tercatat di aplikasi MEGURU!`); } }
      gantungan(this.item.x, this.item.y, 60);
    } else {
      gantungan(tx, ty - 70, 60);
      kotak(40, H / 2 - 60, Math.min(360, W / 2 - 160), 150, 18);
      tulis("Catatan batch", 62, H / 2 - 42, { u: 18, b: 800, w: BIRU });
      tulis(`Plastik: ${G.pilihan} · Suhu: ${JENIS[G.pilihan].leleh + 60} °C`, 62, H / 2 - 10, { u: 15 });
      tulis(`Produk: gantungan kunci ${G.bentuk} · ${G.berat} g`, 62, H / 2 + 16, { u: 15 });
      if (tombol(62, H / 2 + 44, 220, 46, "Selesai →")) lanjut();
    }
  },
});

// ───────────────────────── 9 · akhir ─────────────────────────
ADEGAN.push({
  masuk() { megu.classList.add("lambai"); bunyi("selesai"); say("Terima kasih!!! Kamu sudah mengubah sampah plastik jadi barang berguna bersama MEGURU. Sampai jumpa lagi!"); this.konfeti = Array.from({ length: 90 }, () => ({ x: Math.random() * W, y: -Math.random() * H, v: 60 + Math.random() * 120, c: WARNA[Math.floor(Math.random() * 4)][0], a: Math.random() * 6 })); },
  gambar(dt) {
    latar();
    for (const k of this.konfeti) { k.y += k.v * dt; k.a += dt * 3; if (k.y > H) k.y = -10; ctx.save(); ctx.translate(k.x, k.y); ctx.rotate(k.a); ctx.fillStyle = k.c; ctx.fillRect(-5, -3, 10, 6); ctx.restore(); }
    const w = Math.min(520, W - 40), x = (W - w) / 2, y = Math.max(30, H / 2 - 230);
    kotak(x, y, w, 420, 26);
    tulis("Terima kasih!", W / 2, y + 26, { u: 40, b: 800, a: "center", w: BIRU });
    gantungan(W / 2, y + 160, 55);
    const bintang = G.skor >= 110 ? 3 : G.skor >= 80 ? 2 : 1;
    tulis("★".repeat(bintang) + "☆".repeat(3 - bintang), W / 2, y + 240, { u: 34, a: "center", w: "#f5b400" });
    tulis(`Skor ${G.skor} · ${G.pilihan} · ${G.berat} g`, W / 2, y + 290, { u: 18, b: 600, a: "center" });
    if (tombol(x + 60, y + 340, w - 120, 54, "Main lagi")) ke(1);
  },
});

// ───────────────────────── loop ─────────────────────────
let tLalu = performance.now();
function frame(t) {
  const dt = Math.min(0.05, (t - tLalu) / 1000); tLalu = t; waktu += dt;
  inputFrame();
  ctx.clearRect(0, 0, W, H);
  adegan.gambar(dt);
  kursor();
  requestAnimationFrame(frame);
}
ke(0);
requestAnimationFrame(frame);

// kait uji otomatis (hanya dengan ?uji=1)
if (new URLSearchParams(location.search).has("uji")) window.__uji = { ke, G, ADEGAN, P, get adegan() { return adegan; } };
