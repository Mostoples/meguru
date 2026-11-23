// MEGURU — ilustrasi tampak depan mesin (koordinat mm, sama dengan gambar DXF)
const H0 = 2080; // tinggi acuan; SVG y = H0 - y
const Y = y => H0 - y;
const R = (x, y, w, h, extra = "") => `<rect x="${x}" y="${Y(y + h)}" width="${w}" height="${h}" ${extra}/>`;
const C = (x, y, r, extra = "") => `<circle cx="${x}" cy="${Y(y)}" r="${r}" ${extra}/>`;
const PL = (pts, extra = "") => `<polygon points="${pts.map(([x, y]) => `${x},${Y(y)}`).join(" ")}" ${extra}/>`;
const L = (x1, y1, x2, y2, extra = "") => `<line x1="${x1}" y1="${Y(y1)}" x2="${x2}" y2="${Y(y2)}" ${extra}/>`;
const T = (x, y, s, extra = "") => `<text x="${x}" y="${Y(y)}" ${extra}>${s}</text>`;

// Label dengan garis penunjuk
const label = (x1, y1, x2, y2, text, anchor = "start") =>
  `<g class="ms-lbl">${L(x1, y1, x2, y2)}${C(x1, y1, 6)}${T(x2 + (anchor === "start" ? 12 : -12), y2 - 10, text, `text-anchor="${anchor}"`)}</g>`;

