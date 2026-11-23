// MEGURU — pintu masuk Firebase. Mode normal: SDK asli (firebase-live.js).
// Mode demo (?demo, atau dibuka dari file://): tiruan lokal di memori (firebase-demo.js) —
// tanpa akun, tanpa jaringan, tidak pernah menulis ke Firestore produksi.
// Aktif: buka  /?demo#/dashboard  · keluar dari demo:  /?demo=0
function detectDemo() {
  try {
    const q = new URLSearchParams(location.search);
    if (q.has("demo")) {
      const v = q.get("demo");
      if (v === "0" || v === "off") sessionStorage.removeItem("mg-demo");
      else sessionStorage.setItem("mg-demo", v === "guest" ? "guest" : "1");
    }
    return location.protocol === "file:" || !!sessionStorage.getItem("mg-demo");
  } catch {
    return location.protocol === "file:";
  }
}

export const IS_DEMO = detectDemo();
const impl = IS_DEMO ? await import("./firebase-demo.js") : await import("./firebase-live.js");

export const {
  app, auth, db, googleProvider,
  onAuthStateChanged, signInWithEmailAndPassword, createUserWithEmailAndPassword,
  signInWithPopup, sendPasswordResetEmail, signOut, updateProfile,
  doc, getDoc, setDoc, updateDoc, addDoc, deleteDoc, collection, query, orderBy, limit, where,
  onSnapshot, getDocs, serverTimestamp, Timestamp, increment
} = impl;
