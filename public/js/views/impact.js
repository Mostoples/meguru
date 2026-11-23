// Dampak Circular Economy 5.0
import { query, orderBy, limit, getDocs } from "../firebase.js";
import { state, sub } from "../store.js";
import { IMPACT, OUTPUTS } from "../config.js";
import { $, icon, num, rupiah, toast } from "../ui.js";
import { i3d } from "../art.js";

export default async function impact(el) {
  el.innerHTML = `<div class="skeleton" style="height:240px"></div>`;

  let batches = [];
  try {
    const snap = await getDocs(query(sub("batches"), orderBy("startedAt", "desc"), limit(1000)));
    batches = snap.docs.map(d => d.data()).filter(b => b.status === "completed");
  } catch (e) {
    console.warn(e);
  }

  const inKg = batches.reduce((a, b) => a + (b.inputKg || 0), 0);
  const outKg = batches.reduce((a, b) => a + (b.outputKg || 0), 0);
  const totals = state.machine?.totals || {};
  const solarKWh = (totals.solarWh || 0) / 1000;
  const gridKWh = (totals.gridWh || 0) / 1000;
  const solarShare = solarKWh + gridKWh ? solarKWh / (solarKWh + gridKWh) : 0;
  const co2Plastic = inKg * IMPACT.co2PerKgPlastic;
  const co2Solar = solarKWh * IMPACT.gridEmission;
  const bottles = inKg * 1000 / IMPACT.bottleGram;
  const value = batches.reduce((a, b) => a + (b.outputKg || 0) * (OUTPUTS[b.mode]?.pricePerKg || 0), 0);
  const yieldRate = inKg ? outKg / inKg : 0;
  const trees = (co2Plastic + co2Solar) / 21; // ±21 kg CO2 diserap satu pohon per tahun

  // Skor sirkularitas: rendemen material (40%), energi terbarukan (40%), keragaman output (20%)
  const modesUsed = new Set(batches.map(b => b.mode)).size;
  const score = Math.round(yieldRate * 40 + solarShare * 40 + (modesUsed / 3) * 20);
  const R = 70, C = 2 * Math.PI * R;

  el.innerHTML = `
    <div class="grid g-3">
      <div class="card hero impact-hero span-2">
        ${i3d("leaf", { animated: true, size: 96 })}
        <div class="eyebrow">Total plastik diselamatkan dari TPA</div>
        <div class="big grad-text">${num(inKg, 2)} kg</div>
        <p class="muted">setara ± <b style="color:var(--mg-text)">${num(bottles)}</b> botol / kemasan plastik</p>
        <div class="row mt" style="justify-content:center">
          <button class="btn btn-brand" id="btn-share">${icon("share", 18)} Bagikan Dampak</button>
        </div>
      </div>
      <div class="card" style="text-align:center">
        <div class="eyebrow" style="margin-bottom:10px">Skor Sirkularitas</div>
        <div class="score-ring">
          <svg width="170" height="170" viewBox="0 0 170 170">
            <defs><linearGradient id="sg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1646D6"/><stop offset="1" stop-color="#8CC6FF"/></linearGradient></defs>
            <circle cx="85" cy="85" r="${R}" fill="none" stroke="var(--mg-tint-3)" stroke-width="14"/>
            <circle cx="85" cy="85" r="${R}" fill="none" stroke="url(#sg)" stroke-width="14" stroke-linecap="round"
              stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - score / 100)}" style="filter:drop-shadow(0 4px 8px rgba(47,123,255,.35))"/>
          </svg>
          <div class="lbl"><div><b class="grad-text">${score}</b><span class="small muted">/ 100</span></div></div>
        </div>
        <div class="small muted mt">Rendemen 40% · Energi terbarukan 40% · Multi-output 20%</div>
      </div>
    </div>

    <div class="grid g-4 mt">
      ${tile("leaf", "CO₂ Dihindari", num(co2Plastic + co2Solar, 1), "kg CO₂e", `${num(co2Plastic, 1)} daur ulang + ${num(co2Solar, 1)} surya`, "ok")}
      ${tile("scale", "Produk Upcycle", num(outKg, 2), "kg", `Rendemen ${num(yieldRate * 100, 1)}%`)}
      ${tile("sun", "Energi Surya", num(solarKWh, 2), "kWh", `${num(solarShare * 100, 0)}% dari total energi`, "warn")}
      ${tile("box", "Nilai Ekonomi", rupiah(value), "", "Estimasi harga jual produk")}
    </div>

    <div class="grid g-2 mt">
      <div class="card">
        <div class="card-head"><div class="card-title">${i3d("recycle", { size: 34 })} Pilar Circular Economy 5.0</div></div>
        <div class="stack">
          ${pillar("Reduce — sampah ke TPA", Math.min(1, inKg / 100), `${num(inKg, 1)} / 100 kg target`)}
          ${pillar("Recycle — rendemen material", yieldRate, `${num(yieldRate * 100, 1)}%`)}
          ${pillar("Renewable — energi surya", solarShare, `${num(solarShare * 100, 0)}%`)}
          ${pillar("Upcycle — keragaman produk", modesUsed / 3, `${modesUsed} / 3 jenis output`)}
          ${pillar("Human-centric 5.0 — kontrol digital", 1, "Monitoring & kontrol via aplikasi")}
        </div>
      </div>
      <div class="card">
        <div class="card-head"><div class="card-title">${i3d("co2", { size: 34 })} Setara dengan…</div></div>
        <div class="grid" style="gap:12px;grid-template-columns:repeat(2,minmax(0,1fr))">
          <div class="card-inset"><div class="eyebrow">Pohon menyerap CO₂ / tahun</div><div class="stat"><div class="val">${num(trees, 1)}</div></div></div>
          <div class="card-inset"><div class="eyebrow">Botol plastik</div><div class="stat"><div class="val">${num(bottles)}</div></div></div>
          <div class="card-inset"><div class="eyebrow">Km mobil tidak ditempuh</div><div class="stat"><div class="val">${num((co2Plastic + co2Solar) / 0.17, 0)}</div></div></div>
          <div class="card-inset"><div class="eyebrow">Batch diproses</div><div class="stat"><div class="val">${num(batches.length)}</div></div></div>
        </div>
        <p class="small muted mt">Faktor estimasi: ${IMPACT.co2PerKgPlastic} kg CO₂e/kg plastik didaur ulang, ${IMPACT.gridEmission} kg CO₂/kWh listrik jaringan, 0,17 kg CO₂/km mobil, 21 kg CO₂/pohon/tahun. Sesuaikan dengan referensi penelitian Anda di <span class="mono">js/config.js</span>.</p>
      </div>
    </div>`;

  $("#btn-share", el).onclick = async () => {
    const text = `♻️ MEGURU telah menyelamatkan ${num(inKg, 2)} kg plastik (≈${num(bottles)} botol), menghasilkan ${num(outKg, 2)} kg produk upcycle, dan menghindari ${num(co2Plastic + co2Solar, 1)} kg CO₂e dengan ${num(solarShare * 100, 0)}% energi surya. #CircularEconomy5 #MEGURU`;
    try {
      if (navigator.share) await navigator.share({ title: "Dampak MEGURU", text });
      else { await navigator.clipboard.writeText(text); toast("Teks dampak disalin ke clipboard.", "ok"); }
    } catch {}
  };
}

function tile(ic, label, val, unit, foot, tone = "brand") {
  return `<div class="card stat"><div class="top"><span>${label}</span><span class="ic-wrap">${i3d({ sun: "solar", box: "coin" }[ic] || ic, { size: 44 })}</span></div>
    <div class="val">${val}<small>${unit}</small></div><div class="foot">${foot}</div></div>`;
}

function pillar(label, ratio, detail) {
  const pct = Math.max(0, Math.min(1, ratio)) * 100;
  return `<div><div class="row-between small"><b>${label}</b><span class="muted">${detail}</span></div>
    <div class="meter" style="margin-top:6px"><span style="width:${pct}%"></span></div></div>`;
}
