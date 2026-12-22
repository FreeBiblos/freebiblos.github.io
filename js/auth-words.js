// What a reader sees when signing in, or anything else about an account, doesn't work (js/sync.js, js/account-delete.js,
// account/delete/).
export const friendly = (e) => ({
  'auth/invalid-credential': 'That email and password don’t match.',
  'auth/wrong-password': 'That email and password don’t match.',
  'auth/user-not-found': 'There’s no account with that email. Tap “Create account”.',
  'auth/email-already-in-use': 'There’s already an account with that email. Tap “Sign in”.',
  'auth/weak-password': 'Please use a password of at least 6 characters.',
  'auth/invalid-email': 'That doesn’t look like an email address.',
  'auth/too-many-requests': 'Too many tries. Please wait a minute and try again.',
  'auth/network-request-failed': 'No connection. Please try again when you’re online.',
  'auth/operation-not-allowed': 'This sign-in method isn’t switched on yet.',
  'auth/unauthorized-domain': 'Sign-in isn’t allowed on this website yet.',
  'auth/popup-blocked': 'Your browser blocked the sign-in window. Please allow pop-ups and try again.',
}[e && e.code] || `That didn’t work. Please try again.${e && e.code ? ` (${e.code})` : ''}`);

// The sign-in window was closed, or another one took its place: nothing went wrong.
export const closedPopup = (e) => !!e && (e.code === 'auth/popup-closed-by-user' || e.code === 'auth/cancelled-popup-request');

// Firebase no longer knows this account: it was deleted, here or on another device.
export const accountGone = (e) => !!e && ['auth/user-not-found', 'auth/user-token-expired', 'auth/user-disabled', 'auth/invalid-user-token'].includes(e.code);
