// MEGURU — MODE DEMO: tiruan Firebase Auth + Firestore di memori peramban.
// Tidak ada jaringan, akun, atau penulisan ke Firestore produksi. Data contoh dibuat saat dimuat
// (riwayat batch 14 hari, telemetri 24 jam, notifikasi, pengguna). Simulator digital twin
// menulis ke tiruan ini sehingga seluruh aplikasi bisa dicoba, direkam, dan dipresentasikan.
import { DEFAULT_RECIPES, DEFAULT_MAINTENANCE } from "./config.js";

const MACHINE = "machines/meguru-01";

// ── Timestamp & sentinel ──────────────────────────────────────────
export class Timestamp {
  constructor(seconds, nanoseconds = 0) { this.seconds = seconds; this.nanoseconds = nanoseconds; }
  static now() { return Timestamp.fromMillis(Date.now()); }
  static fromMillis(ms) { return new Timestamp(Math.floor(ms / 1000), Math.round((ms % 1000) * 1e6)); }
  static fromDate(d) { return Timestamp.fromMillis(d.getTime()); }
  toMillis() { return this.seconds * 1000 + Math.round(this.nanoseconds / 1e6); }
  toDate() { return new Date(this.toMillis()); }
  valueOf() { return String(this.toMillis()).padStart(15, "0"); }
}
const SERVER_TS = { __sentinel: "ts" };
export const serverTimestamp = () => SERVER_TS;
export const increment = n => ({ __sentinel: "inc", n });

function resolve(val, prev) {
  if (val === SERVER_TS) return Timestamp.now();
  if (val && val.__sentinel === "inc") return (Number(prev) || 0) + val.n;
  if (Array.isArray(val)) return val.map(v => resolve(v));
  if (val && typeof val === "object" && !(val instanceof Timestamp)) {
    const o = {};
    for (const [k, v] of Object.entries(val)) o[k] = resolve(v, prev?.[k]);
    return o;
  }
  return val;
}
const clone = v => (v && typeof v === "object" && !(v instanceof Timestamp))
  ? (Array.isArray(v) ? v.map(clone) : Object.fromEntries(Object.entries(v).map(([k, x]) => [k, clone(x)])))
  : v;

// ── penyimpanan ───────────────────────────────────────────────────
const docs = new Map();          // "a/b/c/d" → data
const listeners = new Set();     // { path, kind, q, cb }
let idSeq = 0;
const newId = () => "demo" + Date.now().toString(36) + (idSeq++).toString(36);

export const app = { name: "[DEMO]", options: { projectId: "meguru-demo" } };
export const db = { type: "firestore-demo" };

const join = parts => parts.filter(p => p !== db && p != null).flatMap(p => typeof p === "string" ? p.split("/") : [p.path]).join("/");
export function collection(base, ...segs) {
  return { type: "collection", path: join([base?.path ?? base, ...segs]) };
}
export function doc(base, ...segs) {
  let path = join([base?.path ?? base, ...segs]);
  if (path.split("/").length % 2 === 1) path += "/" + newId();
  return { type: "document", path, id: path.split("/").at(-1) };
}
export const orderBy = (field, dir = "asc") => ({ t: "orderBy", field, dir });
export const limit = n => ({ t: "limit", n });
export const where = (field, op, value) => ({ t: "where", field, op, value });
export const query = (ref, ...cs) => ({ type: "query", path: ref.path, cs });

const cmp = (a, b) => {
  const va = a instanceof Timestamp ? a.toMillis() : a, vb = b instanceof Timestamp ? b.toMillis() : b;
  return va < vb ? -1 : va > vb ? 1 : 0;
};
function runQuery(q) {
  const prefix = q.path + "/";
  const depth = q.path.split("/").length + 1;
  let rows = [...docs.entries()].filter(([p]) => p.startsWith(prefix) && p.split("/").length === depth)
    .map(([p, d]) => ({ id: p.split("/").at(-1), path: p, d }));
  for (const c of q.cs || []) {
    if (c.t === "where") {
      rows = rows.filter(r => {
        const v = r.d[c.field], x = cmp(v, c.value);
        return { "==": x === 0, ">=": x >= 0, ">": x > 0, "<=": x <= 0, "<": x < 0, "!=": x !== 0 }[c.op] ?? true;
      });
    }
  }
  const orders = (q.cs || []).filter(c => c.t === "orderBy");
  if (orders.length) rows.sort((a, b) => {
    for (const o of orders) { const x = cmp(a.d[o.field], b.d[o.field]); if (x) return o.dir === "desc" ? -x : x; }
    return 0;
  });
  const lim = (q.cs || []).find(c => c.t === "limit");
  if (lim) rows = rows.slice(0, lim.n);
  const out = rows.map(r => ({ id: r.id, ref: { type: "document", path: r.path, id: r.id }, exists: () => true, data: () => clone(r.d) }));
  return { docs: out, empty: !out.length, size: out.length, forEach: f => out.forEach(f), metadata: { fromCache: false } };
}
function docSnap(ref) {
  const d = docs.get(ref.path);
  return { id: ref.id, ref, exists: () => d !== undefined, data: () => d === undefined ? undefined : clone(d), metadata: { fromCache: false } };
}
function snapshotFor(target) { return target.type === "document" ? docSnap(target) : runQuery(target); }

