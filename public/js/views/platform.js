// Halaman Platform — pengenalan aplikasi MEGURU bergaya produk enterprise
import { state } from "../store.js";
import { esc } from "../ui.js";
import { icon } from "../ui.js";
import { mount, ico3d } from "./_site.js";

// tangkapan layar aplikasi baru (Playwright, mode demo) — dibuat ulang oleh tools/qa_mobile.py
const app = (n) => `assets/app2/screens/${n}.webp`;

const FITUR = [
  ["gauge", "Monitoring real-time", "Status mesin, suhu tiga zona, RPM shredder, level hopper, dan berat produk diperbarui tiap beberapa detik langsung dari ESP32."],
  ["control", "Kontrol jarak jauh", "Mulai batch, jeda, hentikan, atur suhu target dan kecepatan ekstruder, atau muat resep proses yang tersimpan."],
  ["battery", "Neraca energi", "Produksi panel surya, kondisi baterai, dan konsumsi PLN terpisah, lengkap dengan riwayat 24 jam dan 7 hari."],
  ["bell", "Peringatan & perawatan", "Overheat, shredder macet, hopper kosong, baterai lemah, serta jadwal servis berbasis jam operasi mesin."],
  ["leaf", "Laporan dampak", "Plastik terselamatkan, CO₂e dihindari, nilai ekonomi produk, dan skor sirkularitas yang bisa dibagikan."],
  ["shield", "Peran & keamanan", "Admin, operator, dan viewer dengan aturan keamanan Firestore per peran — kontrol mesin hanya untuk yang berwenang."]
];

const LAYAR = [
  ["dashboard", "Dashboard", "Status, suhu, energi, alur tujuh tahap"],
  ["control", "Kontrol", "Panel LCD, resep, dan stop darurat"],
  ["energy", "Energi surya", "Aliran daya panel → baterai → beban"],
  ["alerts", "Notifikasi", "Riwayat peringatan & tindak lanjut"],
  ["guide", "Panduan plastik", "Kode resin 1–7 dan kesesuaiannya"],
  ["impact", "Dampak CE 5.0", "Plastik terselamatkan, CO₂e, nilai ekonomi"]
];

const PERAN = [
  ["AD", "Admin", "Seluruh fitur, kelola peran pengguna, hapus data"],
  ["OP", "Operator", "Kontrol mesin, catat batch, kelola resep & perawatan"],
  ["VW", "Viewer", "Melihat monitoring, produksi, dan laporan dampak"]
];

const TEKNIS = [
  ["Antarmuka", "PWA — HTML, CSS, JavaScript native; dapat di-install di Android & desktop"],
  ["Autentikasi", "Firebase Auth — email/password dan Google"],
  ["Basis data", "Cloud Firestore dengan aturan keamanan berbasis peran"],
  ["Hosting", "Firebase Hosting + service worker (mode offline)"],
  ["Perangkat", "ESP32-S3, termokopel tipe K, load cell HX711, sensor arus INA219"],
  ["Visual 3D", "Model & render Blender; penampil three.js"],
  ["Latensi target", "< 3 detik dari mesin ke layar aplikasi"]
];

