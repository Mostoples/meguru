// MEGURU · kerangka halaman publik bergaya aplikasi ponsel (AQUENT): app bar, navigasi bawah
// berikon 3D, latar bergerak (loop Blender), reveal saat digulir, lightbox, penghitung angka.
// Semua citra 3D di assets/app2/ dirender lewat Blender CLI (cad/blender/app_assets/).
import { state } from "../store.js";
import { esc, icon } from "../ui.js";
import { IS_DEMO } from "../firebase.js";
import { still, bgLoop, machine, b2Spin, motionOK } from "../art.js";

export const NAV = [
  ["#/", "Beranda", "recycle"],
  ["#/mesin", "Mesin", "extruder"],
  ["#/platform", "Platform", "phone"],
  ["#/guide", "Panduan", "bottle"],
  ["#/about", "Riset", "co2"]
];

// Bentuk mesin. B2 = rancangan FINAL (menara vertikal, kasing putih tertutup).
// A/B/C = alternatif awal yang tetap bisa diputar di penampil 3D.
export const VARIANTS = [
  {
    id: "b2", kode: "MGR-B2", nama: "B2 Final", sub: "Menara tertutup",
    desc: "Rancangan final MEGURU: modul ditumpuk vertikal sehingga material turun oleh gravitasi — tutup hopper → pencuci → shredder → penampung → ekstruder vertikal → ruang produk — lalu seluruhnya dibungkus kasing putih tertutup dengan layar sentuh dan garis cahaya status.",
    galeri: [["b2:b2_hero", "Tampak 3/4"], ["b2:b2_front", "Tampak depan"], ["b2:b2_open", "Tutup & pintu terbuka"], ["b2:b2_ghost", "Tembus pandang (isi mesin)"]],
    specs: [["Dimensi kasing (P × L × T)", "760 × 680 × 1960 mm"], ["Tinggi dengan panel surya", "± 2330 mm"],
            ["Footprint lantai", "0,52 m²"], ["Aliran material", "Gravitasi antar modul"], ["Akses", "Tutup atas + pintu ruang produk"]],
    plus: ["Bagian bergerak tertutup penuh — aman untuk sekolah", "Hemat lantai seperti varian B", "Layar sentuh & status cahaya di badan mesin"],
    minus: ["Servis modul dalam perlu membuka panel kasing"]
  },
  {
    id: "a", kode: "MGR-A", nama: "Horizontal", sub: "Meja kerja beroda",
    desc: "Seluruh modul berjajar di atas satu meja kerja setinggi 840 mm. Bentuk paling terbuka: setiap tahap terlihat dan mudah dijangkau, cocok untuk laboratorium sekolah dan demonstrasi proses.",
    galeri: [["varian-a-hero", "Tampak 3/4"], ["varian-a-kiri", "Tampak kiri"], ["varian-a-ekstruder", "Ekstruder & heater"],
             ["varian-a-panel", "Panel kontrol"], ["varian-a-shredder", "Potongan shredder"], ["varian-a-exploded", "Tampilan terurai"]],
    specs: [["Dimensi (P × L × T)", "1900 × 800 × 2226 mm"], ["Tinggi meja kerja", "840 mm"],
            ["Footprint lantai", "1,52 m²"], ["Bobot estimasi", "± 180 kg"], ["Mobilitas", "4 roda kastor 4\""]],
    plus: ["Semua modul terlihat dan mudah diakses", "Perawatan & penggantian die paling cepat", "Ideal untuk peragaan proses ke siswa"],
    minus: ["Butuh area kerja paling luas"]
  },
  {
    id: "b", kode: "MGR-B", nama: "Vertikal", sub: "Menara bertingkat",
    desc: "Modul ditumpuk menjadi menara sehingga material turun oleh gravitasi: pengepul → shredder → penampung → ekstruder → pencetak. Bentuk ini mengikuti sketsa awal tim dan menjadi dasar rancangan final B2.",
    galeri: [["varian-b-hero", "Tampak 3/4"], ["varian-b-kiri", "Tampak kiri"], ["varian-b-panel", "Panel & spooler"],
             ["varian-b-shredder", "Modul shredder"], ["varian-b-exploded", "Tampilan terurai"]],
    specs: [["Dimensi (P × L × T)", "± 700 × 700 × 2500 mm"], ["Tinggi bukaan hopper", "2180 mm"],
            ["Footprint lantai", "0,49 m²"], ["Bobot estimasi", "± 150 kg"], ["Aliran material", "Gravitasi antar modul"]],
    plus: ["Hemat luas lantai (sepertiga varian A)", "Perpindahan antar tahap tanpa konveyor", "Modul dapat dilepas satu per satu"],
    minus: ["Perlu pijakan untuk mengisi hopper"]
  },
  {
    id: "c", kode: "MGR-C", nama: "Boks", sub: "Kabinet tertutup",
    desc: "Seluruh mekanisme berada di dalam kabinet berpintu dengan panel kontrol menyatu di daun pintu. Bagian bergerak tidak terjangkau tangan saat beroperasi.",
    galeri: [["varian-c-hero", "Tampak 3/4"], ["varian-c-kiri", "Tampak kiri"], ["varian-c-panel", "Panel kontrol"],
             ["varian-c-dalam", "Potongan (pintu dilepas)"], ["varian-c-exploded", "Tampilan terurai"]],
    specs: [["Dimensi (P × L × T)", "1300 × 750 × 1900 mm"], ["Tinggi meja atas", "1560 mm"],
            ["Footprint lantai", "0,98 m²"], ["Bobot estimasi", "± 195 kg"], ["Akses servis", "2 pintu + panel belakang"]],
    plus: ["Bagian berputar tertutup penuh", "Suara & debu lebih teredam", "Tampilan rapi untuk ruang publik"],
    minus: ["Servis harus membuka pintu kabinet"]
  }
];

