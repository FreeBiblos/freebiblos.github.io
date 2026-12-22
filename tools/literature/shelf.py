"""What every book definition uses: the Book record, and the steps the makers share."""
import re

from shape import (curl, flat, is_head, kind, marks, split_verse, stanzas, tidy_breaks, title_page, verse_lines)

GROUPS = [('faith', 'Christian classics'), ('novels', 'Novels'), ('stories', 'Stories and fables')]
SHELF = []

# Reasons check.py prints for the parts of a source that are not in the book.
CUT_CONTENTS = 'the printed contents list (the reader has its own)'
CUT_PICTURES = 'the caption of a picture (the books here have no pictures)'
CUT_PICTURE_LINE = 'a line about the pictures, which are not included'


class Book:
    """One book.

    id      for good: readers' places and reading logs are kept under it
    pg      the number of its source, or None when the maker reads its own files
    make    source blocks in, finished sections out
    cut     what check.py may find in the plain-text source and not in the book: (pattern, reason[, what is left])
    fix     words that differ on purpose: (source's, ours, reason)
    notes   pattern where the notes at the end of the plain-text source start (they are moved to where they are called)
    extra   words the book has and the plain-text source lacks: (words, where they come from)
    txt     a function that gives the plain-text source, when it is not simply pg<number>.txt
    mended  (in the rest of the record) 1 when correct() sets slips of the HTML file right; About this text says so
    caps_ok why some words are capitals in the plain-text source and not here (small capitals)
    """
    def __init__(self, id, pg, make, **meta):
        self.id, self.pg, self.make = id, pg, make
        self.cut = meta.pop('cut', [])
        self.fix = meta.pop('fix', [])
        self.notes = meta.pop('notes', None)
        self.caps_ok = meta.pop('caps_ok', '')
        self.txt = meta.pop('txt', None)
        self.extra = meta.pop('extra', [])
        self.meta = meta
        SHELF.append(self)


def heads(p):
    """A test for sectionise(): a heading whose words match p."""
    r = re.compile(p)
    return lambda w, b: is_head(b) and bool(r.search(w))


def contents(b):
    """A printed contents list or list of pictures: its heading, or the list itself."""
    w = flat(b['x']).lower().strip('.')
    if b['tag'] == 'table':
        return b['links'] > 3
    if b['tag'] == 'p' and b['links'] == 1 and re.match(r'^chapter [ivxl]+—', w):
        return True
    return 'toc' in b['cls'] or (is_head(b) or b['tag'] == 'p') and w in ('contents', 'illustrations')


def typed(raw, straight=False, apos=False, skip=None, kinds=None):
    """Source blocks to [type, words, block]. skip(b) drops one; kinds(b) names its type when kind() would not."""
    out = []
    for b in raw:
        if skip and skip(b):
            continue
        k = (kinds and kinds(b)) or kind(b)
        x = marks(b['x'])
        if b['tag'] == 'pre' and k == 'fn':
            x = re.sub(r'\s+', ' ', x).strip()
        elif b['tag'] == 'pre':
            for st in stanzas(verse_lines(x)):
                out.append([k, curl(st, apos) if straight or apos else st, b])
            continue
        x = x.strip(' ')
        if straight or apos:
            x = curl(x, apos)
        out.append([k, x, b])
    return out


LEAD = re.compile(r'^(_?\^?(?:(?:CHAPTER|Chapter|SECTION|STAVE|PART|BOOK)\s+[IVXLC\d]+[.—]*|[IVXLC]+\.?))(?:\s+|(?<=—))(\S.*)$', re.S)


def split_headings(sections):
    """'CHAPTER I. The Period' becomes the heading 'CHAPTER I.' and, under it, 'The Period'."""
    for s in sections:
        out = []
        for t, x in s['blocks']:
            m = LEAD.match(x) if t == 'h' and '\n' not in x else None
            if t == 'h' and '\n' in x:
                a, b = x.split('\n', 1)
            elif m:
                a, b = m.group(1), m.group(2)
            else:
                out.append([t, x])
                continue
            for mark in '_^':
                if a.count(mark) % 2:
                    a, b = a + mark, mark + b
            out += [['h', a], ['sub', b]]
        s['blocks'] = out
    return sections


def finish(sections):
    if sections[0]['title'] == 'Title Page' and sections[0]['blocks'][0][0] != 'tt':
        sections[0]['blocks'] = title_page(sections[0]['blocks'])
    split_headings(sections)
    for s in sections:
        s['blocks'] = [[t, x] for t, x in tidy_breaks(split_verse(s['blocks']))]
    return sections


def correct(raw, pairs):
    """Slips of the HTML file, set right after the plain-text file (or a printed copy): each must be there once or more."""
    for wrong, right in pairs:
        assert any(wrong in b['x'] for b in raw), wrong
        raw = [dict(b, x=b['x'].replace(wrong, right)) if wrong in b['x'] else b for b in raw]
    return raw


def index(raw, p):
    """The first block whose words match p."""
    return next(i for i, b in enumerate(raw) if re.search(p, flat(b['x'])))
