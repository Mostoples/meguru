// Profil pengguna & preferensi
import { auth, db, doc, updateDoc, updateProfile, signOut, sendPasswordResetEmail } from "../firebase.js";
import { state, emit, canOperate } from "../store.js";
import { sim } from "../simulator.js";
import { $, esc, icon, toast, fmtDateTime } from "../ui.js";
import { i3d } from "../art.js";

const ROLE_LABEL = { admin: "Admin", operator: "Operator", viewer: "Viewer" };

export default function profile(el) {
  const p = state.profile || {};
  const u = state.user;
  const isPassword = u?.providerData?.some(x => x.providerId === "password");

  el.innerHTML = `
    <div class="grid g-3">
      <div class="card" style="text-align:center">
        <div class="avatar" style="width:88px;height:88px;font-size:34px;margin:6px auto 14px">${p.photoURL ? `<img src="${esc(p.photoURL)}" alt="" referrerpolicy="no-referrer">` : esc((p.name || "?").charAt(0).toUpperCase())}</div>
        <h3>${esc(p.name)}</h3>
        <p class="small muted">${esc(p.email)}</p>
        <span class="chip tone-brand mt" style="margin-top:12px">${icon("user", 14)} ${ROLE_LABEL[p.role] || p.role}</span>
        <p class="small muted mt">Bergabung ${fmtDateTime(p.createdAt)}</p>
      </div>

      <div class="card span-2">
        <div class="card-head"><div class="card-title">${i3d("user", { size: 34 })} Data Akun</div></div>
        <form id="pf">
          <div class="form-grid">
            <div class="field"><label for="p-name">Nama</label><input class="input" id="p-name" name="name" required maxlength="60" value="${esc(p.name)}"></div>
            <div class="field"><label for="p-inst">Instansi / tim</label><input class="input" id="p-inst" name="institution" maxlength="80" value="${esc(p.institution || "")}"></div>
          </div>
          <div class="row">
            <button class="btn btn-brand" type="submit">${icon("check", 18)} Simpan</button>
            ${isPassword ? `<button class="btn" type="button" id="btn-reset">Kirim link ganti password</button>` : ""}
          </div>
        </form>
      </div>
    </div>

    <div class="grid g-2 mt">
      <div class="card">
        <div class="card-head"><div class="card-title">${i3d("control", { size: 34 })} Preferensi Perangkat</div></div>
        <div class="stack">
          ${canOperate() ? `
          <div class="row-between">
            <div><b>Simulator mesin (digital twin)</b><div class="small muted">Jalankan mesin virtual di perangkat ini selama ESP32 belum terhubung.</div></div>
            <label class="switch"><input type="checkbox" id="pref-sim" ${sim.enabled() ? "checked" : ""}><span class="track"></span></label>
          </div>` : ""}
          <div class="row-between">
            <div><b>Notifikasi perangkat</b><div class="small muted">Tampilkan peringatan kritis sebagai notifikasi sistem.</div></div>
            <button class="btn btn-sm" id="btn-notif">${"Notification" in window && Notification.permission === "granted" ? "Aktif" : "Aktifkan"}</button>
          </div>
          <div class="row-between">
            <div><b>Install aplikasi</b><div class="small muted">Pasang MEGURU sebagai aplikasi di HP / desktop.</div></div>
            <button class="btn btn-sm" id="btn-install">${icon("download", 16)} Install</button>
          </div>
        </div>
      </div>
      <div class="card">
        <div class="card-head"><div class="card-title">${i3d("shield", { size: 34 })} Hak Akses Peran</div></div>
        <table class="tbl"><tbody>
          <tr><td><b>Admin</b></td><td class="small">Semua fitur + kelola peran pengguna, hapus data</td></tr>
          <tr><td><b>Operator</b></td><td class="small">Kontrol mesin, catat batch, kelola resep & perawatan</td></tr>
          <tr><td><b>Viewer</b></td><td class="small">Hanya melihat monitoring, produksi & dampak</td></tr>
        </tbody></table>
        <button class="btn btn-bad btn-block mt" id="btn-out">${icon("logout", 18)} Keluar</button>
      </div>
    </div>`;

  $("#pf", el).onsubmit = async e => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    try {
      await updateDoc(doc(db, "users", u.uid), { name: f.name.trim(), institution: f.institution.trim() });
      await updateProfile(u, { displayName: f.name.trim() });
      Object.assign(state.profile, { name: f.name.trim(), institution: f.institution.trim() });
      emit("profile");
      toast("Profil tersimpan.", "ok");
    } catch (err) { toast("Gagal: " + (err.code || err.message), "bad"); }
  };

  $("#btn-reset", el)?.addEventListener("click", async () => {
    try { await sendPasswordResetEmail(auth, u.email); toast("Link ganti password dikirim ke email.", "ok"); }
    catch (err) { toast("Gagal: " + err.code, "bad"); }
  });

  $("#pref-sim", el)?.addEventListener("change", e => sim.setEnabled(e.target.checked));

  $("#btn-notif", el).onclick = async () => {
    if (!("Notification" in window)) return toast("Browser tidak mendukung notifikasi.", "bad");
    const r = await Notification.requestPermission();
    $("#btn-notif", el).textContent = r === "granted" ? "Aktif" : "Aktifkan";
  };

  $("#btn-install", el).onclick = async () => {
    const prompt = window.__mgInstallPrompt;
    if (prompt) {
      prompt.prompt();
      await prompt.userChoice;
      window.__mgInstallPrompt = null;
    } else if (window.matchMedia("(display-mode: standalone)").matches) {
      toast("MEGURU sudah terpasang sebagai aplikasi.", "ok");
    } else {
      toast("Gunakan menu browser → \"Install app\" / \"Tambahkan ke Layar Utama\".", "info", 6000);
    }
  };

  $("#btn-out", el).onclick = async () => { await signOut(auth); location.hash = "#/"; };
}
