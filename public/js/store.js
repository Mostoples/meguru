// MEGURU — state global aplikasi + akses Firestore
import {
  auth, db, doc, getDoc, setDoc, updateDoc, addDoc, collection, query, orderBy, limit,
  onSnapshot, getDocs, serverTimestamp
} from "./firebase.js";
import { MACHINE_ID, defaultMachine, DEFAULT_RECIPES, DEFAULT_MAINTENANCE } from "./config.js";
import { toDate } from "./ui.js";

const listeners = new Set();

export const state = {
  user: null,        // Firebase user
  profile: null,     // users/{uid}
  authReady: false,
  machine: null,     // machines/{MACHINE_ID}
  machineLoaded: false,
  history: [],       // buffer telemetri live (±10 menit)
  alerts: [],        // 50 alert terbaru
  online: navigator.onLine
};

export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function emit(reason) {
  listeners.forEach(fn => { try { fn(state, reason); } catch (e) { console.error(e); } });
}

export const role = () => state.profile?.role || "viewer";
export const canOperate = () => ["admin", "operator"].includes(role());
export const isAdmin = () => role() === "admin";

export const machineRef = () => doc(db, "machines", MACHINE_ID);
export const sub = name => collection(db, "machines", MACHINE_ID, name);

// Mesin dianggap offline jika tidak ada pembaruan > 30 detik
export function isMachineOnline(m = state.machine) {
  const d = toDate(m?.updatedAt);
  return !!d && Date.now() - d.getTime() < 30000;
}

// ── Profil ─────────────────────────────────────────────────────
export async function ensureProfile(user, extra = {}) {
  const ref = doc(db, "users", user.uid);
  const snap = await getDoc(ref);
  if (snap.exists()) return { id: user.uid, ...snap.data() };
  const profile = {
    name: extra.name || user.displayName || user.email?.split("@")[0] || "Pengguna",
    email: user.email || "",
    photoURL: user.photoURL || "",
    role: "operator",
    institution: extra.institution || "",
    createdAt: serverTimestamp()
  };
  await setDoc(ref, profile);
  return { id: user.uid, ...profile };
}

// ── Langganan data realtime ──────────────────────────────────
let unsubs = [];

export function startDataListeners() {
  stopDataListeners();
  unsubs.push(onSnapshot(machineRef(), async snap => {
    if (!snap.exists()) {
      state.machine = null;
      state.machineLoaded = true;
      emit("machine");
      if (canOperate() && !snap.metadata.fromCache) await seedMachine();
      return;
    }
    const m = snap.data();
    state.machine = m;
    state.machineLoaded = true;
    pushHistory(m);
    emit("machine");
  }, err => console.warn("machine listener:", err.code || err)));

  unsubs.push(onSnapshot(query(sub("alerts"), orderBy("createdAt", "desc"), limit(50)), snap => {
    state.alerts = snap.docs.map(d => ({ id: d.id, ...d.data() }));
    emit("alerts");
  }, err => console.warn("alerts listener:", err.code || err)));
}

export function stopDataListeners() {
  unsubs.forEach(u => u());
  unsubs = [];
}

// Simulator memanggil ini agar grafik lokal mulus (tiap detik)
export function pushHistory(m) {
  const t = Date.now();
  const last = state.history.at(-1);
  if (last && t - last.t < 900) return;
  state.history.push({
    t,
    z1: m.temps?.z1 ?? 0, z2: m.temps?.z2 ?? 0, z3: m.temps?.z3 ?? 0,
    solar: m.solar?.power ?? 0, grid: m.gridPower ?? 0, load: m.loadPower ?? 0,
    battery: m.solar?.battery ?? 0, rpm: m.shredderRpm ?? 0
  });
  const cutoff = t - 10 * 60e3;
  while (state.history.length && state.history[0].t < cutoff) state.history.shift();
}

// ── Seed data awal ─────────────────────────────────────────────
async function seedMachine() {
  try {
    await setDoc(machineRef(), { ...defaultMachine(), updatedAt: serverTimestamp(), createdAt: serverTimestamp() });
    const r = await getDocs(query(collection(db, "recipes"), limit(1)));
    if (r.empty) for (const rec of DEFAULT_RECIPES) await addDoc(collection(db, "recipes"), { ...rec, createdAt: serverTimestamp() });
    const mt = await getDocs(query(sub("maintenance"), limit(1)));
    if (mt.empty) for (const t of DEFAULT_MAINTENANCE) await addDoc(sub("maintenance"), { ...t, lastDoneHours: 0, lastDoneAt: serverTimestamp() });
  } catch (e) {
    console.warn("seed gagal:", e);
  }
}

// ── Perintah kontrol ───────────────────────────────────────────
// Aplikasi menulis `control`; firmware mesin (atau simulator) mengeksekusinya.
export async function sendCommand(cmd, params = {}) {
  const control = {
    cmd, ...params,
    by: state.user?.uid || null,
    byName: state.profile?.name || "",
    at: Date.now()
  };
  await updateDoc(machineRef(), { control });
  await addDoc(sub("events"), { type: "command", cmd, params, by: control.byName, createdAt: serverTimestamp() });
}

export async function updateMachine(patch) {
  await updateDoc(machineRef(), patch);
}

export async function ackAlert(id) {
  await updateDoc(doc(db, "machines", MACHINE_ID, "alerts", id), {
    ack: true, ackBy: state.profile?.name || "", ackAt: serverTimestamp()
  });
}

export { auth, db };
