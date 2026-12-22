#!/usr/bin/env python3
"""How much of a finished book is also in the scanned text of an old printing: used to show that a translation is the old
one, when its transcription was made from a later book.

  python -I tools/literature/compare_printing.py thoughts-pascal ia-thoughts-trotter-1910_djvu.txt

Counts the words of the book that stand in a run of five words also found in the scan. Scans misread letters, so an
identical text comes out at about 97 to 99 percent; the longest runs not found are printed to be looked at.
"""
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
BOOKS = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'literature', 'books')
RUN = 5


def words(s):
    return re.findall(r'[a-z]+', unicodedata.normalize('NFKD', s.lower().replace('æ', 'ae').replace('œ', 'oe')))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    book, scan = sys.argv[1:3]
    old = words(re.sub(r'-\s*\n\s*', '', open(os.path.join(HERE, 'sources', scan), encoding='utf-8', errors='replace').read()))
    seen = {tuple(old[i:i + RUN]) for i in range(len(old) - RUN + 1)}
    head = json.load(open(os.path.join(BOOKS, book, 'book.json'), encoding='utf-8'))
    sections = [s for k in range(head['pieces']) for s in json.load(open(os.path.join(BOOKS, book, f'{k}.json'), encoding='utf-8'))]
    total = same = 0
    for row, blocks in zip(head['sections'], sections):
        w = words(' '.join(x for t, x in blocks if t in ('p', 'q', 'v', 'vc')))
        hit = [False] * len(w)
        for i in range(len(w) - RUN + 1):
            if tuple(w[i:i + RUN]) in seen:
                hit[i:i + RUN] = [True] * RUN
        total += len(w)
        same += sum(hit)
        missing = sorted((m.group(0) for m in re.finditer(r'0+', ''.join('1' if h else '0' for h in hit))), key=len)
        longest = re.search(missing[-1], ''.join('1' if h else '0' for h in hit)) if missing else None
        print(f'{row["title"][:50]:52}{sum(hit) / max(1, len(w)):6.1%}   ' + (' '.join(w[longest.start():longest.end()])[:110] if longest else ''))
    print(f'{same / total:.1%} of {total:,} words')


if __name__ == '__main__':
    main()
