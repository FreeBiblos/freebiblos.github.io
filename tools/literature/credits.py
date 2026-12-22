#!/usr/bin/env python3
"""Writes Classic Books' credits page, literature/credits/index.html, from the books' own data.

  python -I tools/literature/credits.py           write the page (build.py does it too, after the catalogue)
  python -I tools/literature/credits.py --check   change nothing; exit code 1 when the page is not what it would write

Nothing about a book is typed here. Its title, author, year and translator or editor are the catalogue's
(literature/catalog.js); its edition, source and rights are the paragraphs of its own "About this text"
(literature/books/<id>/book.json). Both come from the book definitions, books_*.py. The words around the list are in
credits.html.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHELF = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'literature')
PAGE = os.path.join(SHELF, 'credits', 'index.html')
# Names that are linked wherever a book's own words have them.
LINKS = {'Text Creation Partnership': 'https://textcreationpartnership.org/'}

esc = lambda s: html.escape(s, quote=True)


def catalogue():
    src = open(os.path.join(SHELF, 'catalog.js'), encoding='utf-8').read()
    groups = json.loads(re.search(r'window\.LIT_GROUPS = (.*);', src).group(1))
    books = [json.loads(line.rstrip(',')) for line in re.findall(r'^  (\{.*\},?)$', src, re.M)]
    return groups, books


def entry(b):
    about = json.load(open(os.path.join(SHELF, 'books', b['id'], 'book.json'), encoding='utf-8'))['about']
    paragraphs = re.findall(r'<p>(.*?)</p>', about, re.S)
    source = [p for p in paragraphs if re.match(r'<b>The (text|First Part|Second Part)\b', p)]
    rights = [p for p in paragraphs if p.startswith('<b>Rights.</b>')]
    assert source and len(rights) == 1, b['id']
    source = [re.sub(r'</?b>', '', p) for p in source]
    linked = 0
    for k, p in enumerate(source):
        p, n = re.subn(r'eBook #(\d+)', r'<a href="https://www.gutenberg.org/ebooks/\1">eBook \1</a>', p)
        linked += n
        for name, url in LINKS.items():
            p = p.replace(name, f'<a href="{url}">{name}</a>')
        source[k] = p
    assert linked, (b['id'], 'no source with a number')
    who = f'{b["author"]}, {b["year"]}.' + (f' {b["by"]}.' if b['by'] else '')
    lines = ''.join(f'<span class="c">{p}</span>' for p in source)
    rights = rights[0].replace('<b>Rights.</b>', '').strip()
    return (f'<li id="{esc(b["id"])}"><span class="t"><a href="../#{esc(b["id"])}">{esc(b["title"])}</a></span>'
            f'<span class="l">{esc(who)}</span>{lines}<span class="n">{rights}</span></li>')


def text():
    groups, books = catalogue()
    out = []
    for g, name in groups:
        rows = [entry(b) for b in books if b['group'] == g]
        out.append(f'  <h3>{esc(name)}</h3>\n  <ul class="credits">\n' + '\n'.join(rows) + '\n  </ul>')
    page = open(os.path.join(HERE, 'credits.html'), encoding='utf-8').read()
    assert page.count('{{BOOKS}}') == 1
    page = page.replace('{{BOOKS}}', '\n'.join(out))
    assert page.count('<span class="t"><a href="../#') == len(books)
    return page, len(books)


def main():
    page, n = text()
    if '--check' in sys.argv:
        same = os.path.exists(PAGE) and open(PAGE, encoding='utf-8').read() == page
        print(f'credits: {n} books, ' + ('the page is up to date' if same else 'THE PAGE IS NOT what the books say: run credits.py'))
        sys.exit(0 if same else 1)
    with open(PAGE, 'wb') as f:
        f.write(page.encode('utf-8'))
    print(f'credits/index.html: {n} books')


if __name__ == '__main__':
    main()
