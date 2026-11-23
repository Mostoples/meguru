// Dashboard real-time
import { state, subscribe, isMachineOnline, canOperate } from "../store.js";
import { STAGES, STATUS, OUTPUTS, PLASTICS, TEMP_MIN, TEMP_MAX, TEMP_LIMIT } from "../config.js";
import { $, esc, icon, num, lineChart, timeAgo, duration } from "../ui.js";
import { twinHTML, updateTwin, initTwin } from "../b2twin.js";
import { still, machine as mimg, STAGE_ICON, i3d } from "../art.js";

const stat = (id, ic, label) => `
  <div class="card stat">
    <div class="top"><span>${label}</span><span class="ic-wrap">${i3d(ic, { size: 44 })}</span></div>
    <div class="val" id="${id}-val">—</div>
    <div class="foot" id="${id}-foot">&nbsp;</div>
  </div>`;

export default function dashboard(el) {
  const hour = new Date().getHours();
  const salam = hour < 11 ? "Selamat pagi" : hour < 15 ? "Selamat siang" : hour < 18 ? "Selamat sore" : "Selamat malam";
  el.innerHTML = `
    <div class="hello"><div style="flex:1;min-width:0"><small>${salam},</small><h2>${esc(state.profile?.name?.split(" ")[0] || "Operator")}</h2></div>
      <a class="btn btn-sm" href="#/alerts">${icon("bell", 16)} Notifikasi</a></div>
    <div id="dash-banner"></div>

    <div class="card hero device-card">
      <div class="dc-halo"></div>
      <img class="dc-img" src="${mimg("b2_hero")}" alt="Mesin MEGURU B2" width="220" height="300">
      <div class="dc-text">
        <span class="chip" id="mode-chip"></span>
        <h3>${esc(state.machine?.name || "MEGURU-01")}</h3>
        <p id="s-status-foot">&nbsp;</p>
        <div class="dc-big" id="s-status-val">—</div>
        <div class="dc-act"><a class="btn btn-sm btn-brand" href="#/control">${icon("sliders", 16)} Kontrol mesin</a></div>
      </div>
    </div>

    <div class="grid g-4 mt">
      ${stat("s-temp", "heater", "Suhu nozzle (Z3)")}
      ${stat("s-solar", "solar", "Daya surya")}
      ${stat("s-batt", "battery", "Baterai")}
      ${stat("s-weight", "scale", "Timbangan")}
    </div>

    <div class="card mt">
      <div class="card-head">
        <div class="card-title">${i3d("recycle", { size: 34 })} Alur proses</div>
        <div class="row small muted" id="batch-info"></div>
      </div>
      <div class="pipeline" id="pipeline"></div>
    </div>

    <div class="card mt">
      <div class="card-head"><div class="card-title">${i3d("gauge", { size: 34 })} Digital twin B2</div><span class="chip tone-muted">tembus pandang</span></div>
      ${twinHTML()}
    </div>

    <div class="card mt">
      <div class="card-head">
        <div class="card-title">${i3d("heater", { size: 34 })} Heater 3 zona</div>
        <span class="chip mono" id="target-chip"></span>
      </div>
      <div class="temps" id="temps"></div>
      <canvas class="chart mt" id="temp-chart" aria-label="Grafik suhu 10 menit terakhir"></canvas>
      <div class="legend mt"><span><i style="background:var(--c-6fb6ff)"></i>Z1 feed</span><span><i style="background:var(--c-80dee5)"></i>Z2 kompresi</span><span><i style="background:var(--c-ff9f5a)"></i>Z3 nozzle</span><span><i style="background:rgba(25,185,122,.3)"></i>${TEMP_MIN}–${TEMP_MAX} °C</span></div>
    </div>

    <div class="grid g-4 mt">
      ${stat("s-rpm", "shredder", "Shredder")}
      ${stat("s-hopper", "hopper", "Level hopper")}
      ${stat("s-water", "wash", "Air pre-cleaning")}
      <a class="card stat" href="#/production" style="color:inherit;text-decoration:none">
        <div class="top"><span>Produksi</span><span class="ic-wrap">${i3d("chart", { size: 44 })}</span></div>
        <div class="val" id="s-total-val">—</div><div class="foot">Total hasil · riwayat →</div></a>
    </div>

    <div class="card mt">
      <div class="card-head"><div class="card-title">${i3d("solar", { size: 34 })} Aliran daya</div><a class="btn btn-sm btn-ghost" href="#/energy">Detail →</a></div>
      <canvas class="chart sm" id="power-chart"></canvas>
      <div class="legend mt"><span><i style="background:var(--c-ffc85a)"></i>Surya</span><span><i style="background:var(--c-a99bf5)"></i>PLN</span><span><i style="background:var(--c-80dee5)"></i>Beban</span></div>
    </div>

    <div class="card mt">
      <div class="card-head"><div class="card-title">${i3d("bell", { size: 34 })} Notifikasi terbaru</div><a class="btn btn-sm btn-ghost" href="#/alerts">Semua →</a></div>
      <div id="recent-alerts"></div>
    </div>`;

  initTwin($("#twin", el), () => state.machine && isMachineOnline(state.machine) ? state.machine : { status: "idle", solar: {} });

  let lastChart = 0;

  function update() {
    const m = state.machine;
    const banner = $("#dash-banner", el);
    if (!state.machineLoaded) return;
    if (!m) {
      banner.innerHTML = `<div class="banner info">${icon("info", 18)} Data mesin belum tersedia. ${canOperate() ? "Menyiapkan data awal…" : "Minta operator/admin untuk mengaktifkan mesin."}</div>`;
      return;
    }
    const online = isMachineOnline(m);
    banner.innerHTML = online ? "" : `<div class="banner warn">${icon("wifi", 18)} Mesin offline (update terakhir ${timeAgo(m.updatedAt)}). ${canOperate() ? "Aktifkan <b>Simulasi digital twin</b> di Menu untuk demo, atau hubungkan firmware ESP32." : ""}</div>`;

    const st = online ? STATUS[m.status] || STATUS.idle : STATUS.offline;
    $("#s-status-val", el).innerHTML = `<span class="tone-${st.tone}">${st.label}</span>`;
    $("#s-status-foot", el).textContent = `${OUTPUTS[m.mode]?.short || "-"} · ${PLASTICS[m.plasticType]?.label || m.plasticType || "-"}`;

    const z3 = m.temps?.z3 ?? 0;
    $("#s-temp-val", el).innerHTML = `${num(z3, 1)}<small>°C</small>`;
    $("#s-temp-foot", el).textContent = `Target ${m.targetTemp} °C`;
    $("#s-solar-val", el).innerHTML = `${num(m.solar?.power)}<small>W</small>`;
    $("#s-solar-foot", el).textContent = `PLN ${num(m.gridPower)} W · Beban ${num(m.loadPower)} W`;
    const batt = m.solar?.battery ?? 0;
    $("#s-batt-val", el).innerHTML = `${num(batt, 0)}<small>%</small>`;
    $("#s-batt-foot", el).innerHTML = `<div class="meter ${batt < 25 ? "bad" : "ok"}"><span style="width:${batt}%"></span></div>`;

    // Pipeline
    const active = ["running", "paused", "error", "emergency"].includes(m.status) && m.batch;
    $("#pipeline", el).innerHTML = STAGES.map((s, i) => {
      let cls = "";
      if (active) {
        if (i < m.stage) cls = "done";
        else if (i === m.stage) cls = m.status === "paused" ? "active paused" : ["error", "emergency"].includes(m.status) ? "active fault" : "active";
      }
      const prog = i === m.stage && active ? `<div class="meter prog"><span style="width:${Math.round((m.stageProgress || 0) * 100)}%"></span></div>` : "";
      return `<div class="pipe-step ${cls}"><div class="pipe-node"><img src="${still(STAGE_ICON[s.key])}" alt="" width="60" height="60"><em>${cls.includes("done") ? "✓" : i + 1}</em></div><b>${s.label}</b><span>${s.desc}</span>${prog}</div>`;
    }).join("");

    const act = $("#pipeline .pipe-step.active", el);
    if (act && act.dataset.seen !== String(m.stage)) { act.dataset.seen = m.stage; act.parentElement.scrollTo({ left: act.offsetLeft - 18, behavior: "smooth" }); }
    const b = m.batch;
    $("#batch-info", el).innerHTML = b
      ? `<span class="chip">${icon("box", 14)} Input ${num(b.inputKg, 2)} kg</span><span class="chip">${icon("control", 14)} ${duration(Date.now() - b.startedAt)}</span>`
      : `<span>Tidak ada batch berjalan</span>`;

    $("#mode-chip", el).innerHTML = `${icon(OUTPUTS[m.mode]?.icon || "box", 14)} ${OUTPUTS[m.mode]?.label || "-"}`;
    updateTwin($("#twin", el), online ? m : { status: "idle", solar: {} });

    $("#target-chip", el).textContent = `Target ${m.targetTemp} °C`;
    $("#temps", el).innerHTML = ["z1", "z2", "z3"].map((z, i) => {
      const v = m.temps?.[z] ?? 0;
      const cls = v > TEMP_LIMIT ? "over" : v >= TEMP_MIN ? "hot" : "";
      return `<div class="card-inset temp-zone"><div class="eyebrow">Zona ${i + 1}</div><div class="v ${cls}">${num(v, 1)}°</div></div>`;
    }).join("");

    $("#s-rpm-val", el).innerHTML = `${num(m.shredderRpm)}<small>RPM</small>`;
    $("#s-rpm-foot", el).innerHTML = `Beban motor ${num(m.motorLoad)}%<div class="meter" style="margin-top:6px"><span style="width:${m.motorLoad || 0}%"></span></div>`;
    $("#s-hopper-val", el).innerHTML = `${num(m.hopperLevel)}<small>%</small>`;
    $("#s-hopper-foot", el).innerHTML = `<div class="meter ${m.hopperLevel < 15 ? "bad" : ""}"><span style="width:${m.hopperLevel}%"></span></div>`;
    $("#s-water-val", el).innerHTML = `${num(m.waterLevel)}<small>%</small>`;
    $("#s-water-foot", el).innerHTML = `<div class="meter ${m.waterLevel < 15 ? "bad" : ""}"><span style="width:${m.waterLevel}%"></span></div>`;
    $("#s-weight-val", el).innerHTML = `${num(m.weight || 0, 3)}<small>kg</small>`;
    $("#s-weight-foot", el).textContent = "Batch berjalan";
    $("#s-total-val", el).innerHTML = `${num(m.totals?.outputKg || 0, 1)}<small>kg</small>`;

    if (Date.now() - lastChart > 1500) {
      lastChart = Date.now();
      drawCharts();
    }
  }

  function drawCharts() {
    const h = state.history;
    lineChart($("#temp-chart", el), [
      { color: "#6fb6ff", data: h.map(p => ({ x: p.t, y: p.z1 })) },
      { color: "#80dee5", data: h.map(p => ({ x: p.t, y: p.z2 })) },
      { color: "#ff9f5a", data: h.map(p => ({ x: p.t, y: p.z3 })) }
    ], { yMin: 0, yMax: 260, bands: [{ from: TEMP_MIN, to: TEMP_MAX, color: "rgba(25,185,122,.08)" }] });
    lineChart($("#power-chart", el), [
      { color: "#ffc85a", data: h.map(p => ({ x: p.t, y: p.solar })) },
      { color: "#a99bf5", data: h.map(p => ({ x: p.t, y: p.grid })) },
      { color: "#80dee5", data: h.map(p => ({ x: p.t, y: p.load })) }
    ], { yMin: 0 });
  }

  function renderAlerts() {
    const list = state.alerts.slice(0, 4);
    $("#recent-alerts", el).innerHTML = list.length ? list.map(a => `
      <div class="alert-item ${a.ack ? "acked" : ""}">
        <div class="ic-wrap tone-${a.level === "critical" ? "bad" : a.level === "warning" ? "warn" : "brand"}">${icon(a.level === "info" ? "info" : "alert", 18)}</div>
        <div class="msg"><b>${esc(a.message)}</b><span class="small muted">${timeAgo(a.createdAt)}</span></div>
      </div>`).join("") : `<div class="empty">${i3d("bell", { size: 84 })}<p>Belum ada notifikasi.</p></div>`;
  }

  update();
  renderAlerts();
  const unsub = subscribe((s, reason) => {
    if (reason === "machine") update();
    if (reason === "alerts") renderAlerts();
  });
  const onResize = () => drawCharts();
  window.addEventListener("resize", onResize);
  const iv = setInterval(update, 5000);
  return () => { unsub(); clearInterval(iv); window.removeEventListener("resize", onResize); };
}
