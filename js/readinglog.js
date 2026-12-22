/* Reading log: a shelf like Goodreads' for FreeBiblos (the Bible) and Classic Books (/literature/).
   Kept on this device (localStorage), one log per app: Reading, Finished and Want to read; how far along each book
   is; time read, counted only while the page is visible and the reader is active; the day each book was finished;
   and a yearly total. No streaks, reminders, badges or rankings.

   LINK_READY below is off until smashPC's side is live: then nothing about smashPC is shown and nothing is sent. Once it
   is on, a switch that starts off, "Add my reading to my smashPC accountability report", links this app to the reader's
   smashPC account (authorization code with PKCE, smashPC's accountability sign-in) and from then on sends what is
   read to smashpc.com, where it is kept sealed in their accountability report. Turning it off, or the link ending on
   smashPC, stops sending at once. docs/reading-log.md has the whole design and the API contract.

   Plain JS, no dependencies. Exposes window.ReadingLog: init, at, active, book, render, forget. */
(() => {
  'use strict';

  // ---------- The one switch for the link to smashPC ----------
  // false: My books is the reader's own log, on this device; no word of smashPC, no request to it. What to change with
  // it (the privacy pages, Google Play's answers) is in docs/release-dec21.md, "When the link to smashPC goes on".
  const LINK_READY = false;

  const SMASHPC = 'https://smashpc.com';
  const LINK_START = SMASHPC + '/accountability/reading-log/link';
  const FINISH = SMASHPC + '/accountability/api/reading-log/finish';
  const ENTRIES = SMASHPC + '/accountability/api/reading-log';
  const END = SMASHPC + '/accountability/api/reading-log/end';

  const TICK_MS = 5000;              // how often time read is counted
  const IDLE_MS = 2 * 60 * 1000;     // no scroll, tap, key or page turn for this long: not reading
  const SHELVED_S = 60;              // a book read this long goes on the Reading shelf by itself
  const CHAPTER_READ_S = 20;         // a chapter read this long counts as read (the Bible)
  const JUMP = 4;                    // moved this many percent at once: a jump (the slider, the contents), not reading
  const SETTLE_MS = 20 * 1000;       // after a jump, how far along a book is counts again once somebody has read there this long
  const SLICE_S = 300;               // an entry for smashPC covers at most this much reading
  const SEND_EVERY_MS = 5 * 60 * 1000;
  const MOST_OUT = 1000;             // entries waiting to be sent, at most
  const MOST_BATCH = 100;            // entries in one call (smashPC's limit)
  const KEPT_DAYS = 29;              // older entries are not sent (smashPC keeps 30 days)
  const PENDING_MS = 20 * 60 * 1000; // a link started this long ago is no longer waited for
  const APPS = ['freebiblos', 'classicbooks'];
  // everything kept on the device, per app: the log, the link, what waits to be sent, the batch being sent, a link begun
  const NAMES = ['reading-log', 'reading-link', 'reading-out', 'reading-batch', 'reading-link-pending'];

  let opts = null;
  let here = null;                   // where the reader is: { id, title, pos, of, part, progress }
  let jumped = 0;                    // when the reader last jumped inside the book
  let lastActive = Date.now();
  let lastTick = Date.now();
  let slice = null;                  // reading not yet put in the outbox: { id, title, pos, of, part, progress, seconds }
  let sending = false;
  let lastSendTry = 0;
  let year = new Date().getFullYear();
  let tab = 'reading';
  let openMore = '';
  let message = '';                  // a line about the link (an error, or that it stopped)

  // ---------- Storage: read fresh and written at once, so two tabs never undo each other ----------
  const key = (name) => `${name}-v1:${opts.app}`;
  function read(name, fallback) {
    try { return JSON.parse(localStorage.getItem(key(name))) || fallback; } catch (e) { return fallback; }
  }
  function write(name, value) {
    try {
      if (value === null) localStorage.removeItem(key(name));
      else localStorage.setItem(key(name), JSON.stringify(value));
    } catch (e) { /* storage full or off: the log stays as it was */ }
  }
  const emptyLog = () => ({ books: {}, days: {} });
  function change(fn) {
    const log = read('reading-log', emptyLog());
    if (!log.books) log.books = {};
    if (!log.days) log.days = {};
    const out = fn(log);
    write('reading-log', log);
    return out;
  }
  const link = () => (LINK_READY && opts ? read('reading-link', null) : null);

  // ---------- Small helpers ----------
  const $ = (s, root = document) => root.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const pad = (n) => String(n).padStart(2, '0');
  const dayOf = (t) => { const d = new Date(t); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
  const stamp = (t) => new Date(Math.floor(t / 1000) * 1000).toISOString().replace('.000Z', 'Z');
  function duration(seconds) {
    const m = Math.floor((seconds || 0) / 60);
    if (m < 1) return 'Under a minute';
    if (m < 60) return `${m}\u00a0min`;
    return `${Math.floor(m / 60)}\u00a0h${m % 60 ? `\u00a0${m % 60}\u00a0min` : ''}`;
  }
  function dateText(t) {
    const d = new Date(t);
    const opt = { month: 'short', day: 'numeric' };
    if (d.getFullYear() !== new Date().getFullYear()) opt.year = 'numeric';
    return d.toLocaleDateString(undefined, opt).replace(/ /g, '\u00a0');
  }
  function b64url(bytes) {
    let s = '';
    bytes.forEach((b) => { s += String.fromCharCode(b); });
    return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  const random = (n) => b64url(crypto.getRandomValues(new Uint8Array(n)));
  const toast = (msg) => (opts && opts.toast ? opts.toast(msg) : null);

  // ---------- The shelf ----------
  function bookIn(log, id, title) {
    let b = log.books[id];
    if (!b) {
      b = log.books[id] = { id, title: title || id, shelf: null, added: Date.now(), started: null, last: null,
        seconds: 0, parts: {}, pos: null, of: null, part: '', progress: 0, finished: [] };
    }
    if (title) b.title = title;
    if (!b.parts) b.parts = {};
    if (!b.finished) b.finished = [];
    return b;
  }
  const chaptersRead = (b) => Object.values(b.parts || {}).filter((s) => s >= CHAPTER_READ_S).length;

  // Moves a book to Finished (by hand or by reading to its end), and tells smashPC when linked.
  function finish(id, byHand) {
    flushSlice();
    const now = Date.now();
    const title = change((log) => {
      const b = log.books[id];
      if (!b || b.shelf === 'finished') return '';
      b.shelf = 'finished';
      b.finished.push(now);
      b.progress = 100;
      return b.title;
    });
    if (!title) return;
    const b = read('reading-log', emptyLog()).books[id];
    const entry = { book: id, title, part: b.part || '', seconds: 0, progress: 100, finished: true, at: stamp(now) };
    if (b.pos && b.of && b.pos <= b.of) { entry.pos = b.pos; entry.of = b.of; }
    queue(entry);
    if (!byHand) toast(`${title} is on your Finished shelf.`);
    render();
  }

  // Counts reading time while the page is visible and the reader has been active in the last IDLE_MS.
  function tick() {
    const now = Date.now();
    const dt = Math.min(now - lastTick, 2 * TICK_MS) / 1000;
    lastTick = now;
    if (!opts || !here || document.visibilityState !== 'visible') return;
    if (!opts.reading()) return;
    if (now - lastActive > IDLE_MS && !(opts.playing && opts.playing())) return;
    const h = here;
    let done = false;
    change((log) => {
      const b = bookIn(log, h.id, h.title);
      b.seconds += dt;
      b.last = now;
      if (!b.started) b.started = now;
      if (h.pos) {
        b.parts[h.pos] = (b.parts[h.pos] || 0) + dt;
        b.pos = h.pos;
        b.of = h.of;
      }
      if (h.part) b.part = h.part;
      if (opts.mode === 'chapters' && b.of) b.progress = Math.round((100 * chaptersRead(b)) / b.of);
      else if (typeof h.progress === 'number' && now - jumped > SETTLE_MS) b.progress = Math.max(b.progress || 0, h.progress);
      if ((b.shelf === null || b.shelf === 'want') && b.seconds >= SHELVED_S) b.shelf = 'reading';
      const d = log.days[dayOf(now)] || (log.days[dayOf(now)] = { s: 0, b: {} });
      d.s += dt;
      d.b[h.id] = (d.b[h.id] || 0) + dt;
      done = b.shelf === 'reading' && b.progress >= (opts.mode === 'chapters' ? 100 : 99);
      return b;
    });
    if (link()) {
      if (slice && (slice.id !== h.id || slice.pos !== h.pos)) flushSlice();
      if (!slice) slice = { id: h.id, title: h.title, pos: h.pos, of: h.of, part: h.part || '', seconds: 0 };
      slice.seconds += dt;
      slice.progress = read('reading-log', emptyLog()).books[h.id].progress;
      if (slice.seconds >= SLICE_S) flushSlice();
    }
    if (done) finish(h.id, false);
  }

  // ---------- Sending to smashPC (only while linked) ----------
  function queue(entry) {
    if (!link()) return;
    const out = read('reading-out', []);
    out.push(entry);
    write('reading-out', out.slice(-MOST_OUT));
  }
  function flushSlice() {
    if (!opts) return;
    const s = slice;
    slice = null;
    if (!s || !link()) return;
    const seconds = Math.round(s.seconds);
    if (seconds < 1) return;
    const entry = { book: s.id, title: s.title, part: s.part || '', seconds, at: stamp(Date.now()) };
    if (s.pos && s.of && s.pos <= s.of) { entry.pos = s.pos; entry.of = s.of; }
    if (typeof s.progress === 'number') entry.progress = Math.max(0, Math.min(100, Math.round(s.progress)));
    queue(entry);
  }
  function stopLink(line) {
    write('reading-link', null);
    write('reading-out', null);
    write('reading-batch', null);
    slice = null;
    message = line || '';
    render();
  }
  async function send(hidden) {
    const l = link();
    if (!l || sending || !navigator.onLine) return;
    sending = true;
    lastSendTry = Date.now();
    try {
      for (let round = 0; round < 10; round++) {
        let batch = read('reading-batch', null);
        if (!batch) {
          const oldest = Date.now() - KEPT_DAYS * 86400000;
          const out = read('reading-out', []).filter((e) => Date.parse(e.at) > oldest);
          if (!out.length) { write('reading-out', null); break; }
          batch = { id: random(16), entries: out.slice(0, MOST_BATCH) };
          write('reading-batch', batch);
          write('reading-out', out.slice(MOST_BATCH));
        }
        const res = await fetch(ENTRIES, {
          method: 'POST', mode: 'cors', credentials: 'omit', cache: 'no-store', keepalive: !!hidden,
          headers: { Authorization: `Bearer ${l.key}`, 'Content-Type': 'application/json' },
          body: JSON.stringify({ app: opts.app, batch: batch.id, entries: batch.entries }),
        });
        if (res.status === 401) { stopLink('Stopped: the link to smashPC ended there. Turning it on links again.'); return; }
        if (res.status === 400) { write('reading-batch', null); continue; }   // refused whole: not sent again
        if (!res.ok) { message = res.status === 503 ? 'smashPC isn’t taking reading right now. It’s kept here and sent later.' : ''; break; }
        write('reading-batch', null);
        const now = Date.now();
        const cur = link();
        if (cur && cur.key === l.key) write('reading-link', { ...cur, lastSent: now });
        message = '';
      }
    } catch (e) {
      // offline or smashPC unreachable: kept, and sent later
    } finally {
      sending = false;
      render();
    }
  }

  // Turning the switch on: a PKCE pair and a state kept here, then smashPC's page in this window.
  async function startLink() {
    if (!window.crypto || !crypto.subtle) { message = 'This browser can’t link to smashPC.'; render(); return; }
    const verifier = random(32);
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
    const challenge = b64url(new Uint8Array(digest));
    const state = random(16);
    write('reading-link-pending', { verifier, state, at: Date.now() });
    const q = new URLSearchParams({ app: opts.app, c: challenge, s: state });
    location.assign(`${LINK_START}?${q}`);
  }
  // smashPC hands the code back in this page's fragment, which never reaches a server: taken out of the address at once.
  const returned = (() => {
    const hash = location.hash || '';
    if (!LINK_READY || !hash.includes('smashpc-code=')) return null;
    const q = new URLSearchParams(hash.slice(1));
    history.replaceState(null, '', location.pathname + location.search);
    return { code: q.get('smashpc-code') || '', state: q.get('smashpc-state') || '' };
  })();
  // a link that did not finish says why where the switch is, so the shelf is opened (after the page has drawn its
  // first view, which may close panels as it goes)
  function showShelf() {
    setTimeout(() => {
      if (opts.openShelf) opts.openShelf();
      render();
    }, 0);
  }
  async function finishLink(back) {
    const pending = read('reading-link-pending', null);
    write('reading-link-pending', null);
    if (!pending || pending.state !== back.state || Date.now() - pending.at > PENDING_MS || !/^[A-Za-z0-9_-]{43}$/.test(back.code)) {
      message = 'The link to smashPC didn’t finish. Turning it on starts again.';
      showShelf();
      return;
    }
    const old = link();
    const body = new URLSearchParams({ app: opts.app, code: back.code, verifier: pending.verifier });
    if (old && old.key) body.set('previous', old.key);
    try {
      const res = await fetch(FINISH, { method: 'POST', mode: 'cors', credentials: 'omit', cache: 'no-store', body });
      const said = await res.json().catch(() => ({}));
      if (!res.ok || !said.key) {
        message = said.error === 'links'
          ? 'This smashPC account has the most reading apps it can have (10). They are listed on smashpc.com/accountability.'
          : 'The link to smashPC didn’t finish. Turning it on starts again.';
        showShelf();
        return;
      }
      write('reading-link', { key: said.key, account: said.account || {}, since: Date.now(), lastSent: 0 });
      write('reading-out', null);
      write('reading-batch', null);
      message = '';
      toast('Your reading is added to your smashPC accountability report from now on.');
      showShelf();
    } catch (e) {
      message = 'smashPC couldn’t be reached, so the link didn’t finish. Turning it on starts again.';
      showShelf();
    }
  }
  async function endLink() {
    const l = link();
    flushSlice();
    stopLink('');
    if (!l) return;
    try {
      await fetch(END, { method: 'POST', mode: 'cors', credentials: 'omit', cache: 'no-store', keepalive: true,
        headers: { Authorization: `Bearer ${l.key}` } });
    } catch (e) { /* the key is gone from this device either way; smashPC also ends it when the account changes */ }
  }

  // Everything the reading log keeps on this device, for both apps (FreeBiblos and Classic Books share the site), gone
  // at once: the shelves, the time read, what waits to be sent; and each link to smashPC ended there. For the
  // site's own "delete my data" or account deletion to call: ReadingLog.forget().
  async function forget() {
    const ends = [];
    for (const app of APPS) {
      let l = null;
      try { l = JSON.parse(localStorage.getItem(`reading-link-v1:${app}`)); } catch (e) { /* none */ }
      for (const name of NAMES) {
        try { localStorage.removeItem(`${name}-v1:${app}`); } catch (e) { /* storage off */ }
      }
      if (LINK_READY && l && l.key) {
        ends.push(fetch(END, { method: 'POST', mode: 'cors', credentials: 'omit', cache: 'no-store', keepalive: true,
          headers: { Authorization: `Bearer ${l.key}` } }).catch(() => {}));
      }
    }
    slice = null;
    here = null;
    message = '';
    await Promise.all(ends);
    render();
  }

  // ---------- Drawing the shelf ----------
  function years(log) {
    const ys = new Set([new Date().getFullYear()]);
    Object.keys(log.days).forEach((d) => ys.add(+d.slice(0, 4)));
    Object.values(log.books).forEach((b) => (b.finished || []).forEach((t) => ys.add(new Date(t).getFullYear())));
    return [...ys].sort((a, z) => a - z);
  }
  function yearCard(log) {
    const ys = years(log);
    if (!ys.includes(year)) year = ys[ys.length - 1];
    let finished = 0;
    Object.values(log.books).forEach((b) => (b.finished || []).forEach((t) => { if (new Date(t).getFullYear() === year) finished++; }));
    let seconds = 0;
    Object.entries(log.days).forEach(([d, v]) => { if (+d.slice(0, 4) === year) seconds += v.s || 0; });
    const i = ys.indexOf(year);
    const books = `${finished} ${finished === 1 ? 'book' : 'books'} finished`;
    const sum = !finished && seconds < 60 ? `No reading here yet in ${year}` : `${books} · ${esc(duration(seconds))} read`;
    return `<div class="rl-year">
      <button class="rl-yr-btn" data-year="${ys[i - 1] || ''}" aria-label="Previous year" ${i > 0 ? '' : 'disabled'}>‹</button>
      <div class="rl-yr-mid"><div class="rl-yr">${year}</div><div class="rl-yr-sum">${sum}</div></div>
      <button class="rl-yr-btn" data-year="${ys[i + 1] || ''}" aria-label="Next year" ${i < ys.length - 1 ? '' : 'disabled'}>›</button>
    </div>`;
  }
  function where(b) {
    if (opts.mode === 'chapters' && b.of) return `${chaptersRead(b)} of ${b.of} chapters`;
    return b.part ? `${b.part} · ${b.progress || 0}%` : `${b.progress || 0}%`;
  }
  function row(b) {
    const finishedAt = (b.finished || []).length ? b.finished[b.finished.length - 1] : 0;
    let meta;   // one line, or two where a cover stands beside it
    if (b.shelf === 'finished') meta = [`Finished ${dateText(finishedAt)}`, b.seconds >= 60 ? duration(b.seconds) : ''];
    else if (b.shelf === 'want') meta = [`Added ${dateText(b.added)}`];
    else meta = [where(b), `${duration(b.seconds)}${b.last ? ` · ${dateText(b.last)}` : ''}`];
    meta = meta.filter(Boolean).map((x) => `<span>${esc(x)}</span>`).join('<i> · </i>');
    const pct = b.shelf === 'finished' ? 100 : Math.max(0, Math.min(100, b.progress || 0));
    const bar = b.shelf === 'want' ? '' : `<div class="rl-bar" aria-hidden="true"><div style="width:${pct}%"></div></div>`;
    const more = openMore === b.id ? `<div class="rl-acts">
        ${b.shelf !== 'finished' ? `<button class="secondary" data-act="finish" data-id="${esc(b.id)}">Mark as finished</button>` : `<button class="secondary" data-act="again" data-id="${esc(b.id)}">Read again</button>`}
        ${b.shelf !== 'want' ? `<button class="secondary" data-act="want" data-id="${esc(b.id)}">Want to read</button>` : ''}
        <button class="secondary rl-remove" data-act="remove" data-id="${esc(b.id)}">Remove</button>
      </div>` : '';
    const cover = opts.cover ? opts.cover(b.id) : '';   // Classic Books draws the book's own
    return `<li class="rl-book${openMore === b.id ? ' open' : ''}">
      <div class="rl-row">
        <button class="go${cover ? ' rl-cover' : ''}" data-open="${esc(b.id)}">${cover}<div class="rl-what">
          <div class="ref">${esc(b.title)}</div>
          <div class="rl-meta">${meta}</div>
          ${bar}
        </div></button>
        <button class="rl-more" data-more="${esc(b.id)}" aria-expanded="${openMore === b.id}" aria-label="More for ${esc(b.title)}">⋯</button>
      </div>
      ${more}
    </li>`;
  }
  function linkPart() {
    if (!LINK_READY) return '<p class="muted small-note rl-kept">Your reading log is kept on this device.</p>';
    const l = link();
    const who = l && l.account ? (l.account.handle ? `${l.account.name ? `${l.account.name} · ` : ''}smashpc.com/${l.account.handle}` : 'your smashPC account') : '';
    let status;
    if (l) {
      const out = read('reading-out', []).length + ((read('reading-batch', null) || {}).entries || []).length;
      status = `On for ${esc(who)}. ${l.lastSent ? `Last sent ${new Date(l.lastSent).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}.` : 'Nothing sent yet.'}${out ? ' Some reading is waiting to be sent.' : ''}`;
    } else {
      status = 'Off. Your reading stays on this device.';
    }
    return `<h3>smashPC</h3>
      <label class="rl-switch-row">
        <span class="rl-switch-text"><b>Add my reading to my smashPC accountability report</b>
          <small>Sends the books you read here, how far along each one is, when one is finished and your time reading to your accountability report on smashpc.com, where the partners you chose there can see it. Only reading from when it is on.</small></span>
        <input type="checkbox" class="rl-switch" role="switch" id="rl-link" ${l ? 'checked' : ''}>
      </label>
      <p class="muted small-note rl-link-status" role="status">${status}${message ? `<br><span class="rl-msg">${esc(message)}</span>` : ''}</p>`;
  }
  function render() {
    const body = opts && document.getElementById('mybooks-body');
    if (!body || body.closest('[hidden]')) return;
    const log = read('reading-log', emptyLog());
    const books = Object.values(log.books).filter((b) => b.shelf === tab);
    books.sort((a, z) => {
      const ta = tab === 'finished' ? a.finished[a.finished.length - 1] : tab === 'want' ? a.added : a.last;
      const tz = tab === 'finished' ? z.finished[z.finished.length - 1] : tab === 'want' ? z.added : z.last;
      return (tz || 0) - (ta || 0);
    });
    const empty = { reading: 'Books you read show here, with how far along you are and your time reading.',
      finished: 'Books you finish show here, with the day you finished them.',
      want: 'Books you want to read show here.' }[tab];
    const onShelf = new Set(Object.values(log.books).filter((b) => b.shelf).map((b) => b.id));
    const choices = (opts.books ? opts.books() : []).filter((b) => !onShelf.has(b.id));
    const add = tab === 'want' && choices.length ? `<div class="rl-add">
        <select id="rl-pick" aria-label="Book to add">${choices.map((b) => `<option value="${esc(b.id)}">${esc(b.title)}</option>`).join('')}</select>
        <button class="primary" data-act="add">Add</button>
      </div>` : '';
    const tabs = [['reading', 'Reading'], ['finished', 'Finished'], ['want', 'Want to read']]
      .map(([v, t]) => `<button data-tab="${v}" class="${tab === v ? 'on' : ''}" aria-pressed="${tab === v}">${t}</button>`).join('');
    body.innerHTML = `${yearCard(log)}
      <div class="seg rl-tabs">${tabs}</div>
      <ul class="list rl-list">${books.map(row).join('')}</ul>
      ${books.length ? '' : `<p class="muted rl-empty">${empty}</p>`}
      ${add}
      ${linkPart()}`;
  }
  function onShelfClick(e) {
    const btn = e.target.closest('button');
    if (!btn) return;
    if (btn.dataset.tab) { tab = btn.dataset.tab; openMore = ''; return render(); }
    if (btn.dataset.year) { year = +btn.dataset.year; return render(); }
    if (btn.dataset.more) { openMore = openMore === btn.dataset.more ? '' : btn.dataset.more; return render(); }
    if (btn.dataset.open && opts.open) return opts.open(btn.dataset.open);
    const id = btn.dataset.id;
    switch (btn.dataset.act) {
      case 'finish': openMore = ''; return finish(id, true);
      case 'again':
        change((log) => { const b = log.books[id]; if (b) { b.shelf = 'reading'; b.parts = {}; b.progress = 0; } });
        openMore = ''; tab = 'reading'; return render();
      case 'want':
        change((log) => { const b = log.books[id]; if (b) { b.shelf = 'want'; b.added = Date.now(); } });
        openMore = ''; return render();
      case 'remove': {
        const b = read('reading-log', emptyLog()).books[id];
        if (b && !confirm(`Remove ${b.title} from My books? Its time read here is removed too.`)) return;
        change((log) => {
          delete log.books[id];
          Object.values(log.days).forEach((d) => { if (d.b && d.b[id]) { d.s -= d.b[id]; delete d.b[id]; } });
        });
        openMore = ''; return render();
      }
      case 'add': {
        const pick = $('#rl-pick');
        const choice = (opts.books ? opts.books() : []).find((b) => pick && b.id === pick.value);
        if (choice) change((log) => { const b = bookIn(log, choice.id, choice.title); b.shelf = 'want'; b.added = Date.now(); });
        return render();
      }
      default:
    }
  }
  function onShelfChange(e) {
    if (e.target.id !== 'rl-link') return;
    message = '';
    if (e.target.checked) startLink();
    else endLink();
  }

  // How far along a book is, for the shelf outside this panel: { shelf, progress, part, finished: when last }, or null.
  function book(id) {
    const b = opts && (read('reading-log', emptyLog()).books || {})[id];
    if (!b || !b.shelf) return null;
    const progress = b.shelf === 'finished' ? 100 : Math.max(0, Math.min(100, b.progress || 0));
    return { shelf: b.shelf, progress, part: b.part || '', finished: (b.finished || []).slice(-1)[0] || 0 };
  }

  // ---------- Starting ----------
  function active() { lastActive = Date.now(); }
  function at(place) {
    if (place && here && (place.id !== here.id || place.pos !== here.pos)) flushSlice();
    if (!place || !here || place.id !== here.id) jumped = 0;
    else if (Math.abs((place.progress || 0) - (here.progress || 0)) > JUMP) jumped = Date.now();
    here = place && place.id ? { ...place } : null;
    if (!here) flushSlice();
  }
  function init(options) {
    opts = options;
    ['pointerdown', 'keydown', 'wheel', 'touchstart', 'scroll'].forEach((t) => window.addEventListener(t, active, { passive: true, capture: true }));
    setInterval(tick, TICK_MS);
    setInterval(() => {
      if (!link()) return;
      const out = read('reading-out', []);
      if (read('reading-batch', null) || out.length >= 50 || out.some((e) => e.finished) || (out.length && Date.now() - lastSendTry > SEND_EVERY_MS)) send(false);
    }, 60000);
    document.addEventListener('visibilitychange', () => {
      lastTick = Date.now();
      if (document.visibilityState === 'hidden') { flushSlice(); send(true); } else { active(); render(); }
    });
    window.addEventListener('pagehide', () => { flushSlice(); send(true); });
    window.addEventListener('online', () => send(false));
    // another tab, or the window that finished the link, changed the log: draw it again
    window.addEventListener('storage', (e) => { if (e.key && e.key.endsWith(`:${opts.app}`)) render(); });
    const body = document.getElementById('mybooks-body');
    if (body) {
      body.addEventListener('click', onShelfClick);
      body.addEventListener('change', onShelfChange);
    }
    if (returned) finishLink(returned);
    else send(false);
  }

  window.ReadingLog = { init, at, active, book, render, forget };
})();
