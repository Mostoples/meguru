// MEGURU — simulator mesin (digital twin)
// Berperan sebagai firmware: membaca `control` dari Firestore, menjalankan fisika sederhana,
// lalu menulis status/telemetri. Saat ESP32 asli terpasang, simulator cukup dimatikan.
import { updateDoc, addDoc, getDocs, serverTimestamp, Timestamp } from "./firebase.js";
import { state, subscribe, emit, pushHistory, machineRef, sub, canOperate } from "./store.js";
import { STAGES, TEMP_LIMIT, IMPACT, OUTPUTS, PLASTICS } from "./config.js";

const HOST_ID = Math.random().toString(36).slice(2, 10);
const TICK_MS = 1000;
const WRITE_EVERY = 2;       // detik
const TELEMETRY_EVERY = 15;  // detik

// Durasi tahap (detik, dipercepat untuk demo)
const STAGE_SEC = { hopper: 4, cleaning: 15, shredding: 20, heating: null, extruding: 30, molding: 15, weighing: 6 };

const PANEL_WP = 600;          // 2 × 300 Wp
const BATTERY_WH = 2400;       // 24 V 100 Ah
const BATTERY_RESERVE = 20;    // % minimum sebelum beralih ke PLN
const HOPPER_CAPACITY_KG = 5;

let timer = null;
let m = null;
let tickCount = 0;
let cloud = 0.9;
let lastAlertAt = {};
let unsub = null;
let maintenance = [];
let faultOverheat = 0;

export const sim = {
  get running() { return !!timer; },
  get isHost() { return m?.simHost?.id === HOST_ID; },
  enabled() {
    try { return (localStorage.getItem("mg-sim") ?? "1") === "1"; } catch { return true; }
  },
  setEnabled(on) {
    try { localStorage.setItem("mg-sim", on ? "1" : "0"); } catch {}
    on ? start() : stop();
    emit("sim");
  },
  syncWithRole() {
    if (canOperate() && this.enabled()) start(); else stop();
  }
};

function start() {
  if (timer || !canOperate()) return;
  unsub = subscribe((s, reason) => { if (reason === "machine") adoptRemote(s.machine); });
  adoptRemote(state.machine);
  timer = setInterval(tick, TICK_MS);
  loadMaintenance();
}

function stop() {
  clearInterval(timer);
  timer = null;
  unsub?.();
  unsub = null;
  m = null;
}

// Ambil pengaturan & perintah dari dokumen remote, pertahankan fisika lokal
function adoptRemote(remote) {
  if (!remote) return;
  if (!m) {
    m = structuredClone(remote);
    m.controlAppliedAt ??= remote.control?.at || 0;
    return;
  }
  for (const k of ["control", "mode", "plasticType", "targetTemp", "extrudeRpm", "recipeId", "timerMin", "name", "location", "simHost"]) {
    if (k in remote) m[k] = remote[k];
  }
}

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const rnd = (a, b) => a + Math.random() * (b - a);
const round = (v, d = 1) => Math.round(v * 10 ** d) / 10 ** d;

function hostAllowed() {
  const h = m.simHost;
  return !h || h.id === HOST_ID || Date.now() - (h.at || 0) > 10000;
}

async function tick() {
  if (!m) return;
  if (!hostAllowed()) return; // perangkat lain sedang menjadi host simulator
  tickCount++;

  applyControl();
  physics();

  // Update UI lokal setiap detik
  state.machine = { ...state.machine, ...livePatch(), updatedAt: Timestamp.now() };
  pushHistory(state.machine);
  emit("machine");

  if (tickCount % WRITE_EVERY === 0) {
    updateDoc(machineRef(), { ...livePatch(), simHost: { id: HOST_ID, at: Date.now() }, updatedAt: serverTimestamp() })
      .catch(e => console.warn("sim write:", e.code || e));
  }
  if (tickCount % TELEMETRY_EVERY === 0) {
    addDoc(sub("telemetry"), {
      ts: serverTimestamp(),
      t1: round(m.temps.z1), t2: round(m.temps.z2), t3: round(m.temps.z3),
      solarW: Math.round(m.solar.power), gridW: Math.round(m.gridPower), loadW: Math.round(m.loadPower),
      battery: round(m.solar.battery), rpm: Math.round(m.shredderRpm), status: m.status, stage: m.stage
    }).catch(() => {});
  }
  if (tickCount % 60 === 0) checkMaintenance();
}