let pending = false;
function notify() {
  if (pending) return;
  pending = true;
  queueMicrotask(() => {
    pending = false;
    listeners.forEach(l => { try { l.cb(snapshotFor(l.target)); } catch (e) { console.error(e); } });
  });
}
export function onSnapshot(target, next, error) {
  const l = { target: target.type === "collection" ? { ...target, cs: [] } : target, cb: next };
  listeners.add(l);
  queueMicrotask(() => { if (listeners.has(l)) { try { next(snapshotFor(l.target)); } catch (e) { error?.(e); } } });
  return () => listeners.delete(l);
}

export async function getDoc(ref) { return docSnap(ref); }
export async function getDocs(q) { return runQuery(q.type === "collection" ? { ...q, cs: [] } : q); }
export async function setDoc(ref, data, opts) {
  const prev = docs.get(ref.path);
  docs.set(ref.path, opts?.merge ? { ...prev, ...resolve(data, prev) } : resolve(data));
  notify();
}
export async function updateDoc(ref, patch) {
  const prev = docs.get(ref.path);
  if (prev === undefined) throw Object.assign(new Error("Dokumen tidak ditemukan (demo)"), { code: "not-found" });
  docs.set(ref.path, { ...prev, ...resolve(patch, prev) });
  notify();
}
export async function addDoc(coll, data) {
  const ref = doc(coll.path + "/" + newId());
  docs.set(ref.path, resolve(data));
  notify();
  return ref;
}
export async function deleteDoc(ref) { docs.delete(ref.path); notify(); }

// ── Auth tiruan ───────────────────────────────────────────────────
const DEMO_USER = { uid: "demo-admin", email: "demo@meguru.id", displayName: "Operator Demo", photoURL: "", isAnonymous: false };
const authListeners = new Set();
let signedIn = (() => { try { return sessionStorage.getItem("mg-demo") !== "guest"; } catch { return true; } })();
export const auth = { get currentUser() { return signedIn ? DEMO_USER : null; } };
export const googleProvider = { providerId: "google.com" };
const emitAuth = () => authListeners.forEach(cb => cb(auth.currentUser));
export function onAuthStateChanged(_a, cb) {
  authListeners.add(cb);
  setTimeout(() => cb(auth.currentUser), 0);
  return () => authListeners.delete(cb);
}
const login = async (name) => {
  if (name) DEMO_USER.displayName = name;
  signedIn = true;
  try { sessionStorage.setItem("mg-demo", "1"); } catch {}
  emitAuth();
  return { user: DEMO_USER };
};
export const signInWithEmailAndPassword = () => login();
export const createUserWithEmailAndPassword = () => login();
export const signInWithPopup = () => login();
export async function signOut() {
  signedIn = false;
  try { sessionStorage.setItem("mg-demo", "guest"); } catch {}
  emitAuth();
}
export async function sendPasswordResetEmail() {}
export async function updateProfile(user, p) { Object.assign(user, p); }

