// Offline support: cache the app and the Bible text on first visit.
// Bump CACHE whenever files change so phones pick up a complete, matching set, and APP in literature/sw.js with it: the
// two apps share files (css/style.css, js/readinglog.js and more), so both carry one number.
const CACHE = 'kjv-v44';
const ASSETS = [
  './', 'index.html', 'css/style.css', 'js/readinglog.js', 'js/app.js', 'js/sync.js', 'js/firebase-config.js',
  'vendor/firebase-2.js', 'data/kjv.json', 'manifest.webmanifest',
  'icons/icon.svg', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png',
  'js/app-mode.js', 'js/back.js', 'js/auth-words.js', 'js/account-delete.js',
  'credits/', 'privacy/', 'css/pages.css', 'js/page.js',
];
// Only the app itself and its web fonts are cached; sign-in and sync always go to the network.
const isFont = (url) => url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
// The app's code and page are checked with the server first so updates arrive together;
// the large, rarely changing files (Bible text, SDK, icons, fonts) are served from the cache. So a changed one takes a new
// name (vendor/firebase-2.js): otherwise the worker already on a phone hands its old copy to the new scripts.
const isAppCode = (url) =>
  url.origin === self.location.origin && /(\/|\.html|\.js|\.css|\.webmanifest)$/.test(url.pathname) &&
  !url.pathname.includes('/vendor/');

self.addEventListener('install', (e) => {
  // cache: 'reload' skips the browser's HTTP cache so every file is the current version.
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(ASSETS.map((a) => new Request(a, { cache: 'reload' }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      // Its own older copies only: the shelf of classic books keeps its own (literature/sw.js).
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('kjv-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  // Bibles from the FreeBiblos texts repo are kept once downloaded (its list is checked online first).
  if (url.hostname === 'freebiblos.com' && url.pathname.startsWith('/BibleApp-texts/')) {
    e.respondWith(url.pathname.endsWith('/index.json') ? networkFirst(e.request) : cacheFirst(e.request));
    return;
  }
  if (url.origin !== self.location.origin && !isFont(url)) return;
  // Recorded audio streams straight from the server (media needs range requests).
  if (url.pathname.includes('/audio/') || url.pathname.startsWith('/BibleApp-audio')) return;
  // Literature books are checked with the server first, so corrections reach readers.
  const fresh = isAppCode(url) || url.pathname.includes('/literature/books/');
  e.respondWith(fresh ? networkFirst(e.request) : cacheFirst(e.request));
});

// Try the server (bypassing the HTTP cache); fall back to the saved copy when offline or slow.
async function networkFirst(req) {
  const cache = await caches.open(CACHE);
  try {
    const res = await Promise.race([
      fetch(req, { cache: 'no-cache' }),
      new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), 4000)),
    ]);
    if (res.ok) cache.put(req, res.clone());
    return res;
  } catch (err) {
    const cached = await cache.match(req, { ignoreSearch: true });
    if (cached) return cached;
    return fetch(req);
  }
}

async function cacheFirst(req) {
  const cache = await caches.open(CACHE);
  const cached = await cache.match(req, { ignoreSearch: true });
  if (cached) return cached;
  const res = await fetch(req);
  if (res && (res.ok || res.type === 'opaque')) cache.put(req, res.clone());
  return res;
}
