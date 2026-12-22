// Offline support for the shelf of classic books, by itself: its own worker for /literature/ and its own copies, so
// it neither downloads the Bible nor touches the Bible reader's worker (../sw.js) and what that keeps.
//
// The page, its looks and its scripts are kept after the first visit; a book once it is opened, the whole of it.
// APP carries the same number as CACHE in ../sw.js: bump both when any file changes. BOOKS has no version: opened books stay through an update, and a
// book corrected on the site is fetched again when it is next opened with a connection.
const APP = 'lit-app-v44';
const BOOKS = 'lit-books';
const ASSETS = [
  './', 'lit.css', 'lit.js', 'catalog.js', 'bookdata.js', 'shelf.js', 'classics.css', 'classics.js', 'manifest.webmanifest',
  'icons/classic-books-192.png', 'icons/classic-books-512.png',
  '../css/style.css', '../js/app-mode.js', '../js/readinglog.js', '../js/back.js', '../icons/icon.svg',
  'privacy/', 'credits/', '../css/pages.css', '../js/page.js',
];
const isFont = (url) => url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
const isOurs = (url) => url.origin === self.location.origin;
const isWhole = (url) => isBook(url) && url.pathname.endsWith('/book.json');   // names a book's pieces
const isBook = (url) => isOurs(url) && /^\/literature\/(texts|books)\//.test(url.pathname);
// The site's own files are kept without their query (?app=..., ?v=...); Google's style sheets differ by theirs.
const keyOf = (url) => (isOurs(url) ? url.origin + url.pathname : url.href);
const cacheOf = (url) => (isBook(url) ? BOOKS : APP);

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(APP)
      .then((c) => c.addAll(ASSETS.map((a) => new Request(a, { cache: 'reload' }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('lit-') && k !== APP && k !== BOOKS).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  const url = new URL(e.request.url);
  if (!isOurs(url) && !isFont(url)) return;   // the dictionary always asks the internet
  if (isFont(url) || /\.(png|svg|woff2)$/.test(url.pathname)) return e.respondWith(cacheFirst(e.request, url));
  const answer = networkFirst(e.request, url);
  if (!isWhole(url)) return e.respondWith(answer);
  e.respondWith(answer.then((res) => res.clone()));
  e.waitUntil(answer.then((res) => keepPieces(url, res)).catch(() => {}));
});

// What the page had loaded before this worker was there to see it (classics.js), a book opened on the very first
// visit among it.
self.addEventListener('message', (e) => {
  if (!e.data || !Array.isArray(e.data.keep)) return;
  e.waitUntil(Promise.all(e.data.keep.map(async (href) => {
    const url = new URL(href);
    if (!isOurs(url) && !isFont(url)) return;
    const cache = await caches.open(cacheOf(url));
    if (await cache.match(keyOf(url))) return;
    const css = url.hostname === 'fonts.googleapis.com';   // a style sheet is fetched without CORS, as the page does
    const res = await fetch(href, css ? { mode: 'no-cors' } : {});
    if (res.ok || res.type === 'opaque') await cache.put(keyOf(url), res.clone());
    if (isWhole(url)) await keepPieces(url, res);
  }).map((p) => p.catch(() => {}))));
});

// A long book comes in pieces: book.json says how many ("pieces") and which edition of the file this is ("v"), and
// 0.json, 1.json ... are beside it. Once it is opened, all of it is kept.
async function keepPieces(url, res) {
  if (!res.ok) return;
  const book = await res.clone().json();
  const cache = await caches.open(BOOKS);
  const mark = keyOf(url) + '?kept';   // the edition whose pieces are all here
  const kept = await cache.match(mark).then((r) => (r ? r.text() : ''));
  if (!book.pieces || (kept && kept === book.v)) return;
  for (let i = 0; i < book.pieces; i++) {
    const piece = new URL(`${i}.json`, keyOf(url)).href;
    const r = await fetch(piece, { cache: 'no-cache' });
    if (!r.ok) return;
    await cache.put(piece, r);
  }
  await cache.put(mark, new Response(book.v || ''));
}

// Asks the server first (past the browser's own cache); the kept copy answers when offline or slow.
async function networkFirst(req, url) {
  const cache = await caches.open(cacheOf(url));
  try {
    const res = await Promise.race([
      fetch(req, { cache: 'no-cache' }),
      new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), 4000)),
    ]);
    if (res.ok) await cache.put(keyOf(url), res.clone());
    return res;
  } catch (err) {
    return (await cache.match(keyOf(url))) || fetch(req);
  }
}

async function cacheFirst(req, url) {
  const cache = await caches.open(cacheOf(url));
  const kept = await cache.match(keyOf(url));
  if (kept) return kept;
  const res = await fetch(req);
  if (res.ok || res.type === 'opaque') await cache.put(keyOf(url), res.clone());
  return res;
}
