// Deleting a FreeBiblos account: the sign-in (Firebase Authentication) and everything kept under it (Firestore).
// Shown in the reader under Aa > Account (js/sync.js) and on the public page account/delete/, which Google Play asks
// for. docs/play-site.md has the whole of it.
//
// The order matters: the reader confirms and, when their sign-in is older than Firebase allows, signs in again;
// then the documents go, while the account can still prove whose they are (firestore.rules); then the account; and last,
// once the account is really gone, the reading log on this device (My books, js/readinglog.js, which both pages load).
import {
  GoogleAuthProvider, EmailAuthProvider, reauthenticateWithPopup, reauthenticateWithCredential, deleteUser,
  doc, deleteDoc,
} from '../vendor/firebase-2.js';
import { friendly, closedPopup, accountGone } from './auth-words.js';

// Every document kept for an account. One that is added later (and to firestore.rules) belongs in this list too: the
// database cannot be asked from a browser what is under an account.
export const accountDocs = (uid) => [`users/${uid}`];

// Firebase deletes an account only within five minutes of a sign-in; half a minute is left for the deletion itself.
const RECENT_MS = 4.5 * 60 * 1000;

const isGoogle = (user) => user.providerData.some((p) => p.providerId === 'google.com');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// Until when (this device's clock) the last sign-in is recent enough. The ages come from a fresh token, which carries
// the server's own times, so a device with a wrong clock is not misjudged.
async function recentUntil(user) {
  const t = await user.getIdTokenResult(true);
  const age = Date.parse(t.issuedAtTime) - Date.parse(t.authTime);
  return Date.now() + RECENT_MS - age;
}

// Whether the account can have documents at all, as firestore.rules decide it (signedIn): an email account that was
// never confirmed cannot, and the database would refuse its deletion too.
async function canStore(user) {
  const { claims } = await user.getIdTokenResult();
  return claims.email_verified === true || (claims.firebase && claims.firebase.sign_in_provider === 'google.com');
}

// Puts "Delete account" into `root` for the account user() names.
//   user():     the signed-in account (Firebase's User), or null
//   before():   stop saving to the account, and let a save on its way finish
//   failed():   the account was not deleted: saving may go on
//   done(user): the account is deleted
export function mountDelete(root, { db, user, before, failed, done }) {
  let until = 0;       // the sign-in is recent until then
  let busy = false;
  let turn = 0;

  function close() {
    turn++;
    busy = false;
    root.innerHTML = '<button type="button" class="link del-open">Delete account</button>';
    root.querySelector('.del-open').addEventListener('click', open);
  }

  async function open() {
    const u = user();
    if (!u) return;
    const mine = ++turn;
    root.innerHTML = '<p class="muted small-note">One moment…</p>';
    try {
      until = await recentUntil(u);
    } catch (e) {
      until = 0;   // offline, or the account is gone already: the button says which
    }
    if (mine === turn) draw(u);
  }

  function draw(u, words = '') {
    const again = Date.now() >= until;
    const google = isGoogle(u);
    root.innerHTML = `
      <form class="del-form" autocomplete="on">
        <h3>Delete this account</h3>
        <p>Deleting <b>${esc(u.email || 'this account')}</b> removes:</p>
        <ul>
          <li>the sign-in: the email address${google ? ', and the name and picture address from Google' : ' and password'}</li>
          <li>what is kept with it: your reading place, bookmarks, saved verses and reading plan</li>
          <li>the reading log on this device: My books, in FreeBiblos and in Classic Books</li>
        </ul>
        <p>A deleted account can’t be brought back. This device keeps its own copy of your place, bookmarks, saved verses and plan.</p>
        ${again && google ? '<p>Google asks you to sign in once more first.</p>' : ''}
        ${again && !google ? `<input type="email" autocomplete="username" value="${esc(u.email || '')}" hidden>
        <label>Your password, once more
          <input class="del-pass" type="password" autocomplete="current-password" required></label>` : ''}
        <p class="notice del-words" role="alert"${words ? '' : ' hidden'}>${esc(words)}</p>
        <div class="acct-actions">
          <button type="submit" class="primary">${again && google ? 'Sign in and delete' : 'Delete account'}</button>
          <button type="button" class="secondary del-cancel">Cancel</button>
        </div>
      </form>`;
    root.querySelector('.del-cancel').addEventListener('click', () => { if (!busy) close(); });
    root.querySelector('.del-form').addEventListener('submit', (e) => { e.preventDefault(); run(u); });
  }

  async function run(u) {
    if (busy || user() !== u) return;
    const pass = root.querySelector('.del-pass');
    if (Date.now() >= until && !isGoogle(u) && !pass) return draw(u);   // the page stood open too long
    busy = true;
    const button = root.querySelector('.del-form button[type="submit"]');
    button.disabled = true;
    button.textContent = 'Deleting…';
    let stopped = false;
    try {
      if (Date.now() >= until) {
        if (isGoogle(u)) {
          const provider = new GoogleAuthProvider();
          provider.setCustomParameters({ login_hint: u.email || '' });
          await reauthenticateWithPopup(u, provider);   // first thing after the press, or browsers block the window
        } else {
          await reauthenticateWithCredential(u, EmailAuthProvider.credential(u.email, pass.value));
        }
        until = Date.now() + RECENT_MS;
      }
      stopped = true;
      await before();
      if (await canStore(u)) for (const path of accountDocs(u.uid)) await deleteDoc(doc(db, path));
      await deleteUser(u);
      finished(u);
    } catch (e) {
      if (accountGone(e)) return finished(u);   // deleted from another device in the meantime
      busy = false;
      if (stopped) failed();
      if (e && e.code === 'auth/requires-recent-login') until = 0;
      if (user() !== u) return close();
      draw(u, words(e));
    }
  }

  function finished(u) {
    busy = false;
    if (window.ReadingLog) window.ReadingLog.forget();
    close();
    done(u);
  }

  function words(e) {
    const code = e && e.code;
    if (closedPopup(e)) return 'The Google window was closed. The account is still there.';
    if (code === 'auth/wrong-password' || code === 'auth/invalid-credential') return 'That password doesn’t match this account. The account is still there.';
    if (code === 'auth/user-mismatch') return `That was a different Google account. This one is ${user().email}, and it is still there.`;
    if (code === 'auth/requires-recent-login') return 'Deleting the account needs a new sign-in. The account is still there.';
    if (navigator.onLine === false) return 'No connection. The account is still there.';
    return friendly(e);
  }

  close();
  return { close };
}
