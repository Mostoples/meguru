// MEGURU — Firebase asli (modular SDK via CDN, tanpa bundler). Dimuat oleh firebase.js bila bukan mode demo.
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js";
import {
  getAuth, onAuthStateChanged, signInWithEmailAndPassword, createUserWithEmailAndPassword,
  signInWithPopup, GoogleAuthProvider, sendPasswordResetEmail, signOut, updateProfile,
  setPersistence, browserLocalPersistence
} from "https://www.gstatic.com/firebasejs/10.14.1/firebase-auth.js";
import {
  initializeFirestore, persistentLocalCache, persistentMultipleTabManager,
  doc, getDoc, setDoc, updateDoc, addDoc, deleteDoc, collection, query, orderBy, limit, where,
  onSnapshot, getDocs, serverTimestamp, Timestamp, increment
} from "https://www.gstatic.com/firebasejs/10.14.1/firebase-firestore.js";

const firebaseConfig = {
  apiKey: "AIzaSyCIMDIr2mm-06XMYG0yn2BZ2icAECBGRGA",
  authDomain: "meguru-id.firebaseapp.com",
  databaseURL: "https://meguru-id-default-rtdb.firebaseio.com",
  projectId: "meguru-id",
  storageBucket: "meguru-id.firebasestorage.app",
  messagingSenderId: "483825973652",
  appId: "1:483825973652:web:ae704def4e37893e91b781"
};

export const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
setPersistence(auth, browserLocalPersistence).catch(() => {});

// Cache lokal agar data terakhir tetap tampil saat offline (PWA)
let firestore;
try {
  firestore = initializeFirestore(app, {
    localCache: persistentLocalCache({ tabManager: persistentMultipleTabManager() })
  });
} catch (e) {
  console.warn("Persistent cache tidak tersedia, pakai memori:", e);
  firestore = initializeFirestore(app, {});
}
export const db = firestore;

export const googleProvider = new GoogleAuthProvider();

export {
  onAuthStateChanged, signInWithEmailAndPassword, createUserWithEmailAndPassword,
  signInWithPopup, sendPasswordResetEmail, signOut, updateProfile,
  doc, getDoc, setDoc, updateDoc, addDoc, deleteDoc, collection, query, orderBy, limit, where,
  onSnapshot, getDocs, serverTimestamp, Timestamp, increment
};
