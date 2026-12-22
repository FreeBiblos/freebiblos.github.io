// The shelf's offline copies: starts its worker (sw.js), which keeps the shelf and every opened book. On the first visit
// it starts after the page has loaded, so it is told what the page already fetched, a book among it.
(() => {
  'use strict';
  if (!('serviceWorker' in navigator)) return;
  const tell = (worker) => {
    if (!worker) return;
    const seen = performance.getEntriesByType('resource').map((r) => r.name).filter((u) => /^https?:/.test(u));
    worker.postMessage({ keep: Array.from(new Set(seen)) });
  };
  window.addEventListener('load', async () => {
    try {
      const reg = await navigator.serviceWorker.register('sw.js');
      const own = () => (navigator.serviceWorker.controller || {}).scriptURL === new URL('sw.js', location.href).href;
      if (own()) return;
      navigator.serviceWorker.addEventListener('controllerchange', () => { if (own()) tell(navigator.serviceWorker.controller); });
      tell(reg.active);
    } catch (e) { /* the shelf works without it, with a connection */ }
  });
})();
