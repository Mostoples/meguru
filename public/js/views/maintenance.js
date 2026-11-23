// Jadwal perawatan berbasis jam operasi
import { query, orderBy, onSnapshot, addDoc, updateDoc, deleteDoc, doc, serverTimestamp } from "../firebase.js";
import { db, state, subscribe, sub, canOperate, isAdmin } from "../store.js";
import { MACHINE_ID } from "../config.js";
import { $, esc, icon, num, fmtDateTime, dialog, toast } from "../ui.js";
import { i3d } from "../art.js";

export default function maintenance(el) {
  let tasks = [];

  el.innerHTML = `
    <div class="grid g-3">
      <div class="card stat"><div class="top"><span>Jam Operasi Mesin</span><span class="ic-wrap">${i3d("gauge", { size: 44 })}</span></div><div class="val" id="hours">—</div><div class="foot">Akumulasi saat status berjalan</div></div>
      <div class="card stat"><div class="top"><span>Perlu Servis</span><span class="ic-wrap">${i3d("bell", { size: 44 })}</span></div><div class="val" id="due">—</div><div class="foot">Tugas melewati interval</div></div>
      <div class="card stat"><div class="top"><span>Segera</span><span class="ic-wrap">${i3d("wrench", { size: 44 })}</span></div><div class="val" id="soon">—</div><div class="foot">Sisa &lt; 20% interval</div></div>
    </div>
    <div class="card mt">
      <div class="card-head">
        <div class="card-title">${i3d("wrench", { size: 34 })} Daftar Perawatan</div>
        ${canOperate() ? `<button class="btn btn-sm btn-brand" id="btn-add">${icon("plus", 16)} Tambah Tugas</button>` : ""}
      </div>
      <div class="stack" id="tasks"></div>
    </div>`;

  function render() {
    const hours = state.machine?.runHours || 0;
    $("#hours", el).innerHTML = `${num(hours, 2)}<small>jam</small>`;
    let due = 0, soon = 0;
    const rows = tasks.map(t => {
      const used = hours - (t.lastDoneHours || 0);
      const ratio = t.intervalHours ? used / t.intervalHours : 0;
      const remain = t.intervalHours - used;
      if (ratio >= 1) due++; else if (ratio >= 0.8) soon++;
      const tone = ratio >= 1 ? "bad" : ratio >= 0.8 ? "warn" : "ok";
      return { t, ratio, remain, tone };
    }).sort((a, b) => b.ratio - a.ratio);
    $("#due", el).textContent = due;
    $("#soon", el).textContent = soon;
    $("#tasks", el).innerHTML = rows.length ? rows.map(({ t, ratio, remain, tone }) => `
      <div class="card-inset">
        <div class="row-between">
          <div><b>${esc(t.task)}</b><div class="small muted">${esc(t.component)} · tiap ${num(t.intervalHours)} jam · terakhir ${fmtDateTime(t.lastDoneAt)}</div></div>
          <div class="row">
            <span class="chip tone-${tone}">${ratio >= 1 ? "Terlambat " + num(-remain, 1) + " jam" : "Sisa " + num(remain, 1) + " jam"}</span>
            ${canOperate() ? `<button class="btn btn-sm btn-ok" data-done="${t.id}">${icon("check", 16)} Selesai</button>` : ""}
            ${isAdmin() ? `<button class="btn btn-sm btn-ghost" data-del="${t.id}" aria-label="Hapus">${icon("trash", 16)}</button>` : ""}
          </div>
        </div>
        <div class="meter ${tone === "bad" ? "bad" : tone === "warn" ? "solar" : "ok"}" style="margin-top:10px"><span style="width:${Math.min(100, ratio * 100)}%"></span></div>
      </div>`).join("") : `<div class="empty">${i3d("wrench", { size: 84 })}<p>Belum ada jadwal perawatan.</p></div>`;
  }

  const unsubTasks = onSnapshot(query(sub("maintenance"), orderBy("task")), snap => {
    tasks = snap.docs.map(d => ({ id: d.id, ...d.data() }));
    render();
  }, e => toast("Gagal memuat: " + e.code, "bad"));

  el.addEventListener("click", async e => {
    const done = e.target.closest("[data-done]")?.dataset.done;
    const del = e.target.closest("[data-del]")?.dataset.del;
    if (done) {
      const t = tasks.find(x => x.id === done);
      if (!await dialog({ title: "Tandai perawatan selesai?", body: `<b>${esc(t.task)}</b> — penghitung jam akan direset.`, confirmText: "Selesai", tone: "ok" })) return;
      try {
        await updateDoc(doc(db, "machines", MACHINE_ID, "maintenance", done), {
          lastDoneHours: state.machine?.runHours || 0, lastDoneAt: serverTimestamp(), lastDoneBy: state.profile?.name || ""
        });
        await addDoc(sub("events"), { type: "maintenance", cmd: "maintenance", params: { task: t.task }, by: state.profile?.name || "", createdAt: serverTimestamp() });
        toast("Perawatan dicatat.", "ok");
      } catch (err) { toast("Gagal: " + err.code, "bad"); }
    }
    if (del) {
      if (!await dialog({ title: "Hapus tugas perawatan?", confirmText: "Hapus", tone: "bad" })) return;
      deleteDoc(doc(db, "machines", MACHINE_ID, "maintenance", del)).catch(err => toast("Gagal: " + err.code, "bad"));
    }
  });

  $("#btn-add", el)?.addEventListener("click", async () => {
    const d = await dialog({
      title: "Tugas perawatan baru", confirmText: "Simpan",
      body: `<form>
        <div class="field"><label>Tugas</label><input class="input" name="task" required maxlength="80"></div>
        <div class="form-grid">
          <div class="field"><label>Komponen</label><select class="input" name="component">${["Hopper", "Pre-Cleaning", "Shredder", "Heater", "Ekstruder", "Nozzle", "Timbangan", "Panel Kontrol", "Panel Surya", "Baterai"].map(c => `<option>${c}</option>`).join("")}</select></div>
          <div class="field"><label>Interval (jam)</label><input class="input" name="intervalHours" type="number" min="1" required value="100"></div>
        </div></form>`
    });
    if (!d) return;
    try {
      await addDoc(sub("maintenance"), { task: d.task.trim(), component: d.component, intervalHours: Number(d.intervalHours), lastDoneHours: state.machine?.runHours || 0, lastDoneAt: serverTimestamp() });
      toast("Tugas ditambahkan.", "ok");
    } catch (err) { toast("Gagal: " + err.code, "bad"); }
  });

  const unsub = subscribe((s, r) => { if (r === "machine") $("#hours", el).innerHTML = `${num(s.machine?.runHours || 0, 2)}<small>jam</small>`; });
  return () => { unsub(); unsubTasks(); };
}
