// Energi surya: aliran daya, baterai, riwayat
import { query, orderBy, where, limit, getDocs, Timestamp } from "../firebase.js";
import { state, subscribe, sub } from "../store.js";
import { IMPACT } from "../config.js";
import { $, icon, num, lineChart, barChart, toDate } from "../ui.js";
import { i3d } from "../art.js";

export default function energy(el) {
  let range = "24h";

  el.innerHTML = `
    <div class="grid g-4">
      <div class="card stat"><div class="top"><span>Produksi PV</span><span class="ic-wrap">${i3d("solar", { size: 44 })}</span></div><div class="val" id="e-pv">—</div><div class="foot" id="e-pv-f"></div></div>
      <div class="card stat"><div class="top"><span>Baterai</span><span class="ic-wrap">${i3d("battery", { size: 44 })}</span></div><div class="val" id="e-bat">—</div><div class="foot" id="e-bat-f"></div></div>
      <div class="card stat"><div class="top"><span>Dari PLN</span><span class="ic-wrap">${i3d("coin", { size: 44 })}</span></div><div class="val" id="e-grid">—</div><div class="foot" id="e-grid-f"></div></div>
      <div class="card stat"><div class="top"><span>Energi Terbarukan Hari Ini</span><span class="ic-wrap">${i3d("leaf", { size: 44 })}</span></div><div class="val" id="e-share">—</div><div class="foot" id="e-share-f"></div></div>
    </div>

    <div class="card mt">
      <div class="card-head"><div class="card-title">${i3d("battery", { size: 34 })} Aliran Energi Saat Ini</div></div>
      <div class="flow">
        <div class="card-inset flow-node"><div class="ic-big">${i3d("solar", { size: 56 })}</div><span class="small muted">Panel Surya 600 Wp</span><b id="f-pv">0 W</b></div>
        <div class="flow-arrow" id="a-pv"></div>
        <div class="card-inset flow-node"><div class="ic-big">${i3d("battery", { size: 56 })}</div><span class="small muted">Baterai 24 V 100 Ah</span><b id="f-bat">0%</b></div>
        <div class="flow-arrow" id="a-load"></div>
        <div class="card-inset flow-node"><div class="ic-big">${i3d("extruder", { size: 56 })}</div><span class="small muted">Beban Mesin</span><b id="f-load">0 W</b>
          <div class="small" style="margin-top:6px;color:var(--mg-purple)" id="f-grid"></div></div>
      </div>
    </div>

    <div class="card mt">
      <div class="card-head"><div class="card-title">${i3d("gauge", { size: 34 })} Daya Real-time (10 menit)</div>
        <div class="legend"><span><i style="background:var(--c-ffc85a)"></i>Surya</span><span><i style="background:var(--c-a99bf5)"></i>PLN</span><span><i style="background:var(--c-80dee5)"></i>Beban</span></div></div>
      <canvas class="chart" id="live-chart"></canvas>
    </div>

    <div class="card mt">
      <div class="card-head">
        <div class="card-title">${i3d("solar", { size: 34 })} Riwayat Energi (Wh)</div>
        <div class="seg" id="range"><button data-r="24h" class="active">24 jam</button><button data-r="7d">7 hari</button></div>
      </div>
      <canvas class="chart" id="hist-chart"></canvas>
      <div class="row-between mt">
        <div class="legend"><span><i style="background:var(--c-ffc85a)"></i>Surya</span><span><i style="background:var(--c-a99bf5)"></i>PLN</span></div>
        <div class="small muted" id="hist-sum"></div>
      </div>
    </div>`;

  let lastLive = 0;
  function update() {
    const m = state.machine;
    if (!m) return;
    const pv = m.solar?.power || 0, grid = m.gridPower || 0, load = m.loadPower || 0, bat = m.solar?.battery || 0;
    $("#e-pv", el).innerHTML = `${num(pv)}<small>W</small>`;
    $("#e-pv-f", el).textContent = `${num(m.solar?.voltage || 0, 1)} V · ${num(m.solar?.current || 0, 2)} A`;
    $("#e-bat", el).innerHTML = `${num(bat, 1)}<small>%</small>`;
    $("#e-bat-f", el).innerHTML = `≈ ${num(bat / 100 * 2400)} Wh tersimpan<div class="meter ${bat < 25 ? "bad" : "ok"}" style="margin-top:6px"><span style="width:${bat}%"></span></div>`;
    $("#e-grid", el).innerHTML = `${num(grid)}<small>W</small>`;
    $("#e-grid-f", el).textContent = `Beban total ${num(load)} W`;
    const t = m.energyToday || {};
    const total = (t.solarWh || 0) + (t.gridWh || 0);
    const share = total ? (t.solarWh || 0) / total * 100 : 0;
    $("#e-share", el).innerHTML = `${num(share, 0)}<small>%</small>`;
    $("#e-share-f", el).textContent = `${num((t.solarWh || 0) / 1000, 2)} kWh surya · ${num((t.gridWh || 0) / 1000, 2)} kWh PLN`;

    $("#f-pv", el).textContent = `${num(pv)} W`;
    $("#f-bat", el).textContent = `${num(bat, 0)}%`;
    $("#f-load", el).textContent = `${num(load)} W`;
    $("#f-grid", el).textContent = grid > 1 ? `+ ${num(grid)} W dari PLN` : "100% mandiri energi";
    $("#a-pv", el).classList.toggle("on", pv > 1);
    const loadArrow = $("#a-load", el);
    loadArrow.classList.toggle("on", load > 1);
    loadArrow.classList.toggle("grid", grid > 1);

    if (Date.now() - lastLive > 1500) {
      lastLive = Date.now();
      const h = state.history;
      lineChart($("#live-chart", el), [
        { color: "#ffc85a", data: h.map(p => ({ x: p.t, y: p.solar })) },
        { color: "#a99bf5", data: h.map(p => ({ x: p.t, y: p.grid })) },
        { color: "#80dee5", data: h.map(p => ({ x: p.t, y: p.load })) }
      ], { yMin: 0, area: true });
    }
  }

  let histBars = [];
  async function loadHistory() {
    const hours = range === "24h" ? 24 : 168;
    const from = Timestamp.fromMillis(Date.now() - hours * 3600e3);
    $("#hist-sum", el).textContent = "Memuat…";
    try {
      const snap = await getDocs(query(sub("telemetry"), where("ts", ">=", from), orderBy("ts", "desc"), limit(5000)));
      const rows = snap.docs.map(d => d.data()).filter(r => r.ts).map(r => ({ t: toDate(r.ts).getTime(), s: r.solarW || 0, g: r.gridW || 0 })).sort((a, b) => a.t - b.t);
      const bucketMs = range === "24h" ? 3600e3 : 86400e3;
      const n = range === "24h" ? 24 : 7;
      const now = new Date();
      const end = range === "24h" ? new Date(now.getFullYear(), now.getMonth(), now.getDate(), now.getHours() + 1).getTime()
                                  : new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1).getTime();
      const buckets = Array.from({ length: n }, (_, i) => ({ start: end - (n - i) * bucketMs, s: 0, g: 0 }));
      for (let i = 0; i < rows.length; i++) {
        const dt = i ? Math.min(60, (rows[i].t - rows[i - 1].t) / 1000) : 15; // detik, jeda > 60 dtk dianggap mati
        const idx = Math.floor((rows[i].t - buckets[0].start) / bucketMs);
        if (idx < 0 || idx >= n) continue;
        buckets[idx].s += rows[i].s * dt / 3600;
        buckets[idx].g += rows[i].g * dt / 3600;
      }
      histBars = buckets.map(b => {
        const d = new Date(b.start);
        return {
          label: range === "24h" ? (d.getHours() % 3 === 0 ? String(d.getHours()).padStart(2, "0") : "") : d.toLocaleDateString("id-ID", { weekday: "short" }),
          values: [{ v: b.s, color: "#ffc85a" }, { v: b.g, color: "#a99bf5" }]
        };
      });
      drawHist();
      const sS = buckets.reduce((a, b) => a + b.s, 0), sG = buckets.reduce((a, b) => a + b.g, 0);
      $("#hist-sum", el).textContent = `Surya ${num(sS / 1000, 2)} kWh · PLN ${num(sG / 1000, 2)} kWh · CO₂ dihindari ≈ ${num(sS / 1000 * IMPACT.gridEmission, 2)} kg`;
    } catch (e) {
      console.warn(e);
      $("#hist-sum", el).textContent = "Gagal memuat riwayat.";
    }
  }
  const drawHist = () => barChart($("#hist-chart", el), histBars, { unit: "Wh" });

  el.querySelectorAll("#range button").forEach(b => b.onclick = () => {
    range = b.dataset.r;
    el.querySelectorAll("#range button").forEach(x => x.classList.toggle("active", x === b));
    loadHistory();
  });

  update();
  loadHistory();
  const unsub = subscribe((s, r) => { if (r === "machine") update(); });
  const onResize = () => { lastLive = 0; update(); drawHist(); };
  window.addEventListener("resize", onResize);
  return () => { unsub(); window.removeEventListener("resize", onResize); };
}
