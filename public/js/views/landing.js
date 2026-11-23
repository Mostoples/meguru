// Beranda MEGURU — hero ponsel: mesin final B2 berputar di podium neumorph (render Blender)
import { state } from "../store.js";
import { esc, icon } from "../ui.js";
import { mount, heroVideo, ico3d, VARIANTS, asset } from "./_site.js";
import { STAGES } from "../config.js";
import { still, STAGE_ICON } from "../art.js";

const PILAR = [
  ["solar", "Energi surya", "Panel 2 × 300 Wp dan baterai 24 V 100 Ah menggerakkan seluruh proses; PLN hanya cadangan otomatis saat baterai di bawah 20%."],
  ["filament", "Multi-output", "Filamen 3D 1,75 mm, lembaran 100 × 3 mm, dan batang Ø 20 mm dari satu sistem — cukup menukar die di ujung ekstruder."],
  ["phone", "Kontrol aplikasi", "Suhu tiap zona, energi, dan hasil produksi terpantau langsung; operator dapat memulai, menjeda, atau menghentikan proses dari jarak jauh."]
];

const DAMPAK = [
  ["recycle", 5, 0, "kg", "kapasitas hopper per batch", "±"],
  ["leaf", 1.5, 1, "kg", "CO₂e dihindari tiap kg plastik*", ""],
  ["solar", 600, 0, "Wp", "panel surya terpasang", ""],
  ["chart", 85, 0, "%", "target rendemen material", "≥"]
];

const TIM = [
  ["SMA Negeri 4 Surakarta", [["Gisela Illyana Antonetta Putri", "XI.F1"], ["Rachel Putri Donna Maheswari", "XI.F1"],
    ["Danurdara Nunggal Widura", "XI.F6"], ["Rashya Putra Daniata Alifianantangguh", "XI.F6"], ["Febriano Cahya Immanuel", "XI.F1"]]],
  ["SMA Negeri 1 Surakarta", [["Maria Cinta Ekaristi W.A.", "XI.2/22"]]]
];

const inisial = n => n.split(/\s+/).filter(w => /^[A-Z]/.test(w)).slice(0, 2).map(w => w[0]).join("");
const thumb = v => v.id === "b2" ? asset("b2:b2_hero") : `assets/mesin/varian-${v.id}-hero.webp`;