/** Jalur gambar galeri: "b2:nama" → render B2 (app2), selain itu render studio lama di assets/mesin/. */
export const asset = n => n.startsWith("b2:") ? machine(n.slice(3)) : `assets/mesin/${n}.webp`;
export const mesin = n => `assets/mesin/${n}.webp`;

// nama ikon lama → ikon 3D baru (app2)
const ICO3D = {
  surya: "solar", spool: "filament", ponsel: "phone", daurulang: "recycle", daun: "leaf", pabrik: "extruder",
  corong: "hopper", gigi: "shredder", panas: "heater", timbang: "scale", chip: "control", awan: "co2",
  baterai: "battery", lonceng: "bell", perisai: "shield", kubus: "deco_cube"
};
/** Ikon 3D (still; animasi bila `animated`). */
export function ico3d(name, size = "", alt = "", animated = false) {
  const n = ICO3D[name] || name;
  const src = animated && motionOK() ? `assets/app2/anim/${n}.webp` : still(n);
  return `<span class="s-ico3d ${size}"><img src="${src}" alt="${esc(alt)}" loading="lazy" decoding="async" width="96" height="96"></span>`;
}

/** Hero mesin B2 berputar di atas podium neumorph. */
export function heroVideo() {
  return `<div class="s-podium">${b2Spin()}</div>`;
}
/** Emblem: loop ikon daur ulang 3D. */
export function emblem(cls = "") {
  return `<div class="s-emblem ${cls}">${ico3d("recycle", "lg", "", true)}</div>`;
}
export function bgLayers() { return `<div class="app-bg" aria-hidden="true">${bgLoop()}</div>`; }

export function brand() {
  return `<span class="s-brand"><img src="assets/app2/brand/emblem.webp" alt="" width="36" height="36">
    <span><b>MEGURU</b><small>Solar Recycling</small></span></span>`;
}

export function nav(active) {
  const masuk = state.user
    ? `<a class="btn btn-sm btn-brand" href="#/dashboard">Dashboard</a>`
    : `<a class="btn btn-sm btn-brand" href="#/login">Masuk</a>`;
  return `<header class="s-bar" id="a-nav">
      <a href="#/" aria-label="MEGURU — beranda">${brand()}</a>
      <div class="row" style="gap:8px">${IS_DEMO ? `<span class="chip" title="Data simulasi lokal">DEMO</span>` : ""}${masuk}</div>
    </header>
    <nav class="bottom-nav s-nav" aria-label="Navigasi utama">
      ${NAV.map(([h, t, i]) => `<a href="${h}" class="${h === active ? "active" : ""}" ${h === active ? 'aria-current="page"' : ""}>
        <img src="${still(i)}" width="34" height="34" alt="" aria-hidden="true"><span>${t}</span></a>`).join("")}
    </nav>`;
}

export function footer() {
  return `<footer class="s-foot">
      ${brand()}
      <p>Mesin daur ulang plastik multi-tahap bertenaga surya dengan kontrol berbasis aplikasi — penelitian pelajar berbasis kerangka Circular Economy 5.0.</p>
      <div class="s-foot-links">
        <a href="#/mesin">Mesin 3D</a><a href="#/platform">Platform</a><a href="#/guide">Panduan plastik</a>
        <a href="#/about">Tentang riset</a><a href="cad/MEGURU_3D_isometrik.dxf" download>Unduh DXF</a><a href="#/login">Masuk aplikasi</a>
      </div>
      <small>© ${new Date().getFullYear()} MEGURU · SMA Negeri 4 & SMA Negeri 1 Surakarta · Aset 3D dirender dengan Blender</small>
    </footer>`;
}

