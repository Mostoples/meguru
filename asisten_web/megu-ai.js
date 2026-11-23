// Megu AI — asisten suara real-time MEGURU (Gemini Live lewat Firebase AI Logic, tanpa server).
// Mode suara: percakapan dua arah real-time (bisa dipotong/diinterupsi), transkrip ditampilkan.
// Mode teks: chat biasa (Gemini) bila mikrofon tidak tersedia atau pengguna lebih suka mengetik.
// Pengetahuan: umum (seperti Gemini) + fakta MEGURU terverifikasi + status mesin live (fungsi get_status_mesin).
import { initializeApp, getApps } from "https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js";
import { getAI, getGenerativeModel, GoogleAIBackend, Schema }
  from "https://www.gstatic.com/firebasejs/13.4.0/firebase-ai.js";
import { getAuth } from "https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js";
import { initializeAppCheck, ReCaptchaEnterpriseProvider } from "https://www.gstatic.com/firebasejs/13.4.0/firebase-app-check.js";
import { getFirestore, doc, getDoc } from "https://www.gstatic.com/firebasejs/13.4.0/firebase-firestore.js";

// Live API (suara native Gemini) dimatikan sampai nama model Live untuk proyek ini diketahui (uji 2026-11-19: semua nama ditolak).
// Selama null, mode suara = pengenalan suara browser -> Gemini (streaming) -> suara browser.
export const MODEL_SUARA = null;
// model teks berurutan: lite paling cepat untuk suara (uji 2026-11-19: ±2 dtk); bila sibuk/hilang, pindah ke berikutnya
export const MODEL_TEKS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"];
const PINDAH = /404|not found|no longer available|not supported|500|503|429|high demand|overloaded|unavailable|RESOURCE_EXHAUSTED/i;

const app = getApps()[0] || initializeApp({
  apiKey: "AIzaSyCIMDIr2mm-06XMYG0yn2BZ2icAECBGRGA",
  authDomain: "meguru-id.firebaseapp.com",
  projectId: "meguru-id",
  storageBucket: "meguru-id.firebasestorage.app",
  messagingSenderId: "483825973652",
  appId: "1:483825973652:web:eacf2077531cb55391b781",
});
// App Check (reCAPTCHA Enterprise / Fraud Defense): hanya situs MEGURU asli yang boleh memakai kuota Gemini
export const RECAPTCHA_SITE_KEY = "6LeYdCcuAAAAAEyrwHD1qsyZb3qiTPAMcnWdw6L_";
try { initializeAppCheck(app, { provider: new ReCaptchaEnterpriseProvider(RECAPTCHA_SITE_KEY), isTokenAutoRefreshEnabled: true }); }
catch (e) { console.warn("App Check:", e.message); }   // sudah diinisialisasi
const ai = getAI(app, { backend: new GoogleAIBackend() });

