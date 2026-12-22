// Sign-in (Google, or email and password) and sync of the reader's place, bookmarks, saved verses
// and reading plan via Firebase.
import { firebaseConfig } from './firebase-config.js';
import { friendly, closedPopup, accountGone } from './auth-words.js';
import { mountDelete } from './account-delete.js';
import {
  initializeApp, getAuth, GoogleAuthProvider, signInWithPopup, signOut, onAuthStateChanged,
  createUserWithEmailAndPassword, signInWithEmailAndPassword, sendPasswordResetEmail, sendEmailVerification,
  getFirestore, doc, getDoc, setDoc, updateDoc,
} from '../vendor/firebase-2.js';

const K = window.KJV;
const $ = (s) => document.querySelector(s);
const statusEl = $('#sync-status');
const summaryEl = $('#account-summary');

let user = null;
let pushTimer = 0;
let lastSynced = null;
let message = '';
let farewell = '';               // what the panel says once the account is deleted
let deleting = false;            // the account is being deleted: nothing is saved to it any more
let saving = Promise.resolve();  // the save on its way, if any

// Email accounts must confirm their address before they can sync (Google accounts already are).
const confirmed = () => user && (user.emailVerified || user.providerData.some((p) => p.providerId === 'google.com'));
const canSync = () => !deleting && confirmed();

function render() {
  $('#acct-out').hidden = !!user;
  $('#acct-in').hidden = !user;
  $('#acct-verify').hidden = !user || confirmed();
  if (message) statusEl.textContent = message;
  else if (user) {
    const when = lastSynced ? ` · synced ${lastSynced.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}` : '';
    statusEl.textContent = `Signed in as ${user.email}${canSync() ? when : ''}`;
  } else {
    statusEl.textContent = 'Sign in to save your progress and keep it in step on all your devices.';
  }
  summaryEl.textContent = user ? `Signed in · ${user.email}` : 'Sign in to save your progress';
}