function livePatch() {
  return {
    status: m.status, stage: m.stage, stageProgress: round(m.stageProgress, 2),
    temps: { z1: round(m.temps.z1), z2: round(m.temps.z2), z3: round(m.temps.z3) },
    shredderRpm: Math.round(m.shredderRpm), motorLoad: Math.round(m.motorLoad),
    extruderRpmActual: Math.round(m.extruderRpmActual || 0),
    hopperLevel: round(m.hopperLevel), waterLevel: round(m.waterLevel), weight: round(m.weight, 3),
    solar: { power: Math.round(m.solar.power), voltage: round(m.solar.voltage), current: round(m.solar.current, 2), battery: round(m.solar.battery, 2) },
    gridPower: Math.round(m.gridPower), loadPower: Math.round(m.loadPower),
    energyToday: { solarWh: round(m.energyToday.solarWh), gridWh: round(m.energyToday.gridWh), day: m.energyToday.day },
    runHours: round(m.runHours, 4),
    batch: m.batch || null,
    totals: m.totals,
    fault: m.fault || null,
    controlAppliedAt: m.controlAppliedAt || 0,
    simulated: true
  };
}

// ── Perintah ───────────────────────────────────────────────────
function applyControl() {
  const c = m.control;
  if (!c || !c.at || c.at <= (m.controlAppliedAt || 0)) return;
  m.controlAppliedAt = c.at;

  switch (c.cmd) {
    case "start": {
      if (!["idle"].includes(m.status)) return;
      const inputKg = clamp(Number(c.inputKg) || 1, 0.1, HOPPER_CAPACITY_KG);
      if (m.hopperLevel < (inputKg / HOPPER_CAPACITY_KG) * 100 * 0.5) {
        raise("hopper_empty", "warning", "Hopper hampir kosong — isi plastik sebelum memulai.");
        return;
      }
      if (c.mode) m.mode = c.mode;
      if (c.plasticType) m.plasticType = c.plasticType;
      if (c.targetTemp) m.targetTemp = Number(c.targetTemp);
      if (c.extrudeRpm) m.extrudeRpm = Number(c.extrudeRpm);
      m.recipeId = c.recipeId || null;
      m.timerMin = Number(c.timerMin) || 0;
      m.status = "running";
      m.stage = 0;
      m.stageProgress = 0;
      m.stageElapsed = 0;
      m.weight = 0;
      m.fault = null;
      m.batch = {
        startedAt: Date.now(), inputKg, mode: m.mode, plasticType: m.plasticType,
        recipeId: m.recipeId, targetTemp: m.targetTemp, solarWh: 0, gridWh: 0, operator: c.byName || ""
      };
      break;
    }
    case "pause": if (m.status === "running") m.status = "paused"; break;
    case "resume": if (m.status === "paused") m.status = "running"; break;
    case "stop":
      if (m.batch) finishBatch("aborted");
      m.status = "idle"; m.stage = 0; m.stageProgress = 0;
      break;
    case "estop":
      if (m.batch) finishBatch("aborted");
      m.status = "emergency"; m.fault = "estop";
      raise("estop", "critical", `Stop darurat diaktifkan oleh ${c.byName || "operator"}.`, true);
      break;
    case "reset":
      if (["error", "emergency"].includes(m.status)) { m.status = "idle"; m.fault = null; m.stage = 0; m.stageProgress = 0; }
      break;
    case "refill":
      m.hopperLevel = 100; m.waterLevel = 100;
      break;
    case "setTemp":
      m.targetTemp = clamp(Number(c.targetTemp) || m.targetTemp, 160, 230);
      break;
  }
}

