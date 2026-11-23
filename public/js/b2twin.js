// MEGURU — digital twin MEGURU B2: render "tembus pandang" (Blender) + titik modul yang menyala
// sesuai tahap proses. Posisi titik diproyeksikan dari model 3D (machine.py hotspots → pack.py).
import { machine, ART } from "./art.js";
import { STAGES } from "./config.js";

const LABEL = {
  hopper: "Hopper", cleaning: "Pencuci", shredding: "Shredder", heating: "Heater", extruding: "Ekstruder",
  molding: "Cetak", weighing: "Timbangan", solar: "Surya", panel: "Layar"
};
// cadangan bila hotspots.json belum ada (perkiraan dari render b2_ghost)
let HS = {
  hopper: [.5, .3], cleaning: [.62, .27], shredding: [.48, .34], heating: [.5, .45], extruding: [.46, .5],
  molding: [.5, .68], weighing: [.5, .84], solar: [.5, .05], panel: [.4, .42]
};
let loaded = null;
export function loadHotspots() {
  loaded ??= fetch(`${ART}/machine/hotspots.json`).then(r => r.ok ? r.json() : null).then(j => { if (j) HS = { ...HS, ...j }; return HS; }).catch(() => HS);
  return loaded;
}

export function twinHTML() {
  return `<div class="b2-twin" id="twin" role="img" aria-label="Digital twin MEGURU B2: modul aktif menyala sesuai tahap proses">
    <img src="${machine("b2_ghost")}" alt="" width="540" height="900" loading="lazy">
    <div class="hs-layer"></div>
  </div>`;
}

function place(root) {
  const layer = root.querySelector(".hs-layer");
  if (!layer || layer.childElementCount) return;
  layer.innerHTML = Object.entries(HS).map(([k, [x, y]]) =>
    `<span class="hs ${x > .5 ? "r" : "l"}" data-k="${k}" style="left:${(x * 100).toFixed(1)}%;top:${(y * 100).toFixed(1)}%"><i></i><b>${LABEL[k] || k}</b></span>`).join("");
}

/** Perbarui twin dari dokumen mesin. */
export function updateTwin(root, m) {
  if (!root) return;
  place(root);
  const running = ["running", "paused"].includes(m?.status);
  const fault = ["error", "emergency"].includes(m?.status);
  const stageKey = STAGES[m?.stage]?.key;
  root.querySelectorAll(".hs").forEach(h => {
    const k = h.dataset.k;
    const on = (running && k === stageKey) || (k === "solar" && (m?.solar?.power || 0) > 5) || (k === "panel" && !!m);
    h.classList.toggle("on", on);
    h.classList.toggle("now", running && k === stageKey);
    h.classList.toggle("fault", fault && k === stageKey);
  });
  root.classList.toggle("is-running", m?.status === "running");
}

export function initTwin(root, m) {
  loadHotspots().then(() => { root.querySelector(".hs-layer").innerHTML = ""; updateTwin(root, m()); });
}
