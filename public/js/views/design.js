// Rancangan mesin: gambar teknik (DXF LibreCAD), diagram sistem, BOM
import { machineSVG } from "../machine-svg.js";
import { icon } from "../ui.js";
import { i3d, machine } from "../art.js";

const BOM = [
  ["Rangka", "Besi hollow 50×50 mm, 1900 × 800 × 840 mm, roda kastor 4\" (2 dengan rem)", "1 set"],
  ["Kanopi PV", "Tiang hollow 50×50 mm tinggi 2000 mm, dudukan panel tilt 15°", "1 set"],
  ["Panel surya", "Monocrystalline 300 Wp, Vmp ±33 V (seri → ±66 V)", "2 unit"],
  ["Solar charge controller", "MPPT 40 A, 24 V", "1 unit"],
  ["Baterai", "LiFePO₄ 24 V 100 Ah (2,4 kWh) + BMS", "1 unit"],
  ["Inverter hybrid", "Pure sine 24 V → 220 V, 2000 W, auto-switch PLN", "1 unit"],
  ["Hopper", "Plat stainless 1,2 mm, kapasitas ±5 kg, bukaan 360 × 360 mm", "1 unit"],
  ["Pre-cleaning", "Tangki SS 400 × 400 × 420 mm, spray bar 5 nozzle, pompa DC 24 V 120 W", "1 set"],
  ["Tangki air", "PE 60 L + filter sedimen", "1 unit"],
  ["Shredder", "Dual shaft, pisau SKD-11 tebal 5 mm (hasil ±5 mm), saringan 5 mm", "1 unit"],
  ["Motor shredder", "Gear motor 750 W, 60–75 RPM", "1 unit"],
  ["Ekstruder", "Barrel Ø 25 mm × 490 mm, screw L/D 20, feed throat", "1 unit"],
  ["Motor ekstruder", "Gear motor DC 370 W, 10–60 RPM + driver PWM", "1 unit"],
  ["Heater band", "Mika 300 W × 3 zona + SSR 25 A", "3 unit"],
  ["Sensor suhu", "Termokopel tipe K + MAX6675", "3 unit"],
  ["Nozzle & die", "Die filamen 1,75 mm, die lembaran 100 × 3 mm, die batang Ø 20 mm (tukar cepat)", "3 unit"],
  ["Puller & spool", "Roller penarik + motor stepper NEMA17, spool 1 kg", "1 set"],
  ["Cetakan & pendingin", "Bak pendingin air 180 × 70 mm + kipas 24 V", "1 set"],
  ["Timbangan digital", "Load cell 5 kg + HX711, resolusi 1 g", "1 set"],
  ["Panel kontrol", "ESP32-S3, LCD TFT 4,3\" (800×480), tombol, emergency stop NC", "1 set"],
  ["Sensor tambahan", "Arus INA219/ACS712, sensor level ultrasonik hopper & air, sensor tegangan PV", "1 set"]
];