// ── Fisika ─────────────────────────────────────────────────────
function physics() {
  const dt = TICK_MS / 1000;
  const running = m.status === "running";
  const stageKey = STAGES[m.stage]?.key;
  const heatersOn = (running || m.status === "paused") && ["heating", "extruding", "molding"].includes(stageKey);

  // Progres tahap
  if (running) {
    m.stageElapsed = (m.stageElapsed || 0) + dt;
    const dur = STAGE_SEC[stageKey];
    if (stageKey === "heating") {
      const minT = Math.min(m.temps.z1 + 15, m.temps.z2 + 5, m.temps.z3);
      m.stageProgress = clamp((minT - IMPACT.ambient) / (m.targetTemp - IMPACT.ambient), 0, 1);
      if (minT >= m.targetTemp - 4) nextStage();
    } else {
      m.stageProgress = clamp(m.stageElapsed / dur, 0, 1);
      if (m.stageElapsed >= dur) nextStage();
    }
    m.runHours = (m.runHours || 0) + dt / 3600;
    if (m.timerMin > 0 && m.batch && Date.now() - m.batch.startedAt > m.timerMin * 60e3) {
      raise("timer", "info", `Timer ${m.timerMin} menit tercapai — proses dihentikan.`, true);
      finishBatch("aborted");
      m.status = "idle"; m.stage = 0; m.stageProgress = 0;
    }
  }

  const cur = STAGES[m.stage]?.key;
  const active = m.status === "running";

  // Hopper & air
  if (active && cur === "hopper" && m.batch) {
    m.hopperLevel = clamp(m.hopperLevel - (m.batch.inputKg / HOPPER_CAPACITY_KG) * 100 / STAGE_SEC.hopper * dt, 0, 100);
  }
  if (active && cur === "cleaning") m.waterLevel = clamp(m.waterLevel - 0.25 * dt, 0, 100);

  // Shredder
  const shredTarget = active && cur === "shredding" ? rnd(55, 75) : 0;
  m.shredderRpm += (shredTarget - m.shredderRpm) * 0.35;
  m.motorLoad = active && cur === "shredding" ? clamp(60 + rnd(-12, 25), 0, 100) : Math.max(0, m.motorLoad * 0.5);
  if (active && cur === "shredding" && Math.random() < 0.0008) {
    m.status = "error"; m.fault = "jam";
    raise("jam", "critical", "Shredder macet (overload motor). Bersihkan pisau lalu tekan Reset.", true);
  }

  // Heater 3 zona
  const targets = { z1: m.targetTemp - 15, z2: m.targetTemp - 5, z3: m.targetTemp };
  let heaterW = 0;
  for (const z of ["z1", "z2", "z3"]) {
    const t = m.temps[z];
    if (heatersOn && m.status !== "emergency") {
      const err = targets[z] - t;
      const duty = clamp(err / 25, 0, 1);
      heaterW += duty * 300;
      m.temps[z] = t + clamp(err * 0.12, -1.5, 4) + rnd(-0.4, 0.4);
    } else {
      m.temps[z] = t - (t - IMPACT.ambient) * 0.015 + rnd(-0.1, 0.1);
    }
  }
  if (active && cur === "extruding" && Math.random() < 0.0006) faultOverheat = 12;
  if (faultOverheat > 0) { m.temps.z3 += 3.5; faultOverheat--; }
  const hottest = Math.max(m.temps.z1, m.temps.z2, m.temps.z3);
  if (hottest > TEMP_LIMIT) {
    raise("overheat", "critical", `Suhu ${hottest.toFixed(0)} °C melewati batas aman ${TEMP_LIMIT} °C — heater dipotong otomatis.`);
    m.temps.z3 -= 5;
  }

  // Ekstruder & timbangan
  m.extruderRpmActual = active && ["extruding", "molding"].includes(cur) ? (m.extrudeRpm || 28) + rnd(-1.5, 1.5) : 0;
  if (active && cur === "weighing" && m.batch) {
    m.batch.outputKgTarget ??= m.batch.inputKg * yieldFor(m.batch.plasticType, m.batch.mode);
    m.weight = m.batch.outputKgTarget * clamp(m.stageProgress * 1.15, 0, 1) + rnd(-0.002, 0.002);
  }

  // Energi
  const now = new Date();
  const h = now.getHours() + now.getMinutes() / 60;
  cloud = clamp(cloud + rnd(-0.03, 0.03), 0.55, 1);
  const sunFactor = Math.max(0, Math.sin(Math.PI * (h - 6) / 12));
  const solarAvail = PANEL_WP * sunFactor * cloud;

  let load = m.status === "emergency" ? 5 : 18; // kontroler + LCD
  if (active && cur === "cleaning") load += 120;
  if (active && cur === "shredding") load += 750 * m.motorLoad / 100;
  load += heaterW;
  if (m.extruderRpmActual) load += 370 * (m.extruderRpmActual / 40) * 0.7;
  if (active && cur === "molding") load += 70;

  let batteryWh = m.solar.battery / 100 * BATTERY_WH;
  let solarUsed = Math.min(solarAvail, load);
  let deficit = load - solarUsed;
  let grid = 0;
  const surplus = solarAvail - solarUsed;
  if (surplus > 0 && batteryWh < BATTERY_WH) {
    const charge = Math.min(surplus * 0.95, (BATTERY_WH - batteryWh) * 3600 / dt);
    batteryWh += charge * dt / 3600;
    solarUsed += charge / 0.95;
  }
  if (deficit > 0) {
    const fromBatt = batteryWh / BATTERY_WH * 100 > BATTERY_RESERVE ? Math.min(deficit, 1000) : 0;
    batteryWh -= fromBatt * dt / 3600;
    grid = deficit - fromBatt;
  }
  m.solar.battery = clamp(batteryWh / BATTERY_WH * 100, 0, 100);
  m.solar.power = solarUsed;
  m.solar.voltage = sunFactor > 0 ? 66 + rnd(-1.5, 1.5) : 0;
  m.solar.current = m.solar.voltage ? solarUsed / m.solar.voltage : 0;
  m.gridPower = grid;
  m.loadPower = load;

  const day = now.toISOString().slice(0, 10);
  if (m.energyToday?.day !== day) m.energyToday = { solarWh: 0, gridWh: 0, day };
  const sWh = solarUsed * dt / 3600, gWh = grid * dt / 3600;
  m.energyToday.solarWh += sWh;
  m.energyToday.gridWh += gWh;
  m.totals ??= { inputKg: 0, outputKg: 0, batches: 0, solarWh: 0, gridWh: 0 };
  m.totals.solarWh = round((m.totals.solarWh || 0) + sWh, 2);
  m.totals.gridWh = round((m.totals.gridWh || 0) + gWh, 2);
  if (m.batch) { m.batch.solarWh += sWh; m.batch.gridWh += gWh; }

  // Alarm kondisi
  if (m.solar.battery < 25) raise("battery_low", "warning", `Baterai surya ${m.solar.battery.toFixed(0)}% — beban beralih ke PLN.`);
  if (active && m.hopperLevel < 10) raise("hopper_low", "warning", "Level hopper di bawah 10%.");
  if (m.waterLevel < 15) raise("water_low", "warning", "Tangki air pre-cleaning hampir habis.");
}

