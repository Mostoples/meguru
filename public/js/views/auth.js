// Halaman login / daftar / lupa password
import {
  auth, googleProvider, signInWithEmailAndPassword, createUserWithEmailAndPassword,
  signInWithPopup, sendPasswordResetEmail, updateProfile
} from "../firebase.js";
import { $, icon, toast } from "../ui.js";
import { IS_DEMO } from "../firebase.js";
import { bgLayers, brand, ico3d, wire } from "./_site.js";

const ERR = {
  "auth/invalid-credential": "Email atau password salah.",
  "auth/wrong-password": "Email atau password salah.",
  "auth/user-not-found": "Akun tidak ditemukan.",
  "auth/email-already-in-use": "Email sudah terdaftar. Silakan masuk.",
  "auth/weak-password": "Password minimal 6 karakter.",
  "auth/invalid-email": "Format email tidak valid.",
  "auth/popup-closed-by-user": "Login Google dibatalkan.",
  "auth/too-many-requests": "Terlalu banyak percobaan. Coba lagi nanti.",
  "auth/network-request-failed": "Tidak ada koneksi internet.",
  "auth/operation-not-allowed": "Metode login ini belum diaktifkan di Firebase Console.",
  "auth/unauthorized-domain": "Domain ini belum diizinkan di Firebase Auth (Authorized domains)."
};
const msg = e => ERR[e.code] || e.message;

export default function authView(el) {
  let mode = "login";

  el.innerHTML = `
  <div class="site">
    ${bgLayers()}
    <header class="s-bar"><a href="#/" aria-label="MEGURU — beranda">${brand()}</a><a class="btn btn-sm" href="#/">← Beranda</a></header>
    <main class="s-main s-auth">
      <div class="s-auth-hero" aria-hidden="true"><div class="halo"></div>${ico3d("shield", "lg", "", true)}</div>
      <span class="s-label">Ruang kendali MEGURU</span>
      <h1 class="s-title" id="auth-title" style="font-size:27px">Selamat datang <em>kembali.</em></h1>
      <p class="s-lead" id="auth-sub" style="margin-bottom:16px">Masuk untuk membuka dashboard mesin.</p>
      ${IS_DEMO ? `<div class="banner demo">${icon("info", 18)} Mode demo — isi email & password apa saja; tidak ada akun yang dibuat.</div>` : ""}
      <div class="card s-auth-card">
        <div class="seg" role="tablist" style="margin-bottom:16px">
          <button class="active" data-mode="login" type="button" role="tab">Masuk</button>
          <button data-mode="register" type="button" role="tab">Daftar</button>
        </div>
        <form id="auth-form" novalidate>
          <div class="field reg-only hidden"><label for="f-name">Nama lengkap</label><input class="input" id="f-name" name="name" autocomplete="name"></div>
          <div class="field reg-only hidden"><label for="f-inst">Instansi / tim (opsional)</label><input class="input" id="f-inst" name="institution" autocomplete="organization"></div>
          <div class="field"><label for="f-email">Email</label><input class="input" id="f-email" name="email" type="email" inputmode="email" autocomplete="email" required></div>
          <div class="field"><label for="f-pass">Password</label><input class="input" id="f-pass" name="password" type="password" minlength="6" autocomplete="current-password" required></div>
          <div class="form-error" id="auth-err" role="alert"></div>
          <button class="btn btn-brand btn-block" id="auth-submit" type="submit" style="min-height:56px;border-radius:20px;font-size:16px">Masuk</button>
        </form>
        <button class="s-link" id="btn-forgot" type="button">Lupa password?</button>
        <div class="divider">atau</div>
        <button class="btn btn-block" id="btn-google" type="button" style="min-height:52px">${icon("google", 18)} Lanjutkan dengan Google</button>
      </div>
      <div class="s-pills" style="justify-content:center;margin-top:18px">
        <span class="s-pill"><img src="assets/app2/icons/gauge.webp" alt="">Real-time</span>
        <span class="s-pill"><img src="assets/app2/icons/shield.webp" alt="">Aturan peran</span>
        <span class="s-pill"><img src="assets/app2/icons/co2.webp" alt="">Offline-ready</span>
      </div>
    </main>
  </div>`;

  const form = $("#auth-form", el), err = $("#auth-err", el), submit = $("#auth-submit", el);

  el.querySelectorAll("[data-mode]").forEach(b => b.onclick = () => {
    mode = b.dataset.mode;
    el.querySelectorAll("[data-mode]").forEach(x => x.classList.toggle("active", x === b));
    $("#auth-title", el).innerHTML = mode === "register" ? "Buat akun <em>baru.</em>" : "Selamat datang <em>kembali.</em>";
    $("#auth-sub", el).textContent = mode === "register" ? "Akun baru otomatis berperan operator." : "Masuk untuk membuka dashboard mesin.";
    el.querySelectorAll(".reg-only").forEach(x => x.classList.toggle("hidden", mode !== "register"));
    $("#f-name", el).required = mode === "register";
    $("#f-pass", el).autocomplete = mode === "register" ? "new-password" : "current-password";
    submit.textContent = mode === "register" ? "Buat Akun" : "Masuk";
    err.textContent = "";
  });

  const busy = on => { submit.disabled = on; $("#btn-google", el).disabled = on; };

  form.onsubmit = async e => {
    e.preventDefault();
    err.textContent = "";
    if (!form.reportValidity()) return;
    const f = Object.fromEntries(new FormData(form));
    busy(true);
    try {
      if (mode === "register") {
        sessionStorage.setItem("mg-signup", JSON.stringify({ name: f.name, institution: f.institution }));
        const cred = await createUserWithEmailAndPassword(auth, f.email.trim(), f.password);
        await updateProfile(cred.user, { displayName: f.name });
        toast("Akun berhasil dibuat. Selamat datang!", "ok");
      } else {
        await signInWithEmailAndPassword(auth, f.email.trim(), f.password);
      }
    } catch (e) {
      err.textContent = msg(e);
      busy(false);
    }
  };

  $("#btn-google", el).onclick = async () => {
    err.textContent = "";
    busy(true);
    try { await signInWithPopup(auth, googleProvider); }
    catch (e) { err.textContent = msg(e); busy(false); }
  };

  $("#btn-forgot", el).onclick = async () => {
    const email = $("#f-email", el).value.trim();
    if (!email) { err.textContent = "Isi email terlebih dahulu untuk reset password."; return; }
    try {
      await sendPasswordResetEmail(auth, email);
      toast("Link reset password telah dikirim ke email Anda.", "ok");
    } catch (e) { err.textContent = msg(e); }
  };

  return wire(el);
}
