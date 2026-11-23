// Tombol mengambang "Tanya Megu" — membuka asisten suara MEGURU (/asisten/?mini=1) dalam panel.
// Dipasang di app MEGURU (index.html) dan game AR dengan: <script type="module" src="/asisten/tombol.js"></script>
(() => {
  if (window.parent !== window || location.pathname.startsWith("/asisten")) return;
  const BASE = "/asisten/";
  const css = document.createElement("style");
  css.textContent = `
    #megu-fab { position: fixed; right: 18px; bottom: 18px; z-index: 2147483000; width: 64px; height: 64px; border-radius: 50%;
      border: 0; padding: 6px; cursor: pointer; background: radial-gradient(circle at 30% 30%, #4a8dff, #1f5fe0);
      box-shadow: 0 10px 30px rgba(31,95,224,.45); transition: transform .15s; }
    #megu-fab:hover { transform: scale(1.06); }
    #megu-fab img { width: 100%; height: 100%; object-fit: contain; }
    #megu-fab span { position: absolute; right: 70px; top: 50%; transform: translateY(-50%); white-space: nowrap; background: #0d1f3d;
      color: #fff; font: 600 13px "Segoe UI", system-ui, sans-serif; padding: 6px 10px; border-radius: 10px; opacity: 0; transition: opacity .2s; pointer-events: none; }
    #megu-fab:hover span { opacity: 1; }
    #megu-panel { position: fixed; right: 18px; bottom: 92px; z-index: 2147483000; width: min(420px, calc(100vw - 24px));
      height: min(640px, calc(100vh - 120px)); border: 0; border-radius: 20px; box-shadow: 0 20px 60px rgba(0,0,0,.45); background: #04101f; }
    @media (max-width: 520px) { #megu-panel { right: 12px; left: 12px; width: auto; bottom: 88px; height: calc(100vh - 110px); } }`;
  document.head.appendChild(css);
  const fab = document.createElement("button");
  fab.id = "megu-fab";
  fab.setAttribute("aria-label", "Tanya Megu, asisten suara MEGURU");
  fab.innerHTML = `<img src="${BASE}megu.svg" alt=""><span>Tanya Megu</span>`;
  let panel = null;
  const tutup = () => { panel?.remove(); panel = null; };
  fab.onclick = () => {
    if (panel) return tutup();
    panel = document.createElement("iframe");
    panel.id = "megu-panel";
    panel.src = BASE + "?mini=1";
    panel.allow = "microphone; autoplay";
    panel.title = "Megu, asisten suara MEGURU";
    document.body.appendChild(panel);
  };
  addEventListener("message", (e) => { if (e.origin === location.origin && e.data === "megu-tutup") tutup(); });
  const pasang = () => document.body.appendChild(fab);
  document.body ? pasang() : addEventListener("DOMContentLoaded", pasang);
})();
