// MEGURU — utilitas UI: escape, format, ikon, toast, dialog, grafik canvas

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

export function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

const nfCache = {};
export function num(v, digits = 0) {
  const key = digits;
  nfCache[key] ??= new Intl.NumberFormat("id-ID", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  return nfCache[key].format(Number(v) || 0);
}

export function rupiah(v) {
  return "Rp " + num(Math.round(v));
}

export function toDate(ts) {
  if (!ts) return null;
  if (ts instanceof Date) return ts;
  if (typeof ts.toDate === "function") return ts.toDate();
  if (typeof ts === "number") return new Date(ts);
  if (ts.seconds) return new Date(ts.seconds * 1000);
  return new Date(ts);
}

export function fmtDateTime(ts) {
  const d = toDate(ts);
  if (!d) return "—";
  return d.toLocaleString("id-ID", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

export function timeAgo(ts) {
  const d = toDate(ts);
  if (!d) return "—";
  const s = Math.round((Date.now() - d.getTime()) / 1000);
  if (s < 10) return "baru saja";
  if (s < 60) return `${s} dtk lalu`;
  if (s < 3600) return `${Math.floor(s / 60)} mnt lalu`;
  if (s < 86400) return `${Math.floor(s / 3600)} jam lalu`;
  return `${Math.floor(s / 86400)} hari lalu`;
}

export function duration(ms) {
  const s = Math.max(0, Math.round(ms / 1000));
  const m = Math.floor(s / 60), r = s % 60;
  return m ? `${m} mnt ${r} dtk` : `${r} dtk`;
}

// ── Ikon (stroke, 24×24) ───────────────────────────────────────
const P = {
  dashboard: '<rect x="3" y="3" width="7" height="9" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="14" y="12" width="7" height="9" rx="2"/><rect x="3" y="16" width="7" height="5" rx="2"/>',
  control: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  sliders: '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  box: '<path d="M21 8l-9-5-9 5 9 5 9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>',
  leaf: '<path d="M5 21c0-9 5-15 16-16-1 11-7 16-16 16z"/><path d="M5 21l8-8"/>',
  bell: '<path d="M18 16V11a6 6 0 10-12 0v5l-2 2h16l-2-2z"/><path d="M10 21h4"/>',
  wrench: '<path d="M14.7 6.3a4 4 0 00-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 005.4-5.4l-2.5 2.5-2.4-.6-.6-2.4 2.5-2.5z"/>',
  book: '<path d="M4 4h6a3 3 0 013 3v13a2 2 0 00-2-2H4z"/><path d="M20 4h-6a3 3 0 00-3 3v13a2 2 0 012-2h7z"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
  cad: '<path d="M3 21h18M5 21V9l7-5 7 5v12"/><path d="M9 21v-6h6v6"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0116 0"/>',
  users: '<circle cx="9" cy="8" r="3.5"/><path d="M2 20a7 7 0 0114 0"/><circle cx="17" cy="9" r="2.5"/><path d="M16 14a5 5 0 016 6"/>',
  recipe: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h7M9 17h5"/>',
  play: '<path d="M7 4l13 8-13 8z"/>',
  pause: '<path d="M7 4h4v16H7zM14 4h4v16h-4z"/>',
  stop: '<rect x="5" y="5" width="14" height="14" rx="2"/>',
  alert: '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>',
  logout: '<path d="M15 4h4v16h-4M10 8l-4 4 4 4M6 12h11"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  thermo: '<path d="M10 14V5a2 2 0 014 0v9a4 4 0 11-4 0z"/><path d="M12 10v6"/>',
  battery: '<rect x="2" y="7" width="18" height="10" rx="2"/><path d="M22 11v2M6 10v4M10 10v4"/>',
  bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
  gauge: '<path d="M4 18a9 9 0 1116 0"/><path d="M12 13l4-4"/>',
  drop: '<path d="M12 3s7 7.5 7 12a7 7 0 01-14 0c0-4.5 7-12 7-12z"/>',
  scale: '<path d="M4 20h16M6 20l2-9h8l2 9M12 11V5M8 5h8"/>',
  recycle: '<path d="M7 19H4l3-5M17 19h3l-3-5M9 5l3-2 3 5"/><path d="M7 14l-2-3 3-5M17 14l2-3-4-6M8 19h8"/>',
  download: '<path d="M12 4v11M7 10l5 5 5-5M4 20h16"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
  check: '<path d="M5 12l5 5 9-10"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  share: '<circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4"/>',
  google: '<path d="M21 12.2c0-.7-.1-1.3-.2-1.9H12v3.6h5.1a4.4 4.4 0 01-1.9 2.9v2.4h3.1c1.8-1.7 2.7-4.1 2.7-7z" fill="#4285F4" stroke="none"/><path d="M12 21.5c2.6 0 4.7-.9 6.3-2.3l-3.1-2.4c-.9.6-2 .9-3.2.9-2.5 0-4.6-1.7-5.3-3.9H3.5v2.5a9.5 9.5 0 008.5 5.2z" fill="#34A853" stroke="none"/><path d="M6.7 13.8a5.7 5.7 0 010-3.6V7.7H3.5a9.5 9.5 0 000 8.6l3.2-2.5z" fill="#FBBC05" stroke="none"/><path d="M12 6.3c1.4 0 2.6.5 3.6 1.4l2.7-2.7A9.5 9.5 0 003.5 7.7l3.2 2.5C7.4 8 9.5 6.3 12 6.3z" fill="#EA4335" stroke="none"/>',
  spool: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><path d="M12 3v6M12 15v6"/>',
  sheet: '<path d="M3 8l9-4 9 4-9 4z"/><path d="M3 12l9 4 9-4M3 16l9 4 9-4"/>',
  rod: '<rect x="3" y="9" width="18" height="6" rx="3"/><path d="M7 9v6"/>',
  moon: '<path d="M20 14.5A8.5 8.5 0 019.5 4a8.5 8.5 0 1010.5 10.5z"/>',
  wifi: '<path d="M2 9a15 15 0 0120 0M5 12.5a10 10 0 0114 0M8.5 16a5 5 0 017 0"/><circle cx="12" cy="19" r="1"/>'
};

export function icon(name, size = 20, cls = "") {
  return `<svg class="ic ${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[name] || P.info}</svg>`;
}

// ── Toast ──────────────────────────────────────────────────────
export function toast(message, tone = "info", ms = 3500) {
  let host = $("#toasts");
  if (!host) {
    host = document.createElement("div");
    host.id = "toasts";
    host.setAttribute("aria-live", "polite");
    document.body.appendChild(host);
  }
  const el = document.createElement("div");
  el.className = `toast toast-${tone}`;
  el.innerHTML = `${icon(tone === "bad" ? "alert" : tone === "ok" ? "check" : "info", 18)}<span>${esc(message)}</span>`;
  host.appendChild(el);
  setTimeout(() => { el.classList.add("out"); setTimeout(() => el.remove(), 300); }, ms);
}

// ── Dialog konfirmasi / form ──────────────────────────────────
export function dialog({ title, body = "", confirmText = "OK", cancelText = "Batal", tone = "brand", onOpen }) {
  return new Promise(resolve => {
    const wrap = document.createElement("div");
    wrap.className = "modal-backdrop";
    wrap.innerHTML = `
      <div class="modal card" role="dialog" aria-modal="true" aria-labelledby="dlg-title">
        <h3 id="dlg-title">${esc(title)}</h3>
        <div class="modal-body">${body}</div>
        <div class="modal-actions">
          ${cancelText ? `<button class="btn btn-ghost" data-act="cancel">${esc(cancelText)}</button>` : ""}
          <button class="btn btn-${tone}" data-act="ok">${esc(confirmText)}</button>
        </div>
      </div>`;
    document.body.appendChild(wrap);
    const close = val => { wrap.remove(); document.removeEventListener("keydown", onKey); resolve(val); };
    const onKey = e => { if (e.key === "Escape") close(null); };
    document.addEventListener("keydown", onKey);
    wrap.addEventListener("click", e => {
      if (e.target === wrap) return close(null);
      const act = e.target.closest("[data-act]")?.dataset.act;
      if (act === "cancel") close(null);
      if (act === "ok") {
        const form = wrap.querySelector("form");
        if (form) {
          if (!form.reportValidity()) return;
          close(Object.fromEntries(new FormData(form)));
        } else close(true);
      }
    });
    onOpen?.(wrap);
    wrap.querySelector("input,select,button[data-act=ok]")?.focus();
  });
}

// ── Grafik garis canvas (tanpa library) ───────────────────────
function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

// Warna seri grafik mengikuti tema: "#80dee5" → nilai token --c-80dee5 bila ada
export function themeColor(c) {
  return typeof c === "string" && c.startsWith("#") ? cssVar("--c-" + c.slice(1).toLowerCase()) || c : c;
}

/**
 * series: [{ label, color, data: [{x:Number(ms), y:Number}] }]
 * opts: { yMin, yMax, unit, bands: [{from,to,color}], area: bool }
 */
export function lineChart(canvas, series, opts = {}) {
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  if (!rect.width) return;
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  const W = rect.width, H = rect.height;
  const pad = { l: 42, r: 12, t: 12, b: 24 };
  const pts = series.flatMap(s => s.data);
  ctx.clearRect(0, 0, W, H);

  const grid = cssVar("--mg-grid") || "rgba(255,255,255,.08)";
  const txt = cssVar("--mg-text-3") || "#8aa";
  ctx.font = `11px ${cssVar("--mg-font-mono") || "monospace"}`;

  if (!pts.length) {
    ctx.fillStyle = txt;
    ctx.textAlign = "center";
    ctx.fillText("Belum ada data", W / 2, H / 2);
    return;
  }
  const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
  let xMin = Math.min(...xs), xMax = Math.max(...xs);
  if (xMax === xMin) xMax = xMin + 1;
  let yMin = opts.yMin ?? Math.min(...ys), yMax = opts.yMax ?? Math.max(...ys);
  if (opts.yMin == null) yMin = Math.min(yMin, ...(opts.bands || []).map(b => b.from));
  if (opts.yMax == null) yMax = Math.max(yMax, ...(opts.bands || []).map(b => b.to));
  if (yMax === yMin) { yMax += 1; yMin -= 1; }
  const span = yMax - yMin;
  if (opts.yMin == null) yMin -= span * 0.05;
  if (opts.yMax == null) yMax += span * 0.08;

  const X = x => pad.l + (x - xMin) / (xMax - xMin) * (W - pad.l - pad.r);
  const Y = y => pad.t + (1 - (y - yMin) / (yMax - yMin)) * (H - pad.t - pad.b);

  (opts.bands || []).forEach(b => {
    ctx.fillStyle = b.color;
    ctx.fillRect(pad.l, Y(b.to), W - pad.l - pad.r, Y(b.from) - Y(b.to));
  });

  ctx.strokeStyle = grid;
  ctx.fillStyle = txt;
  ctx.lineWidth = 1;
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let i = 0; i <= 4; i++) {
    const v = yMin + (yMax - yMin) * i / 4;
    const y = Y(v);
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
    ctx.fillText(num(v, Math.abs(yMax - yMin) < 10 ? 1 : 0), pad.l - 6, y);
  }
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  const longRange = xMax - xMin > 36 * 3600e3;
  for (let i = 0; i <= 3; i++) {
    const t = xMin + (xMax - xMin) * i / 3;
    const d = new Date(t);
    const label = longRange
      ? d.toLocaleDateString("id-ID", { day: "2-digit", month: "short" })
      : d.toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" });
    ctx.fillText(label, Math.min(Math.max(X(t), pad.l + 18), W - pad.r - 18), H - pad.b + 7);
  }

  series.forEach(s => {
    if (!s.data.length) return;
    s = { ...s, color: themeColor(s.color) };
    const data = [...s.data].sort((a, b) => a.x - b.x);
    ctx.beginPath();
    data.forEach((p, i) => i ? ctx.lineTo(X(p.x), Y(p.y)) : ctx.moveTo(X(p.x), Y(p.y)));
    ctx.strokeStyle = s.color;
    ctx.lineWidth = 2.4;
    ctx.lineJoin = "round";
    ctx.shadowColor = s.color;
    ctx.shadowBlur = 4;
    ctx.stroke();
    ctx.shadowBlur = 0;
    if (opts.area) {
      ctx.lineTo(X(data.at(-1).x), Y(yMin));
      ctx.lineTo(X(data[0].x), Y(yMin));
      ctx.closePath();
      const g = ctx.createLinearGradient(0, pad.t, 0, H - pad.b);
      g.addColorStop(0, s.color + "55");
      g.addColorStop(1, s.color + "00");
      ctx.fillStyle = g;
      ctx.fill();
    }
  });
}

// Bar chart sederhana: bars [{label, values:[{v,color}]}] (bertumpuk)
export function barChart(canvas, bars, opts = {}) {
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  if (!rect.width) return;
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  const W = rect.width, H = rect.height;
  const pad = { l: 42, r: 8, t: 10, b: 24 };
  ctx.clearRect(0, 0, W, H);
  ctx.font = `11px ${cssVar("--mg-font-mono") || "monospace"}`;
  const txt = cssVar("--mg-text-3"), grid = cssVar("--mg-grid");
  const max = Math.max(1, ...bars.map(b => b.values.reduce((a, v) => a + v.v, 0))) * 1.1;
  const Y = v => pad.t + (1 - v / max) * (H - pad.t - pad.b);
  ctx.textAlign = "right"; ctx.textBaseline = "middle";
  for (let i = 0; i <= 4; i++) {
    const v = max * i / 4;
    ctx.strokeStyle = grid; ctx.beginPath(); ctx.moveTo(pad.l, Y(v)); ctx.lineTo(W - pad.r, Y(v)); ctx.stroke();
    ctx.fillStyle = txt; ctx.fillText(num(v, max < 10 ? 1 : 0), pad.l - 6, Y(v));
  }
  const slot = (W - pad.l - pad.r) / Math.max(1, bars.length);
  const bw = Math.min(28, slot * 0.6);
  bars.forEach((b, i) => {
    const cx = pad.l + slot * i + slot / 2;
    let acc = 0;
    b.values.forEach(v => {
      const y0 = Y(acc), y1 = Y(acc + v.v);
      ctx.fillStyle = themeColor(v.color);
      ctx.beginPath();
      ctx.roundRect ? ctx.roundRect(cx - bw / 2, y1, bw, y0 - y1, 3) : ctx.rect(cx - bw / 2, y1, bw, y0 - y1);
      ctx.fill();
      acc += v.v;
    });
    ctx.fillStyle = txt; ctx.textAlign = "center"; ctx.textBaseline = "top";
    ctx.fillText(b.label, cx, H - pad.b + 7);
    ctx.textAlign = "right"; ctx.textBaseline = "middle";
  });
  if (opts.unit) { ctx.textAlign = "left"; ctx.fillStyle = txt; ctx.fillText(opts.unit, 4, 6); }
}

export function downloadCSV(filename, rows) {
  const csv = rows.map(r => r.map(c => {
    const s = String(c ?? "");
    return /[",;\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  }).join(",")).join("\n");
  const blob = new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export function logoHTML(size = "md") {
  return `<span class="logo logo-${size}">
    <img src="assets/logo.png" alt="MEGURU" onerror="this.remove()">
    <span class="logo-fallback" aria-hidden="true">meguru</span>
  </span>`;
}

// ── Tema: satu tema terang "AQUENT" (neumorph putih-biru). API lama dipertahankan agar aman.
export function currentTheme() { return "light"; }
export function setTheme() {}
export function themeToggleHTML() { return ""; }
