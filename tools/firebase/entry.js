// What js/ uses from the Firebase JS SDK, bundled into vendor/firebase-2.js. To remake it (Node, in an empty folder):
//   npm i firebase@12.19.0 esbuild@0.28.2 && cp <this file> entry.js
//   npx esbuild entry.js --bundle --minify --format=esm --target=es2020 --legal-comments=none --outfile=firebase.js
// then put the first line of vendor/firebase-2.js (its name, version and licence) back on top, give the file the next number
// (firebase-3.js: phones keep the old name's copy, sw.js says why) in js/sync.js, js/account-delete.js,
// account/delete/delete.js and sw.js, and bump CACHE there.
export { initializeApp } from 'firebase/app';
export {
  getAuth, GoogleAuthProvider, EmailAuthProvider, signInWithPopup, signOut, onAuthStateChanged,
  createUserWithEmailAndPassword, signInWithEmailAndPassword, sendPasswordResetEmail, sendEmailVerification,
  reauthenticateWithCredential, reauthenticateWithPopup, deleteUser,
} from 'firebase/auth';
export { getFirestore, doc, getDoc, setDoc, updateDoc, deleteDoc } from 'firebase/firestore/lite';
