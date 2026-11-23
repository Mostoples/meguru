// Halaman Mesin — penampil 3D interaktif (B2 final + varian A/B/C, GLB dari Blender) + spesifikasi & gambar teknik
import { esc, icon } from "../ui.js";
import { mount, ico3d, asset, VARIANTS } from "./_site.js";
import { STAGES, OUTPUTS, PLASTICS } from "../config.js";
import { still, STAGE_ICON, OUTPUT_ICON, machine } from "../art.js";

const MODUL = [
  ["hopper", "Hopper & pre-cleaning", "Bak input ±5 kg dengan spray bar lima nozzle; kotoran, minyak, dan sisa makanan dibilas sebelum pencacahan."],
  ["shredder", "Shredder dual shaft", "Dua poros berlawanan arah, 6–7 pisau SKD-11 per poros dengan saringan 5 mm; digerakkan gear motor 750 W."],
  ["heater", "Heater tiga zona", "Tiga heater band 300 W dengan termokopel tipe K per zona, dikendalikan SSR dan PID pada 160–230 °C."],
  ["extruder", "Ekstruder screw", "Barrel Ø25 mm dengan screw L/D 20, motor DC 370 W berpengatur kecepatan 10–60 RPM."],
  ["filament", "Nozzle & die tukar cepat", "Tiga die: filamen 1,75 mm, lembaran 100 × 3 mm, dan batang Ø20 mm; dengan bak pendingin dan puller."],
  ["scale", "Timbangan digital", "Load cell 5 kg dengan HX711, resolusi 1 g; berat hasil langsung tercatat sebagai data batch."],
  ["solar", "Sistem surya", "2 × 300 Wp, MPPT 40 A, baterai LiFePO₄ 24 V 100 Ah, inverter hybrid 2 kW dengan alih otomatis ke PLN."],
  ["control", "Kontrol ESP32-S3", "Layar sentuh 4,3 inci, tombol darurat NC, sensor suhu/berat/arus; telemetri ke Firebase tiap beberapa detik."]
];

const UNDUH = [
  ["MEGURU_3D_isometrik.dxf", "DXF isometrik 3D", "LibreCAD · garis tersembunyi dihapus"],
  ["MEGURU_rancangan_mesin.dxf", "DXF gambar kerja 2D", "Tampak depan, samping, atas"],
  ["MEGURU_3D_isometrik.png", "PNG gambar teknik", "Untuk lampiran laporan"]
];

const OUT_PLASTIK = { filament: "HDPE · PP", sheet: "HDPE · LDPE", pvc: "PP · HDPE" };
const heroOf = v => v.id === "b2" ? machine("b2_hero") : `assets/mesin/varian-${v.id}-hero.webp`;

