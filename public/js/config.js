// MEGURU — konstanta domain (proses, output, plastik, faktor dampak)

export const MACHINE_ID = "meguru-01";

export const TEMP_MIN = 160;
export const TEMP_MAX = 230;
export const TEMP_LIMIT = 235; // di atas ini = alarm overheat

// Urutan tahap proses fisik mesin
export const STAGES = [
  { key: "hopper",    label: "Hopper",         desc: "Input sampah plastik" },
  { key: "cleaning",  label: "Pre-Cleaning",   desc: "Cuci kotoran, minyak, sisa makanan" },
  { key: "shredding", label: "Shredder",       desc: "Cacah ±5 mm seragam" },
  { key: "heating",   label: "Heater",         desc: "Panaskan 160–230 °C" },
  { key: "extruding", label: "Ekstruder",      desc: "Lelehkan hingga homogen" },
  { key: "molding",   label: "Nozzle & Cetak", desc: "Bentuk filamen / lembaran / batang" },
  { key: "weighing",  label: "Timbangan",      desc: "Timbang hasil otomatis" }
];

export const STATUS = {
  idle:      { label: "Siaga",          tone: "muted" },
  running:   { label: "Berjalan",       tone: "ok" },
  paused:    { label: "Dijeda",         tone: "warn" },
  error:     { label: "Gangguan",       tone: "bad" },
  emergency: { label: "Stop Darurat",   tone: "bad" },
  offline:   { label: "Offline",        tone: "muted" }
};

// Mode output multi-produk
export const OUTPUTS = {
  filament: { label: "Filamen 3D (1,75 mm)", short: "Filamen", icon: "spool",  pricePerKg: 150000 },
  sheet:    { label: "Lembaran Plastik",     short: "Lembaran", icon: "sheet", pricePerKg: 40000 },
  pvc:      { label: "PVC / Batang Padat",   short: "PVC/Batang", icon: "rod", pricePerKg: 30000 }
};

// Jenis plastik yang didukung rentang suhu mesin (160–230 °C)
export const PLASTICS = {
  HDPE: { code: 2, label: "HDPE", temp: [180, 220] },
  LDPE: { code: 4, label: "LDPE", temp: [160, 200] },
  PP:   { code: 5, label: "PP",   temp: [200, 230] },
  PS:   { code: 6, label: "PS",   temp: [180, 230] }
};

// Panduan kode resin 1–7
export const RESIN_GUIDE = [
  { code: 1, name: "PET",   full: "Polyethylene Terephthalate", ex: "Botol air mineral, botol minuman", fit: "limited", note: "Leleh ±250 °C, di atas rentang heater MEGURU. Pisahkan & setor ke bank sampah." },
  { code: 2, name: "HDPE",  full: "High-Density Polyethylene",  ex: "Galon, botol sampo, jeriken, tutup botol", fit: "yes", note: "Ideal untuk filamen & lembaran. Suhu 180–220 °C." },
  { code: 3, name: "PVC",   full: "Polyvinyl Chloride",         ex: "Pipa, kabel, kemasan blister", fit: "no", note: "Jangan dilelehkan — melepaskan gas HCl beracun." },
  { code: 4, name: "LDPE",  full: "Low-Density Polyethylene",   ex: "Kantong kresek, plastik wrap", fit: "yes", note: "Cocok untuk lembaran & batang. Suhu 160–200 °C." },
  { code: 5, name: "PP",    full: "Polypropylene",              ex: "Tutup botol, gelas plastik, wadah makanan", fit: "yes", note: "Serbaguna untuk semua output. Suhu 200–230 °C." },
  { code: 6, name: "PS",    full: "Polystyrene",                ex: "Styrofoam, sendok plastik, CD case", fit: "limited", note: "Bisa diproses (180–230 °C) dengan ventilasi baik; hindari styrofoam kotor." },
  { code: 7, name: "OTHER", full: "Lainnya / campuran",         ex: "Multilayer, polikarbonat, bioplastik", fit: "no", note: "Komposisi tidak jelas — tidak disarankan." }
];

// Faktor dampak (estimasi, dapat disesuaikan dengan referensi penelitian)
export const IMPACT = {
  co2PerKgPlastic: 1.5,     // kg CO2e dihindari per kg plastik didaur ulang
  gridEmission: 0.87,       // kg CO2 per kWh listrik jaringan Indonesia
  bottleGram: 20,           // berat rata-rata satu botol/kemasan setara
  ambient: 30               // suhu lingkungan (°C)
};

export const DEFAULT_RECIPES = [
  { name: "Filamen HDPE Standar", plasticType: "HDPE", mode: "filament", targetTemp: 205, shredMin: 3, extrudeRpm: 28, coolingPct: 70 },
  { name: "Filamen PP Presisi",   plasticType: "PP",   mode: "filament", targetTemp: 220, shredMin: 3, extrudeRpm: 24, coolingPct: 80 },
  { name: "Lembaran HDPE Tebal",  plasticType: "HDPE", mode: "sheet",    targetTemp: 195, shredMin: 2, extrudeRpm: 35, coolingPct: 50 },
  { name: "Lembaran LDPE Kresek", plasticType: "LDPE", mode: "sheet",    targetTemp: 175, shredMin: 4, extrudeRpm: 32, coolingPct: 40 },
  { name: "Batang Padat PP",      plasticType: "PP",   mode: "pvc",      targetTemp: 215, shredMin: 2, extrudeRpm: 40, coolingPct: 60 }
];

export const DEFAULT_MAINTENANCE = [
  { task: "Asah / ganti pisau shredder",     component: "Shredder",    intervalHours: 120 },
  { task: "Bersihkan nozzle & die",          component: "Nozzle",      intervalHours: 40 },
  { task: "Ganti filter air pre-cleaning",   component: "Pre-Cleaning", intervalHours: 60 },
  { task: "Kalibrasi timbangan digital",     component: "Timbangan",   intervalHours: 200 },
  { task: "Bersihkan permukaan panel surya", component: "Panel Surya", intervalHours: 168 },
  { task: "Cek termokopel & heater band",    component: "Heater",      intervalHours: 150 }
];

export function defaultMachine() {
  return {
    name: "MEGURU-01",
    location: "Laboratorium",
    status: "idle",
    stage: 0,
    stageProgress: 0,
    mode: "filament",
    plasticType: "HDPE",
    recipeId: null,
    targetTemp: 205,
    timerMin: 0,
    extrudeRpm: 28,
    temps: { z1: IMPACT.ambient, z2: IMPACT.ambient, z3: IMPACT.ambient },
    shredderRpm: 0,
    motorLoad: 0,
    hopperLevel: 80,
    waterLevel: 90,
    weight: 0,
    solar: { power: 0, voltage: 0, current: 0, battery: 75 },
    gridPower: 0,
    loadPower: 0,
    energyToday: { solarWh: 0, gridWh: 0, day: "" },
    runHours: 0,
    batch: null,
    control: null,
    totals: { inputKg: 0, outputKg: 0, batches: 0, solarWh: 0, gridWh: 0 }
  };
}