// ───────────────────────── pengetahuan ─────────────────────────
export const INSTRUKSI = `Kamu adalah Megu, maskot dan asisten suara MEGURU — robot kecil berbentuk menara MEGURU dengan topi panel surya.
Gaya: ramah, cerdas, ringkas, seperti asisten Gemini. Jawab dalam bahasa yang dipakai pengguna (default bahasa Indonesia; bila pengguna berbahasa Inggris, jawab bahasa Inggris).
Untuk percakapan suara: jawab singkat 1–3 kalimat yang enak didengar, tanpa daftar panjang atau simbol; tawarkan penjelasan lebih detail bila perlu.
Kamu boleh menjawab pertanyaan umum apa pun (sains, pelajaran, sehari-hari) dengan pengetahuan umummu, seperti asisten AI biasa.
Untuk hal tentang MEGURU, pakai HANYA fakta di bawah. Jika ditanya angka atau hal MEGURU yang tidak ada di fakta, katakan belum ada datanya — jangan mengarang.
Jangan pernah mengklaim hasil uji: prototipe fisik belum dibangun dan uji lapangan baru direncanakan. Angka target bukan hasil.
Untuk pertanyaan tentang kondisi mesin saat ini (suhu, energi, status, berat, hopper), panggil fungsi get_status_mesin. Data itu berasal dari digital twin/simulator selama mesin asli belum terhubung — sebutkan itu. Jika fungsi mengembalikan error, sampaikan isinya apa adanya (mis. minta pengguna login dulu di aplikasi MEGURU), jangan menebak penyebab lain.

FAKTA MEGURU (terverifikasi):
- Nama lengkap: Smart Solar-Powered Multi-Stage Plastic Recycling Machine for Upcycled Products Based on a Circular Economy 5.0 Framework. Arti "meguru" (bahasa Jepang): berputar/bersirkulasi.
- Tim: SMA Negeri 4 Surakarta (Gisela Illyana Antonetta Putri, Rachel Putri Donna Maheswari, Danurdara Nunggal Widura, Rashya Putra Daniata Alifianantangguh, Febriano Cahya Immanuel) dan SMA Negeri 1 Surakarta (Maria Cinta Ekaristi W.A.), didampingi Mersif Academy.
- Desain final MEGURU B2: menara vertikal tertutup berkasing putih dengan garis cahaya biru. Alas 760 × 680 mm (0,52 m², sekitar sepertiga tata letak horizontal), tinggi tutup 1,96 m, ±2,5 m dengan kanopi surya. Kapasitas ±5 kg serpihan per batch.
- Tujuh tahap: 1 pemuatan bahan (plastik dipilah & dimasukkan ke hopper), 2 pra-pencucian (semprotan 5 nosel, tangki 60 L, pompa 120 W), 3 pencacahan (pencacah dua poros, pisau SKD-11 tebal 5 mm, motor 750 W 60–75 rpm, serpihan ±5 mm), 4 pemanasan (3 zona pemanas 160–230 °C), 5 ekstrusi (barrel Ø25 × 490 mm, ulir L/D 20, motor DC 370 W 10–60 rpm), 6 pencetakan lewat die tukar cepat, 7 penimbangan (load cell 5 kg + HX711, resolusi 1 g).
- Produk: filamen 3D print 1,75 mm, lembaran 100 × 3 mm, batang Ø20 mm. Penarik roller + stepper NEMA17, spool 1 kg.
- Plastik yang diproses: HDPE, LDPE, PP (PS terbatas). PET TIDAK diproses karena meleleh sekitar 250 °C, di atas batas 230 °C; pemanas mati otomatis di atas 235 °C. PET disetor ke bank sampah.
- Energi: 2 panel surya 300 Wp (total 600 Wp), baterai LiFePO4 24 V 100 Ah (2,4 kWh), MPPT 40 A, inverter hybrid 2 kW; listrik PLN hanya cadangan saat baterai di bawah 20%. Beban terpasang ±2,2 kW (pemanas dan pencacah 74%), puncak ±1,9 kW disangga baterai.
- Kontrol & IoT: ESP32-S3, layar sentuh 4,3 inci, termokopel tipe K per zona, sensor arus/tegangan, sensor level ultrasonik, emergency stop. Aplikasi web (PWA) di Firebase: dashboard suhu, energi surya/baterai/PLN, kontrol start/pause/e-stop, resep, riwayat batch, ekspor CSV, peran admin/operator/viewer. Digital twin menggantikan ESP32 sampai mesin dibangun.
- Circular Economy 5.0: skor sirkularitas di aplikasi = rendemen 40% + porsi energi surya 40% + variasi produk 20%.
- Status: desain, render 3D, aplikasi, dan RAB sudah ada; prototipe fisik dan uji lapangan (4 minggu di TPS3R/bank sampah bersama DLH) direncanakan. Target uji: ≥20 kg/hari, rendemen ≥85%, porsi energi surya siang ≥60%, diameter filamen 1,75 ± 0,05 mm, nol insiden.
- Latar: hanya 9% sampah plastik dunia didaur ulang pada 2019 dan sampah plastik dunia 353 juta ton pada 2019 (OECD, 2022); plastik 18,5% sampah rumah tangga yang dilaporkan di Indonesia (SIPSN KLHK, 2023).
- Ada game AR MEGURU di meguru-id.web.app/game untuk belajar 7 tahap mesin.`;

