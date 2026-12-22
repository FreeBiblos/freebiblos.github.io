// Which of smashPC's two Android apps this page is open in, if any. Each app shows the site in the phone's own Chrome
// (docs/play-apps.md), which names the app that opened the page in document.referrer: android-app://<its package>/.
// It is kept for the life of the window (sessionStorage), since later pages in it have the page before as referrer; not
// longer, because the apps and the website share one storage in that Chrome. The shelf installed from a browser
// (literature/manifest.webmanifest) opens with ?app=classic-books and counts as Classic Books too.
//
// Loaded first on both pages, before anything is drawn.
window.InApp = (() => {
  'use strict';

  // ---------- The one setting ----------
  // Bible texts the FreeBiblos app for Android leaves out; the website keeps them. The ids are those of js/app.js
  // (LANG_TEXTS) and of the BibleApp-texts list. None, since 21 December 2026: every text is in the app with its
  // credit, the 35 whose licences are non-commercial among them. After a change, run
  // `python tools/credits/build_credits.py page`, which says on the credits page what the app leaves out, and prints every
  // text with such a licence.
  const LEFT_OUT = [];

  const APPS = { 'com.smashpc.freebiblos': 'freebiblos', 'com.smashpc.classicbooks': 'classics' };
  let name = '';
  try { name = sessionStorage.getItem('in-app') || ''; } catch (e) { /* storage is off */ }
  const from = /^android-app:\/\/([\w.]+)/.exec(document.referrer);
  if (from && APPS[from[1]]) name = APPS[from[1]];
  else if (/[?&]app=classic-books(&|$)/.test(location.search)) name = 'classics';
  if (name) try { sessionStorage.setItem('in-app', name); } catch (e) { /* storage is off */ }

  // css: .in-classics on <html>, so the shelf draws itself as Classic Books from the start (literature/classics.css)
  document.documentElement.classList.toggle('in-classics', name === 'classics');
  return { name, classics: name === 'classics', leftOut: name === 'freebiblos' ? LEFT_OUT : [] };
})();