if (!firebaseConfig.apiKey) {
  statusEl.textContent = 'Sign-in isn’t set up yet.';
  summaryEl.textContent = 'Sign-in coming soon';
  K.releaseHold();
} else {
  const app = initializeApp(firebaseConfig);
  const auth = getAuth(app);
  const db = getFirestore(app);
  const userDoc = () => doc(db, 'users', user.uid);

  async function push() {
    clearTimeout(pushTimer);
    pushTimer = 0;
    if (!canSync()) return;
    saving = store();
    await saving;
    lastSynced = new Date();
    message = '';
    render();
  }

  // Changes the saved data only where it is already there. A device still signed in to an account that was deleted
  // on another one would otherwise write the reading back after it.
  async function store() {
    const u = user;
    const data = K.syncData();
    try {
      await updateDoc(userDoc(), data);
    } catch (e) {
      if (!e || e.code !== 'not-found') throw e;
      await u.reload();   // fails when the account no longer exists
      if (user === u && canSync()) await setDoc(userDoc(), data);
    }
  }

  async function pull() {
    if (!canSync()) return;
    try {
      const snap = await getDoc(userDoc());
      const local = K.syncData();
      if (!snap.exists()) {
        K.setUid(user.uid);
        await push();
      } else {
        const remote = snap.data();
        if (K.uid !== user.uid) {
          K.applyRemote(remote, user.uid);   // first sync on this device: merge
          await push();
        } else if ((remote.updatedAt || 0) > local.updatedAt) {
          K.applyRemote(remote, user.uid);
        } else if (local.updatedAt > (remote.updatedAt || 0)) {
          await push();
        }
      }
      lastSynced = new Date();
      message = '';
      render();
    } catch (e) {
      handleError(e);
    }
  }

  function handleError(e) {
    if (accountGone(e)) {   // deleted on another device: sign out here too; the reading on this device stays
      farewell = 'This account was deleted or switched off, so this device is signed out.';
      K.setUid(null);
      signOut(auth).catch(() => {});
      if (!user) { message = farewell; render(); }   // Firebase had signed this device out already
      return;
    }
    if (e && e.code === 'permission-denied') {
      message = `${user ? user.email : 'This account'} can’t sync yet. Ask the owner of the app to approve it.`;
    } else {
      message = user ? `Signed in as ${user.email} · offline, will sync when connected` : '';
    }
    render();
  }

  const deletion = mountDelete($('#acct-delete'), {
    db,
    user: () => user,
    async before() {
      deleting = true;
      clearTimeout(pushTimer);
      pushTimer = 0;
      await saving.catch(() => {});
      farewell = 'Your account is deleted, with the reading kept in it and the reading log on this device.';
    },
    failed() { deleting = false; farewell = ''; },
    done() {
      deleting = false;
      K.setUid(null);
      K.toast('Account deleted.');
    },
  });

  onAuthStateChanged(auth, async (u) => {
    user = u;
    message = u ? '' : farewell;
    if (u) farewell = '';
    deletion.close();
    if (typeof K.setAccount === 'function') await K.setAccount(canSync() ? u.email : null).catch(() => {});
    render();
    if (u) await pull();
    K.releaseHold();
  });

  const busy = async (fn) => {
    message = '';
    try { await fn(); } catch (e) { K.toast(friendly(e)); message = friendly(e); }
    render();
  };
  const creds = () => [$('#acct-email').value.trim(), $('#acct-pass').value];

  $('#btn-google').addEventListener('click', () => busy(async () => {
    const provider = new GoogleAuthProvider();
    provider.setCustomParameters({ prompt: 'select_account' });
    try {
      await signInWithPopup(auth, provider);
    } catch (e) {
      if (closedPopup(e)) return;
      throw e;
    }
  }));
  $('#acct-form').addEventListener('submit', (e) => {
    e.preventDefault();
    busy(() => signInWithEmailAndPassword(auth, ...creds()));
  });
  $('#btn-signup').addEventListener('click', () => busy(async () => {
    const [email, pass] = creds();
    if (!email || pass.length < 6) throw { code: !email ? 'auth/invalid-email' : 'auth/weak-password' };
    const cred = await createUserWithEmailAndPassword(auth, email, pass);
    await sendEmailVerification(cred.user);
    K.toast('Account created. Check your inbox to confirm your email.');
  }));
  $('#btn-forgot').addEventListener('click', () => busy(async () => {
    const [email] = creds();
    if (!email) throw { code: 'auth/invalid-email' };
    await sendPasswordResetEmail(auth, email);
    K.toast('Password reset email sent.');
  }));
  $('#btn-resend').addEventListener('click', () => busy(async () => {
    await sendEmailVerification(user);
    K.toast('Confirmation email sent again.');
  }));
  $('#btn-recheck').addEventListener('click', () => busy(async () => {
    await user.reload();
    await user.getIdToken(true);   // refresh so the database sees the confirmed email
    user = auth.currentUser;
    if (typeof K.setAccount === 'function') await K.setAccount(canSync() ? user.email : null).catch(() => {});
    if (canSync()) { K.toast('Email confirmed. Syncing…'); await pull(); } else K.toast('Not confirmed yet. Please use the link in the email.');
  }));
  $('#btn-signout').addEventListener('click', async () => {
    if (pushTimer) await push().catch(() => {});
    await signOut(auth);
    K.setUid(null);
    message = farewell = '';
    render();
  });

  // Send changes a few seconds after they happen; check for newer data when the app comes back.
  document.addEventListener('kjv:changed', () => {
    if (!canSync()) return;
    clearTimeout(pushTimer);
    pushTimer = setTimeout(() => push().catch(handleError), 3000);
  });
  document.addEventListener('visibilitychange', () => {
    if (!canSync()) return;
    if (document.visibilityState === 'visible') pull();
    else if (pushTimer) push().catch(() => {});
  });
  window.addEventListener('online', pull);
}