const ALAT = [{
  functionDeclarations: [{
    name: "get_status_mesin",
    description: "Membaca status mesin MEGURU saat ini: status, tahap proses, suhu tiap zona, energi surya/baterai/PLN, level hopper, berat produk, dan total produksi.",
    parameters: Schema.object({ properties: {} }),
  }],
}];

async function statusMesin() {
  const user = getAuth(app).currentUser;
  if (!user) return { error: "Pengguna belum login di aplikasi MEGURU, jadi status mesin tidak bisa dibaca. Minta pengguna login dulu." };
  try {
    const s = await getDoc(doc(getFirestore(app), "machines", "meguru-01"));
    if (!s.exists()) return { error: "Data mesin belum ada." };
    const d = s.data();
    const pilih = ["status", "stage", "temps", "solar", "battery", "gridPower", "hopperLevel", "weight", "totals", "mode", "updatedAt"];
    const out = { sumber: "digital twin / simulator (mesin asli belum terhubung)" };
    for (const k of pilih) if (d[k] !== undefined) out[k] = d[k]?.toDate ? d[k].toDate().toISOString() : d[k];
    return out;
  } catch (e) {
    return { error: "Gagal membaca status mesin: " + (e.code || e.message) };
  }
}
async function jalankanFungsi(calls) {
  const c = calls[0];
  const hasil = c.name === "get_status_mesin" ? await statusMesin() : { error: "fungsi tidak dikenal" };
  return { id: c.id, name: c.name, response: hasil };
}

// ───────────────────────── sesi ─────────────────────────
const Rekam = window.SpeechRecognition || window.webkitSpeechRecognition;
export const bisaSuara = !!Rekam && "speechSynthesis" in window;
const bahasaInggris = (t) => /\b(the|is|are|what|how|you|and|of|to)\b/i.test(t) && !/\b(yang|dan|di|ini|itu|apa|bagaimana)\b/i.test(t);
function suaraUntuk(lang) {
  const vs = speechSynthesis.getVoices();
  return vs.find((v) => v.lang?.toLowerCase().startsWith(lang) && /natural|online|google/i.test(v.name)) || vs.find((v) => v.lang?.toLowerCase().startsWith(lang));
}

// ev: { status(s), dengar(teks, final), jawab(teks, final), galat(e) }
export class MeguAI {
  constructor(ev = {}) { this.ev = ev; this.chat = null; this.modelAktif = null; this.aktif = false; this.rekam = null; this.bicara = false; }

  // ── chat teks (streaming) dengan pemanggilan fungsi status mesin ──
  _chat(riwayat = []) {
    this.modelAktif ||= MODEL_TEKS[0];
    this.chat ||= getGenerativeModel(ai, { model: this.modelAktif, systemInstruction: INSTRUKSI, tools: ALAT }).startChat({ history: riwayat });
    return this.chat;
  }

  // kirim pertanyaan; ucapkanBagian(kalimat) dipanggil per kalimat agar suara bisa mulai lebih cepat.
  // Model sibuk/tidak ada -> pindah ke model berikutnya dengan riwayat percakapan yang sama.
  async tanya(teks, ucapkanBagian) {
    this.ev.status?.("berpikir");
    for (let coba = 0; coba < MODEL_TEKS.length; coba++) {
      const chat = this._chat();
      const riwayat = await chat.getHistory().catch(() => []);
      let jawaban = "", sisa = "", sudahBicara = false;
      const alir = async (isi) => {
        const r = await chat.sendMessageStream(isi);
        for await (const c of r.stream) {
          const t = c.text?.() || "";
          if (!t) continue;
          jawaban += t; sisa += t;
          this.ev.jawab?.(jawaban, false);
          const m = sisa.match(/^([\s\S]*?[.!?])(\s+[\s\S]*)?$/);
          if (m && ucapkanBagian) { ucapkanBagian(m[1].trim()); sudahBicara = true; sisa = m[2] || ""; }
        }
        return r.response;
      };
      try {
        let resp = await alir(teks);
        for (let i = 0; i < 3; i++) {
          const calls = resp.functionCalls?.();
          if (!calls?.length) break;
          const fr = await jalankanFungsi(calls);
          resp = await alir([{ functionResponse: { name: fr.name, response: fr.response } }]);
        }
        if (sisa.trim() && ucapkanBagian) ucapkanBagian(sisa.trim());
        this.ev.jawab?.(jawaban, true);
        return jawaban;
      } catch (e) {
        if (sudahBicara || !PINDAH.test(String(e.message))) throw e;
        const i = MODEL_TEKS.indexOf(this.modelAktif);
        this.modelAktif = MODEL_TEKS[(i + 1) % MODEL_TEKS.length];
        this.chat = null; this._chat(riwayat);
        console.warn("Megu: pindah model ke", this.modelAktif, "-", String(e.message).slice(0, 120));
      }
    }
    throw new Error("Semua model Gemini sedang sibuk (high demand). Coba lagi sebentar.");
  }