export default function mesinView(el) {
  const q = new URLSearchParams(location.hash.split("?")[1] || "");
  let active = Math.max(0, VARIANTS.findIndex(v => v.id === q.get("v")));
  const V = () => VARIANTS[active];

  const detail = v => `
    <article class="card ${v.id === "b2" ? "hero" : ""}" style="margin-top:16px">
      <span class="s-label">${v.kode} · ${esc(v.sub)}</span>
      <h2 style="font-size:22px;margin:12px 0 6px">Varian ${esc(v.nama)}</h2>
      <p class="s-lead" style="font-size:13.5px">${esc(v.desc)}</p>
      <ul class="s-list">
        ${v.plus.map(t => `<li><span>${esc(t)}</span></li>`).join("")}
        ${v.minus.map(t => `<li class="warn"><span>${esc(t)}</span></li>`).join("")}
      </ul>
    </article>
    <article class="card" style="margin-top:16px">
      <div class="eyebrow" style="margin-bottom:6px">Spesifikasi</div>
      <dl class="s-dl">${v.specs.map(([k, s]) => `<div><dt>${esc(k)}</dt><dd>${esc(s)}</dd></div>`).join("")}</dl>
    </article>
    <div class="s-gallery" style="margin-top:8px">
      ${v.galeri.map(([f, t]) => `
        <button type="button" data-zoom="${asset(f)}" aria-label="${esc(t)}">
          <img src="${asset(f)}" alt="${esc(t)}" loading="lazy"><span>${esc(t)}</span></button>`).join("")}
    </div>`;

  const content = `
    <section class="s-head">
      <span class="s-label"><span class="pulse"></span>Penampil 3D · model Blender</span>
      <h1>Putar mesinnya. <em>MEGURU B2 final.</em></h1>
      <p>Seret untuk memutar, cubit untuk mendekat. Semua varian memakai modul proses dan energi surya yang sama — berbeda tata letaknya.</p>
    </section>

    <div class="s-tabs" role="tablist" aria-label="Pilih varian">
      ${VARIANTS.map((v, i) => `<button type="button" role="tab" data-v="${i}" class="${i === active ? "on" : ""}" aria-selected="${i === active}">${esc(v.nama)}<small>${v.kode}</small></button>`).join("")}
    </div>

    <div class="s-stage3d" id="stage">
      <img class="fallback" id="stage-fallback" src="${heroOf(V())}" alt="Varian ${esc(V().nama)}">
      <div class="loader" id="stage-loader">MEMUAT MODEL 3D<i></i></div>
      <div class="ui tr">
        <button class="icon-btn" type="button" id="btn-rotate" title="Putar otomatis" aria-label="Putar otomatis" aria-pressed="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 12a8 8 0 11-2.3-5.6"/><path d="M20 4v4h-4"/></svg></button>
        <button class="icon-btn" type="button" id="btn-reset" title="Kembalikan sudut pandang" aria-label="Kembalikan sudut pandang">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></svg></button>
        <button class="icon-btn" type="button" id="btn-full" title="Layar penuh" aria-label="Layar penuh">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg></button>
      </div>
      <div class="ui bl">
        <span class="chip" id="stage-name">${V().kode} · ${esc(V().nama.toUpperCase())}</span>
        <span class="hint" id="stage-hint">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11V5.5a1.5 1.5 0 013 0V11m0-1.5a1.5 1.5 0 013 0V11m0-.5a1.5 1.5 0 013 0V15a6 6 0 01-6 6h-1a6 6 0 01-5.2-3L4 14.5a1.5 1.5 0 012.6-1.5L9 16"/></svg>
          SERET · PUTAR</span>
      </div>
    </div>

    <div id="detail">${detail(V())}</div>

    <section class="s-sec" id="modul">
      <div class="s-sec-head rv"><span class="s-label">01 · Modul utama</span>
        <h2>Delapan modul yang <em>dipakai bersama</em>.</h2></div>
      <div class="s-feats">
        ${MODUL.map(([i, t, d], k) => `
          <article class="s-feat rv" style="--d:${(k % 4) * 60}ms">${ico3d(i, "md")}
            <div><span class="idx">${String(k + 1).padStart(2, "0")}</span><h3>${t}</h3><p>${d}</p></div></article>`).join("")}
      </div>
    </section>

    <section class="s-sec" id="proses">
      <div class="s-sec-head rv"><span class="s-label">02 · Alur proses</span>
        <h2>Dari plastik terpilah ke <em>produk bernilai</em>.</h2></div>
      <div class="s-steps">
        ${STAGES.map((s, i) => `
          <div class="s-step rv" style="--d:${i * 50}ms">
            <div class="node"><img src="${still(STAGE_ICON[s.key])}" alt="" loading="lazy"><i>${i + 1}</i></div>
            <div><b>${esc(s.label)}</b><span>${esc(s.desc)}</span></div></div>`).join("")}
      </div>
      <div class="s-feats" style="margin-top:20px">
        ${Object.entries(OUTPUTS).map(([k, o], i) => `
          <article class="s-feat rv" style="--d:${i * 70}ms">${ico3d(OUTPUT_ICON[k] || "sheet", "md")}
            <div><h3>${esc(o.short)}</h3><p>${esc(o.label)} · ${OUT_PLASTIK[k] || "HDPE · PP"} · Rp ${o.pricePerKg.toLocaleString("id-ID")}/kg</p></div></article>`).join("")}
      </div>
      <p class="s-note">Plastik yang didukung: ${Object.values(PLASTICS).map(p => `${esc(p.label)} (#${p.code})`).join(" · ")} — PVC tidak dilelehkan karena melepaskan gas HCl.</p>
    </section>

    <section class="s-sec" id="gambar">
      <div class="s-sec-head rv"><span class="s-label">03 · Gambar teknik</span>
        <h2>Gambar kerja <em>siap dibuka di LibreCAD</em>.</h2></div>
      <div class="s-gallery">
        <button type="button" data-zoom="assets/blueprint/ga-2d.webp" aria-label="Gambar kerja 2D"><img src="assets/blueprint/ga-2d.webp" alt="Gambar kerja 2D MEGURU" loading="lazy"><span>Gambar kerja 2D</span></button>
        <button type="button" data-zoom="assets/blueprint/isometrik.webp" aria-label="Gambar isometrik 3D"><img src="assets/blueprint/isometrik.webp" alt="Gambar isometrik 3D MEGURU" loading="lazy"><span>Isometrik 3D</span></button>
      </div>
      <div class="s-feats">
        ${UNDUH.map(([f, t, d]) => `
          <a class="s-feat" href="cad/${f}" download style="color:inherit">${ico3d("blueprint", "sm")}
            <div><h3>${t}</h3><p>${d} · <span class="mono">${f}</span></p></div></a>`).join("")}
      </div>
    </section>

    <section class="s-cta rv">
      ${ico3d("phone", "lg", "", true)}
      <h2>Satu aplikasi untuk <em>semua bentuk</em>.</h2>
      <p>Pemilihan bentuk tidak mengubah cara mengoperasikannya — panel, resep, dan laporan tetap sama.</p>
      <div class="s-actions"><a class="btn btn-brand" href="#/platform">Lihat platform</a><a class="btn" href="#/about">Tentang riset</a></div>
    </section>`;

  const cleanup = mount(el, "#/mesin", content);

  // ── penampil 3D ──
  const stage = el.querySelector("#stage");
  const loaderEl = el.querySelector("#stage-loader");
  const fallback = el.querySelector("#stage-fallback");
  const nameEl = el.querySelector("#stage-name");
  const detailEl = el.querySelector("#detail");
  const btnRot = el.querySelector("#btn-rotate");
  let viewer = null, dead = false;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const setProgress = p => loaderEl.style.setProperty("--p", `${Math.round(Math.max(.1, p) * 100)}%`);

  async function start() {
    try {
      const { createViewer } = await import("../viewer3d.js");
      if (dead) return;
      viewer = createViewer(stage, { onProgress: setProgress, onReady: () => stage.classList.add("ready") });
      if (reduce) { viewer.setAutoRotate(false); btnRot.setAttribute("aria-pressed", "false"); }
      await viewer.load(`assets/3d/varian-${V().id}.glb`);
    } catch (e) {
      console.warn("Penampil 3D tidak tersedia:", e);
      loaderEl.textContent = "Mode gambar — penampil 3D tidak didukung perangkat ini";
      
      el.querySelector("#stage-hint").style.display = "none";
    }
  }

  const saveData = navigator.connection?.saveData;
  if (saveData) {
    loaderEl.innerHTML = `<button class="btn btn-sm btn-brand" type="button">Muat model 3D (±1 MB)</button>`;
    loaderEl.querySelector("button").onclick = () => { loaderEl.innerHTML = "MEMUAT MODEL 3D<i></i>"; start(); };
  } else start();

  el.querySelectorAll(".s-tabs button").forEach(b => b.addEventListener("click", async () => {
    const i = Number(b.dataset.v);
    if (i === active) return;
    active = i;
    el.querySelectorAll(".s-tabs button").forEach(x => { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b); });
    nameEl.textContent = `${V().kode} · ${V().nama.toUpperCase()}`;
    fallback.src = heroOf(V());
    detailEl.innerHTML = detail(V());
    
    history.replaceState(null, "", `#/mesin?v=${V().id}`);
    if (viewer) {
      stage.classList.remove("ready");
      try { await viewer.load(`assets/3d/varian-${V().id}.glb`); }
      catch (e) { console.warn(e); stage.classList.remove("ready"); }
    }
  }));

  btnRot.addEventListener("click", () => {
    if (!viewer) return;
    const on = !viewer.autoRotate;
    viewer.setAutoRotate(on);
    btnRot.setAttribute("aria-pressed", on);
  });
  el.querySelector("#btn-reset").addEventListener("click", () => viewer?.reset());
  el.querySelector("#btn-full").addEventListener("click", () => {
    if (document.fullscreenElement) document.exitFullscreen?.();
    else stage.requestFullscreen?.().catch(() => {});
  });

  return () => { dead = true; viewer?.dispose(); cleanup(); };
}
