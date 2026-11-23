// Tentang penelitian (publik)
import { state } from "../store.js";
import { icon } from "../ui.js";
import { i3d, machine } from "../art.js";
import { mountPage } from "./_site.js";

const COMPONENTS = [
  ["box", "Hopper", "Wadah input tempat memasukkan sampah plastik."],
  ["drop", "Pre-Cleaning System", "Mencuci dan membersihkan plastik dari kotoran, minyak, serta sisa makanan sebelum dicacah."],
  ["gauge", "Shredder (Pencacah)", "Menghancurkan plastik menjadi potongan kecil berukuran seragam (±5 mm)."],
  ["thermo", "Heater & Ekstruder", "Memanaskan dan melelehkan plastik pada suhu 160–230 °C hingga homogen."],
  ["spool", "Nozzle & Cetakan", "Membentuk lelehan plastik menjadi filamen, batang padat, atau produk jadi lainnya."],
  ["scale", "Timbangan Digital", "Menimbang berat hasil produk daur ulang secara otomatis."],
  ["dashboard", "Panel Kontrol", "Layar LCD 4,3\" untuk pengaturan suhu, waktu, serta monitoring proses secara real-time."],
  ["sun", "Panel Surya", "Sumber energi terbarukan yang mengurangi ketergantungan pada listrik konvensional."]
];

export default function about(el) {
  const outside = !state.user;
  const inner = `
  <div>

    <div class="card">
      <div class="eyebrow">Judul Penelitian</div>
      <h2 style="font-size:clamp(20px,2.6vw,30px);margin:10px 0 0;font-weight:800">
        <span class="grad-text">MEGURU</span>: Smart Solar-Powered Multi-Stage Plastic Recycling Machine for Upcycled Products Based on a Circular Economy 5.0 Framework
      </h2>
    </div>

    <div class="grid g-3 mt">
      <div class="card span-2 prose">
        <div class="card-title" style="margin-bottom:14px">${i3d("recipe", { size: 34 })} Background</div>
        <p>Environmental crises have become increasingly complex global challenges as human activities, population growth, and consumption continue to increase. One of the most significant environmental issues is the rapid accumulation of waste, particularly <b>plastic waste</b>, which continues to increase while waste management systems remain unable to keep pace with the amount of waste generated. The imbalance between plastic waste production and its management has resulted in the accumulation of waste in landfills and the environment, potentially causing soil, water, and ecosystem pollution. Furthermore, the long degradation period of plastic makes it a persistent environmental pollutant. Therefore, an innovative waste management approach is needed, not only to reduce the amount of plastic waste but also to transform discarded plastic into useful and economically valuable materials.</p>
        <p>Conventional plastic recycling generally involves sorting, cleaning, shredding, melting, and reshaping. Several technologies produce specific outputs such as 3D-printing filament or plastic sheets. However, many existing systems are designed to produce only one type of output or require multiple separate machines, depend on non-renewable electricity, and are still operated and monitored manually.</p>
        <p>To address these challenges, <b>MEGURU</b> is proposed as an integrated plastic recycling system. Its novelty lies in three integrated features: <b>(1) solar panels as a renewable energy source</b>, <b>(2) multi-output capability producing PVC, plastic sheets, and plastic filament within a single system</b>, and <b>(3) an application-based control and monitoring system</b>. Together, they position MEGURU as an innovative approach to transforming plastic waste into valuable resources while supporting the principles of the <b>Circular Economy 5.0 framework</b>.</p>
      </div>
      <div class="stack">
        ${[["sun", "Renewable Energy", "Solar-powered operation with battery storage"], ["sheet", "Multi-Output", "PVC, plastic sheets & filament in one machine"], ["sliders", "Digital Control", "Remote monitoring & control via PWA"]].map(([ic, t, d]) => `
          <div class="card feature" style="display:flex;gap:12px;align-items:center"><div>${i3d({ sun: "solar", sheet: "sheet", sliders: "control" }[ic] || "recycle", { size: 56 })}</div><div><h3 style="font-size:15px">${t}</h3><p class="small muted">${d}</p></div></div>`).join("")}
      </div>
    </div>

    <div class="card mt">
      <div class="card-head"><div class="card-title">${i3d("blueprint", { size: 34 })} Deskripsi Mesin</div>${state.user ? `<a class="btn btn-sm" href="#/design">Rancangan lengkap →</a>` : ""}</div>
      <p style="color:var(--mg-text-2);margin-bottom:18px"><b style="color:var(--mg-text)">MEGURU</b> adalah mesin daur ulang plastik skala kecil terintegrasi yang dirancang untuk mengolah limbah plastik secara efisien, bersih, dan ramah lingkungan.</p>
      <div class="grid g-2" style="align-items:center">
        <div class="machine-wrap" style="text-align:center"><img src="${machine("b2_front")}" alt="Mesin MEGURU B2 tampak depan" style="max-height:420px;width:auto;margin:0 auto" loading="lazy"><div class="small muted">MEGURU B2 — rancangan final (render Blender)</div></div>
        <div class="grid" style="gap:10px;grid-template-columns:repeat(2,minmax(0,1fr))">
          ${COMPONENTS.map(([ic, t, d]) => `<div class="card-inset"><div class="row" style="gap:8px;margin-bottom:4px"><span class="tone-brand">${icon(ic, 18)}</span><b>${t}</b></div><div class="small muted">${d}</div></div>`).join("")}
        </div>
      </div>
    </div>
  </div>`;
  if (!outside) { el.innerHTML = inner; return; }
  const { body, activate } = mountPage(el, "#/about", {
    eyebrow: "Penelitian", title: 'Tentang <span class="lit">penelitian</span> MEGURU.',
    lead: "Latar belakang, kebaruan, dan deskripsi mesin daur ulang plastik multi-tahap bertenaga surya."
  });
  body.innerHTML = inner;
  return activate();
}
