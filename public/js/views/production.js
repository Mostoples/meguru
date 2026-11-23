// Produksi: riwayat batch, rendemen, stok output, ekspor CSV
import { query, orderBy, limit, onSnapshot, addDoc, serverTimestamp, Timestamp } from "../firebase.js";
import { state, sub, canOperate } from "../store.js";
import { OUTPUTS, PLASTICS } from "../config.js";
import { $, esc, icon, num, fmtDateTime, toDate, downloadCSV, dialog, toast, barChart } from "../ui.js";
import { i3d } from "../art.js";

export default function production(el) {
  let batches = [];
  let filter = { mode: "", plastic: "", status: "" };

  el.innerHTML = `
    <div class="grid g-4" id="prod-stats"></div>

    <div class="grid g-3 mt">
      <div class="card span-2">
        <div class="card-head"><div class="card-title">${i3d("chart", { size: 34 })} Output per Hari (kg, 14 hari)</div>
          <div class="legend">${Object.entries(OUTPUTS).map(([k, o], i) => `<span><i style="background:var(--c-${COLORS[k].slice(1)})"></i>${o.short}</span>`).join("")}</div></div>
        <canvas class="chart" id="prod-chart"></canvas>
      </div>
      <div class="card">
        <div class="card-head"><div class="card-title">${i3d("sheet", { size: 34 })} Stok Produk</div></div>
        <div class="stack" id="stock"></div>
      </div>
    </div>

    <div class="card mt">
      <div class="card-head">
        <div class="card-title">${i3d("recipe", { size: 34 })} Riwayat Batch</div>
        <div class="row">
          <select class="input" id="f-mode" style="width:auto"><option value="">Semua output</option>${Object.entries(OUTPUTS).map(([k, o]) => `<option value="${k}">${o.short}</option>`).join("")}</select>
          <select class="input" id="f-plastic" style="width:auto"><option value="">Semua plastik</option>${Object.keys(PLASTICS).map(k => `<option>${k}</option>`).join("")}</select>
          <select class="input" id="f-status" style="width:auto"><option value="">Semua status</option><option value="completed">Selesai</option><option value="aborted">Dibatalkan</option></select>
          ${canOperate() ? `<button class="btn btn-sm" id="btn-manual">${icon("plus", 16)} Catat Manual</button>` : ""}
          <button class="btn btn-sm btn-brand" id="btn-csv">${icon("download", 16)} CSV</button>
        </div>
      </div>
      <div class="table-wrap">
        <table class="tbl">
          <thead><tr><th>Mulai</th><th>Output</th><th>Plastik</th><th class="num">Input</th><th class="num">Hasil</th><th class="num">Rendemen</th><th class="num">Durasi</th><th class="num">Surya</th><th>Status</th><th>Operator</th></tr></thead>
          <tbody id="rows"><tr><td colspan="10" class="muted">Memuat…</td></tr></tbody>
        </table>
      </div>
    </div>`;

  const filtered = () => batches.filter(b =>
    (!filter.mode || b.mode === filter.mode) && (!filter.plastic || b.plasticType === filter.plastic) && (!filter.status || b.status === filter.status));

  function render() {
    const done = batches.filter(b => b.status === "completed");
    const inKg = done.reduce((a, b) => a + (b.inputKg || 0), 0);
    const outKg = done.reduce((a, b) => a + (b.outputKg || 0), 0);
    const avgDur = done.length ? done.reduce((a, b) => a + (b.durationSec || 0), 0) / done.length : 0;
    $("#prod-stats", el).innerHTML = [
      ["box", "Batch Selesai", num(done.length), "", `${batches.length - done.length} dibatalkan`],
      ["recycle", "Plastik Diolah", num(inKg, 2), "kg", "dari 200 batch terakhir"],
      ["scale", "Produk Dihasilkan", num(outKg, 2), "kg", ""],
      ["gauge", "Rendemen Rata-rata", num(inKg ? outKg / inKg * 100 : 0, 1), "%", `Durasi rata-rata ${num(avgDur / 60, 1)} mnt`]
    ].map(([ic, l, v, u, f]) => `<div class="card stat"><div class="top"><span>${l}</span><span class="ic-wrap">${i3d({ box: "recycle", recycle: "hopper", sheet: "filament", gauge: "gauge", scale: "scale", control: "gauge" }[ic] || "chart", { size: 44 })}</span></div><div class="val">${v}<small>${u}</small></div><div class="foot">${f}</div></div>`).join("");

    const stock = Object.fromEntries(Object.keys(OUTPUTS).map(k => [k, 0]));
    done.forEach(b => { stock[b.mode] = (stock[b.mode] || 0) + (b.outputKg || 0); });
    const maxS = Math.max(0.001, ...Object.values(stock));
    $("#stock", el).innerHTML = Object.entries(OUTPUTS).map(([k, o]) => `
      <div class="card-inset">
        <div class="row-between"><span class="row" style="gap:8px">${icon(o.icon, 18)}<b>${o.short}</b></span><b class="mono">${num(stock[k], 2)} kg</b></div>
        <div class="meter" style="margin-top:8px"><span style="width:${stock[k] / maxS * 100}%;background:var(--c-${COLORS[k].slice(1)})"></span></div>
      </div>`).join("");

    const rows = filtered();
    $("#rows", el).innerHTML = rows.length ? rows.map(b => `
      <tr>
        <td class="small">${fmtDateTime(b.startedAt)}</td>
        <td>${icon(OUTPUTS[b.mode]?.icon || "box", 16)} ${esc(OUTPUTS[b.mode]?.short || b.mode)}</td>
        <td><span class="chip">${esc(b.plasticType)}</span></td>
        <td class="num">${num(b.inputKg, 2)} kg</td>
        <td class="num">${num(b.outputKg, 2)} kg</td>
        <td class="num">${b.status === "completed" ? num(b.yieldPct, 1) + "%" : "—"}</td>
        <td class="num">${num((b.durationSec || 0) / 60, 1)} mnt</td>
        <td class="num">${num(b.solarWh || 0, 1)} Wh</td>
        <td>${b.status === "completed" ? `<span class="chip tone-ok">Selesai</span>` : `<span class="chip tone-warn">Dibatalkan</span>`}</td>
        <td class="small">${esc(b.operator || "-")}${b.simulated ? ` <span class="muted">(sim)</span>` : ""}</td>
      </tr>`).join("") : `<tr><td colspan="10"><div class="empty">${icon("box", 28)}<p>Belum ada batch. Mulai dari halaman <a href="#/control">Kontrol</a>.</p></div></td></tr>`;

    drawChart();
  }

  function drawChart() {
    const days = 14;
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const bars = Array.from({ length: days }, (_, i) => {
      const d = new Date(today.getTime() - (days - 1 - i) * 86400e3);
      const vals = Object.fromEntries(Object.keys(OUTPUTS).map(k => [k, 0]));
      batches.forEach(b => {
        const t = toDate(b.startedAt);
        if (b.status === "completed" && t && t >= d && t < new Date(d.getTime() + 86400e3)) vals[b.mode] += b.outputKg || 0;
      });
      return { label: i % 2 === 0 ? d.getDate().toString() : "", values: Object.entries(vals).map(([k, v]) => ({ v, color: COLORS[k] })) };
    });
    barChart($("#prod-chart", el), bars, { unit: "kg" });
  }

  const unsub = onSnapshot(query(sub("batches"), orderBy("startedAt", "desc"), limit(200)), snap => {
    batches = snap.docs.map(d => ({ id: d.id, ...d.data() }));
    render();
  }, e => { $("#rows", el).innerHTML = `<tr><td colspan="10" class="muted">Gagal memuat: ${esc(e.code)}</td></tr>`; });

  ["mode", "plastic", "status"].forEach(k => $(`#f-${k}`, el).onchange = e => { filter[k] = e.target.value; render(); });

  $("#btn-csv", el).onclick = () => {
    downloadCSV(`meguru-batch-${new Date().toISOString().slice(0, 10)}.csv`, [
      ["mulai", "selesai", "output", "plastik", "input_kg", "hasil_kg", "rendemen_pct", "durasi_detik", "suhu_target", "surya_wh", "pln_wh", "status", "operator"],
      ...filtered().map(b => [fmtDateTime(b.startedAt), fmtDateTime(b.endedAt), b.mode, b.plasticType, b.inputKg, b.outputKg, b.yieldPct, b.durationSec, b.targetTemp, b.solarWh, b.gridWh, b.status, b.operator])
    ]);
  };

  $("#btn-manual", el)?.addEventListener("click", async () => {
    const data = await dialog({
      title: "Catat batch manual",
      confirmText: "Simpan",
      body: `<form class="form-grid">
        <div class="field"><label>Output</label><select class="input" name="mode">${Object.entries(OUTPUTS).map(([k, o]) => `<option value="${k}">${o.short}</option>`).join("")}</select></div>
        <div class="field"><label>Plastik</label><select class="input" name="plasticType">${Object.keys(PLASTICS).map(k => `<option>${k}</option>`).join("")}</select></div>
        <div class="field"><label>Input (kg)</label><input class="input" name="inputKg" type="number" step="0.01" min="0.01" required></div>
        <div class="field"><label>Hasil (kg)</label><input class="input" name="outputKg" type="number" step="0.01" min="0" required></div>
        <div class="field"><label>Durasi (menit)</label><input class="input" name="durationMin" type="number" step="1" min="1" value="30" required></div>
        <div class="field"><label>Suhu (°C)</label><input class="input" name="targetTemp" type="number" min="160" max="230" value="200" required></div>
      </form>`
    });
    if (!data) return;
    const inputKg = Number(data.inputKg), outputKg = Number(data.outputKg);
    if (outputKg > inputKg) return toast("Hasil tidak boleh melebihi input.", "bad");
    const end = Date.now(), dur = Number(data.durationMin) * 60;
    try {
      await addDoc(sub("batches"), {
        status: "completed", mode: data.mode, plasticType: data.plasticType, targetTemp: Number(data.targetTemp),
        inputKg, outputKg, yieldPct: Math.round(outputKg / inputKg * 1000) / 10,
        startedAt: Timestamp.fromMillis(end - dur * 1000), endedAt: Timestamp.fromMillis(end), durationSec: dur,
        solarWh: 0, gridWh: 0, operator: state.profile?.name || "", manual: true, createdAt: serverTimestamp()
      });
      toast("Batch tersimpan.", "ok");
    } catch (e) { toast("Gagal menyimpan: " + e.code, "bad"); }
  });

  const onResize = () => drawChart();
  window.addEventListener("resize", onResize);
  return () => { unsub(); window.removeEventListener("resize", onResize); };
}

const COLORS = { filament: "#80dee5", sheet: "#5fe0a8", pvc: "#a99bf5" };
