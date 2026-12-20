/* Free Biblos · Literature
   A library of classic books and a reader that works like the Bible reader: scroll or turn pages,
   a slider to move quickly through the book, and press-and-hold on any word for its meaning.
   Plain JS, no dependencies. Settings and places are kept in localStorage. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));

  // ---------- The library ----------
  const WORKS = [
    {
      id: 'pilgrims-progress',
      file: 'texts/pilgrims-progress.json',
      title: "The Pilgrim's Progress",
      short: "Pilgrim's Progress",
      author: 'John Bunyan',
      year: '1678 · 1684',
      spine: 'Pilgrim’s Progress',
      desc: 'Both parts, complete and unabridged: Christian’s journey from the City of Destruction to the Celestial City, and Christiana’s that follows it. With Bunyan’s own verses, prefaces and scripture references.',
      about: `
        <p><b>What you are reading.</b> The whole of <i>The Pilgrim’s Progress</i> in Bunyan’s own words, both parts, with nothing abridged, retold or modernised in wording. It keeps his verse prefaces (“The Author’s Apology” and “The Author’s Way of Sending Forth His Second Part”), the rhymes he set through the story, his margin notes (shown in small grey type, such as “Christian’s choice”), and his scripture references.</p>
        <p><b>The First Part</b> (1678) is the text as Bunyan finished revising it in later editions, which added passages such as Mr. Worldly Wiseman. It comes from Project Gutenberg’s transcription (eBook #131). It was checked word by word against Bunyan’s first edition of 1678 (Nath. Ponder, London), keyed by the Text Creation Partnership (EEBO-TCP A30170, public domain): about 91% of the first edition’s words match in order, and the rest are old spellings (“Countrey”), words the 1678 scan could not show, and Bunyan’s own later revisions. The title page shown at the start is the 1678 one.</p>
        <p><b>The Second Part</b> (1684) comes from George Offor’s edition of Bunyan’s Works (1855), transcribed by Project Gutenberg (eBook #6048). Offor’s many footnotes are commentary by later writers, so they are left out. In the Second Part, the few single words in [square brackets] are ones Offor’s edition added for sense.</p>
        <p><b>What was changed:</b> layout only. Spelling is as these editions printed it (shew, Saviour, catch’d), and “--” is printed as a dash. The contents list names stages of the journey so you can find your way around; Bunyan did not divide the book into chapters, and those names are not added to the text.</p>
        <p>All of it is in the public domain. Word meanings come from the free Dictionary API (Wiktionary), with links to Webster’s 1828 dictionary, which is closer to Bunyan’s English.</p>`,
    },
  ];

  // ---------- Settings and places ----------
  const SKEY = 'lit-settings-v1';
  const THEME_COLORS = { paper: '#f4eddc', white: '#ffffff', night: '#161412' };
  const settings = loadSettings();
  function loadSettings() {
    const base = { mode: 'scroll', theme: 'paper', font: 'literata', size: 20 };
    try {   // start from the Bible reader's look
      const b = (JSON.parse(localStorage.getItem('kjv-reader-v1')) || {}).settings || {};
      for (const k of Object.keys(base)) if (b[k] !== undefined) base[k] = b[k];
    } catch (e) { /* ignore */ }
    try { Object.assign(base, JSON.parse(localStorage.getItem(SKEY)) || {}); } catch (e) { /* ignore */ }
    return base;
  }
  const saveSettings = () => { try { localStorage.setItem(SKEY, JSON.stringify(settings)); } catch (e) { /* ignore */ } };
  const posKey = (id) => 'lit-pos-' + id;
  function loadPos(id) { try { return JSON.parse(localStorage.getItem(posKey(id))) || { i: 0 }; } catch (e) { return { i: 0 }; } }
  let posTimer = 0;
  function savePos() {
    if (!book) return;
    clearTimeout(posTimer);
    const i = anchor;
    posTimer = setTimeout(() => { try { localStorage.setItem(posKey(book.id), JSON.stringify({ i, t: Date.now() })); } catch (e) { /* ignore */ } }, 300);
  }

  function applySettings() {
    const body = document.body;
    body.classList.remove('theme-paper', 'theme-white', 'theme-night', 'font-literata', 'font-garamond');
    body.classList.add('theme-' + settings.theme, 'font-' + settings.font);
    body.classList.toggle('mode-page', settings.mode === 'page');
    body.classList.toggle('mode-scroll', settings.mode !== 'page');
    document.documentElement.style.setProperty('--size', settings.size + 'px');
    $('meta[name="theme-color"]').content = THEME_COLORS[settings.theme] || THEME_COLORS.paper;
    for (const [id, v] of [['#set-mode', settings.mode], ['#set-font', settings.font], ['#set-theme', settings.theme]]) {
      $$(id + ' button').forEach((b) => b.classList.toggle('on', b.dataset.v === v));
    }
  }

  // ---------- Library view ----------
  function showLibrary() {
    closeReader();
    document.title = 'Literature · Free Biblos';
    $('#library').hidden = false;
    $('#shelf').innerHTML = WORKS.map((w) => {
      const p = loadPos(w.id);
      const place = p.t ? `<div class="w-place">Continue reading</div>` : '';
      return `<li><button class="work" data-id="${w.id}">
        <span class="spine">${esc(w.spine)}</span>
        <span><div class="w-title">${esc(w.title)}</div><div class="w-meta">${esc(w.author)} · ${esc(w.year)}</div>
        <div class="w-desc">${esc(w.desc)}</div>${place}</span></button></li>`;
    }).join('');
  }
  $('#shelf').addEventListener('click', (e) => {
    const b = e.target.closest('.work');
    if (b) location.hash = b.dataset.id;
  });

  // ---------- Book data ----------
  let book = null;           // { id, work, sections, blocks: [{t, x, s}], cum: [chars before block i], total }
  async function openBook(work) {
    $('#library').hidden = true;
    $('#topbar').hidden = false;
    $('#reader').hidden = false;
    $('#scrub').hidden = false;
    $('#loading').hidden = false;
    $('#title').textContent = work.short;
    document.title = work.title + ' · Free Biblos';
    setBars(true);
    let data;
    try {
      const res = await fetch(work.file);
      data = await res.json();
    } catch (e) {
      $('#loading').textContent = 'Could not open the book. Check your connection and try again.';
      return;
    }
    const blocks = [], starts = [];
    data.sections.forEach((s, k) => {
      starts.push(blocks.length);
      for (const [t, x] of s.blocks) blocks.push({ t, x, s: k });
    });
    const cum = [];
    let n = 0;
    for (const b of blocks) { cum.push(n); n += b.x.length; }
    book = { id: work.id, work, sections: data.sections, blocks, starts, cum, total: n };
    // Pages are measured in the real font, so give it a moment to arrive.
    try {
      const fam = settings.font === 'garamond' ? 'EB Garamond' : 'Literata';
      await Promise.race([document.fonts.load(`${settings.size}px "${fam}"`), new Promise((r) => setTimeout(r, 2500))]);
    } catch (e) { /* ignore */ }
    $('#loading').hidden = true;
    renderToc();
    $('#about-body').innerHTML = work.about;
    goTo(loadPos(work.id).i || 0);
  }
  function closeReader() {
    book = null;
    for (const id of ['#topbar', '#reader', '#pager', '#scrub']) $(id).hidden = true;
    $('#book').innerHTML = '';
    $('#flow').innerHTML = '';
    closeDict();
    closePanels();
  }

  // ---------- Rendering ----------
  function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
  function blockHTML(b, i) {
    let x = esc(b.x);
    if (b.t === 'p') x = x.replace(/^([A-Z][A-Z-]+(?: [A-Z][A-Z-]+)?\.)(\s)/, '<span class="spk">$1</span>$2');
    if (b.t === 'v') x = x.split('\n').map((l) => `<span class="l">${l}</span>`).join('');
    if (b.t === 'tp' && i === 0) x += '<span class="tp-note">Title page of the first edition, 1678</span>';
    const cls = { p: '', v: 'v', n: 'n', h: 'h', sub: 'sub', sig: 'sig', tp: 'tp' }[b.t] || '';
    return `<p class="${cls}" data-i="${i}">${x}</p>`;
  }
  function sectionHTML(k) {
    const s = book.sections[k];
    const first = book.starts[k];
    const last = k + 1 < book.sections.length ? book.starts[k + 1] : book.blocks.length;
    let h = `<section class="sec" data-s="${k}">`;
    if (k === 0 || book.sections[k - 1].part !== s.part) h += `<h2 class="part-title">${esc(s.part)}</h2>`;
    for (let i = first; i < last; i++) h += blockHTML(book.blocks[i], i);
    return h + '</section>';
  }

  // Where the reader is: the first block at the top of the screen (scroll) or on this page (pages).
  function here() {
    if (!book) return 0;
    if (settings.mode === 'page') return pagePosition();
    const top = $('#topbar').getBoundingClientRect().bottom + 4;
    const els = $('#book').querySelectorAll('p[data-i]');
    let lo = 0, hi = els.length - 1, ans = 0;
    while (lo <= hi) {   // the blocks are in order down the page
      const mid = (lo + hi) >> 1;
      if (els[mid].getBoundingClientRect().bottom > top) { ans = mid; hi = mid - 1; } else lo = mid + 1;
    }
    return els.length ? +els[ans].dataset.i : 0;
  }
  let anchor = 0;   // the block the reader is at; kept so a re-layout (font, size, rotation) returns to it
  function goTo(i) {
    i = Math.max(0, Math.min(book.blocks.length - 1, i | 0));
    anchor = i;
    if (settings.mode === 'page') {
      $('#reader').hidden = true;
      $('#pager').hidden = false;
      pageGoTo(i);
    } else {
      $('#pager').hidden = true;
      $('#reader').hidden = false;
      const art = $('#book');
      if (!art.firstChild) art.innerHTML = book.sections.map((_, k) => sectionHTML(k)).join('');
      const el = art.querySelector(`p[data-i="${i}"]`);
      const bar = $('#topbar').offsetHeight;
      window.scrollTo(0, i === 0 ? 0 : el.getBoundingClientRect().top + window.scrollY - bar - 2);
      updateScrub(i);
    }
    savePos();
  }
  function sectionOf(i) { return book.blocks[i].s; }
  function updateScrub(i) {
    if (scrubbing) return;
    $('#scrub-range').value = Math.round((book.cum[i] / book.total) * 1000);
    scrubLabel(i);
  }
  function scrubLabel(i) {
    const s = book.sections[sectionOf(i)];
    const pct = Math.round((book.cum[i] / book.total) * 100);
    $('#scrub-label').textContent = `${s.part} · ${s.title} · ${pct}%`;
  }
  function blockAtFraction(f) {
    const target = f * book.total;
    let lo = 0, hi = book.cum.length - 1;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (book.cum[mid] <= target) lo = mid; else hi = mid - 1;
    }
    return lo;
  }

  // ---------- Scroll mode ----------
  let scrollRaf = 0;
  window.addEventListener('scroll', () => {
    if (!book || settings.mode === 'page' || scrollRaf) return;
    scrollRaf = requestAnimationFrame(() => {
      scrollRaf = 0;
      const i = anchor = here();
      updateScrub(i);
      savePos();
    });
  }, { passive: true });

  // ---------- Page mode (as in the Bible reader) ----------
  const pager = $('#pager');
  const flow = $('#flow');
  const pg = { s: 0, page: 0, pages: 1, step: 1 };

  function layoutPager() {
    const padX = Math.max(24, Math.round((window.innerWidth - 680) / 2));
    const top = 40, bottom = 48;
    flow.style.left = padX + 'px';
    flow.style.width = (window.innerWidth - padX * 2) + 'px';
    flow.style.top = `calc(env(safe-area-inset-top) + ${top}px)`;
    flow.style.bottom = `calc(env(safe-area-inset-bottom) + ${bottom}px)`;
    const W = flow.clientWidth, G = padX * 2;
    flow.style.columnWidth = W + 'px';
    flow.style.columnGap = G + 'px';
    pg.step = W + G;
  }
  // The flow itself slides, so a block's offset from the flow's left edge doesn't change with the page.
  const pageOf = (el) => {
    const r = el.getClientRects()[0];
    return r ? Math.max(0, Math.floor((r.left - flow.getBoundingClientRect().left + 2) / pg.step)) : 0;
  };
  function renderSection(k) {
    flow.innerHTML = sectionHTML(k);
    pg.s = k;
    measurePages();
  }
  function measurePages() {
    layoutPager();
    flow.classList.add('no-anim');
    flow.style.transform = 'none';
    const ps = flow.querySelectorAll('p[data-i]');
    const last = ps[ps.length - 1];
    if (!last) { pg.pages = 1; return; }
    const rects = last.getClientRects();
    const lastLeft = rects[rects.length - 1].left - flow.getBoundingClientRect().left;
    pg.pages = Math.floor((lastLeft + 2) / pg.step) + 1;
  }
  function showPage(p, animate, keepAnchor) {
    pg.page = Math.max(0, Math.min(pg.pages - 1, p));
    flow.classList.toggle('no-anim', !animate);
    flow.style.transform = `translateX(${-pg.page * pg.step}px)`;
    const s = book.sections[pg.s];
    $('#pagefoot').textContent = `${s.title}  ·  ${pg.page + 1} of ${pg.pages}`;
    if (!keepAnchor) anchor = pagePosition();
    updateScrub(anchor);
    savePos();
  }
  function pagePosition() {
    const ps = flow.querySelectorAll('p[data-i]');
    if (!ps.length) return book.starts[pg.s];
    let pick = ps[0];
    for (const el of ps) {
      const p = pageOf(el);
      if (p === pg.page) { pick = el; break; }
      if (p > pg.page) break;
      pick = el;
    }
    return +pick.dataset.i;
  }
  function pageGoTo(i) {
    renderSection(sectionOf(i));
    const el = flow.querySelector(`p[data-i="${i}"]`);
    showPage(el && i !== book.starts[pg.s] ? pageOf(el) : 0, false, true);
  }
  function turnPage(dir) {
    if (dir > 0 && pg.page < pg.pages - 1) return showPage(pg.page + 1, true);
    if (dir < 0 && pg.page > 0) return showPage(pg.page - 1, true);
    const to = pg.s + dir;
    if (to < 0 || to >= book.sections.length) return showPage(pg.page, true);   // the very start or end
    renderSection(to);
    const p = dir > 0 ? 0 : pg.pages - 1;
    slideTo(-p * pg.step + dir * pg.step, false);
    void flow.offsetWidth;
    showPage(p, true);
  }
  function slideTo(x, animate) {
    flow.classList.toggle('no-anim', !animate);
    flow.style.transform = `translateX(${x}px)`;
  }

  // ---------- Touch: swipe to turn, tap for the bars, press and hold for the dictionary ----------
  const drag = { id: null, x: 0, y: 0, dx: 0, v: 0, lastX: 0, lastT: 0, active: false, moved: false, hold: 0, held: false, swiped: false };
  function startPress(e, inPager) {
    if (drag.id !== null || (e.pointerType === 'mouse' && e.button !== 0)) return;
    clearTimeout(drag.hold);
    const now = performance.now();
    Object.assign(drag, { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, v: 0, lastX: e.clientX, lastT: now, active: false, moved: false, held: false, swiped: false, pager: inPager });
    if (!e.target.closest('p[data-i]')) return;
    const x = e.clientX, y = e.clientY;
    drag.hold = setTimeout(() => {
      if (drag.id === null || drag.moved) return;
      drag.held = true;
      lookUpAt(x, y);
      if (navigator.vibrate) navigator.vibrate(10);
    }, 480);
  }
  function movePress(e) {
    if (e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) > 8) { drag.moved = true; clearTimeout(drag.hold); }
    if (!drag.pager) return;
    const now = performance.now();
    if (now > drag.lastT) drag.v = drag.v * 0.4 + ((e.clientX - drag.lastX) / (now - drag.lastT)) * 0.6;
    drag.lastX = e.clientX; drag.lastT = now;
    if (!drag.active) {
      if (drag.held || Math.abs(dx) < 10 || Math.abs(dx) < Math.abs(dy)) return;
      drag.active = true;
      try { pager.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
      closeDict();
    }
    const stuck = dx > 0 ? pg.page === 0 && pg.s === 0 : pg.page === pg.pages - 1 && pg.s === book.sections.length - 1;
    drag.dx = stuck ? dx / 3 : dx;
    slideTo(-pg.page * pg.step + drag.dx, false);
  }
  function endPress(e, cancelled) {
    if (e.pointerId !== drag.id) return;
    drag.id = null;
    clearTimeout(drag.hold);
    if (!drag.active) return;
    drag.active = false;
    drag.swiped = true;
    const dx = drag.dx;
    const v = performance.now() - drag.lastT > 100 ? 0 : drag.v;
    const flick = Math.abs(dx) > 30 && Math.abs(v) > 0.45 && Math.sign(v) === Math.sign(dx);
    if (!cancelled && (Math.abs(dx) > pg.step * 0.33 || flick)) turnPage(dx < 0 ? 1 : -1);
    else slideTo(-pg.page * pg.step, true);
  }
  pager.addEventListener('pointerdown', (e) => startPress(e, true));
  pager.addEventListener('pointermove', movePress);
  pager.addEventListener('pointerup', (e) => endPress(e, false));
  pager.addEventListener('pointercancel', (e) => endPress(e, true));
  pager.addEventListener('contextmenu', (e) => e.preventDefault());
  pager.addEventListener('click', (e) => {
    if (drag.swiped || drag.held) { drag.swiped = drag.held = false; return; }
    if (!$('#dict').hidden) return closeDict();
    // Tap the left or right edge to turn the page; the middle shows or hides the bars and slider.
    const w = window.innerWidth;
    if (e.clientX < w * 0.22) return turnPage(-1);
    if (e.clientX > w * 0.78) return turnPage(1);
    setBars(!barsShown());
  });
  const reader = $('#reader');
  reader.addEventListener('pointerdown', (e) => startPress(e, false));
  reader.addEventListener('pointermove', movePress);
  reader.addEventListener('pointerup', (e) => endPress(e, false));
  reader.addEventListener('pointercancel', (e) => endPress(e, true));
  reader.addEventListener('contextmenu', (e) => { if (e.target.closest('p[data-i]')) e.preventDefault(); });
  reader.addEventListener('click', () => {
    if (drag.held) { drag.held = false; return; }
    if (!$('#dict').hidden) return closeDict();
    setBars(!barsShown());
  });
  // A double-click looks a word up too (handy with a mouse).
  document.addEventListener('dblclick', (e) => {
    if (book && e.target.closest('p[data-i]')) { drag.held = false; lookUpAt(e.clientX, e.clientY); }
  });

  let wheelSum = 0, wheelLocked = false, wheelQuiet = 0;
  pager.addEventListener('wheel', (e) => {
    e.preventDefault();
    clearTimeout(wheelQuiet);
    wheelQuiet = setTimeout(() => { wheelLocked = false; wheelSum = 0; }, 250);
    if (wheelLocked) return;
    wheelSum += Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
    if (Math.abs(wheelSum) < 40) return;
    turnPage(wheelSum > 0 ? 1 : -1);
    wheelLocked = true;
  }, { passive: false });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { closeDict(); closePanels(); return; }
    if (!book || settings.mode !== 'page' || e.target.closest('input')) return;
    if (['ArrowRight', 'PageDown', ' '].includes(e.key)) { e.preventDefault(); turnPage(1); }
    if (['ArrowLeft', 'PageUp'].includes(e.key)) { e.preventDefault(); turnPage(-1); }
  });

  function setBars(show) { document.body.classList.toggle('bars-hidden', !show); }
  const barsShown = () => !document.body.classList.contains('bars-hidden');

  // ---------- Scrubber ----------
  let scrubbing = false;
  const range = $('#scrub-range');
  range.addEventListener('input', () => {
    if (!book) return;
    scrubbing = true;
    scrubLabel(blockAtFraction(range.value / 1000));
  });
  range.addEventListener('change', () => {
    if (!book) return;
    const i = blockAtFraction(range.value / 1000);
    scrubbing = false;
    goTo(i);
  });

  // ---------- Dictionary ----------
  let hlSpan = null;
  function wordAt(x, y) {
    let node, off;
    if (document.caretPositionFromPoint) {
      const p = document.caretPositionFromPoint(x, y);
      if (!p) return null;
      node = p.offsetNode; off = p.offset;
    } else if (document.caretRangeFromPoint) {
      const r = document.caretRangeFromPoint(x, y);
      if (!r) return null;
      node = r.startContainer; off = r.startOffset;
    } else return null;
    if (!node || node.nodeType !== 3) return null;
    const t = node.data, isW = (c) => /[A-Za-zÀ-ÿ'’-]/.test(c);
    let a = off, b = off;
    while (a > 0 && isW(t[a - 1])) a--;
    while (b < t.length && isW(t[b])) b++;
    while (a < b && /['’-]/.test(t[a])) a++;
    while (b > a && /['’-]/.test(t[b - 1])) b--;
    if (b - a < 2) return null;
    return { node, a, b, word: t.slice(a, b) };
  }
  function lookUpAt(x, y) {
    const w = wordAt(x, y);
    if (!w) return;
    clearHl();
    try {
      const r = document.createRange();
      r.setStart(w.node, w.a); r.setEnd(w.node, w.b);
      hlSpan = document.createElement('span');
      hlSpan.className = 'word-hl';
      r.surroundContents(hlSpan);
    } catch (e) { hlSpan = null; }
    showDict(w.word);
  }
  function clearHl() {
    if (!hlSpan) return;
    const parent = hlSpan.parentNode;
    if (parent) { parent.replaceChild(document.createTextNode(hlSpan.textContent), hlSpan); parent.normalize(); }
    hlSpan = null;
  }
  // Old forms: "cometh" → come, "knowest" → know, "catch'd" → catched.
  function candidates(w) {
    w = w.toLowerCase().replace(/’/g, "'");
    const out = [w];
    const add = (s) => { if (s.length > 1 && !out.includes(s)) out.push(s); };
    if (w.endsWith("'s")) add(w.slice(0, -2));
    if (/'d$/.test(w)) { add(w.slice(0, -2) + 'ed'); add(w.slice(0, -2)); add(w.slice(0, -2) + 'e'); }
    if (w.endsWith('eth')) { add(w.slice(0, -3)); add(w.slice(0, -3) + 'e'); add(w.slice(0, -2)); }
    if (w.endsWith('est')) { add(w.slice(0, -3)); add(w.slice(0, -3) + 'e'); add(w.slice(0, -2)); }
    if (w.endsWith('st') && !w.endsWith('est')) add(w.slice(0, -2));
    if (w.includes('-')) add(w.replace(/-/g, ''));
    if (w.endsWith('s')) add(w.slice(0, -1));
    return out.slice(0, 5);
  }
  const dictCache = new Map();
  async function fetchDef(w) {
    if (dictCache.has(w)) return dictCache.get(w);
    let entry = null;
    try {
      const res = await fetch('https://api.dictionaryapi.dev/api/v2/entries/en/' + encodeURIComponent(w));
      if (res.ok) entry = (await res.json())[0] || null;
    } catch (e) { entry = undefined; }   // offline
    if (entry !== undefined) dictCache.set(w, entry);
    return entry;
  }
  let dictSeq = 0;
  async function showDict(word) {
    const seq = ++dictSeq;
    const dict = $('#dict');
    $('#dict-word').textContent = word;
    $('#dict-phon').textContent = '';
    $('#dict-body').innerHTML = '<p class="muted">Looking up…</p>';
    const plain = word.toLowerCase().replace(/’/g, "'");
    $('#dict-1828').href = 'https://webstersdictionary1828.com/Dictionary/' + encodeURIComponent(plain);
    $('#dict-wikt').href = 'https://en.wiktionary.org/wiki/' + encodeURIComponent(plain);
    dict.hidden = false;
    let entry = null, offline = false;
    for (const c of candidates(word)) {
      const r = await fetchDef(c);
      if (seq !== dictSeq) return;
      if (r === undefined) { offline = true; break; }
      if (r) { entry = r; break; }
    }
    if (!entry) {
      $('#dict-body').innerHTML = `<p class="muted">${offline ? 'The dictionary needs an internet connection.' : 'No entry found. Try Webster 1828 below, which has many older words.'}</p>`;
      return;
    }
    if (entry.word.toLowerCase() !== plain) $('#dict-word').textContent = `${word} → ${entry.word}`;
    $('#dict-phon').textContent = entry.phonetic || (entry.phonetics || []).map((p) => p.text).find(Boolean) || '';
    $('#dict-body').innerHTML = (entry.meanings || []).slice(0, 3).map((m) => `
      <div class="pos">${esc(m.partOfSpeech || '')}</div>
      <ol>${(m.definitions || []).slice(0, 3).map((d) => `<li>${esc(d.definition)}${d.example ? ` <span class="ex">“${esc(d.example)}”</span>` : ''}</li>`).join('')}</ol>`).join('');
  }
  function closeDict() { $('#dict').hidden = true; clearHl(); dictSeq++; }
  $('#dict-close').addEventListener('click', closeDict);

  // ---------- Panels ----------
  function openPanel(id) {
    closePanels();
    closeDict();
    if (id === '#panel-nav') markToc();
    $(id).hidden = false;
    $('#scrim').hidden = false;
  }
  function closePanels() { $$('.panel').forEach((p) => { p.hidden = true; }); $('#scrim').hidden = true; }
  $('#scrim').addEventListener('click', closePanels);
  $$('.panel .close').forEach((b) => b.addEventListener('click', closePanels));
  $('#btn-nav').addEventListener('click', () => openPanel('#panel-nav'));
  $('#btn-set').addEventListener('click', () => openPanel('#panel-set'));
  $('#btn-about').addEventListener('click', () => openPanel('#panel-about'));
  $('#btn-lib').addEventListener('click', () => { location.hash = ''; });

  function renderToc() {
    let h = '', part = '';
    book.sections.forEach((s, k) => {
      if (s.part !== part) { if (part) h += '</div>'; part = s.part; h += `<div class="toc-part">${esc(part)}</div><div class="toc">`; }
      const pct = Math.round((book.cum[book.starts[k]] / book.total) * 100);
      h += `<button data-s="${k}"><span>${esc(s.title)}</span><span class="pct">${pct}%</span></button>`;
    });
    $('#nav-body').innerHTML = h + '</div>';
  }
  function markToc() {
    if (!book) return;
    const s = sectionOf(here());
    $$('#nav-body button').forEach((b) => b.classList.toggle('here', +b.dataset.s === s));
    const cur = $('#nav-body button.here');
    if (cur) setTimeout(() => cur.scrollIntoView({ block: 'center' }), 0);
  }
  $('#nav-body').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-s]');
    if (!b) return;
    closePanels();
    goTo(book.starts[+b.dataset.s]);
  });

  // Settings
  function onSeg(id, key) {
    $(id).addEventListener('click', (e) => {
      const b = e.target.closest('button[data-v]');
      if (!b || settings[key] === b.dataset.v) return;
      const i = anchor;
      settings[key] = b.dataset.v;
      saveSettings();
      applySettings();
      if (book) relayout(i);
    });
  }
  onSeg('#set-mode', 'mode');
  onSeg('#set-font', 'font');
  onSeg('#set-theme', 'theme');
  function setSize(d) {
    const i = anchor;
    settings.size = Math.max(14, Math.min(34, settings.size + d));
    saveSettings();
    applySettings();
    if (book) relayout(i);
  }
  $('#size-down').addEventListener('click', () => setSize(-1));
  $('#size-up').addEventListener('click', () => setSize(1));
  function relayout(i) {
    closeDict();
    if (settings.mode !== 'page') $('#flow').innerHTML = '';
    goTo(i);
  }
  let resizeT = 0;
  function reflowPages() {
    if (!book) return;
    clearTimeout(resizeT);
    resizeT = setTimeout(() => (settings.mode === 'page' ? pageGoTo(anchor) : goTo(anchor)), 150);
  }
  window.addEventListener('resize', () => { if (settings.mode === 'page') reflowPages(); });
  if (document.fonts) document.fonts.addEventListener('loadingdone', reflowPages);

  // ---------- Routing ----------
  function route() {
    const id = decodeURIComponent(location.hash.slice(1));
    const w = WORKS.find((x) => x.id === id);
    if (w) { if (!book || book.id !== w.id) { closeReader(); openBook(w); } } else showLibrary();
  }
  window.addEventListener('hashchange', route);
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';   // we restore the reader's place ourselves
  applySettings();
  route();
})();
