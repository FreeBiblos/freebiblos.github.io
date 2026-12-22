// The plain pages (privacy, credits, account deletion) in the theme and typeface the reader chose, on this device,
// in the Bible reader (Aa) or the shelf of classic books.
(() => {
  'use strict';
  const read = (key) => { try { return JSON.parse(localStorage.getItem(key)) || {}; } catch (e) { return {}; } };
  const bible = read('kjv-reader-v1').settings || {};
  const shelf = read('lit-settings-v1');
  const s = location.pathname.startsWith('/literature/') ? { ...bible, ...shelf } : bible;
  const themes = { paper: '#f4eddc', white: '#ffffff', night: '#161412' };
  const theme = themes[s.theme] ? s.theme : 'paper';
  document.body.classList.add('theme-' + theme, 'font-' + (s.font === 'garamond' ? 'garamond' : 'literata'));
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = themes[theme];

  // Credits: type to find a language, a translation or a holder.
  const find = document.querySelector('.find');
  if (find) {
    const plain = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const items = Array.from(document.querySelectorAll('.credits li'), (li) => [li, plain(li.textContent)]);
    const none = document.querySelector('.find-none');
    find.addEventListener('input', () => {
      const q = plain(find.value.trim());
      let shown = 0;
      for (const [li, text] of items) { li.hidden = !text.includes(q); if (!li.hidden) shown++; }
      document.querySelectorAll('.credits').forEach((ul) => { ul.closest('section').hidden = !ul.querySelector('li:not([hidden])'); });
      none.hidden = shown > 0;
    });
  }
})();
