/* Classic Books: the shelf. Draws the books of catalog.js standing on shelves, a group on each, with a cover set in type
   for every book; a search box; and "Continue reading", which My books (../js/readinglog.js) says how far along is.
   Plain JS, no dependencies. Exposes window.LitShelf: draw, find, fill, cover. */
(() => {
  'use strict';

  const WORKS = window.LIT_CATALOG;
  const GROUPS = window.LIT_GROUPS;
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  // "Cafe" finds "Café", "aesop" finds "Æsop".
  const plain = (s) => s.toLowerCase().replace(/æ/g, 'ae').replace(/œ/g, 'oe').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘']/g, '');

  let query = '', group = '', scrolled = 0, places = {}, whole = {};
  const log = (id) => (window.ReadingLog && ReadingLog.book ? ReadingLog.book(id) : null);   // My books: how far along

  // The cover: the title and the author set in type on cloth. The colour, the frame and the size follow the book's place
  // in the catalogue, so neighbours differ, and its thickness follows its length; nothing is drawn or fetched. The size
  // of the type is what the longest word leaves room for.
  const CLOTHS = 7, FRAMES = 4, TALL = [1.5, 1.43, 1.53, 1.46, 1.4];
  function cover(w) {
    const i = WORKS.indexOf(w), [title, author] = w.cover;
    const longest = Math.max(...title.split(' ').map((x) => x.length));
    const size = Math.min(title.length > 26 ? 0.135 : 0.18, 1.4 / longest);
    const thick = Math.max(1.5, Math.min(7, Math.sqrt(w.words / 9000)));
    return `<span class="cover cloth${i % CLOTHS} frame${i % FRAMES}" style="--t:${size.toFixed(3)};--tall:${TALL[i % TALL.length]};--d:${thick.toFixed(1)}" aria-hidden="true"><span class="c-face"><span class="c-title">${esc(title)}</span><span class="c-author">${esc(author)}</span></span></span>`;
  }
  // Books standing on a shelf, face out: what is on the cover is the name of the button too.
  function standing(w) {
    const p = log(w.id), on = p && p.shelf === 'reading';
    return `<li><button class="book${on ? ' begun' : ''}" data-id="${w.id}" title="${esc(`${w.title}, ${w.author}`)}" aria-label="${esc(`${w.title}, ${w.author}${on ? `, ${p.progress}% read` : ''}`)}">${cover(w)}</button></li>`;
  }
  // A line of the list: the same book with a word on what it is.
  function line(w) {
    const kept = `<span class="w-kept"${whole[w.id] ? '' : ' hidden'}>On this device</span>`;
    return `<li><button class="work" data-id="${w.id}">${cover(w)}<span class="w-text">
      <span class="w-title">${esc(w.title)}</span><span class="w-meta">${esc(w.author)} · ${esc(w.year)}</span>
      <span class="w-desc">${esc(w.desc)}</span>${kept}</span></button></li>`;
  }
  // A book being read, with how far along it is (My books keeps that; a book just opened has only its author).
  function going(w) {
    const p = log(w.id), far = p && p.shelf === 'reading';
    return `<li><button class="work slim" data-id="${w.id}">${cover(w)}<span class="w-text">
      <span class="w-title">${esc(w.short)}</span><span class="w-meta">${far ? `${p.part ? `${esc(p.part)} · ` : ''}${p.progress}%` : esc(w.author)}</span>${
  far ? `<span class="w-bar"><span style="width:${p.progress}%"></span></span>` : ''}</span></button></li>`;
  }
  const row = (title, list, look, draw) => (list.length ? `<section class="shelf-group"><h2>${esc(title)}</h2><ul class="${look}">${list.map(draw).join('')}</ul></section>` : '');

  function find(q, g) {
    const words = plain(q).split(/\s+/).filter(Boolean);
    return WORKS.filter((w) => {
      if (g && w.group !== g) return false;
      const name = plain(`${w.title} ${w.short} ${w.author} ${w.by}`);
      return words.every((x) => name.includes(x));
    });
  }
  // Opened and not finished. A finished book comes back here when it is opened again on a later day.
  const stillOpen = (w) => {
    if (!places[w.id]) return false;
    const p = log(w.id);
    return !(p && p.shelf === 'finished' && places[w.id] - p.finished < 12 * 3600e3);
  };
  // All the books stand on their shelves; one group, or what a search finds, is a list that says more about each.
  function fill() {
    const list = find(query, group), all = !query.trim() && !group;
    let h = '';
    if (all) h += row('Continue reading', WORKS.filter(stillOpen).sort((a, b) => places[b.id] - places[a.id]).slice(0, 3), 'going', going);
    for (const [g, name] of GROUPS) h += row(name, list.filter((w) => w.group === g), all ? 'case' : 'shelf-list', all ? standing : line);
    $('#shelf').innerHTML = h || '<p class="muted none">No book on the shelf has that title or author.</p>';
    document.querySelectorAll('#shelf-groups button').forEach((b) => {
      const on = b.dataset.g === group;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on);
    });
  }

  // place(id) gives { i, t } for a book that has been opened (t: when it was last read).
  function draw(place) {
    places = {};
    for (const w of WORKS) { const p = place(w.id); if (p.t) places[w.id] = p.t; }
    fill();
    window.scrollTo(0, scrolled);
    LitBook.saved(WORKS).then((s) => {
      if (JSON.stringify(s) === JSON.stringify(whole)) return;
      whole = s;   // marked in place: a shelf drawn anew under a finger loses its tap
      document.querySelectorAll('.shelf-list .work').forEach((b) => { b.querySelector('.w-kept').hidden = !whole[b.dataset.id]; });
    });
  }

  $('#shelf-groups').innerHTML = [['', 'All'], ...GROUPS].map(([g, name]) => `<button data-g="${g}">${esc(name)}</button>`).join('');
  $('#shelf-groups').addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (b) { group = b.dataset.g; fill(); b.scrollIntoView({ inline: 'center', block: 'nearest' }); }
  });
  $('#shelf-search').addEventListener('input', (e) => { query = e.target.value; fill(); });
  $('#shelf').addEventListener('click', () => { scrolled = window.scrollY; }, true);

  window.LitShelf = { draw, find, fill, cover: (id) => { const w = WORKS.find((x) => x.id === id); return w ? cover(w) : ''; } };
})();
