// Kelola pengguna (admin)
import { db, collection, query, orderBy, onSnapshot, doc, updateDoc } from "../firebase.js";
import { state } from "../store.js";
import { $, esc, icon, fmtDateTime, toast, dialog } from "../ui.js";
import { i3d } from "../art.js";

export default function users(el) {
  el.innerHTML = `
    <div class="banner info">${icon("info", 18)} Pengguna baru otomatis berperan <b>operator</b>. Turunkan ke <b>viewer</b> untuk akses hanya-lihat (juri, tamu, publik).</div>
    <div class="card">
      <div class="table-wrap"><table class="tbl">
        <thead><tr><th>Pengguna</th><th>Instansi</th><th>Bergabung</th><th>Peran</th></tr></thead>
        <tbody id="rows"><tr><td colspan="4" class="muted">Memuat…</td></tr></tbody>
      </table></div>
    </div>`;

  const unsub = onSnapshot(query(collection(db, "users"), orderBy("createdAt", "desc")), snap => {
    $("#rows", el).innerHTML = snap.docs.map(d => {
      const u = d.data();
      const me = d.id === state.user?.uid;
      return `<tr>
        <td><div class="row" style="gap:10px;flex-wrap:nowrap">
          <span class="avatar" style="width:32px;height:32px;font-size:13px">${u.photoURL ? `<img src="${esc(u.photoURL)}" alt="" referrerpolicy="no-referrer">` : esc((u.name || "?").charAt(0).toUpperCase())}</span>
          <div><b>${esc(u.name)}</b>${me ? ` <span class="chip">Anda</span>` : ""}<div class="small muted">${esc(u.email)}</div></div></div></td>
        <td class="small">${esc(u.institution || "-")}</td>
        <td class="small">${fmtDateTime(u.createdAt)}</td>
        <td><select class="input" style="width:auto" data-uid="${d.id}" data-name="${esc(u.name)}" ${me ? "disabled title=\"Tidak dapat mengubah peran sendiri\"" : ""}>
          ${["admin", "operator", "viewer"].map(r => `<option value="${r}" ${u.role === r ? "selected" : ""}>${r}</option>`).join("")}
        </select></td>
      </tr>`;
    }).join("");
  }, e => toast("Gagal memuat pengguna: " + e.code, "bad"));

  el.addEventListener("change", async e => {
    const sel = e.target.closest("select[data-uid]");
    if (!sel) return;
    const ok = await dialog({ title: "Ubah peran?", body: `Ubah peran <b>${esc(sel.dataset.name)}</b> menjadi <b>${esc(sel.value)}</b>?`, confirmText: "Ubah" });
    if (!ok) { sel.value = [...sel.options].find(o => o.defaultSelected)?.value; return; }
    try {
      await updateDoc(doc(db, "users", sel.dataset.uid), { role: sel.value });
      toast("Peran diperbarui.", "ok");
    } catch (err) { toast("Gagal: " + err.code, "bad"); }
  });

  return unsub;
}