// ── data contoh ───────────────────────────────────────────────────
(function seed() {
  const now = Date.now(), H = 3600e3, D = 24 * H;
  const ts = ms => Timestamp.fromMillis(ms);
  docs.set("users/demo-admin", { name: "Operator Demo", email: DEMO_USER.email, photoURL: "", role: "admin", institution: "SMA Negeri 4 Surakarta", createdAt: ts(now - 30 * D) });
  [["Gisela Putri", "operator"], ["Rachel Maheswari", "operator"], ["Tamu Pameran", "viewer"]].forEach(([n, r], i) =>
    docs.set(`users/demo-u${i}`, { name: n, email: `${n.split(" ")[0].toLowerCase()}@contoh.id`, role: r, institution: "SMA Negeri 4 Surakarta", createdAt: ts(now - (20 - i * 5) * D) }));

  // riwayat batch 14 hari
  const modes = ["filament", "sheet", "pvc"], plast = ["HDPE", "PP", "LDPE", "HDPE"];
  let tin = 0, tout = 0, nb = 0, sWh = 0, gWh = 0;
  for (let d = 13; d >= 0; d--) {
    const n = 1 + ((d * 7) % 3);
    for (let k = 0; k < n; k++) {
      const start = now - d * D - (9 - k * 2.5) * H;
      if (start > now - 0.5 * H) continue;
      const inputKg = +(2.2 + ((d * 13 + k * 5) % 25) / 10).toFixed(2);
      const yieldPct = 82 + ((d * 3 + k) % 9);
      const outputKg = +(inputKg * yieldPct / 100).toFixed(3);
      const solar = 380 + ((d * 17 + k * 11) % 260), grid = (d + k) % 4 === 0 ? 60 + (d % 5) * 15 : 0;
      tin += inputKg; tout += outputKg; nb++; sWh += solar; gWh += grid;
      docs.set(`${MACHINE}/batches/b${d}_${k}`, {
        status: "completed", mode: modes[(d + k) % 3], plasticType: plast[(d + k) % 4], recipeId: null,
        targetTemp: 195 + ((d + k) % 4) * 8, inputKg, outputKg, yieldPct,
        startedAt: ts(start), endedAt: ts(start + 0.8 * H), durationSec: 2880,
        solarWh: solar, gridWh: grid, operator: k % 2 ? "Gisela Putri" : "Operator Demo", simulated: true, createdAt: ts(start + 0.8 * H)
      });
    }
  }
  // telemetri 24 jam (tiap 15 menit), kurva surya harian
  for (let t = now - D; t <= now; t += 15 * 60e3) {
    const hr = new Date(t).getHours() + new Date(t).getMinutes() / 60;
    const sun = Math.max(0, Math.sin((hr - 6) / 12 * Math.PI));
    const run = hr > 8 && hr < 15 && Math.floor(hr * 4) % 5 < 3;
    const load = run ? 520 + (hr * 37 % 90) : 25;
    const solarW = Math.round(560 * sun * (0.85 + 0.15 * Math.sin(t / 7e5)));
    docs.set(`${MACHINE}/telemetry/t${t}`, {
      ts: ts(t), t1: run ? 188 : 31, t2: run ? 201 : 31, t3: run ? 207 : 30,
      solarW, gridW: run && solarW < load * 0.5 ? Math.round(load * 0.4) : 0, loadW: Math.round(load),
      battery: Math.round(55 + 35 * sun), rpm: run ? 42 : 0, status: run ? "running" : "idle", stage: run ? 4 : 0
    });
  }
  const m = {
    name: "MEGURU-01", location: "Laboratorium SMA N 4 Surakarta", status: "idle", stage: 0, stageProgress: 0,
    mode: "filament", plasticType: "HDPE", recipeId: null, targetTemp: 205, timerMin: 0, extrudeRpm: 28,
    temps: { z1: 31, z2: 31, z3: 30 }, shredderRpm: 0, motorLoad: 0, extruderRpmActual: 0,
    hopperLevel: 78, waterLevel: 88, weight: 0,
    solar: { power: 0, voltage: 0, current: 0, battery: 74 }, gridPower: 0, loadPower: 0,
    energyToday: { solarWh: 0, gridWh: 0, day: "" }, runHours: 46, batch: null, control: null,
    totals: { inputKg: +tin.toFixed(2), outputKg: +tout.toFixed(2), batches: nb, solarWh: sWh, gridWh: gWh },
    updatedAt: ts(now), createdAt: ts(now - 30 * D)
  };
  docs.set(MACHINE, m);
  DEFAULT_RECIPES.forEach((r, i) => docs.set(`recipes/r${i}`, { ...r, createdAt: ts(now - (20 - i) * D) }));
  DEFAULT_MAINTENANCE.forEach((t, i) => docs.set(`${MACHINE}/maintenance/m${i}`,
    { ...t, lastDoneHours: Math.max(0, 46 - t.intervalHours * (i === 1 ? 1.1 : i === 2 ? 0.85 : 0.3)), lastDoneAt: ts(now - (12 - i) * D) }));
  [
    ["info", "batch_done", "Batch selesai: 2,61 kg Filamen HDPE.", 2 * H, true],
    ["warning", "maint", "Jadwal perawatan: Bersihkan nozzle & die.", 5 * H, false],
    ["warning", "low_battery", "Baterai di bawah 25% — beralih ke PLN otomatis.", 20 * H, true],
    ["critical", "overheat", "Suhu zona 3 melewati 235 °C — heater dimatikan sementara.", 2 * D, true]
  ].forEach(([level, type, message, ago, ack], i) =>
    docs.set(`${MACHINE}/alerts/a${i}`, { level, type, message, ack, createdAt: ts(now - ago) }));
})();
