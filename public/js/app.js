// MEGURU — entry SPA: router hash, shell, auth
import { auth, onAuthStateChanged, signOut, IS_DEMO } from "./firebase.js";
import { state, subscribe, ensureProfile, startDataListeners, stopDataListeners, canOperate, isAdmin, isMachineOnline, emit } from "./store.js";
import { sim } from "./simulator.js";
import { STATUS } from "./config.js";
import { $, esc, icon, toast } from "./ui.js";
import { still, anim, motionOK, bgLoop, ROUTE_ICON } from "./art.js";

const ROUTES = {
  "/":            { view: "landing",     public: true, bare: true },
  "/login":       { view: "auth",        public: true, bare: true },
  "/mesin":       { view: "mesin",       public: true, bare: true },
  "/platform":    { view: "platform",    public: true, bare: true },
  "/dashboard":   { view: "dashboard",   title: "Dashboard", sub: "Monitoring real-time mesin MEGURU" },
  "/control":     { view: "control",     title: "Kontrol Mesin", sub: "Mode output, resep & perintah jarak jauh" },
  "/energy":      { view: "energy",      title: "Energi Surya", sub: "Produksi PV, baterai & konsumsi PLN" },
  "/production":  { view: "production",  title: "Produksi", sub: "Riwayat batch & rendemen" },
  "/recipes":     { view: "recipes",     title: "Resep Proses", sub: "Parameter suhu & kecepatan per jenis plastik" },
  "/impact":      { view: "impact",      title: "Dampak Circular Economy 5.0", sub: "Plastik terselamatkan, CO₂ & nilai ekonomi" },
  "/alerts":      { view: "alerts",      title: "Notifikasi", sub: "Peringatan & log kejadian" },
  "/maintenance": { view: "maintenance", title: "Perawatan", sub: "Jadwal servis berbasis jam operasi" },
  "/guide":       { view: "guide",       public: true,       title: "Panduan Pemilahan Plastik", sub: "Kode resin 1–7 & kesesuaian mesin" },
  "/design":      { view: "design",      title: "Rancangan Mesin", sub: "Gambar teknik & diagram sistem" },
  "/about":       { view: "about",       public: true,       title: "Tentang Penelitian", sub: "Latar belakang & spesifikasi MEGURU" },
  "/profile":     { view: "profile",     title: "Profil", sub: "Akun & preferensi" },
  "/users":       { view: "users",       title: "Pengguna", sub: "Kelola peran akses", admin: true }
};

// [judul grup, [[rute, label, "admin"?]]]
const NAV = [
  ["Monitoring", [["/dashboard", "Dashboard"], ["/control", "Kontrol"], ["/energy", "Energi Surya"], ["/alerts", "Notifikasi"]]],
  ["Produksi", [["/production", "Produksi"], ["/recipes", "Resep"], ["/impact", "Dampak CE 5.0"], ["/maintenance", "Perawatan"]]],
  ["Informasi", [["/mesin", "Mesin 3D"], ["/design", "Rancangan"], ["/guide", "Panduan Plastik"], ["/platform", "Platform"], ["/about", "Tentang"]]],
  ["Akun", [["/profile", "Profil"], ["/users", "Pengguna", "admin"]]]
];

// navigasi bawah: 4 tujuan + tombol Menu; Kontrol = tombol aksi tengah
const BOTTOM = [["/dashboard", "Beranda"], ["/energy", "Energi"], ["/control", "Kontrol", true], ["/production", "Produksi"]];

let cleanup = null;
let shellMounted = false;
let renderSeq = 0;