export default function landing(el) {
  const masuk = state.user
    ? `<a class="btn btn-brand" href="#/dashboard">${icon("dashboard", 18)} Buka dashboard</a>`
    : `<a class="btn btn-brand" href="#/login">Masuk aplikasi ${icon("play", 16)}</a>`;

  const content = `
    <section class="s-hero" aria-label="Pengenalan MEGURU">
      <div style="position:relative">
        <img class="s-deco" src="${still("deco_torus")}" alt="" style="width:64px;left:4px;top:40px" aria-hidden="true">
        <img class="s-deco" src="${still("deco_pellets")}" alt="" style="width:92px;right:-6px;top:6px;animation-delay:-3s" aria-hidden="true">
        <img class="s-deco" src="${still("deco_sphere")}" alt="" style="width:34px;right:30px;top:230px;animation-delay:-5s" aria-hidden="true">
        ${heroVideo()}
        <div class="s-hud" style="left:2px;top:150px"><img src="${still("solar")}" alt=""><div><b>292 W</b>daya surya</div></div>
        <div class="s-hud" style="right:0;top:290px;animation-delay:-2.5s"><img src="${still("heater")}" alt=""><div><b>205 °C</b>nozzle · Z3</div></div>
      </div>
      <span class="s-label rv"><span class="pulse"></span>01 · Circular Economy 5.0</span>
      <h1 class="s-title rv" style="--d:60ms">Sampah plastik jadi bahan baku baru, <em>digerakkan matahari.</em></h1>
      <p class="s-lead rv" style="--d:120ms">MEGURU B2 mengolah plastik terpilah lewat tujuh tahap dalam satu menara tertutup — dicuci, dicacah ±5 mm, dilelehkan 160–230 °C, lalu dicetak menjadi filamen, lembaran, atau batang. Bertenaga surya dan terpantau lewat aplikasi.</p>
      <div class="s-actions rv" style="--d:180ms">${masuk}<a class="btn" href="#/mesin">${icon("cad", 18)} Putar mesin 3D</a></div>
      <dl class="s-stats rv" style="--d:240ms">
        <div><dt>7<small>tahap</small></dt><dd>hopper → timbangan</dd></div>
        <div><dt>3<small>output</small></dt><dd>filamen · lembaran · batang</dd></div>
        <div><dt>600<small>Wp</small></dt><dd>panel surya</dd></div>
      </dl>
    </section>

    <section class="s-sec" id="teknologi">
      <div class="s-sec-head rv"><span class="s-label">02 · Teknologi</span>
        <h2>Tiga keputusan rancangan yang <em>membedakan</em>.</h2>
        <p>Mesin daur ulang skala kecil umumnya satu keluaran, listrik jaringan, dan manual. MEGURU menjawab ketiganya.</p></div>
      <div class="s-feats">
        ${PILAR.map(([i, t, d], k) => `
          <article class="s-feat rv" style="--d:${k * 80}ms">${ico3d(i, "md", "", true)}
            <div><span class="idx">0${k + 1}</span><h3>${t}</h3><p>${d}</p></div></article>`).join("")}
      </div>
    </section>

    <section class="s-sec" id="bentuk">
      <div class="s-sec-head rv"><span class="s-label">03 · Bentuk mesin</span>
        <h2>Rancangan final <em>MEGURU B2</em>.</h2>
        <p>Menara vertikal berkasing putih tertutup. Tiga bentuk alternatif awal tetap bisa diputar di penampil 3D.</p></div>
      <div class="s-scroller">
        ${VARIANTS.map((v, k) => `
          <a class="s-vcard rv ${v.id === "b2" ? "final" : ""}" href="#/mesin?v=${v.id}" style="--d:${k * 70}ms">
            <div class="shot"><span class="chip ${v.id === "b2" ? "" : "tone-muted"}">${v.kode}${v.id === "b2" ? " · FINAL" : ""}</span>
              <img src="${thumb(v)}" alt="Varian ${esc(v.nama)}" loading="lazy"></div>
            <div class="body"><h3>${esc(v.nama)}</h3><p>${esc(v.sub)} · ${esc(v.specs[0][1])}</p>
              <span class="more">Buka di penampil 3D ${icon("play", 12)}</span></div>
          </a>`).join("")}
      </div>
    </section>

    <section class="s-sec" id="proses">
      <div class="s-sec-head rv"><span class="s-label">04 · Alur proses</span>
        <h2>Tujuh tahap, <em>satu aliran</em>.</h2>
        <p>Serpihan HDPE, LDPE, dan PP turun dari hopper hingga timbangan tanpa dipindah tangan — setiap tahap tercatat sensor.</p></div>
      <div class="s-steps">
        ${STAGES.map((s, i) => `
          <div class="s-step rv" style="--d:${i * 50}ms">
            <div class="node"><img src="${still(STAGE_ICON[s.key])}" alt="" loading="lazy"><i>${i + 1}</i></div>
            <div><b>${esc(s.label)}</b><span>${esc(s.desc)}</span></div>
          </div>`).join("")}
      </div>
    </section>

    <section class="s-sec" id="platform">
      <div class="card hero rv" style="overflow:hidden">
        <span class="s-label">05 · Platform</span>
        <h2 style="font-size:22px;margin:12px 0 8px">Mesin yang <span class="lit">melapor sendiri</span>.</h2>
        <p class="s-lead" style="font-size:13.5px">Setiap batch tercatat otomatis: suhu tiap zona, energi surya dan PLN, berat hasil, serta rendemen.</p>
        <ul class="s-list">
          <li><span><b>Monitoring real-time</b> tujuh tahap proses</span></li>
          <li><span><b>Peringatan</b> overheat, macet, dan jadwal perawatan</span></li>
          <li><span><b>Peran</b> admin · operator · viewer</span></li>
          <li><span><b>PWA</b> di atas Firebase — tetap terbuka saat offline</span></li>
        </ul>
        <div class="s-actions"><a class="btn" href="#/platform">${icon("info", 18)} Jelajahi platform</a></div>
        ${ico3d("phone", "lg", "", true).replace('class="s-ico3d lg"', 'class="s-ico3d lg" style="position:absolute;right:-8px;top:8px;opacity:.95"')}
      </div>
    </section>

    <section class="s-sec" id="dampak">
      <div class="s-sec-head rv"><span class="s-label">06 · Dampak</span>
        <h2>Angka yang <em>dipantau</em>, bukan diperkirakan.</h2></div>
      <div class="s-impact">
        ${DAMPAK.map(([i, n, dec, unit, d, pre], k) => `
          <article class="rv" style="--d:${k * 60}ms">${ico3d(i, "sm")}
            <div class="v">${pre}<span data-count="${n}" data-dec="${dec}">${n.toLocaleString("id-ID", { minimumFractionDigits: dec })}</span><small>${unit}</small></div>
            <p>${d}</p></article>`).join("")}
      </div>
      <p class="s-note">*Faktor estimasi OECD Global Plastics Outlook (2022); nilai aktual dihitung dari data batch di aplikasi.</p>
    </section>

    <section class="s-sec" id="tim">
      <div class="s-sec-head rv"><span class="s-label">07 · Tim peneliti</span>
        <h2>Dirancang dan dibangun oleh <em>pelajar</em>.</h2></div>
      <div class="stack">
        ${TIM.map(([sekolah, orang], k) => `
          <article class="card rv" style="--d:${k * 80}ms">
            <div class="eyebrow">${orang.length} peneliti</div>
            <h3 style="font-size:17px;margin-top:6px">${esc(sekolah)}</h3>
            <ul class="s-people">${orang.map(([n, kls]) => `<li><span class="av">${inisial(n)}</span><div><b>${esc(n)}</b><small>Kelas ${esc(kls)}</small></div></li>`).join("")}</ul>
          </article>`).join("")}
      </div>
    </section>

    <section class="s-cta rv">
      ${ico3d("recycle", "lg", "", true)}
      <h2>Siap melihat MEGURU <em>bekerja</em>?</h2>
      <p>Masuk dan jalankan simulasi digital twin: mulai batch, pantau suhu tiap zona, dan lihat energi surya secara langsung.</p>
      <div class="s-actions">${masuk}</div>
    </section>`;

  return mount(el, "#/", content);
}