export default function platform(el) {
  const masuk = state.user
    ? `<a class="btn btn-brand" href="#/dashboard">${icon("dashboard", 18)} Buka dashboard</a>`
    : `<a class="btn btn-brand" href="#/login">Coba aplikasinya ${icon("play", 16)}</a>`;

  const content = `
    <section class="s-head">
      <span class="s-head-ico">${ico3d("phone", "lg", "", true)}</span>
      <span class="s-label"><span class="pulse"></span>Platform · v2.0</span>
      <h1 style="padding-right:92px">Ruang kendali mesin daur ulang, <em>di dalam saku.</em></h1>
      <p>Satu aplikasi untuk memantau proses, mengendalikan mesin, mencatat produksi, dan melaporkan dampak lingkungan — tetap terbuka saat offline.</p>
      <div class="s-actions">${masuk}<button class="btn" type="button" data-scroll="arsitektur">${icon("cad", 18)} Arsitektur</button></div>
      <dl class="s-stats">
        <div><dt>&lt;3<small>dtk</small></dt><dd>latensi target</dd></div>
        <div><dt>3<small>peran</small></dt><dd>admin · operator · viewer</dd></div>
        <div><dt>17<small>layar</small></dt><dd>modul aplikasi</dd></div>
      </dl>
    </section>

    <section class="s-sec" id="layar">
      <div class="s-sec-head rv"><span class="s-label">01 · Antarmuka</span>
        <h2>Layar yang dipakai <em>setiap hari</em>.</h2>
        <p>Diambil langsung dari aplikasi saat simulator digital twin berjalan.</p></div>
      <div class="s-shots">
        ${LAYAR.map(([f, t, d]) => `
          <figure><img src="${app(f)}" alt="Layar ${esc(t)}" loading="lazy" width="390" height="844">
            <figcaption><b>${esc(t)}</b>${esc(d)}</figcaption></figure>`).join("")}
      </div>
    </section>

    <section class="s-sec" id="fitur">
      <div class="s-sec-head rv"><span class="s-label">02 · Kemampuan</span>
        <h2>Semua yang dibutuhkan untuk <em>satu lini daur ulang</em>.</h2></div>
      <div class="s-feats">
        ${FITUR.map(([i, t, d], k) => `
          <article class="s-feat rv" style="--d:${(k % 3) * 70}ms">${ico3d(i, "md")}
            <div><span class="idx">${String(k + 1).padStart(2, "0")}</span><h3>${t}</h3><p>${d}</p></div></article>`).join("")}
      </div>
    </section>

    <section class="s-sec" id="arsitektur">
      <div class="s-sec-head rv"><span class="s-label">03 · Arsitektur</span>
        <h2>Dari sensor ke layar, <em>satu jalur data</em>.</h2>
        <p>Perintah aplikasi ditulis ke Firestore dan dieksekusi ESP32; telemetri kembali di jalur yang sama.</p></div>
      <div class="s-flowcards">
        ${[["gauge", "Sensor mesin", "Termokopel tipe K, load cell HX711, sensor arus INA219."],
           ["control", "ESP32-S3", "Kontrol & akuisisi; menggerakkan SSR heater dan driver motor."],
           ["co2", "Firebase", "Auth + Firestore: status live, telemetri, batch, resep, aturan per peran."],
           ["phone", "Aplikasi PWA", "Menampilkan data, mengirim perintah, menyimpan salinan offline."]]
          .map(([i, t, d], k) => `<article class="s-feat rv" style="--d:${k * 70}ms">${ico3d(i, "md")}<div><span class="idx">LANGKAH ${k + 1}</span><h3>${t}</h3><p>${d}</p></div></article>`).join("")}
      </div>
    </section>

    <section class="s-sec" id="peran">
      <div class="s-sec-head rv"><span class="s-label">04 · Tata kelola</span>
        <h2>Kontrol mesin bukan untuk <em>semua orang</em>.</h2>
        <p>Pengguna baru berperan operator; admin dapat menurunkannya menjadi viewer. Aturan ditegakkan di server lewat Firestore rules.</p></div>
      <article class="card rv"><ul class="s-people" style="margin:0">
        ${PERAN.map(([a, n, d]) => `<li><span class="av">${a}</span><div><b>${n}</b><small>${d}</small></div></li>`).join("")}
      </ul></article>
      <article class="card rv" style="margin-top:14px">
        <div class="eyebrow" style="margin-bottom:6px">Spesifikasi teknis</div>
        <dl class="s-dl">${TEKNIS.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>
      </article>
    </section>

    <section class="s-sec" id="integrasi">
      <div class="s-sec-head rv"><span class="s-label">05 · Integrasi mesin</span>
        <h2>Siap dihubungkan ke <em>perangkat keras</em>.</h2>
        <p>Selama firmware belum terpasang, aplikasi menjalankan digital twin: mesin virtual yang mengeksekusi perintah dan menghasilkan telemetri seperti mesin sungguhan.</p></div>
      <div class="s-steps">
        ${[["Menulis perintah", "Aplikasi menyimpan perintah (start, jeda, suhu, stop darurat) pada dokumen mesin.", "phone"],
           ["Firmware mengeksekusi", "ESP32 membaca perintah baru, menjalankannya, lalu menandai waktu eksekusi.", "control"],
           ["Telemetri kembali", "Status, suhu, energi, dan batch ditulis balik dan tampil di semua perangkat.", "chart"]]
          .map(([t, d, i], k) => `<div class="s-step rv"><div class="node"><img src="assets/app2/icons/${i}.webp" alt="" loading="lazy"><i>${k + 1}</i></div><div><b>${t}</b><span>${d}</span></div></div>`).join("")}
      </div>
    </section>

    <section class="s-cta rv">
      ${ico3d("control", "lg", "", true)}
      <h2>Jalankan <em>simulatornya</em> sekarang.</h2>
      <p>Masuk, aktifkan simulasi, lalu mulai batch pertama — tidak perlu mesin fisik untuk mencoba seluruh alurnya.</p>
      <div class="s-actions">${masuk}<a class="btn" href="#/mesin">Mesin 3D</a></div>
    </section>`;

  return mount(el, "#/platform", content);
}