export function machineSVG({ labels = true, dims = false } = {}) {
  const teeth = (cx, cy, r) => Array.from({ length: 10 }, (_, i) => {
    const a = i * Math.PI / 5;
    return L(cx + Math.cos(a) * (r - 18), cy + Math.sin(a) * (r - 18), cx + Math.cos(a) * (r + 6), cy + Math.sin(a) * (r + 6));
  }).join("");

  return `
<svg class="machine-svg" viewBox="-200 -40 2520 ${H0 + 170}" role="img" aria-label="Tampak depan mesin MEGURU">
  <defs>
    <linearGradient id="ms-pv" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1b4f8a"/><stop offset="1" stop-color="#0d2a4d"/>
    </linearGradient>
    <pattern id="ms-cells" width="81" height="40" patternUnits="userSpaceOnUse">
      <rect width="81" height="40" fill="url(#ms-pv)"/><path d="M81 0V40M0 0H81" stroke="#8ec5ff" stroke-opacity=".35" stroke-width="3"/>
    </pattern>
  </defs>

  <g class="ms-frame">
    ${R(0, 60, 50, 1940)}${R(1850, 60, 50, 1940)}
    ${R(0, 800, 1900, 40)}
    ${R(0, 150, 1900, 30)}
    ${C(25, 30, 30)}${C(1875, 30, 30)}
    ${L(-100, 0, 2000, 0, 'class="ms-ground"')}
  </g>

  <g class="ms-part" data-part="solar">
    ${R(-50, 2000, 970, 40, 'fill="url(#ms-cells)"')}${R(980, 2000, 970, 40, 'fill="url(#ms-cells)"')}
  </g>

  <g class="ms-part" data-part="battery">
    ${R(80, 180, 400, 250, 'rx="10"')}
    ${R(120, 380, 60, 30)}${R(380, 380, 60, 30)}
    ${T(280, 280, "24V 100Ah", 'class="ms-in" text-anchor="middle"')}
  </g>
  <g class="ms-part" data-part="mppt">
    ${R(520, 180, 300, 200, 'rx="10"')}
    ${T(670, 265, "MPPT + Inverter", 'class="ms-in" text-anchor="middle"')}
  </g>
  <g class="ms-part" data-part="cleaning">
    ${R(900, 180, 350, 340, 'rx="14"')}
    ${T(1075, 330, "Tangki Air", 'class="ms-in" text-anchor="middle"')}
  </g>

  <g class="ms-part" data-part="hopper">
    ${PL([[80, 1500], [440, 1500], [320, 1260], [200, 1260]])}
  </g>

  <g class="ms-part" data-part="cleaning">
    ${R(60, 840, 400, 420, 'rx="12"')}
    ${L(100, 1210, 420, 1210, 'class="ms-spray"')}
    ${[140, 200, 260, 320, 380].map(x => L(x, 1205, x - 12, 1150, 'class="ms-spray"')).join("")}
    <path class="ms-water" d="M70 ${Y(990)} q40 -20 80 0 t80 0 t80 0 t80 0 t80 0 V${Y(850)} H70z"/>
    ${L(260, 840, 260, 520, 'class="ms-pipe"')}${L(260, 520, 900, 520, 'class="ms-pipe"')}
  </g>

  <g class="ms-part" data-part="shredder">
    ${PL([[440, 1200], [440, 1250], [600, 1320], [600, 1270]])}
    ${R(520, 1040, 340, 260, 'rx="12"')}
    <g class="ms-spin">${C(640, 1170, 55)}${teeth(640, 1170, 55)}</g>
    <g class="ms-spin rev">${C(760, 1170, 55)}${teeth(760, 1170, 55)}</g>
    ${R(560, 860, 260, 140, 'rx="10"')}
    ${L(690, 1000, 690, 1040)}
    ${PL([[830, 1060], [860, 1100], [990, 1250], [960, 1200]])}
  </g>

  <g class="ms-part" data-part="extruder">
    ${R(880, 1030, 80, 100, 'rx="6"')}
    ${PL([[960, 1260], [1100, 1260], [1065, 1110], [995, 1110]])}
    ${R(960, 1050, 490, 60, 'rx="8"')}
    <path class="ms-screw" d="M975 ${Y(1080)} ${Array.from({ length: 23 }, (_, i) => `L${995 + i * 20} ${Y(i % 2 ? 1060 : 1100)}`).join(" ")}"/>
  </g>

  <g class="ms-part" data-part="heater">
    ${R(1010, 1036, 100, 88, 'rx="6"')}${R(1160, 1036, 100, 88, 'rx="6"')}${R(1310, 1036, 100, 88, 'rx="6"')}
    ${T(1060, 1066, "Z1", 'class="ms-in" text-anchor="middle"')}${T(1210, 1066, "Z2", 'class="ms-in" text-anchor="middle"')}${T(1360, 1066, "Z3", 'class="ms-in" text-anchor="middle"')}
  </g>

  <g class="ms-part" data-part="nozzle">
    ${PL([[1450, 1045], [1450, 1115], [1505, 1095], [1505, 1065]])}
    ${L(1505, 1080, 1700, 1080, 'class="ms-filament"')}
    ${C(1600, 1100, 16)}${C(1600, 1060, 16)}
    ${C(1760, 1170, 95)}${C(1760, 1170, 22)}
    ${R(1745, 880, 30, 200)}
    ${R(1540, 900, 180, 70, 'rx="6"')}
  </g>

  <g class="ms-part" data-part="scale">
    ${R(1530, 840, 300, 34, 'rx="6"')}
    ${R(1545, 874, 150, 20, 'rx="4"')}
  </g>

  <g class="ms-part" data-part="panel">
    ${R(1120, 860, 290, 150, 'rx="12"')}
    ${R(1145, 890, 120, 76, 'rx="4" class="ms-lcd"')}
    ${C(1370, 950, 22, 'class="ms-estop"')}
    ${C(1310, 910, 12)}${C(1350, 895, 12)}
  </g>

  ${labels ? `
    ${label(260, 1440, -120, 1700, "Hopper", "start")}
    ${label(110, 1000, -120, 1120, "Pre-Cleaning", "start")}
    ${label(700, 1260, 560, 1640, "Shredder ±5 mm")}
    ${label(1210, 1124, 1080, 1460, "Heater 3 Zona")}
    ${label(1000, 1250, 880, 1560, "Ekstruder")}
    ${label(1480, 1100, 1480, 1400, "Nozzle & Cetakan")}
    ${label(1760, 1265, 1700, 1600, "Spool Filamen")}
    ${label(1680, 860, 1720, 640, "Timbangan Digital")}
    ${label(1205, 930, 1320, 720, "Panel LCD 4,3&quot;")}
    ${label(500, 2020, 500, 1870, "Panel Surya 2×300 Wp")}
    ${label(280, 430, -120, 620, "Baterai")}
  ` : ""}

  ${dims ? `
    <g class="ms-dim">
      ${L(0, -40, 1900, -40)}${L(0, -20, 0, -60)}${L(1900, -20, 1900, -60)}${T(950, -100, "1900", 'text-anchor="middle"')}
      ${L(2040, 0, 2040, 2040)}${T(2060, 1020, "2040", 'transform="rotate(-90 2060 ' + Y(1020) + ')" text-anchor="middle"')}
    </g>` : ""}
</svg>`;
}

// Petakan tahap aktif → komponen yang disorot
export const STAGE_PARTS = [["hopper"], ["cleaning"], ["shredder"], ["heater"], ["extruder", "heater"], ["nozzle"], ["scale"]];

export function highlightMachine(root, m) {
  const svg = root.querySelector(".machine-svg");
  if (!svg || !m) return;
  const running = ["running", "paused"].includes(m.status);
  const active = new Set(running ? STAGE_PARTS[m.stage] || [] : []);
  if ((m.solar?.power || 0) > 5) active.add("solar");
  svg.querySelectorAll(".ms-part").forEach(g => {
    g.classList.toggle("on", active.has(g.dataset.part));
  });
  svg.classList.toggle("is-running", m.status === "running" && m.stage === 2);
  svg.classList.toggle("is-fault", ["error", "emergency"].includes(m.status));
}
