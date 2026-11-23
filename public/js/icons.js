// MEGURU — set ikon & aset SVG buatan sendiri (beranimasi lewat CSS di aura.css)
// Semua path digambar manual pada kanvas 24×24, mewarisi currentColor.

const S = (body, cls = "") =>
  `<svg class="ico ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"
        stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;

export const ICONS = {
  // ── proses mesin ───────────────────────────────────────────────
  hopper: `<path class="p-body" d="M3.5 4h17l-5.2 6.2v7.4L8.7 21v-10.8z"/><path class="p-flow" d="M12 12.4v6"/>`,
  cuci: `<path class="p-body" d="M5 9h14v8.5a2.5 2.5 0 01-2.5 2.5h-9A2.5 2.5 0 015 17.5z"/>
         <path class="p-drop" d="M8.5 5.4c0 .9-.7 1.6-1.5 1.6s-1.5-.7-1.5-1.6S7 2.8 7 2.8s1.5 1.7 1.5 2.6z"/>
         <path class="p-drop p-drop-2" d="M14 4.2c0 1-.8 1.8-1.7 1.8s-1.8-.8-1.8-1.8S12.3 1.2 12.3 1.2 14 3.2 14 4.2z"/>
         <path class="p-wave" d="M7 15.5c1.2-1 2.3-1 3.4 0s2.3 1 3.4 0 2.3-1 3.2 0"/>`,
  gigi: `<g class="p-gear"><circle cx="9.5" cy="12" r="3.1"/><path d="M9.5 5.2v1.6M9.5 17.2v1.6M2.7 12h1.6M14.7 12h1.6M4.7 7.2l1.1 1.1M13.2 15.7l1.1 1.1M4.7 16.8l1.1-1.1M13.2 8.3l1.1-1.1"/></g>
         <g class="p-gear p-gear-rev"><circle cx="17.6" cy="7.4" r="2"/><path d="M17.6 3.5v1M17.6 11.3v1M13.7 7.4h1M20.5 7.4h1"/></g>`,
  panas: `<path class="p-body" d="M10 14V5a2 2 0 114 0v9a4 4 0 11-4 0z"/><path class="p-merc" d="M12 9.5v6.5"/>
          <path class="p-heat" d="M17.5 6c1.1-1.2 1.1-2.4 0-3.6M20.5 7c1.6-1.8 1.6-3.7 0-5.5"/>`,
  ekstrusi: `<path class="p-body" d="M3 9h11l3.4 3-3.4 3H3z"/><path class="p-flow" d="M17.6 12H22"/>
             <path class="p-dash" d="M5 12h7" stroke-dasharray="2 3"/>`,
  cetak: `<path class="p-body" d="M6 4h9l3 3v13H6z"/><path d="M14 4v4h4"/><path class="p-line" d="M9 12h6M9 16h4"/>`,
  timbang: `<path class="p-base" d="M4 20h16"/><path class="p-body" d="M6 20l2-9h8l2 9"/><path class="p-needle" d="M12 11V5"/><path d="M8.5 5h7"/>`,
  spool: `<g class="p-spin"><circle cx="12" cy="12" r="8.2"/><circle cx="12" cy="12" r="2.6"/><path d="M12 3.8v5.6M12 14.6v5.6M3.8 12h5.6M14.6 12h5.6"/></g>`,

  // ── energi & elektronik ───────────────────────────────────────
  surya: `<g class="p-rays"><path d="M12 1.8v2.4M12 19.8v2.4M4.6 4.6l1.7 1.7M17.7 17.7l1.7 1.7M1.8 12h2.4M19.8 12h2.4M4.6 19.4l1.7-1.7M17.7 6.3l1.7-1.7"/></g>
          <circle class="p-core" cx="12" cy="12" r="4.2"/>`,
  baterai: `<rect class="p-body" x="2.5" y="7" width="16.5" height="10" rx="2.4"/><path d="M22 10.4v3.2"/>
            <rect class="p-fill" x="4.6" y="9.1" width="4" height="5.8" rx="1"/>
            <rect class="p-fill p-fill-2" x="9.6" y="9.1" width="4" height="5.8" rx="1"/>`,
  petir: `<path class="p-bolt" d="M13.4 2L4.8 13.4h6.2l-1.4 8.6 8.6-11.4h-6.2z"/>`,
  chip: `<rect class="p-body" x="6.6" y="6.6" width="10.8" height="10.8" rx="2.2"/>
         <rect class="p-core" x="10" y="10" width="4" height="4" rx="1"/>
         <path class="p-pin" d="M9.6 6.6V3.4M14.4 6.6V3.4M9.6 20.6v-3.2M14.4 20.6v-3.2M6.6 9.6H3.4M6.6 14.4H3.4M20.6 9.6h-3.2M20.6 14.4h-3.2"/>`,
  awan: `<path class="p-body" d="M7.2 18.4A4.2 4.2 0 018 10.1a5.4 5.4 0 0110.2 1.4 3.6 3.6 0 01-.6 7h-10.4z"/>
         <path class="p-sync" d="M10.6 14.4l1.6 1.6 3-3.4"/>`,
  sinyal: `<path class="p-w1" d="M8.6 16.2a4.6 4.6 0 016.8 0"/><path class="p-w2" d="M5.6 13a8.8 8.8 0 0112.8 0"/>
           <path class="p-w3" d="M2.8 9.8a13 13 0 0118.4 0"/><circle class="p-core" cx="12" cy="19.3" r="1.2"/>`,

  // ── aplikasi & data ───────────────────────────────────────────
  ponsel: `<rect class="p-body" x="6.4" y="2.4" width="11.2" height="19.2" rx="2.6"/>
           <path class="p-line" d="M10.6 5.2h2.8"/><path class="p-bar" d="M9.4 18.6h5.2"/>`,
  grafik: `<path class="p-axis" d="M4 4v16h16"/><path class="p-trend" d="M6.6 16.6l3.6-4.2 3 2.6 5.2-6.4"/>
           <circle class="p-dot" cx="18.4" cy="8.6" r="1.5"/>`,
  lonceng: `<g class="p-bell"><path d="M18 16.4V11a6 6 0 10-12 0v5.4l-2 2h16z"/><path d="M10 21h4"/></g>
            <circle class="p-ping" cx="18.4" cy="5.6" r="2.4"/>`,
  perisai: `<path class="p-body" d="M12 2.4l7.6 3v6.2c0 4.4-3 8.3-7.6 10-4.6-1.7-7.6-5.6-7.6-10V5.4z"/>
            <path class="p-check" d="M8.6 12.2l2.4 2.4 4.6-5"/>`,
  daun: `<path class="p-body" d="M4.6 20.2c0-8.6 4.8-14.4 15.2-15.4-1 10.4-6.8 15.2-15.2 15.4z"/>
         <path class="p-vein" d="M4.6 20.2l7.6-7.6"/>`,
  daurulang: `<g class="p-rot"><path d="M7.4 18.6H4.2l2.9-5M17 18.6h3.1l-2.9-5M9.2 5.2l2.8-1.9 2.9 4.8"/>
              <path d="M7.1 13.6L5 10.4l2.9-5M17 13.6l2-3.2-3.9-6M8.2 18.6h7.6"/></g>`,
  kubus: `<g class="p-cube"><path d="M12 2.6l8.4 4.6-8.4 4.7-8.4-4.7z"/><path d="M3.6 7.2v9.6l8.4 4.6 8.4-4.6V7.2"/><path d="M12 11.9v9.5"/></g>`,
  unduh: `<path class="p-arrow" d="M12 3.4v11M7.6 10l4.4 4.4 4.4-4.4"/><path class="p-tray" d="M4 20h16"/>`,
  gembok: `<rect class="p-body" x="4.8" y="10.4" width="14.4" height="10.2" rx="2.4"/>
           <path class="p-shackle" d="M8.4 10.4V7.8a3.6 3.6 0 017.2 0v2.6"/><circle cx="12" cy="15.4" r="1.4"/>`,
  panah: `<path class="p-arrow" d="M4.4 12h14.4M13 6.2l5.8 5.8-5.8 5.8"/>`,
  pabrik: `<path class="p-body" d="M3.4 20.6V11l5.4 3.4V11l5.4 3.4V6.6h6.4v14z"/><path class="p-line" d="M3.4 20.6h17.2"/>
           <path class="p-smoke" d="M17.4 4.4c0-1 1.4-1 1.4-2"/>`,
  target: `<circle class="p-ring" cx="12" cy="12" r="8.4"/><circle class="p-ring p-ring-2" cx="12" cy="12" r="4.6"/><circle class="p-core" cx="12" cy="12" r="1.4"/>`,
  buku: `<path class="p-body" d="M4 4.4h6a3 3 0 013 3v13a2 2 0 00-2-2H4z"/><path class="p-body2" d="M20 4.4h-6a3 3 0 00-3 3v13a2 2 0 012-2h7z"/>`,
  orang: `<circle class="p-head" cx="12" cy="8" r="3.6"/><path class="p-body" d="M4.6 20.6a7.4 7.4 0 0114.8 0"/>`,
  main: `<path class="p-play" d="M8 5.6l11 6.4-11 6.4z"/>`,
};

export function ico(name, cls = "") {
  return S(ICONS[name] || ICONS.kubus, cls);
}

// ── Diagram arsitektur (SVG animasi, dipakai di halaman platform) ──
export function diagramArsitektur() {
  const node = (x, y, w, h, label, sub, cls = "") => `
    <g class="dg-node ${cls}" transform="translate(${x} ${y})">
      <rect width="${w}" height="${h}" rx="12"/>
      <text class="dg-label" x="${w / 2}" y="${h / 2 - 4}">${label}</text>
      <text class="dg-sub" x="${w / 2}" y="${h / 2 + 16}">${sub}</text>
    </g>`;
  const flow = (d, delay = 0) => `<path class="dg-flow" d="${d}" style="animation-delay:${delay}s"/>`;
  return `<svg class="diagram-arsitektur" viewBox="0 0 960 300" role="img" aria-label="Arsitektur sistem MEGURU">
    <path class="dg-wire" d="M190 70H290M490 70H590M790 100V180H490M290 210H190M190 210V140"/>
    ${flow("M190 70H290")}${flow("M490 70H590", .5)}${flow("M790 100V180H490", 1)}${flow("M490 210H290", 1.5)}
    ${node(30, 40, 160, 60, "SENSOR", "suhu · berat · arus", "dg-a")}
    ${node(290, 40, 200, 60, "ESP32-S3", "kontrol & akuisisi", "dg-b")}
    ${node(590, 40, 200, 60, "FIREBASE", "Auth · Firestore", "dg-c")}
    ${node(290, 180, 200, 60, "AKTUATOR", "SSR · driver motor", "dg-b")}
    ${node(30, 180, 160, 60, "MESIN", "7 tahap proses", "dg-a")}
    ${node(590, 180, 200, 60, "APLIKASI PWA", "Android · desktop", "dg-c")}
    <text class="dg-note" x="640" y="150">real-time · &lt; 3 detik</text>
  </svg>`;
}
