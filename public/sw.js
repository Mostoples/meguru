// MEGURU — service worker (app shell cache + offline fallback)
const VERSION = "meguru-v4.0.0";
const ICONS = ["gauge", "control", "solar", "chart", "recipe", "leaf", "bell", "wrench", "user", "bottle", "blueprint",
  "extruder", "phone", "co2", "recycle", "loader", "shield", "hopper", "wash", "shredder", "heater", "filament", "scale", "battery"];
const SHELL = [
  "./", "./index.html", "./offline.html", "./manifest.webmanifest",
  "./css/styles.css", "./css/site.css",
  "./js/app.js", "./js/firebase.js", "./js/firebase-live.js", "./js/firebase-demo.js", "./js/config.js", "./js/store.js",
  "./js/ui.js", "./js/art.js", "./js/b2twin.js", "./js/simulator.js", "./js/machine-svg.js", "./js/icons.js", "./js/viewer3d.js",
  "./js/views/landing.js", "./js/views/_site.js", "./js/views/mesin.js", "./js/views/platform.js", "./js/views/auth.js",
  "./js/views/dashboard.js", "./js/views/control.js", "./js/views/energy.js", "./js/views/production.js",
  "./js/views/recipes.js", "./js/views/impact.js", "./js/views/alerts.js", "./js/views/maintenance.js",
  "./js/views/guide.js", "./js/views/design.js", "./js/views/about.js", "./js/views/profile.js", "./js/views/users.js",
  "./assets/icons/icon-192.png", "./assets/icons/icon-512.png",
  "./assets/app2/brand/emblem.webp", "./assets/app2/bg/bg-poster.webp", "./assets/app2/pat/pat_pellets.webp",
  "./assets/app2/machine/b2_hero.webp", "./assets/app2/machine/b2_ghost.webp", "./assets/app2/machine/hotspots.json",
  ...ICONS.map(n => `./assets/app2/icons/${n}.webp`)
];

self.addEventListener("install", e => {
  // satu file gagal tidak menggagalkan seluruh instalasi
  e.waitUntil(caches.open(VERSION)
    .then(c => Promise.all(SHELL.map(u => c.add(u).catch(err => console.warn("SW precache:", u, err)))))
    .then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);

  // Video diminta per rentang (206) — biarkan peramban menanganinya langsung
  if (req.headers.has("range") || req.destination === "video") return;

  // Jangan cache lalu lintas Firestore / Auth (ditangani SDK)
  if (/firestore\.googleapis|identitytoolkit|securetoken|googleapis\.com\/(identity|token)/.test(url.href)) return;

  // Navigasi: network-first, fallback ke shell / offline
  if (req.mode === "navigate") {
    e.respondWith(
      fetch(req).catch(async () => (await caches.match("./index.html")) || caches.match("./offline.html"))
    );
    return;
  }

  // Aset lokal, SDK Firebase (gstatic) & font: stale-while-revalidate
  if (url.origin === location.origin || /gstatic\.com|fonts\.googleapis\.com/.test(url.host)) {
    e.respondWith(
      caches.open(VERSION).then(async cache => {
        const cached = await cache.match(req);
        const network = fetch(req).then(res => {
          if (res && (res.status === 200 || res.type === "opaque")) cache.put(req, res.clone()).catch(() => {});
          return res;
        }).catch(() => cached);
        return cached || network;
      })
    );
  }
});
