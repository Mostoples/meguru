// Notifikasi & peringatan
import { state, subscribe, ackAlert, canOperate } from "../store.js";
import { $, esc, icon, fmtDateTime, timeAgo, toast } from "../ui.js";
import { i3d } from "../art.js";

const LEVEL = {
  critical: { label: "Kritis", tone: "bad", icon: "alert" },
  warning: { label: "Peringatan", tone: "warn", icon: "alert" },
  info: { label: "Info", tone: "brand", icon: "info" }
};

export default function alerts(el) {
  let filter = "unread";

  el.innerHTML = `
    <div class="row-between" style="margin-bottom:16px">
      <div class="seg" id="flt">
        <button data-f="unread" class="active">Belum dibaca</button>
        <button data-f="critical">Kritis</button>
        <button data-f="all">Semua</button>
      </div>
      <div class="row">
        <button class="btn btn-sm" id="btn-notif">${icon("bell", 16)} Notifikasi Perangkat</button>
        ${canOperate() ? `<button class="btn btn-sm" id="btn-ackall">${icon("check", 16)} Tandai semua dibaca</button>` : ""}
      </div>
    </div>
    <div class="card" id="list"></div>`;

  function render() {
    const items = state.alerts.filter(a => filter === "all" || (filter === "unread" ? !a.ack : a.level === "critical"));
    $("#list", el).innerHTML = items.length ? items.map(a => {
      const L = LEVEL[a.level] || LEVEL.info;
      return `<div class="alert-item ${a.ack ? "acked" : ""}">
        <div class="ic-wrap tone-${L.tone}">${icon(L.icon, 18)}</div>
        <div class="msg">
          <b>${esc(a.message)}</b>
          <span class="small muted">${L.label} · ${fmtDateTime(a.createdAt)} (${timeAgo(a.createdAt)})${a.ack ? ` · dibaca ${esc(a.ackBy || "")}` : ""}</span>
        </div>
        ${!a.ack && canOperate() ? `<button class="btn btn-sm btn-ghost" data-ack="${a.id}" aria-label="Tandai dibaca">${icon("check", 16)}</button>` : ""}
      </div>`;
    }).join("") : `<div class="empty">${i3d("bell", { size: 84 })}<p>Tidak ada notifikasi di filter ini.</p></div>`;
  }

  el.querySelectorAll("#flt button").forEach(b => b.onclick = () => {
    filter = b.dataset.f;
    el.querySelectorAll("#flt button").forEach(x => x.classList.toggle("active", x === b));
    render();
  });

  el.addEventListener("click", e => {
    const id = e.target.closest("[data-ack]")?.dataset.ack;
    if (id) ackAlert(id).catch(err => toast("Gagal: " + err.code, "bad"));
  });

  $("#btn-ackall", el)?.addEventListener("click", async () => {
    const unread = state.alerts.filter(a => !a.ack);
    await Promise.all(unread.map(a => ackAlert(a.id))).catch(err => toast("Gagal: " + err.code, "bad"));
    toast(`${unread.length} notifikasi ditandai dibaca.`, "ok");
  });

  $("#btn-notif", el).onclick = async () => {
    if (!("Notification" in window)) return toast("Browser tidak mendukung notifikasi.", "bad");
    const p = await Notification.requestPermission();
    toast(p === "granted" ? "Notifikasi perangkat aktif untuk peringatan kritis." : "Izin notifikasi ditolak.", p === "granted" ? "ok" : "bad");
  };

  render();
  return subscribe((s, r) => { if (r === "alerts") render(); });
}
