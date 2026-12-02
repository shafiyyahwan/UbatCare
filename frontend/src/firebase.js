import { initializeApp } from 'firebase/app'
import { getAuth } from 'firebase/auth'
import { getFirestore } from 'firebase/firestore'

// TODO: Replace with your Firebase project's config values.
// Firebase console -> Project settings -> General -> Your apps -> SDK setup.
const firebaseConfig = {
  apiKey: "AIzaSyBzGydGfPc_l2FnHGHNSrCMWTMWlkAO7QA",
  authDomain: "ubatcare.firebaseapp.com",
  projectId: "ubatcare",
  storageBucket: "ubatcare.firebasestorage.app",
  messagingSenderId: "308714672507",
  appId: "1:308714672507:web:51c28a8634630ca01c6dde",
  measurementId: "G-KKMHLCGJBC"
};

const app = initializeApp(firebaseConfig)

export const auth = getAuth(app)
export const db = getFirestore(app)
export default app
