// MEGURU · penampil mesin 3D interaktif (three.js, di-vendor lokal di /vendor/three).
// Model GLB diekspor dari Blender (cad/blender/export). Tidak ada shadow map:
// "bayangan" diganti kolam pendar & cincin cahaya di lantai, senada dengan render aura.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const AQUA = new THREE.Color("#2F7BFF");   // biru brand (tema AQUENT)
const TEAL = new THREE.Color("#8CC6FF");
const INDIGO = new THREE.Color("#BFD8FF");

function glowTexture(inner = "rgba(255,255,255,1)", size = 256) {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  const g = c.getContext("2d");
  const grd = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grd.addColorStop(0, inner);
  grd.addColorStop(.35, "rgba(255,255,255,.45)");
  grd.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = grd;
  g.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function ringsTexture(size = 1024) {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  const g = c.getContext("2d");
  const r0 = size / 2;
  for (let r = 40; r < r0; r += 38) {
    const a = Math.max(0, 1 - r / r0) ** 1.6 * .5;
    g.strokeStyle = `rgba(47,123,255,${a * .5})`;
    g.lineWidth = 1.4;
    g.beginPath(); g.arc(r0, r0, r, 0, Math.PI * 2); g.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// tema terang: campuran normal (bayangan & cincin biru), bukan additive seperti panggung gelap lama
const additive = (opts) => new THREE.MeshBasicMaterial({
  transparent: true, depthWrite: false, blending: THREE.NormalBlending, toneMapped: false, ...opts
});

/** Nyalakan aksen mesin sesuai nama material Blender (layar, garis aqua, heater, filamen). */
function glowAccents(root) {
  root.traverse(o => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    mats.forEach(m => {
      const n = (m.name || "").toLowerCase();
      if (n.includes("layar")) { m.emissive = new THREE.Color("#5AA8FF"); m.emissiveIntensity = 1.2; }
      else if (n.startsWith("aqua")) { m.emissive = m.color.clone(); m.emissiveIntensity = .55; }
      else if (n.includes("heater")) { m.emissive = new THREE.Color("#ff6a2a"); m.emissiveIntensity = 1.2; }
      else if (n.includes("filamen")) { m.emissive = AQUA.clone(); m.emissiveIntensity = 1.0; }
      else if (n.includes("sel surya")) { m.roughness = .12; m.metalness = .3; }
      if (m.envMapIntensity !== undefined) m.envMapIntensity = 1.0;
    });
  });
}

function disposeTree(root) {
  root.traverse(o => {
    o.geometry?.dispose?.();
    const mats = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
    mats.forEach(m => { Object.values(m).forEach(v => v?.isTexture && v.dispose()); m.dispose?.(); });
  });
}

/**
 * Buat penampil di dalam `host` (elemen berukuran). Melempar galat bila WebGL tidak tersedia.
 * @returns {{ load(url):Promise, reset():void, setAutoRotate(on):void, dispose():void }}
 */
export function createViewer(host, { onProgress = () => {}, onReady = () => {} } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping ?? THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setClearColor(0x000000, 0);
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), .04).texture;
  scene.environmentIntensity = .9;

  const camera = new THREE.PerspectiveCamera(30, 1, .05, 200);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = .06;
  controls.enablePan = false;
  controls.autoRotate = true;
  controls.autoRotateSpeed = .9;
  controls.minPolarAngle = .45;
  controls.maxPolarAngle = 1.5;
  controls.rotateSpeed = .7;

  // cahaya: kunci lembut + tepi aqua/indigo (sama seperti panggung Blender)
  scene.add(new THREE.HemisphereLight(0xffffff, 0xc6d2e3, .9));
  const key = new THREE.DirectionalLight(0xf2fbff, 2.2);
  key.position.set(-3, 5, 4);
  scene.add(key);
  const rimA = new THREE.PointLight(0x8cc6ff, 18, 0, 1.6);
  rimA.position.set(-3, 2.2, -3);
  scene.add(rimA);
  const rimI = new THREE.PointLight(0xdde9ff, 14, 0, 1.6);
  rimI.position.set(3.2, 1.6, -2.6);
  scene.add(rimI);

  // lantai aura: garis cincin, kolam pendar, dua cincin cahaya
  const floor = new THREE.Group();
  scene.add(floor);
  const rings = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), additive({ map: ringsTexture(), color: 0xffffff, opacity: .55 }));
  const pool = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), additive({ map: glowTexture(), color: new THREE.Color("#3A5A9A"), opacity: .38 }));
  const ringA = new THREE.Mesh(new THREE.RingGeometry(.985, 1, 160), additive({ color: AQUA }));
  const ringAHalo = new THREE.Mesh(new THREE.RingGeometry(.94, 1.06, 160), additive({ color: AQUA, opacity: .22 }));
  const ringI = new THREE.Mesh(new THREE.RingGeometry(1.17, 1.178, 160), additive({ color: TEAL }));
  [rings, pool, ringA, ringAHalo, ringI].forEach((m, i) => {
    m.rotation.x = -Math.PI / 2;
    m.position.y = .002 + i * .0008;
    m.renderOrder = -1;
    floor.add(m);
  });

  const draco = new DRACOLoader().setDecoderPath("vendor/three/draco/");
  const loader = new GLTFLoader().setDRACOLoader(draco);
  const cache = new Map();
  let model = null, radius = 1, target = new THREE.Vector3(), home = null;
  let raf = 0, visible = true, running = true, idleTimer = 0, rise = 1;

  function fit() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(fit);
  ro.observe(host);
  fit();

  function frameModel(obj) {
    const box = new THREE.Box3().setFromObject(obj);
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    obj.position.x -= center.x;
    obj.position.z -= center.z;
    obj.position.y -= box.min.y;
    radius = Math.max(size.x, size.z) * .62;
    floor.scale.setScalar(1);
    rings.scale.setScalar(radius * 5.2);
    pool.scale.setScalar(radius * 2.6);
    [ringA, ringAHalo].forEach(r => r.scale.setScalar(radius * 1.02));
    ringI.scale.setScalar(radius * 1.02);
    target.set(0, size.y * .44, 0);
    const fov = THREE.MathUtils.degToRad(camera.fov);
    const aspectFix = Math.max(1, .78 / Math.max(camera.aspect, .4));
    const dist = (Math.max(size.y, size.x * .8) * .62 / Math.tan(fov / 2)) * aspectFix + radius;
    const az = THREE.MathUtils.degToRad(34), el = THREE.MathUtils.degToRad(12);
    home = new THREE.Vector3(Math.sin(az) * Math.cos(el) * dist, target.y + Math.sin(el) * dist, Math.cos(az) * Math.cos(el) * dist);
    camera.position.copy(home);
    controls.target.copy(target);
    controls.minDistance = dist * .45;
    controls.maxDistance = dist * 1.6;
    rimA.position.set(-radius * 2.4, size.y * .9, -radius * 2.2);
    rimI.position.set(radius * 2.6, size.y * .7, -radius * 2.0);
    controls.update();
  }

  async function load(url) {
    onProgress(0);
    let gltf = cache.get(url);
    if (!gltf) {
      gltf = await new Promise((res, rej) => loader.load(url, res,
        e => e.total && onProgress(e.loaded / e.total), rej));
      gltf.scene.getObjectByName("lantai")?.removeFromParent();   // pengaman: lantai studio lama
      glowAccents(gltf.scene);
      cache.set(url, gltf);
    }
    if (model) scene.remove(model);
    model = gltf.scene;
    model.position.set(0, 0, 0);
    scene.add(model);
    frameModel(model);
    rise = 0;
    onProgress(1);
    onReady();
    kick();
  }

  // interaksi pengguna menjeda putar otomatis; lanjut setelah 5 detik diam
  controls.addEventListener("start", () => { controls.autoRotate = false; clearTimeout(idleTimer); });
  controls.addEventListener("end", () => { idleTimer = setTimeout(() => { controls.autoRotate = running; }, 5000); });

  const clock = new THREE.Clock();
  function tick() {
    raf = 0;
    if (!visible || document.hidden) return;
    const t = clock.getElapsedTime();
    if (model && rise < 1) {
      rise = Math.min(1, rise + .035);
      const e = 1 - Math.pow(1 - rise, 3);
      model.position.y = (1 - e) * -.18;
    }
    ringA.material.opacity = .82 + Math.sin(t * 1.6) * .18;
    ringAHalo.material.opacity = .16 + Math.sin(t * 1.6) * .08;
    pool.material.opacity = .34 + Math.sin(t * .9) * .04;
    controls.update();
    renderer.render(scene, camera);
    raf = requestAnimationFrame(tick);
  }
  function kick() { if (!raf) raf = requestAnimationFrame(tick); }

  const io = new IntersectionObserver(([en]) => { visible = en.isIntersecting; if (visible) kick(); }, { threshold: .02 });
  io.observe(host);
  const onVis = () => { if (!document.hidden) kick(); };
  document.addEventListener("visibilitychange", onVis);

  return {
    load,
    reset() {
      if (!home) return;
      camera.position.copy(home);
      controls.target.copy(target);
      controls.autoRotate = running;
      controls.update();
      kick();
    },
    setAutoRotate(on) { running = on; controls.autoRotate = on; kick(); },
    get autoRotate() { return running; },
    dispose() {
      cancelAnimationFrame(raf);
      clearTimeout(idleTimer);
      io.disconnect(); ro.disconnect();
      document.removeEventListener("visibilitychange", onVis);
      controls.dispose();
      cache.forEach(g => disposeTree(g.scene));
      disposeTree(floor);
      scene.environment?.dispose();
      pmrem.dispose();
      draco.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    }
  };
}