function yieldFor(plastic, mode) {
  const base = { HDPE: 0.92, PP: 0.9, LDPE: 0.87, PS: 0.85 }[plastic] ?? 0.88;
  const modeAdj = { filament: -0.03, sheet: 0, pvc: 0.01 }[mode] ?? 0;
  return clamp(base + modeAdj + rnd(-0.03, 0.02), 0.6, 0.97);
}

function nextStage() {
  m.stageElapsed = 0;
  m.stageProgress = 0;
  if (m.stage < STAGES.length - 1) {
    m.stage++;
  } else {
    finishBatch("completed");
    m.status = "idle";
    m.stage = 0;
  }
}

function finishBatch(status) {
  const b = m.batch;
  if (!b) return;
  const outputKg = status === "completed" ? round(b.outputKgTarget ?? b.inputKg * yieldFor(b.plasticType, b.mode), 3) : 0;
  const endedAt = Date.now();
  m.totals.batches = (m.totals.batches || 0) + (status === "completed" ? 1 : 0);
  if (status === "completed") {
    m.totals.inputKg = round((m.totals.inputKg || 0) + b.inputKg, 3);
    m.totals.outputKg = round((m.totals.outputKg || 0) + outputKg, 3);
  }
  addDoc(sub("batches"), {
    status, mode: b.mode, plasticType: b.plasticType, recipeId: b.recipeId || null,
    targetTemp: b.targetTemp, inputKg: b.inputKg, outputKg,
    yieldPct: status === "completed" ? round(outputKg / b.inputKg * 100) : 0,
    startedAt: Timestamp.fromMillis(b.startedAt), endedAt: Timestamp.fromMillis(endedAt),
    durationSec: Math.round((endedAt - b.startedAt) / 1000),
    solarWh: round(b.solarWh, 2), gridWh: round(b.gridWh, 2),
    operator: b.operator, simulated: true, createdAt: serverTimestamp()
  }).catch(e => console.warn("batch write:", e));
  if (status === "completed") {
    const out = OUTPUTS[b.mode]?.short || b.mode;
    raise("batch_done_" + endedAt, "info", `Batch selesai: ${outputKg.toFixed(2)} kg ${out} ${PLASTICS[b.plasticType]?.label || ""}.`, true);
  }
  m.batch = null;
}

function raise(type, level, message, force = false) {
  const now = Date.now();
  if (!force && now - (lastAlertAt[type] || 0) < 120000) return;
  lastAlertAt[type] = now;
  addDoc(sub("alerts"), { type: type.replace(/_\d+$/, ""), level, message, ack: false, createdAt: serverTimestamp() })
    .catch(() => {});
}

async function loadMaintenance() {
  try {
    const snap = await getDocs(sub("maintenance"));
    maintenance = snap.docs.map(d => ({ id: d.id, ...d.data() }));
  } catch {}
}

function checkMaintenance() {
  loadMaintenance().then(() => {
    maintenance.forEach(t => {
      if ((m.runHours || 0) - (t.lastDoneHours || 0) >= t.intervalHours) {
        raise("maint_" + t.id, "warning", `Jadwal perawatan: ${t.task}.`);
      }
    });
  });
}
