#!/usr/bin/env python3
"""Builds the shelf of Classic Books from the public-domain sources in tools/literature/sources/.

  python -I tools/literature/fetch.py            download the sources (official mirror, checked by SHA-256)
  python -I tools/literature/build.py            build every book, then the catalogue
  python -I tools/literature/build.py moby-dick  build one book, and the catalogue
  python -I tools/literature/check.py            compare every finished book with its source, word by word

Writes literature/books/<id>/book.json (the contents list, the sizes and "About this text"), literature/books/<id>/0.json,
1.json ... (the text, whole sections, in pieces of about 120 KB), literature/catalog.js (the shelf) and
literature/credits/index.html (credits.py).
Needs Python 3.10 with beautifulsoup4 and lxml.
"""
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from parse import flatten                                   # noqa: E402
from shelf import GROUPS, SHELF                             # noqa: E402
import credits as credits_page                               # noqa: E402
import books_faith, books_novels, books_stories             # noqa: E401,E402,F401  (each puts its books on SHELF)

ROOT = os.path.dirname(os.path.dirname(HERE))
SOURCES = os.path.join(HERE, 'sources')
OUT = os.path.join(ROOT, 'literature', 'books')
PIECE = 120_000                                             # characters of JSON in a piece, about
KNOWN = {'p', 'v', 'vc', 'h', 'sub', 'pt', 'a', 'q', 'c', 'sig', 'n', 'fn', 'tp', 'tt', 'num', 'tb', 'br'}

WHAT_CHANGED = ('<p><b>What was changed:</b> layout only. The words, the spelling and the punctuation are the source’s; a program compared '
                'them with it word by word. Straight quotation marks are printed as curved ones. The contents list is this reader’s.</p>')
MEANINGS = ('<p>Word meanings come from the free Dictionary API (Wiktionary), with links to Webster’s 1828 dictionary.</p>')


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def words(blocks):
    return sum(len(re.findall(r'\S*\w\S*', re.sub(r'⟦[^⟧]*⟧', '', x).replace('—', ' '))) for t, x in blocks if t != 'br')


def sections_of(book):
    if book.pg is None:
        return book.make(SOURCES)
    return book.make(flatten(os.path.join(SOURCES, f'pg{book.pg}-images.html')))


def sound(book, sections):
    """What the reader relies on: known types, no empty blocks, italics and small capitals balanced on every line."""
    for s in sections:
        assert s['title'] and s['blocks'], (book.id, s['title'])
        for t, x in s['blocks']:
            where = (book.id, s['title'], t, x[:90])
            assert t in KNOWN and x.strip(), where
            assert not re.search('[\ue000-\ue003]', x), where
            assert 'Gutenberg' not in x, where
            for line in (x.split('\n') if t in ('v', 'vc') else [x]):
                assert line.count('_') % 2 == 0 and line.count('^') % 2 == 0, where


def write(book):
    sections = sections_of(book)
    sound(book, sections)
    m = book.meta
    pieces, cur, size, rows = [], [], 0, []
    for s in sections:
        d = len(dump(s['blocks']))
        if cur and size + d > PIECE:
            pieces.append(cur)
            cur, size = [], 0
        cur.append(s['blocks'])
        size += d
        rows.append({'part': s['part'], 'title': s['title'], 'n': len(s['blocks']), 'c': sum(len(x) for _, x in s['blocks']),
                     'w': words(s['blocks']), 'f': len(pieces)})
    pieces.append(cur)
    texts = [dump(p) for p in pieces]
    changed = WHAT_CHANGED.replace(' The contents list is', ' A few slips of the transcription are set right. The contents list is') if m.get('mended') else WHAT_CHANGED
    about = m['about'] + ('' if m.get('whole_about') else '\n' + changed) + f'\n<p><b>Rights.</b> {m["rights"]}</p>\n' + MEANINGS
    version = hashlib.sha256('\n'.join(texts + [dump(rows), about]).encode('utf-8')).hexdigest()[:10]
    head = {'id': book.id, 'v': version, 'title': m['title'], 'author': m['author'], 'year': m['year'],
            'words': sum(r['w'] for r in rows), 'pieces': len(texts), **m.get('reader', {}), 'sections': rows, 'about': about}
    folder = os.path.join(OUT, book.id)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    total = 0
    for name, body in [('book.json', dump(head))] + [(f'{k}.json', t) for k, t in enumerate(texts)]:
        raw = body.encode('utf-8')
        total += len(raw)
        with open(os.path.join(folder, name), 'wb') as f:
            f.write(raw)
    print(f'{book.id:36}{len(rows):4} sections{head["words"]:9,} words{len(texts):4} pieces{total / 1024:8,.0f} KB')


def catalog():
    """literature/catalog.js: one line a book, by group and then by title."""
    order = {g: k for k, (g, _) in enumerate(GROUPS)}
    rows = []

    def place(b):
        return order[b.meta['group']], re.sub(r'^(the|a|an) ', '', b.meta['short'].lower().replace('æ', 'ae'))
    for b in sorted(SHELF, key=place):
        folder = os.path.join(OUT, b.id)
        head = json.load(open(os.path.join(folder, 'book.json'), encoding='utf-8'))
        m = b.meta
        rows.append({'id': b.id, 'title': m['title'], 'short': m['short'], 'author': m['author'], 'year': m['year'], 'by': m.get('by', ''),
                     'group': m['group'], 'cover': list(m['cover']), 'desc': m['desc'], 'parts': len(head['sections']), 'words': head['words'],
                     'pieces': head['pieces'], 'kb': round(sum(os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder)) / 1024),
                     'v': head['v']})
    body = ('// The shelf of Classic Books. Made by tools/literature/build.py: edit the book definitions there, not this file.\n'
            '// id: for good (places and reading logs are kept under it). parts: entries in the contents list. words: in the whole book.\n'
            f'window.LIT_GROUPS = {dump([list(g) for g in GROUPS])};\n'
            'window.LIT_CATALOG = [\n' + ''.join('  ' + dump(r) + ',\n' for r in rows) + '];\n')
    with open(os.path.join(ROOT, 'literature', 'catalog.js'), 'wb') as f:
        f.write(body.encode('utf-8'))
    print(f'catalog.js: {len(rows)} books, {sum(r["words"] for r in rows):,} words, {sum(r["kb"] for r in rows) / 1024:.1f} MB')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    want = set(sys.argv[1:])
    unknown = want - {b.id for b in SHELF}
    if unknown:
        sys.exit(f'No such book: {", ".join(sorted(unknown))}')
    for b in SHELF:
        if not want or b.id in want:
            write(b)
    catalog()
    credits_page.main()


if __name__ == '__main__':
    main()