export default function design(el) {
  const onZoom = e => {
    const z = e.target.closest("[data-zoom]");
    if (!z) return;
    const box = document.createElement("div");
    box.className = "s-lightbox";
    box.innerHTML = `<img src="${z.dataset.zoom}" alt="">`;
    box.onclick = () => box.remove();
    document.body.appendChild(box);
  };
  el.addEventListener("click", onZoom);
  el.innerHTML = `
    <div class="card hero" style="margin-bottom:18px;overflow:hidden">
      <div class="card-head"><div class="card-title">${i3d("extruder", { size: 34 })} MEGURU B2 — rancangan final</div><span class="chip">MGR-B2</span></div>
      <div class="grid" style="grid-template-columns:repeat(2,minmax(0,1fr));gap:10px">
        <button class="card-inset" data-zoom="${machine("b2_front")}" style="border:0;cursor:zoom-in;padding:6px"><img src="${machine("b2_front")}" alt="B2 tampak depan" style="height:220px;width:100%;object-fit:contain" loading="lazy"><div class="small muted">Tampak depan</div></button>
        <button class="card-inset" data-zoom="${machine("b2_ghost")}" style="border:0;cursor:zoom-in;padding:6px"><img src="${machine("b2_ghost")}" alt="B2 tembus pandang" style="height:220px;width:100%;object-fit:contain" loading="lazy"><div class="small muted">Isi mesin</div></button>
      </div>
      <p class="small muted mt">Kasing 760 × 680 × 1960 mm (± 2330 mm dengan panel surya). Menara vertikal: tutup hopper → pencuci → shredder → penampung → ekstruder vertikal → ruang produk. Skema di bawah adalah diagram proses teknis.</p>
      <div class="row mt"><a class="btn btn-sm btn-brand" href="#/mesin?v=b2">${icon("cad", 16)} Putar B2 dalam 3D</a></div>
    </div>
    <div class="grid g-3">
      <div class="card span-2">
        <div class="card-head">
          <div class="card-title">${i3d("blueprint", { size: 34 })} Skema proses (mm)</div>
          <div class="row">
            <a class="btn btn-sm btn-brand" href="cad/MEGURU_rancangan_mesin.dxf" download>${icon("download", 16)} DXF (LibreCAD)</a>
            <a class="btn btn-sm" href="cad/MEGURU_rancangan_mesin.png" target="_blank" rel="noopener">${icon("download", 16)} PNG</a>
          </div>
        </div>
        <div class="machine-wrap">${machineSVG({ labels: true, dims: true })}</div>
      </div>
      <div class="card">
        <div class="card-head"><div class="card-title">${i3d("gauge", { size: 34 })} Dimensi & Spesifikasi</div></div>
        <table class="tbl">
          <tbody>
            <tr><td class="muted">Dimensi (P×L×T)</td><td class="num">1900 × 800 × 2040</td></tr>
            <tr><td class="muted">Tinggi meja kerja</td><td class="num">840 mm</td></tr>
            <tr><td class="muted">Kapasitas hopper</td><td class="num">±5 kg/batch</td></tr>
            <tr><td class="muted">Ukuran cacahan</td><td class="num">±5 mm</td></tr>
            <tr><td class="muted">Suhu heater</td><td class="num">160–230 °C</td></tr>
            <tr><td class="muted">Output</td><td class="num">Filamen · Lembaran · PVC</td></tr>
            <tr><td class="muted">Panel surya</td><td class="num">2 × 300 Wp</td></tr>
            <tr><td class="muted">Baterai</td><td class="num">24 V 100 Ah</td></tr>
            <tr><td class="muted">Daya puncak</td><td class="num">±1,9 kW</td></tr>
            <tr><td class="muted">Kontroler</td><td class="num">ESP32-S3 + LCD 4,3"</td></tr>
            <tr><td class="muted">Konektivitas</td><td class="num">Wi-Fi → Firebase</td></tr>
          </tbody>
        </table>
        <p class="small muted mt">File DXF berisi tampak depan, samping, atas, diagram alir material, diagram energi & IoT, serta kop gambar. Buka dengan LibreCAD → File → Open.</p>
      </div>
    </div>

    <div class="grid g-2 mt">
      <div class="card">
        <div class="card-head"><div class="card-title">${i3d("recycle", { size: 34 })} Alir Material</div></div>
        ${flow([["Hopper", "Sampah plastik terpilah"], ["Pre-Cleaning", "Spray air + tangki"], ["Shredder", "Cacahan ±5 mm"], ["Heater & Ekstruder", "160–230 °C, 3 zona"], ["Nozzle & Cetakan", "Filamen / Lembaran / PVC"], ["Timbangan Digital", "Berat produk otomatis"]])}
      </div>
      <div class="card">
        <div class="card-head"><div class="card-title">${i3d("solar", { size: 34 })} Energi & IoT</div></div>
        ${flow([["Panel Surya 600 Wp", "DC ±66 V"], ["MPPT 40 A", "Pengisian baterai"], ["Baterai 24 V 100 Ah", "Penyimpanan 2,4 kWh"], ["Inverter Hybrid", "Auto-switch ke PLN"], ["ESP32-S3 + LCD 4,3\"", "SSR heater, driver motor, sensor"], ["Firebase → Aplikasi PWA", "Monitoring & kontrol jarak jauh"]], "solar")}
      </div>
    </div>

    <div class="card mt">
      <div class="card-head"><div class="card-title">${i3d("recipe", { size: 34 })} Daftar Komponen (BOM)</div></div>
      <div class="table-wrap"><table class="tbl">
        <thead><tr><th>#</th><th>Komponen</th><th>Spesifikasi</th><th class="num">Jumlah</th></tr></thead>
        <tbody>${BOM.map((b, i) => `<tr><td class="muted mono">${String(i + 1).padStart(2, "0")}</td><td><b>${b[0]}</b></td><td class="small">${b[1]}</td><td class="num">${b[2]}</td></tr>`).join("")}</tbody>
      </table></div>
    </div>`;
}

function flow(steps, tone = "brand") {
  return `<div class="stack" style="gap:0">${steps.map(([t, d], i) => `
    <div class="row" style="gap:14px;flex-wrap:nowrap">
      <div style="display:flex;flex-direction:column;align-items:center;align-self:stretch">
        <div class="pipe-node" style="width:40px;height:40px;border-radius:12px;color:var(--mg-${tone === "solar" ? "solar" : "aqua"})">${i + 1}</div>
        ${i < steps.length - 1 ? `<div style="flex:1;width:3px;min-height:16px;background:rgba(47,123,255,.2)"></div>` : ""}
      </div>
      <div style="padding-bottom:14px"><b>${t}</b><div class="small muted">${d}</div></div>
    </div>`).join("")}</div>`;
}