const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Pasang perilaku interaktif pada root halaman; kembalikan fungsi cleanup. */
export function wire(root) {
  const off = [];
  const on = (t, ev, fn, opt) => { t.addEventListener(ev, fn, opt); off.push(() => t.removeEventListener(ev, fn, opt)); };

  const bar = root.querySelector(".s-bar");
  const onScroll = () => bar?.classList.toggle("stuck", scrollY > 8);
  on(window, "scroll", onScroll, { passive: true });
  onScroll();

  root.querySelectorAll("[data-scroll]").forEach(b => on(b, "click", () =>
    document.getElementById(b.dataset.scroll)?.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "start" })));

  // lightbox gambar
  on(root, "click", e => {
    const z = e.target.closest("[data-zoom]");
    if (!z) return;
    const box = document.createElement("div");
    box.className = "s-lightbox";
    box.setAttribute("role", "dialog");
    box.innerHTML = `<img src="${z.dataset.zoom}" alt="${esc(z.getAttribute("aria-label") || "")}"><button class="icon-btn" type="button" aria-label="Tutup">${icon("x", 20)}</button>`;
    box.onclick = () => box.remove();
    root.firstElementChild.appendChild(box);
  });
  on(window, "keydown", e => { if (e.key === "Escape") root.querySelector(".s-lightbox")?.remove(); });

  // reveal & penghitung angka
  const count = el => {
    const end = Number(el.dataset.count), dec = Number(el.dataset.dec || 0);
    if (reduced() || !Number.isFinite(end)) return;
    const t0 = performance.now(), dur = 1300;
    const step = t => {
      const p = Math.min((t - t0) / dur, 1), v = end * (1 - Math.pow(1 - p, 3));
      el.textContent = v.toLocaleString("id-ID", { minimumFractionDigits: dec, maximumFractionDigits: dec });
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };
  let io = null;
  const items = root.querySelectorAll(".rv, [data-count]");
  if ("IntersectionObserver" in window && !reduced()) {
    io = new IntersectionObserver(es => es.forEach(en => {
      if (!en.isIntersecting) return;
      en.target.classList.add("in");
      if (en.target.dataset.count) count(en.target);
      en.target.querySelectorAll?.("[data-count]").forEach(count);
      io.unobserve(en.target);
    }), { threshold: .1, rootMargin: "0px 0px -30px 0px" });
    items.forEach(i => io.observe(i));
  } else items.forEach(i => i.classList.add("in"));

  // jeda video di luar layar (hemat baterai)
  const vids = [...root.querySelectorAll("video[autoplay]")];
  let vio = null;
  if ("IntersectionObserver" in window && vids.length) {
    vio = new IntersectionObserver(es => es.forEach(en => {
      if (en.isIntersecting) en.target.play?.().catch(() => {}); else en.target.pause?.();
    }), { threshold: .02 });
    vids.forEach(v => vio.observe(v));
  }
  return () => { off.forEach(f => f()); io?.disconnect(); vio?.disconnect(); };
}

/** Bungkus konten halaman publik dalam kerangka ponsel; kembalikan cleanup. */
export function mount(el, active, content) {
  el.innerHTML = `<div class="site">${bgLayers()}${nav(active)}<main class="s-main">${content}${footer()}</main></div>`;
  return wire(el);
}

/** Kerangka halaman informasi (Panduan, Penelitian) saat belum masuk.
 *  Isi `body`, lalu panggil `activate()` untuk memasang interaksi (mengembalikan cleanup). */
export function mountPage(el, active, { eyebrow, title, lead }) {
  const ic = (NAV.find(n => n[0] === active) || [])[2] || "recycle";
  el.innerHTML = `<div class="site">${bgLayers()}${nav(active)}
    <main class="s-main">
      <section class="s-head rv">
        <span class="s-head-ico">${ico3d(ic, "md", "", true)}</span>
        <span class="s-label">${esc(eyebrow)}</span>
        <h1>${title}</h1>${lead ? `<p>${esc(lead)}</p>` : ""}
      </section>
      <div id="a-page-body" class="s-page-body"></div>
      ${footer()}
    </main></div>`;
  return { body: el.querySelector("#a-page-body"), activate: () => wire(el) };
}
