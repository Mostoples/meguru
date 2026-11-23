// MEGURU — jalur aset visual "app2" (semua dirender Blender CLI: cad/blender/app_assets/).
// Ikon animasi hanya dipakai bila pengguna tidak meminta gerak minimal & tidak dalam mode hemat data.
import { esc } from "./ui.js";

export const ART = "assets/app2";
const reduce = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const saveData = () => !!navigator.connection?.saveData;
export const motionOK = () => !reduce() && !saveData();

export const still = n => `${ART}/icons/${n}.webp`;
export const anim = n => `${ART}/anim/${n}.webp`;
export const machine = n => `${ART}/machine/${n}.webp`;

/** Ikon 3D. anim:true → WebP animasi (loop mulus), selain itu still. */
export function i3d(name, { animated = false, size = 44, cls = "", alt = "", eager = false } = {}) {
  const src = animated && motionOK() ? anim(name) : still(name);
  return `<img class="i3d ${cls}" src="${src}" width="${size}" height="${size}" alt="${esc(alt)}"${alt ? "" : ' aria-hidden="true"'} ${eager ? "" : 'loading="lazy"'} decoding="async">`;
}

// ikon 3D per rute (navigasi bawah, menu, judul halaman)
export const ROUTE_ICON = {
  "/": "recycle", "/dashboard": "gauge", "/control": "control", "/energy": "solar", "/production": "chart",
  "/recipes": "recipe", "/impact": "leaf", "/alerts": "bell", "/maintenance": "wrench", "/users": "user",
  "/guide": "bottle", "/design": "blueprint", "/mesin": "extruder", "/platform": "phone", "/about": "co2",
  "/profile": "user", "/login": "shield"
};

// ikon 3D per tahap proses (config.STAGES)
export const STAGE_ICON = { hopper: "hopper", cleaning: "wash", shredding: "shredder", heating: "heater", extruding: "extruder", molding: "filament", weighing: "scale" };
export const OUTPUT_ICON = { filament: "filament", sheet: "sheet", pvc: "rod" };

/** Latar bergerak (loop Blender) + poster; hanya poster bila gerak dikurangi / hemat data. */
export function bgLoop() {
  const poster = `${ART}/bg/bg-poster.webp`;
  if (!motionOK()) return `<img class="poster" src="${poster}" alt="" aria-hidden="true">`;
  return `<video autoplay muted loop playsinline preload="metadata" poster="${poster}" aria-hidden="true" tabindex="-1">
    <source src="${ART}/bg/bg-loop.webm" type="video/webm"><source src="${ART}/bg/bg-loop.mp4" type="video/mp4"></video>`;
}

/** Turntable mesin MEGURU B2 (render Blender, panggung --bg + podium dipanggang di video). */
export function b2Spin(cls = "") {
  const poster = `${ART}/machine/b2-spin-poster.webp`;
  if (!motionOK()) return `<img class="b2-still ${cls}" src="${poster}" alt="Mesin MEGURU B2" width="580" height="724">`;
  return `<video class="b2-spin ${cls}" autoplay muted loop playsinline preload="metadata" poster="${poster}" aria-label="Mesin MEGURU B2 berputar">
    <source src="${ART}/machine/b2-spin.webm" type="video/webm"><source src="${ART}/machine/b2-spin.mp4" type="video/mp4"></video>`;
}
