// Resep proses
import { db, collection, query, orderBy, onSnapshot, addDoc, updateDoc, deleteDoc, doc, serverTimestamp } from "../firebase.js";
import { canOperate, isAdmin } from "../store.js";
import { OUTPUTS, PLASTICS, TEMP_MIN, TEMP_MAX } from "../config.js";
import { $, esc, icon, dialog, toast } from "../ui.js";
import { i3d, OUTPUT_ICON } from "../art.js";

export default function recipes(el) {
  let list = [];
  el.innerHTML = `
    <div class="row-between" style="margin-bottom:16px">
      <p class="muted">Resep menyimpan parameter terbaik untuk tiap kombinasi plastik & output, agar hasil konsisten antar operator.</p>
      ${canOperate() ? `<button class="btn btn-brand" id="btn-add">${icon("plus", 18)} Resep Baru</button>` : ""}
    </div>
    <div class="grid g-3" id="list"><div class="card skeleton" style="height:180px"></div></div>`;

  const form = (r = {}) => `<form>
    <div class="field"><label>Nama resep</label><input class="input" name="name" required maxlength="60" value="${esc(r.name || "")}"></div>
    <div class="form-grid">
      <div class="field"><label>Plastik</label><select class="input" name="plasticType">${Object.keys(PLASTICS).map(k => `<option ${r.plasticType === k ? "selected" : ""}>${k}</option>`).join("")}</select></div>
      <div class="field"><label>Output</label><select class="input" name="mode">${Object.entries(OUTPUTS).map(([k, o]) => `<option value="${k}" ${r.mode === k ? "selected" : ""}>${o.short}</option>`).join("")}</select></div>
      <div class="field"><label>Suhu target (°C)</label><input class="input" type="number" name="targetTemp" min="${TEMP_MIN}" max="${TEMP_MAX}" required value="${r.targetTemp ?? 200}"></div>
      <div class="field"><label>Ekstruder (RPM)</label><input class="input" type="number" name="extrudeRpm" min="10" max="60" required value="${r.extrudeRpm ?? 30}"></div>
      <div class="field"><label>Waktu cacah (menit)</label><input class="input" type="number" name="shredMin" min="1" max="30" required value="${r.shredMin ?? 3}"></div>
      <div class="field"><label>Kipas pendingin (%)</label><input class="input" type="number" name="coolingPct" min="0" max="100" required value="${r.coolingPct ?? 60}"></div>
    </div>
    <div class="field"><label>Catatan</label><textarea class="input" name="notes" rows="2" maxlength="300">${esc(r.notes || "")}</textarea></div>
  </form>`;

  const normalize = d => ({
    name: d.name.trim(), plasticType: d.plasticType, mode: d.mode, notes: d.notes || "",
    targetTemp: Number(d.targetTemp), extrudeRpm: Number(d.extrudeRpm), shredMin: Number(d.shredMin), coolingPct: Number(d.coolingPct)
  });

  function render() {
    $("#list", el).innerHTML = list.length ? list.map(r => {
      const p = PLASTICS[r.plasticType];
      const inRange = p && r.targetTemp >= p.temp[0] && r.targetTemp <= p.temp[1];
      return `<div class="card">
        <div class="row-between"><span class="chip">${icon(OUTPUTS[r.mode]?.icon || "box", 14)} ${esc(OUTPUTS[r.mode]?.short || r.mode)}</span><span class="chip tone-brand">${esc(r.plasticType)}</span></div>
        <h3 style="margin:14px 0 12px;font-size:17px">${esc(r.name)}</h3>
        <div class="grid g-2" style="gap:10px">
          <div class="card-inset"><div class="eyebrow">Suhu</div><b class="mono ${inRange ? "" : "tone-warn"}">${r.targetTemp} °C</b></div>
          <div class="card-inset"><div class="eyebrow">Ekstruder</div><b class="mono">${r.extrudeRpm} RPM</b></div>
          <div class="card-inset"><div class="eyebrow">Cacah</div><b class="mono">${r.shredMin} mnt</b></div>
          <div class="card-inset"><div class="eyebrow">Pendingin</div><b class="mono">${r.coolingPct}%</b></div>
        </div>
        ${r.notes ? `<p class="small muted mt">${esc(r.notes)}</p>` : ""}
        ${canOperate() ? `<div class="row mt">
          <button class="btn btn-sm" data-edit="${r.id}">Ubah</button>
          ${isAdmin() ? `<button class="btn btn-sm btn-ghost tone-bad" data-del="${r.id}">${icon("trash", 16)} Hapus</button>` : ""}
        </div>` : ""}
      </div>`;
    }).join("") : `<div class="card empty span-3">${icon("recipe", 30)}<p>Belum ada resep.</p></div>`;
  }

  const unsub = onSnapshot(query(collection(db, "recipes"), orderBy("name")), snap => {
    list = snap.docs.map(d => ({ id: d.id, ...d.data() }));
    render();
  }, e => toast("Gagal memuat resep: " + e.code, "bad"));

  $("#btn-add", el)?.addEventListener("click", async () => {
    const d = await dialog({ title: "Resep baru", body: form(), confirmText: "Simpan" });
    if (!d) return;
    try { await addDoc(collection(db, "recipes"), { ...normalize(d), createdAt: serverTimestamp() }); toast("Resep ditambahkan.", "ok"); }
    catch (e) { toast("Gagal: " + e.code, "bad"); }
  });

  el.addEventListener("click", async e => {
    const edit = e.target.closest("[data-edit]")?.dataset.edit;
    const del = e.target.closest("[data-del]")?.dataset.del;
    if (edit) {
      const r = list.find(x => x.id === edit);
      const d = await dialog({ title: "Ubah resep", body: form(r), confirmText: "Simpan" });
      if (!d) return;
      try { await updateDoc(doc(db, "recipes", edit), { ...normalize(d), updatedAt: serverTimestamp() }); toast("Resep diperbarui.", "ok"); }
      catch (err) { toast("Gagal: " + err.code, "bad"); }
    }
    if (del) {
      const r = list.find(x => x.id === del);
      if (!await dialog({ title: "Hapus resep?", body: `Resep <b>${esc(r?.name)}</b> akan dihapus permanen.`, confirmText: "Hapus", tone: "bad" })) return;
      try { await deleteDoc(doc(db, "recipes", del)); toast("Resep dihapus.", "ok"); }
      catch (err) { toast("Gagal: " + err.code, "bad"); }
    }
  });

  return unsub;
}
