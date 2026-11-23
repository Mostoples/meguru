// Panduan pemilahan plastik (publik)
import { state } from "../store.js";
import { RESIN_GUIDE } from "../config.js";
import { esc, icon } from "../ui.js";
import { i3d } from "../art.js";
import { mountPage } from "./_site.js";

const FIT = {
  yes: { label: "Cocok untuk MEGURU", tone: "ok" },
  limited: { label: "Terbatas", tone: "warn" },
  no: { label: "Tidak disarankan", tone: "bad" }
};

const triangle = `<svg viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M26 12l6-8 6 8"/><path d="M32 4v0M38 12l12 20"/><path d="M54 40l-4 10H36"/><path d="M42 44l-6 6 6 6"/><path d="M22 50H14l-4-10"/><path d="M10 32l12-20"/><path d="M6 36l4-4 6 2"/></g></svg>`;

export default function guide(el) {
  const outside = !state.user;
  const inner = `
    <div>
      <div class="banner info">${icon("info", 18)} Pemilahan yang benar menentukan kualitas produk. Rentang heater MEGURU adalah 160–230 °C — pilih plastik yang meleleh di rentang ini.</div>
      <div class="grid g-2">
        ${RESIN_GUIDE.map(r => `
          <div class="card">
            <div class="resin">
              <div class="resin-code">${triangle}<span style="position:relative;top:6px">${r.code}</span></div>
              <div style="min-width:0">
                <div class="row" style="gap:8px"><h3 style="font-size:18px">${esc(r.name)}</h3><span class="chip tone-${FIT[r.fit].tone}"><span class="dot"></span>${FIT[r.fit].label}</span></div>
                <div class="small muted">${esc(r.full)}</div>
              </div>
            </div>
            <div class="card-inset mt small"><b>Contoh:</b> ${esc(r.ex)}</div>
            <p class="small mt" style="color:var(--mg-text-2)">${esc(r.note)}</p>
          </div>`).join("")}
      </div>
      <div class="card mt">
        <div class="card-title" style="margin-bottom:12px">${i3d("shield", { size: 34 })} Langkah persiapan sebelum masuk hopper</div>
        <ol class="prose" style="margin:0;padding-left:20px;color:var(--mg-text-2)">
          <li>Pisahkan berdasarkan kode resin — jangan campur jenis plastik dalam satu batch.</li>
          <li>Lepaskan label kertas, tutup berbahan berbeda, dan komponen logam.</li>
          <li>Bilas sisa makanan/minuman berat; sistem pre-cleaning menangani kotoran ringan & minyak.</li>
          <li>Potong plastik besar agar muat di hopper (maks. ±15 cm).</li>
          <li>Pilah berdasarkan warna bila ingin filamen/lembaran berwarna seragam.</li>
        </ol>
      </div>
    </div>`;
  if (!outside) { el.innerHTML = inner; return; }
  const { body, activate } = mountPage(el, "#/guide", {
    eyebrow: "Panduan", title: 'Panduan <span class="lit">pemilahan plastik</span>.',
    lead: "Kode resin 1–7 dan kesesuaiannya dengan rentang heater MEGURU 160–230 °C."
  });
  body.innerHTML = inner;
  return activate();
}