function currentPath() {
  const p = location.hash.replace(/^#/, "").split("?")[0] || "/";
  return ROUTES[p] ? p : "/dashboard";
}

async function route() {
  const path = currentPath();
  const r = ROUTES[path];
  const seq = ++renderSeq;

  if (!state.authReady) return;
  if (!r.public && !state.user) { location.hash = "#/login"; return; }
  if (path === "/login" && state.user) { location.hash = "#/dashboard"; return; }
  if (r.admin && !isAdmin()) { location.hash = "#/dashboard"; toast("Halaman khusus admin.", "bad"); return; }

  cleanup?.();
  cleanup = null;

  let target;
  const bare = r.bare || (r.public && !state.user);
  if (bare) {
    shellMounted = false;
    target = $("#app");
    target.innerHTML = "";
  } else {
    if (!shellMounted) mountShell();
    updateShell(path);
    target = $("#view");
    target.innerHTML = `<div class="route-loader" role="status" aria-label="Memuat halaman"><img src="${motionOK() ? anim("loader") : still("loader")}" width="96" height="96" alt=""></div>`;
    closeSidebar();
  }

  try {
    const mod = await import(`./views/${r.view}.js`);
    if (seq !== renderSeq) return;
    target.innerHTML = "";
    cleanup = (await mod.default(target, { path })) || null;
    if (!bare) window.scrollTo({ top: 0 });
    document.title = r.title ? `${r.title} · MEGURU` : "MEGURU — Smart Solar Plastic Recycling";
  } catch (e) {
    console.error(e);
    target.innerHTML = `<div class="card empty">${icon("alert", 32)}<p>Gagal memuat halaman. ${esc(e.message)}</p></div>`;
  }
}

// ── Shell (ponsel): app bar + navigasi bawah + lembar menu ────────
const navIco = (path, size = 34) => `<img src="${still(ROUTE_ICON[path] || "recycle")}" width="${size}" height="${size}" alt="" aria-hidden="true">`;

function mountShell() {
  shellMounted = true;
  $("#app").innerHTML = `
    <div class="shell">
      <div class="app-bg" aria-hidden="true">${bgLoop()}</div>
      <header class="topbar">
        <span class="page-ico" id="page-ico" aria-hidden="true"></span>
        <div class="t"><h1 id="page-title"></h1><div class="sub" id="page-sub"></div></div>
        <div class="topbar-right">
          <span id="machine-chip"></span>
          <a href="#/profile" class="avatar" id="avatar" aria-label="Profil"></a>
        </div>
      </header>
      <div id="offline-banner"></div>
      <main class="content" id="view"></main>
      <nav class="bottom-nav" aria-label="Navigasi bawah">
        ${BOTTOM.map(([h, l, fab]) => `<a href="#${h}" data-path="${h}" class="${fab ? "fab" : ""}" aria-label="${l}">${navIco(h, fab ? 42 : 34)}<span>${l}</span></a>`).join("")}
        <button type="button" id="btn-more" aria-label="Buka menu semua halaman" aria-haspopup="dialog">
          <svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><g fill="#8CC6FF"><rect x="6" y="6" width="9" height="9" rx="3.5"/><rect x="19" y="19" width="9" height="9" rx="3.5"/></g><g fill="#2F7BFF"><rect x="19" y="6" width="9" height="9" rx="4.5"/><rect x="6" y="19" width="9" height="9" rx="3.5"/></g></svg>
          <span>Menu</span><i class="badge hidden" id="more-badge"></i>
        </button>
      </nav>
      <div class="sheet-backdrop hidden" id="menu-bd"></div>
      <section class="sheet" id="menu-sheet" role="dialog" aria-modal="true" aria-label="Menu" hidden>
        <span class="grab"></span>
        <div class="row-between"><div><div class="eyebrow">MEGURU · ${IS_DEMO ? "MODE DEMO" : "APLIKASI"}</div><h3>Semua halaman</h3></div>
          <button class="icon-btn" type="button" id="menu-close" aria-label="Tutup menu">${icon("x", 20)}</button></div>
        <div id="nav"></div>
        <div class="sheet-foot">
          <label class="switch hidden" id="sim-switch" title="Simulator mesin (digital twin) di perangkat ini">
            <input type="checkbox" id="sim-toggle"><span class="track"></span><span class="lbl-sim">Simulasi digital twin</span>
          </label>
          <button class="btn btn-sm" id="btn-logout" type="button">${icon("logout", 18)} Keluar</button>
        </div>
      </section>
    </div>`;

  $("#btn-logout").onclick = async () => {
    closeSidebar();
    await signOut(auth);
    location.hash = "#/";
  };
  $("#btn-more").onclick = openSidebar;
  $("#menu-close").onclick = closeSidebar;
  $("#menu-bd").onclick = closeSidebar;
  $("#nav").addEventListener("click", e => { if (e.target.closest("a")) closeSidebar(); });
  $("#sim-toggle").onchange = e => {
    sim.setEnabled(e.target.checked);
    toast(e.target.checked ? "Simulator mesin aktif di perangkat ini." : "Simulator dimatikan — menunggu data mesin asli.", "info");
  };
  renderLive();
}

function updateShell(path) {
  const r = ROUTES[path];
  $("#page-title").textContent = r.title || "";
  $("#page-sub").textContent = (IS_DEMO ? "Demo · " : "") + (r.sub || "");
  $("#page-ico").innerHTML = navIco(path, 38);
  const unread = state.alerts.filter(a => !a.ack).length;
  $("#nav").innerHTML = NAV.map(([group, items]) => {
    const links = items.filter(i => i[2] !== "admin" || isAdmin());
    return `<div class="sheet-group eyebrow">${group}</div><div class="tile-grid">` + links.map(([h, l]) =>
      `<a class="tile ${h === path ? "active" : ""}" href="#${h}">${navIco(h, 48)}<span>${l}</span>${h === "/alerts" && unread ? `<span class="badge">${unread > 99 ? "99+" : unread}</span>` : ""}</a>`
    ).join("") + `</div>`;
  }).join("");
  document.querySelectorAll(".bottom-nav a[data-path]").forEach(a => {
    const on = a.dataset.path === path;
    a.classList.toggle("active", on);
    on ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
  });
  const inMenu = !BOTTOM.some(([h]) => h === path);
  $("#btn-more").classList.toggle("active", inMenu);
  const mb = $("#more-badge");
  mb.textContent = unread > 9 ? "9+" : unread;
  mb.classList.toggle("hidden", !unread);
  const p = state.profile;
  const av = $("#avatar");
  av.innerHTML = p?.photoURL ? `<img src="${esc(p.photoURL)}" alt="" referrerpolicy="no-referrer">` : esc((p?.name || "?").charAt(0).toUpperCase());
}

function renderLive() {
  if (!shellMounted || !$("#machine-chip")) return;
  const m = state.machine;
  const online = isMachineOnline(m);
  const st = online ? STATUS[m?.status] || STATUS.idle : STATUS.offline;
  $("#machine-chip").innerHTML = `<span class="chip tone-${st.tone} ${online && m?.status === "running" ? "pulse" : ""}" title="Status mesin"><span class="dot"></span>${st.label}</span>`;
  const sw = $("#sim-switch");
  sw.classList.toggle("hidden", !canOperate());
  $("#sim-toggle").checked = sim.enabled() && sim.running;
  $("#offline-banner").innerHTML = state.online ? "" :
    `<div class="banner warn" style="margin:4px 16px 0">${icon("wifi", 18)} Offline — menampilkan data terakhir yang tersimpan.</div>`;
}

let lastUnread = -1;
let seenAlerts = null;
subscribe((s, reason) => {
  renderLive();
  if (reason === "alerts") notifyNewAlerts(s.alerts);
  if (reason === "alerts" && shellMounted) {
    const unread = s.alerts.filter(a => !a.ack).length;
    if (unread !== lastUnread) { lastUnread = unread; updateShell(currentPath()); }
  }
});
setInterval(renderLive, 5000); // perbarui status offline mesin

// Peringatan baru → toast + notifikasi sistem (bila diizinkan)
function notifyNewAlerts(alerts) {
  if (!seenAlerts) { seenAlerts = new Set(alerts.map(a => a.id)); return; }
  alerts.filter(a => !seenAlerts.has(a.id) && !a.ack).forEach(a => {
    seenAlerts.add(a.id);
    toast(a.message, a.level === "critical" ? "bad" : a.level === "warning" ? "info" : "ok", 5000);
    if (a.level !== "info" && "Notification" in window && Notification.permission === "granted") {
      navigator.serviceWorker?.ready
        .then(reg => reg.showNotification("MEGURU", { body: a.message, icon: "assets/icons/icon-192.png", tag: a.type }))
        .catch(() => {});
    }
  });
}

function openSidebar() {
  const sh = $("#menu-sheet"), bd = $("#menu-bd");
  if (!sh) return;
  sh.hidden = false; bd.classList.remove("hidden");
  requestAnimationFrame(() => { sh.classList.add("show"); bd.classList.add("show"); });
  setTimeout(() => sh.querySelector(".tile.active, .tile")?.focus({ preventScroll: true }), 300);
}
function closeSidebar() {
  const sh = $("#menu-sheet"), bd = $("#menu-bd");
  if (!sh || sh.hidden) return;
  sh.classList.remove("show"); bd.classList.remove("show");
  setTimeout(() => { if (!sh.classList.contains("show")) { sh.hidden = true; bd.classList.add("hidden"); } }, 420);
}
window.addEventListener("keydown", e => { if (e.key === "Escape") closeSidebar(); });

// ── Auth ───────────────────────────────────────────────────────
onAuthStateChanged(auth, async user => {
  state.user = user;
  if (user) {
    try {
      state.profile = await ensureProfile(user, JSON.parse(sessionStorage.getItem("mg-signup") || "{}"));
      sessionStorage.removeItem("mg-signup");
    } catch (e) {
      console.error(e);
      state.profile = { name: user.displayName || user.email, email: user.email, role: "viewer" };
      toast("Profil tidak bisa dimuat (cek Firestore rules sudah di-deploy).", "bad", 6000);
    }
    startDataListeners();
    sim.syncWithRole();
  } else {
    state.profile = null;
    state.machine = null;
    state.alerts = [];
    seenAlerts = null;
    stopDataListeners();
    sim.syncWithRole();
  }
  state.authReady = true;
  shellMounted = false;
  emit("auth");
  route();
});

window.addEventListener("hashchange", route);
window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); window.__mgInstallPrompt = e; });
window.addEventListener("online", () => { state.online = true; emit("net"); });
window.addEventListener("offline", () => { state.online = false; emit("net"); });

if ("serviceWorker" in navigator && location.protocol !== "file:") {
  window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(e => console.warn("SW:", e)));
}