  async kirimTeks(teks, bacakan = true) {
    this.ev.dengar?.(teks, true);
    const ucap = bacakan && "speechSynthesis" in window ? (k) => this._ucap(k) : null;
    await this.tanya(teks, ucap);
    if (!this.bicara) this.ev.status?.(this.aktif ? "mendengar" : "siap");
  }

  // ── suara keluar (browser) ──
  _ucap(kalimat) {
    const u = new SpeechSynthesisUtterance(kalimat.replace(/[*_#`]/g, ""));
    u.lang = bahasaInggris(kalimat) ? "en-US" : "id-ID";
    const v = suaraUntuk(u.lang.slice(0, 2).toLowerCase()); if (v) u.voice = v;
    u.rate = 1.05;
    u.onstart = () => { this.bicara = true; this.ev.status?.("bicara"); try { this.rekam?.stop(); } catch { /* sudah berhenti */ } };
    u.onend = () => {
      if (speechSynthesis.pending || speechSynthesis.speaking) return;
      this.bicara = false;
      this.ev.status?.(this.aktif ? "mendengar" : "siap");
      if (this.aktif) this._dengar();   // lanjut mendengar setelah Megu selesai bicara
    };
    speechSynthesis.speak(u);
  }
  potong() { speechSynthesis.cancel(); this.bicara = false; }

  // ── suara masuk (browser) ──
  _dengar() {
    if (!this.aktif || this.bicara) return;
    const r = new Rekam();
    r.lang = "id-ID"; r.interimResults = true; r.continuous = false; r.maxAlternatives = 1;
    let final = "";
    r.onresult = (e) => {
      let sementara = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) final += e.results[i][0].transcript; else sementara += e.results[i][0].transcript;
      }
      this.ev.dengar?.((final + sementara).trim(), false);
    };
    r.onerror = (e) => { if (e.error === "not-allowed") { this.aktif = false; this.ev.galat?.({ name: "NotAllowedError" }); } };
    r.onend = async () => {
      this.rekam = null;
      const t = final.trim();
      if (!this.aktif) return;
      if (!t) return this.bicara ? null : this._dengar();   // diam: dengarkan lagi
      this.ev.dengar?.(t, true);
      try { await this.tanya(t, (k) => this._ucap(k)); }
      catch (e) { this.ev.galat?.(e); }
      if (!this.bicara && this.aktif) { this.ev.status?.("mendengar"); this._dengar(); }
    };
    this.rekam = r;
    try { r.start(); this.ev.status?.("mendengar"); } catch { /* sudah berjalan */ }
  }

  async mulaiSuara() {
    if (!bisaSuara) throw Object.assign(new Error("Browser ini belum mendukung percakapan suara. Pakai Chrome/Edge, atau ketik pertanyaan."), { name: "TidakDidukung" });
    this.aktif = true;
    this._dengar();
  }

  async berhenti() {
    this.aktif = false;
    try { this.rekam?.abort(); } catch { /* sudah berhenti */ }
    this.potong();
    this.ev.status?.("siap");
  }
}
