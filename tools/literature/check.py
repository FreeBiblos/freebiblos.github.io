#!/usr/bin/env python3
"""Compares every finished book with its source, word by word and mark by mark, and fails on any difference.

  python -I tools/literature/check.py              every book
  python -I tools/literature/check.py moby-dick    one book
  python -I tools/literature/check.py --table      every book, as the table in docs/classics-shelf.md

The books are built from the HTML files; this reads the plain-text file of the same text, which build.py never opens,
so a slip in the builder shows here. What is compared is what a reader gets: literature/books/<id>/*.json.

Every word and every punctuation mark must be there, in order. Only five things may differ, and each is printed:
  - passages the book definition says are left out (its `cut` list), each with its reason;
  - the few corrections in its `fix` list;
  - notes printed at the end of the source are compared with the notes under the paragraphs that call them;
  - words that are capitals in the plain-text file because the page has small capitals (`caps_ok`).
  - words added from another part of the source (`extra`), such as a title page only the HTML file has.
Not compared: straight or curved quotation marks, "--" or a dash, joined letters (Æneas, Aeneas), the number of dots in
an ellipsis, italics, spaces, line ends, and * * * breaks.
Exit code 1 when any book fails.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shelf import SHELF                                     # noqa: E402
import books_faith, books_novels, books_stories             # noqa: E401,E402,F401

ROOT = os.path.dirname(os.path.dirname(HERE))
SOURCES = os.path.join(HERE, 'sources')
OUT = os.path.join(ROOT, 'literature', 'books')

MARK = r'\[\d+[a-z]?\]|\{\d+[a-z]?\}|\[\*\]'                # how the sources call a note: [7], {7}, [*]


def source_text(book):
    if book.txt:
        return book.txt(SOURCES)
    t = open(os.path.join(SOURCES, f'pg{book.pg}.txt'), encoding='utf-8-sig').read().replace('\r', '')
    a = re.search(r'\*\*\* ?START OF TH[^\n]*\n', t).end()
    return t[a:re.search(r'\*\*\* ?END OF TH', t).start()]


def book_streams(book, apart):
    """The finished book as the reader gets it: its running words, its notes (when they were moved), the calls, and
    the sections whose size in book.json is not the size of their text."""
    folder = os.path.join(OUT, book.id)
    head = json.load(open(os.path.join(folder, 'book.json'), encoding='utf-8'))
    sections = []
    for k in range(head['pieces']):
        sections += json.load(open(os.path.join(folder, f'{k}.json'), encoding='utf-8'))
    assert len(sections) == len(head['sections']), f'{book.id}: sections do not match the contents list'
    main, notes, calls, wrong = [], [], [], []
    for row, blocks in zip(head['sections'], sections):
        if row['n'] != len(blocks) or row['c'] != sum(len(x) for _, x in blocks):
            wrong.append(row['title'])
        for t, x in blocks:
            if t == 'br':
                continue
            if t == 'fn':
                (notes if apart else main).append(re.sub(r'⟦[^⟧]*⟧', '', x))
                continue
            calls += re.findall(r'⟦([^⟧]*)⟧', x)
            main.append(re.sub(r'⟦[^⟧]*⟧', '', x))
    return head, '\n\n'.join(main), '\n\n'.join(notes), calls, wrong


def tokens(s):
    s = re.sub(r'\^\{([^}]*)\}', r'\1', s)                   # M^{rs}: raised letters in the plain-text file
    for a, b in (('“', '"'), ('”', '"'), ('‘', "'"), ('’', "'"), ('--', '—'), ('…', '...'), ('_', ''), ('^', ''), ('*', ''), ('\u200e', ''), ('\u200f', '')):
        s = s.replace(a, b)
    s = re.sub(r'\.\s*\.\s*\.[\s.]*', ' ... ', s)              # the dots of an ellipsis are not counted
    for a, b in (('æ', 'ae'), ('Æ', 'Ae'), ('œ', 'oe'), ('Œ', 'Oe')):      # joined letters, which some plain-text files split
        s = s.replace(a, b)
    return re.findall(r"\w+|[^\w\s]", s)


def differences(a, b):
    """Every place where the two differ: (index in a, words of a, words of b). Walks both and finds its footing again."""
    out, i, j = [], 0, 0
    fold = lambda t: t.casefold()
    A, B = [fold(x) for x in a], [fold(x) for x in b]
    while i < len(A) or j < len(B):
        if i < len(A) and j < len(B) and A[i] == B[j]:
            i += 1
            j += 1
            continue
        found = None
        for d in range(1, 6000):
            for x in range(0, d + 1):
                y = d - x
                if A[i + x:i + x + 6] == B[j + y:j + y + 6] and (len(A) - i - x >= 6 or len(A) - i - x == len(B) - j - y):
                    found = (x, y)
                    break
            if found:
                break
        x, y = found or (len(A) - i, len(B) - j)
        out.append((i, a[i:i + x], b[j:j + y]))
        i += x
        j += y
        if not found:
            break
    return out


def count(s):
    return len(re.findall(r'\S*\w\S*', s.replace('--', ' ').replace('—', ' ')))


def check(book, say):
    text = source_text(book)
    ok, left_out = True, []
    for rule in book.cut:
        pattern, reason, stays = (*rule, '')[:3]
        n = [0, 0]

        def drop(m):
            n[0] += 1
            n[1] += count(m.group(0)) - count(m.expand(stays))
            return m.expand(stays)
        text = re.sub(pattern, drop, text, flags=re.M | re.S)
        if not n[0]:
            ok = False
            say(f'  ! nothing in the source matches the rule for {reason}')
        left_out.append((n[1], reason))
    note_text = ''
    if book.notes:
        m = re.search(book.notes, text, re.M)
        text, note_text = text[:m.start()], text[m.end():]
        note_text = re.sub(r'^ ?(\d+) \(return\)\n\[ ?(.*?)\]\s*$', r'\2', note_text, flags=re.M | re.S)
        note_text = re.sub(r'^\[(\d+): (.*?)\]\s*$', r'\2', note_text, flags=re.M | re.S)
        note_text = re.sub(MARK, '', note_text)
    head, ours, our_notes, our_calls, wrong_size = book_streams(book, bool(book.notes))
    if wrong_size:
        ok = False
        say(f'  ! sizes in book.json do not fit the text of: {", ".join(wrong_size[:5])}')
    for words_, reason in book.extra:
        if words_ not in ours:
            ok = False
            say(f'  ! not in the book: {words_[:60]}')
        ours = ours.replace(words_, '', 1)
        say(f'       added, {count(words_)} words: {reason}')
    mark = book.meta.get('mark', MARK)
    calls = [re.sub(r'\W', '', m) or '*' for m in re.findall(mark, text)]
    text = re.sub(mark, '', text)
    if book.notes and (len(calls) != len(our_calls) if book.meta.get('signs') else calls != our_calls):
        ok = False
        say(f'  ! notes called: {len(calls)} in the source, {len(our_calls)} in the book')
    for wrong, right, reason in book.fix:
        if wrong not in text:
            ok = False
            say(f'  ! nothing in the source to correct: {wrong}')
        text = text.replace(wrong, right)
    capitals = words = 0
    for name, a, b in (('text', text, ours), ('notes', note_text, our_notes)):
        A, B = tokens(a), tokens(b)
        words += count(b)
        diff = differences(A, B)
        for i, x, y in diff[:12]:
            say(f'  ! {name}: … {" ".join(A[max(0, i - 6):i])} | source: {" ".join(x)[:200]!r} | book: {" ".join(y)[:200]!r}')
        if len(diff) > 12:
            say(f'  ! and {len(diff) - 12} more places')
        if diff:
            ok = False
        else:
            changed = [(x, y) for x, y in zip(A, B) if x != y]
            capitals += len(changed)
            if changed and not book.caps_ok:
                ok = False
                say(f'  ! capitals differ in {len(changed)} words: {changed[:12]}')
    result = {'id': book.id, 'title': head['title'], 'words': words, 'left_out': left_out, 'capitals': capitals, 'notes': len(our_calls),
              'fixes': book.fix, 'ok': ok, 'sections': len(head['sections'])}
    say(f'{"ok  " if ok else "FAIL"} {book.id}: {words:,} words, every one in its place' if ok else f'FAIL {book.id}')
    for n, reason in left_out:
        say(f'       left out, {n:,} words: {reason}')
    for wrong, right, reason in book.fix:
        say(f'       corrected: {wrong} to {right} ({reason})')
    if capitals:
        say(f'       {capitals} words in {book.caps_ok}')
    if book.notes:
        say(f'       {len(our_calls)} notes moved from the end to the paragraphs that call them')
    return result


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    table = '--table' in sys.argv
    results = [check(b, (lambda s: None) if table else print) for b in SHELF if not args or b.id in args]
    if table:
        for r in results:
            out = '; '.join(f'{why} ({n:,})' for n, why in r['left_out']) or 'nothing'
            print(f'| {r["title"]} | {"passes" if r["ok"] else "FAILS"} | {r["words"]:,} | {out} |')
    bad = [r['id'] for r in results if not r['ok']]
    print(f'\n{len(results) - len(bad)} of {len(results)} books match their sources.' + (f' Failing: {", ".join(bad)}' if bad else ''))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
