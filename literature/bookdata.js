/* Classic Books: a book's text, fetched in pieces and kept on this device once it has been opened.
   A book is books/<id>/book.json (its contents list and sizes) and books/<id>/0.json, 1.json ... (the text, whole
   sections each; made by tools/literature/build.py). LitBook.open() gives lit.js one book object to work with:

     sections  [{part, title, n, c, w, f}]   n blocks, c characters, w words, in piece f
     blocks    [{t, x, s}]                   every block of the book; t is null until its piece has arrived
     starts    [first block of section k]    cum [characters before block i], total
     has(k)    is section k's text here?     need(k) a promise that it will be

   The sizes in book.json put every block in its place before its words arrive, so a place, the slider and the contents
   list work at once. The rest of the book is fetched quietly after the page is up, and then opens without a connection.

   Plain JS, no dependencies. Exposes window.LitBook: open, saved. */
(() => {
  'use strict';

  // Opened books are kept in the store that the shelf's worker (sw.js) also uses, in its form:
  // each file under its address without ?v=, and book.json?kept holding the edition whose pieces are all there.
  // This file reads and fills the store by itself, so a book is kept even on a first visit, before the worker runs.
  const STORE = 'lit-books';
  const address = (id, name) => new URL(`books/${id}/${name}.json`, document.baseURI).href;
  const mark = (id) => address(id, 'book') + '?kept';
  // Storage can be refused (private windows, a full phone): then a book is simply read over the connection.
  const store = () => (window.caches ? caches.open(STORE).catch(() => null) : Promise.resolve(null));
  async function keptEdition(cache, id) {
    const res = cache && await cache.match(mark(id)).catch(() => null);
    return res ? res.text() : '';
  }

  // Which books are whole on this device: { id: edition }.
  async function saved(catalog) {
    const cache = await store(), out = {};
    const keys = cache ? new Set((await cache.keys().catch(() => [])).map((r) => r.url)) : new Set();
    for (const w of catalog) if (keys.has(mark(w.id))) out[w.id] = await keptEdition(cache, w.id);
    return out;
  }

  async function open(work) {
    const cache = await store();
    const kept = await keptEdition(cache, work.id);
    let v = work.v, whole = kept === v;        // whole: read from this device, ask nobody
    let full = false;                          // no room left to keep it
    async function get(name) {
      if (whole) {
        const res = await cache.match(address(work.id, name)).catch(() => null);
        if (res) return res.json();
        whole = false;
      }
      const res = await fetch(`${address(work.id, name)}?v=${v}`);
      if (!res.ok) throw new Error(`${res.status} ${work.id}/${name}`);
      if (cache) await cache.put(address(work.id, name), res.clone()).catch(() => { full = true; });
      return res.json();
    }
    let head;
    try {
      head = await get('book');
      if (kept && kept !== v && cache) await cache.delete(mark(work.id));   // a corrected edition takes its place
    } catch (e) {
      if (!kept || kept === v) throw e;
      v = kept;                                // no connection: the edition that is here
      whole = true;
      head = await get('book');
    }

    const sections = head.sections, blocks = [], starts = [], cum = [];
    let total = 0;
    sections.forEach((s, k) => {
      starts.push(blocks.length);
      for (let i = 0; i < s.n; i++) {
        blocks.push({ t: null, x: '', s: k });
        cum.push(total + (s.c * i) / s.n);     // about right until the words arrive
      }
      total += s.c;
    });

    const here = new Array(sections.length).fill(false);
    const pieces = [];                         // a promise for each piece asked for
    function piece(f) {
      if (!pieces[f]) {
        pieces[f] = get(String(f)).then((texts) => {
          let k = sections.findIndex((s) => s.f === f);
          if (texts.some((text, j) => !sections[k + j] || text.length !== sections[k + j].n)) throw new Error(`${work.id}/${f} is of another edition`);
          for (const text of texts) {
            let i = starts[k], n = sections.slice(0, k).reduce((a, s) => a + s.c, 0);
            for (const [t, x] of text) {
              blocks[i].t = t;
              blocks[i].x = x;
              cum[i++] = n;
              n += x.length;
            }
            here[k++] = true;
          }
        }).catch((e) => { pieces[f] = null; throw e; });
      }
      return pieces[f];
    }

    return {
      id: work.id, work, about: head.about, speakers: !!head.speakers, partTitles: !!head.partTitles, tpNote: head.tpNote || '',
      sections, blocks, starts, cum, total,
      has: (k) => here[k],
      need: (k) => piece(sections[k].f),
      // Fetches what is still missing, one piece at a time, beginning after the one being read.
      async keep(from) {
        const first = sections[from].f;
        for (let j = 0; j < head.pieces; j++) await piece((first + j) % head.pieces);
        if (cache && !whole && !full) await cache.put(mark(work.id), new Response(v)).catch(() => { /* full */ });
      },
    };
  }

  window.LitBook = { open, saved };
})();
