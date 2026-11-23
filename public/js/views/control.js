// Kontrol mesin jarak jauh
import { db, collection, getDocs, query, orderBy, limit, onSnapshot } from "../firebase.js";
import { state, subscribe, canOperate, sendCommand, isMachineOnline, sub } from "../store.js";
import { OUTPUTS, PLASTICS, STAGES, STATUS, TEMP_MIN, TEMP_MAX } from "../config.js";
import { $, esc, icon, num, toast, dialog, timeAgo } from "../ui.js";
import { i3d, OUTPUT_ICON } from "../art.js";

export default async function control(el) {
  const allowed = canOperate();
  const m0 = state.machine || {};
  const form = {
    mode: m0.mode || "filament",
    plasticType: m0.plasticType || "HDPE",
    targetTemp: m0.targetTemp || 205,
    extrudeRpm: m0.extrudeRpm || 28,
    inputKg: 1,
    timerMin: 0,
    recipeId: ""
  };
  let recipes = [];

  el.innerHTML = `
    ${allowed ? "" : `<div class="banner info">${icon("info", 18)} Akun Anda berperan <b>viewer</b> — kontrol hanya dapat dilihat.</div>`}
    <div id="ctl-banner"></div>
    <div class="grid g-3">
      <div class="card span-2" style="order:2">
        <div class="card-head"><div class="card-title">${i3d("recipe", { size: 34 })} Pengaturan batch</div></div>

        <div class="eyebrow" style="margin-bottom:8px">Mode Output</div>
        <div class="option-cards" id="modes">
          ${Object.entries(OUTPUTS).map(([k, o]) => `
            <button class="opt" data-mode="${k}" type="button" ${allowed ? "" : "disabled"}>
              ${i3d(OUTPUT_ICON[k] || "sheet", { size: 50 })}<b>${o.short}</b><span class="small">${o.label}</span>
            </button>`).join("")}
        </div>

        <div class="form-grid mt">
          <div class="field">
            <label for="c-recipe">Resep</label>
            <select class="input" id="c-recipe" ${allowed ? "" : "disabled"}><option value="">— Manual —</option></select>
          </div>
          <div class="field">
            <label for="c-plastic">Jenis Plastik</label>
            <select class="input" id="c-plastic" ${allowed ? "" : "disabled"}>
              ${Object.entries(PLASTICS).map(([k, p]) => `<option value="${k}">${p.label} (#${p.code}) · ${p.temp[0]}–${p.temp[1]} °C</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label for="c-input">Berat input (kg)</label>
            <input class="input" id="c-input" type="number" min="0.1" max="5" step="0.1" ${allowed ? "" : "disabled"}>
          </div>
          <div class="field">
            <label for="c-timer">Timer (menit, 0 = otomatis)</label>
            <input class="input" id="c-timer" type="number" min="0" max="240" step="1" ${allowed ? "" : "disabled"}>
          </div>
        </div>

        <div class="field">
          <div class="row-between"><label for="c-temp">Suhu target heater</label><b class="mono" id="c-temp-v"></b></div>
          <input id="c-temp" type="range" min="${TEMP_MIN}" max="${TEMP_MAX}" step="1" ${allowed ? "" : "disabled"}>
          <div class="row-between small muted"><span>${TEMP_MIN} °C</span><span id="c-temp-hint"></span><span>${TEMP_MAX} °C</span></div>
        </div>
        <div class="field">
          <div class="row-between"><label for="c-rpm">Kecepatan ekstruder</label><b class="mono" id="c-rpm-v"></b></div>
          <input id="c-rpm" type="range" min="10" max="60" step="1" ${allowed ? "" : "disabled"}>
        </div>
      </div>

      <div class="stack" style="order:1">
        <div class="card hero">
          <div class="card-head"><div class="card-title">${i3d("control", { size: 34 })} Panel LCD 4,3"</div><span id="ctl-chip"></span></div>
          <div class="lcd" id="lcd"></div>
        </div>
        <div class="card">
          <div class="big-actions" id="actions"></div>
          <div style="margin-top:14px">
            <button class="estop" id="btn-estop" ${allowed ? "" : "disabled"}>${icon("stop", 22)} Stop Darurat</button>
          </div>
        </div>
      </div>
    </div>

    <div class="card mt">
      <div class="card-head"><div class="card-title">${i3d("chart", { size: 34 })} Log perintah</div></div>
      <div class="table-wrap"><table class="tbl"><thead><tr><th>Waktu</th><th>Perintah</th><th>Parameter</th><th>Oleh</th></tr></thead><tbody id="cmd-log"><tr><td colspan="4" class="muted">Memuat…</td></tr></tbody></table></div>
    </div>`;

  // Resep
  try {
    const snap = await getDocs(query(collection(db, "recipes"), orderBy("name")));
    recipes = snap.docs.map(d => ({ id: d.id, ...d.data() }));
    $("#c-recipe", el).innerHTML += recipes.map(r => `<option value="${r.id}">${esc(r.name)}</option>`).join("");
  } catch (e) { console.warn(e); }

  const fields = () => {
    el.querySelectorAll("#modes .opt").forEach(b => b.classList.toggle("active", b.dataset.mode === form.mode));
    $("#c-recipe", el).value = form.recipeId;
    $("#c-plastic", el).value = form.plasticType;
    $("#c-input", el).value = form.inputKg;
    $("#c-timer", el).value = form.timerMin;
    $("#c-temp", el).value = form.targetTemp;
    $("#c-temp-v", el).textContent = `${form.targetTemp} °C`;
    const p = PLASTICS[form.plasticType];
    const ok = p && form.targetTemp >= p.temp[0] && form.targetTemp <= p.temp[1];
    $("#c-temp-hint", el).innerHTML = p ? `<span class="${ok ? "tone-ok" : "tone-warn"}">Rekomendasi ${p.label}: ${p.temp[0]}–${p.temp[1]} °C</span>` : "";
    $("#c-rpm", el).value = form.extrudeRpm;
    $("#c-rpm-v", el).textContent = `${form.extrudeRpm} RPM`;
  };
  fields();

  el.querySelectorAll("#modes .opt").forEach(b => b.onclick = () => { form.mode = b.dataset.mode; form.recipeId = ""; fields(); });
  $("#c-recipe", el).onchange = e => {
    const r = recipes.find(x => x.id === e.target.value);
    form.recipeId = e.target.value;
    if (r) Object.assign(form, { mode: r.mode, plasticType: r.plasticType, targetTemp: r.targetTemp, extrudeRpm: r.extrudeRpm });
    fields();
  };
  $("#c-plastic", el).onchange = e => { form.plasticType = e.target.value; form.recipeId = ""; fields(); };
  $("#c-input", el).onchange = e => { form.inputKg = Math.min(5, Math.max(0.1, Number(e.target.value) || 1)); fields(); };
  $("#c-timer", el).onchange = e => { form.timerMin = Math.max(0, Number(e.target.value) || 0); fields(); };
  $("#c-temp", el).oninput = e => { form.targetTemp = Number(e.target.value); form.recipeId = ""; fields(); renderActions(); };
  $("#c-rpm", el).oninput = e => { form.extrudeRpm = Number(e.target.value); form.recipeId = ""; fields(); };

  async function run(cmd, params = {}, okMsg) {
    try {
      sendCommand(cmd, params).catch(e => toast("Gagal mengirim perintah: " + (e.code || e.message), "bad"));
      toast(okMsg || "Perintah dikirim.", "ok");
    } catch (e) {
      toast("Gagal: " + e.message, "bad");
    }
  }

  let actionsKey = "";
  function renderActions() {
    const m = state.machine || {};
    const online = isMachineOnline(m);
    const s = m.status || "idle";
    const key = `${online}|${s}|${form.targetTemp}`;
    const dis = !allowed || !online ? "disabled" : "";
    const btns = [];
    if (s === "idle") btns.push(`<button class="btn btn-ok" data-a="start" ${dis} style="grid-column:span 2">${icon("play", 18)} Mulai Batch</button>`);
    if (s === "running") btns.push(`<button class="btn btn-warn" data-a="pause" ${dis}>${icon("pause", 18)} Jeda</button>`);
    if (s === "paused") btns.push(`<button class="btn btn-ok" data-a="resume" ${dis}>${icon("play", 18)} Lanjut</button>`);
    if (["running", "paused"].includes(s)) btns.push(`<button class="btn" data-a="stop" ${dis}>${icon("stop", 18)} Stop</button>`);
    if (["running", "paused"].includes(s)) btns.push(`<button class="btn" data-a="setTemp" ${dis} style="grid-column:span 2">${icon("thermo", 18)} Terapkan Suhu ${form.targetTemp} °C</button>`);
    if (["error", "emergency"].includes(s)) btns.push(`<button class="btn btn-brand" data-a="reset" ${dis} style="grid-column:span 2">${icon("check", 18)} Reset Gangguan</button>`);
    btns.push(`<button class="btn" data-a="refill" ${dis} style="grid-column:span 2">${icon("drop", 18)} Tandai Hopper & Air Terisi</button>`);
    if (key !== actionsKey) { actionsKey = key; $("#actions", el).innerHTML = btns.join(""); }
    $("#btn-estop", el).disabled = !allowed || !online || s === "emergency";

    const st = online ? STATUS[s] || STATUS.idle : STATUS.offline;
    $("#ctl-chip", el).innerHTML = `<span class="chip tone-${st.tone}"><span class="dot"></span>${st.label}</span>`;
    $("#ctl-banner", el).innerHTML = online || !allowed ? "" : `<div class="banner warn">${icon("wifi", 18)} Mesin offline — perintah tidak dapat dikirim. Aktifkan <b>Simulasi digital twin</b> di Menu untuk demo.</div>`;

    const stage = STAGES[m.stage]?.label || "-";
    const pad = (a, b) => `${a}`.padEnd(11, " ") + b;
    $("#lcd", el).innerHTML = [
      `MEGURU-01   ${new Date().toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" })}`,
      pad("STATUS", `: ${st.label.toUpperCase()}`),
      pad("TAHAP", `: ${m.batch ? stage : "-"}`),
      pad("MODE", `: ${OUTPUTS[m.mode]?.short || "-"} / ${m.plasticType || "-"}`),
      pad("SUHU", `: ${num(m.temps?.z3 || 0, 0)}/${m.targetTemp || 0} °C`),
      pad("SURYA", `: ${num(m.solar?.power || 0)} W  BAT ${num(m.solar?.battery || 0)}%`),
      pad("BERAT", `: ${num(m.weight || 0, 3)} kg`)
    ].map(l => esc(l).replace(/ /g, "&nbsp;")).join("<br>");
  }

  $("#actions", el).addEventListener("click", async e => {
    const a = e.target.closest("[data-a]")?.dataset.a;
    if (!a) return;
    if (a === "start") {
      const p = PLASTICS[form.plasticType];
      const ok = await dialog({
        title: "Mulai batch baru?",
        body: `<div class="stack small">
          <div class="row-between"><span>Mode output</span><b>${OUTPUTS[form.mode].label}</b></div>
          <div class="row-between"><span>Plastik</span><b>${p.label}</b></div>
          <div class="row-between"><span>Suhu target</span><b>${form.targetTemp} °C</b></div>
          <div class="row-between"><span>Ekstruder</span><b>${form.extrudeRpm} RPM</b></div>
          <div class="row-between"><span>Input</span><b>${form.inputKg} kg</b></div>
          <div class="row-between"><span>Timer</span><b>${form.timerMin ? form.timerMin + " menit" : "Otomatis"}</b></div>
          <p class="muted">Pastikan plastik sudah dipilah dan tidak ada orang di area shredder.</p></div>`,
        confirmText: "Mulai", tone: "ok"
      });
      if (ok) run("start", { ...form }, "Perintah mulai dikirim ke mesin.");
    } else if (a === "stop") {
      if (await dialog({ title: "Hentikan batch?", body: "Batch yang berjalan akan dibatalkan dan dicatat sebagai <b>aborted</b>.", confirmText: "Hentikan", tone: "bad" }))
        run("stop", {}, "Perintah stop dikirim.");
    } else if (a === "setTemp") {
      run("setTemp", { targetTemp: form.targetTemp }, `Suhu target ${form.targetTemp} °C dikirim.`);
    } else {
      run(a, {}, { pause: "Mesin dijeda.", resume: "Proses dilanjutkan.", reset: "Reset dikirim.", refill: "Level hopper & air ditandai penuh." }[a]);
    }
  });

  $("#btn-estop", el).onclick = async () => {
    const ok = await dialog({
      title: "⚠ Aktifkan STOP DARURAT?",
      body: "Semua motor dan heater akan dimatikan seketika. Gunakan hanya dalam kondisi bahaya.",
      confirmText: "STOP SEKARANG", tone: "bad"
    });
    if (ok) run("estop", {}, "Stop darurat diaktifkan!");
  };

  // Log perintah
  const unsubLog = onSnapshot(query(sub("events"), orderBy("createdAt", "desc"), limit(10)), snap => {
    const rows = snap.docs.map(d => d.data());
    $("#cmd-log", el).innerHTML = rows.length ? rows.map(r => `
      <tr><td class="small">${timeAgo(r.createdAt)}</td><td><span class="chip">${esc(r.cmd)}</span></td>
      <td class="small muted mono">${esc(Object.entries(r.params || {}).filter(([k]) => !["by", "byName", "at", "cmd"].includes(k)).map(([k, v]) => `${k}=${v}`).join(" ") || "-")}</td>
      <td class="small">${esc(r.by || "-")}</td></tr>`).join("") : `<tr><td colspan="4" class="muted">Belum ada perintah.</td></tr>`;
  }, () => {});

  renderActions();
  const unsub = subscribe((s, reason) => { if (reason === "machine") renderActions(); });
  const iv = setInterval(renderActions, 5000);
  return () => { unsub(); unsubLog(); clearInterval(iv); };
}
