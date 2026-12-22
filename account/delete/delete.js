// The public page for deleting a FreeBiblos account (Google Play asks for one). Signing in here is the reader's own
// sign-in: whoever is signed in to FreeBiblos in this browser is signed in on this page too.
import { firebaseConfig } from '../../js/firebase-config.js';
import { friendly, closedPopup } from '../../js/auth-words.js';
import { mountDelete } from '../../js/account-delete.js';
import {
  initializeApp, getAuth, GoogleAuthProvider, signInWithPopup, signOut, onAuthStateChanged,
  signInWithEmailAndPassword, sendPasswordResetEmail, getFirestore,
} from '../../vendor/firebase-2.js';

const $ = (s) => document.querySelector(s);
const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
let user = null;
let farewell = '';

const say = (words) => { $('#words').textContent = words; };
const attempt = async (fn) => {
  say('');
  try { await fn(); } catch (e) {
    if (closedPopup(e)) return;
    say(e && e.code === 'auth/user-not-found' ? 'There’s no account with that email.' : friendly(e));
  }
};

const deletion = mountDelete($('#delete'), {
  db: getFirestore(app),
  user: () => user,
  async before() { farewell = 'The account is deleted, with the reading kept in it and the reading log on this device.'; },
  failed() { farewell = ''; },
  done() {},
});

onAuthStateChanged(auth, (u) => {
  user = u;
  $('#out').hidden = !!u;
  $('#in').hidden = !u;
  $('#who').textContent = u ? `Signed in as ${u.email}` : farewell || 'Sign in to the account first.';
  if (farewell && !u) $('#out').hidden = true;
  farewell = '';
  deletion.close();
});

$('#google').addEventListener('click', () => attempt(() => {
  const provider = new GoogleAuthProvider();
  provider.setCustomParameters({ prompt: 'select_account' });
  return signInWithPopup(auth, provider);
}));
$('#in-form').addEventListener('submit', (e) => {
  e.preventDefault();
  attempt(() => signInWithEmailAndPassword(auth, $('#email').value.trim(), $('#pass').value));
});
$('#forgot').addEventListener('click', () => attempt(async () => {
  const email = $('#email').value.trim();
  if (!email) throw { code: 'auth/invalid-email' };
  await sendPasswordResetEmail(auth, email);
  say('Password reset email sent.');
}));
$('#signout').addEventListener('click', () => signOut(auth));
