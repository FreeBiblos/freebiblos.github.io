"""Shared steps that turn a flat list of source blocks (parse.py) into a finished book.

A finished book is a list of sections, each {'part', 'title', 'blocks'}; a block is [type, words]:
  p    paragraph                 v    verse, one line per \n        vc   the same verse going on
  h    heading                   sub  second line of a heading      pt   heading of a part or volume
  a    a chapter's summary       q    a letter or a quoted passage  c    centred line(s)
  sig  signature, set right      n    margin note (Bunyan's)        fn   footnote, set where it is called
  tp   title page                tt   its title                     num  a numbered thought
  tb   table: rows \n, cells \t  br   a break in the text (* * *)
Inside the words: _italics_, ^small capitals^, and ⟦1⟧ where a footnote is called.

Nothing here changes a word. Straight quotation marks become curved ones where the transcription
used straight ones (curl); check.py proves that the words and the punctuation are the source's own.
"""
import re

from parse import I_ON, SC_ON, SC_OFF

HEAD = re.compile(r'^h[1-6]$')


def is_head(b):
    return bool(HEAD.match(b['tag']) or any(HEAD.match(c) for c in b['cls']))


def flat(s):
    """The bare words of a block: no marks, one line."""
    return re.sub(r'\s+', ' ', re.sub(r'[_^\ue002\ue003]|⟦[^⟧]*⟧', '', s)).strip()


# ---------- Contents titles ----------
SMALL = {'a', 'an', 'the', 'of', 'and', 'in', 'on', 'at', 'to', 'for', 'with', 'by', 'from', 'or', 'nor', 'but', 'as', 'into', 'upon'}
ROMAN = re.compile(r'^[IVXLC]+[.:]?$')


def title_case(s):
    """ALL CAPITALS to Title Case, for the contents list only (the heading in the text stays as printed)."""
    letters = [c for c in s if c.isalpha()]
    if not letters or sum(c.isupper() for c in letters) / len(letters) < 0.8:
        return s
    out, fresh, prev = [], True, ''
    for w in re.split(r'(\s+|—|-)', s):
        if not w.strip() or w in ('—', '-'):
            out.append(w)
            fresh = fresh or w == '—'
            continue
        core = w.strip('.,;:!?()“”‘’"\'')
        numeral = ROMAN.match(core) and (not prev or prev in ('CHAPTER', 'BOOK', 'PART', 'VOLUME', 'SECTION', 'STAVE', 'VOL', 'ARTICLE'))
        if numeral:
            out.append(w)
        elif core.lower() in SMALL and not fresh:
            out.append(w.lower())
        else:
            low = w.lower()
            k = next((i for i, c in enumerate(low) if c.isalpha()), 0)
            out.append(low[:k] + low[k:k + 1].upper() + low[k + 1:])
        fresh = bool(re.search(r'[.:!?]$', w)) or w == '—'
        prev = core
    return ''.join(out)


def toc(s):
    s = title_case(flat(s))
    s = re.sub(r'^(CHAPTER|BOOK|PART|SECTION|STAVE|VOLUME)\b', lambda m: m.group(1).title(), s)
    s = re.sub(r'\.—\s*', '. ', s)
    s = re.sub(r'^(Part) (ONE|TWO|THREE|FOUR|FIVE|SIX)—', lambda m: f'{m.group(1)} {m.group(2).title()}. ', s)
    s = re.sub(r'^([IVXLC]+) (?=[A-Z])', r'\1. ', s) if re.match(r'^[IVXLC]+ [A-Z][a-z]', s) else s
    s = re.sub(r'^((?:Chapter|Book|Part|Volume|Section|Stave|Vol\.) [IVXLC\d]+)(?:[.—:]+\s*|\s+)(?=\S)', r'\1. ', s, flags=re.I)
    return re.sub(r'(?<![.])\.$', '', s).strip()


# ---------- Quotation marks ----------
ELIDED = {'tis', 'twas', 'twere', 'twill', 'twould', 'twixt', 'em', 'gainst', 'till', 'scape', 'neath', 'bout', 'un',
          't', 's', 'd', 'll', 're', 've', 'cause', 'midst', 'mongst', 'tother', 'fore', 'gan', 'ere', 'sdeath', 'faith', 'prentice', 'tisn'}


def curl(s, apostrophes_only=False):
    """Straight quotation marks to curved ones. Underscores and small-capital marks are looked through."""
    skip = '_^\ue002\ue003'
    n = len(s)

    def near(i, d):
        i += d
        while 0 <= i < n and s[i] in skip:
            i += d
        return s[i] if 0 <= i < n else ''
    out, open_ = [], False
    for i, c in enumerate(s):
        if c == '"':
            p, q = near(i, -1), near(i, 1)
            pq = out[-1] if out else ''
            before_space = p == '' or p.isspace() or p in '([' or (p == "'" and pq == '‘')
            after_space = q == '' or q.isspace() or q in '.,;:!?)]'
            if p in ('—', '-'):
                opens = not after_space and not (open_ and q in '—')
                opens = opens and not (open_ and q == '')
            else:
                opens = before_space and not (q == '' or q.isspace())
            open_ = opens
            out.append('“' if opens else '”')
        elif c == "'":
            p, q = near(i, -1), near(i, 1)
            if apostrophes_only or p.isalnum() or q == '' or q.isspace():
                out.append('’')
            elif p == '' or p.isspace() or p in '(["—-':
                word = re.match(r"[A-Za-z]*", s[i + 1:].lstrip('_^')).group(0).lower()
                out.append('’' if word in ELIDED or q.isdigit() else '‘')
            else:
                out.append('’')
        else:
            out.append(c)
    return ''.join(out)


# ---------- Verse ----------
def verse_lines(x, numbers=False):
    """Lines of a preformatted poem: line numbers at the right taken out, extra indent kept as em spaces."""
    lines = x.split('\n')
    if numbers:
        lines = [re.sub(r'\s{3,}\d+\s*$', '', l) for l in lines]
    pads = [len(l) - len(l.lstrip(' _')) for l in lines if l.strip()]
    base = min(pads) if pads else 0
    out = []
    for l in lines:
        if not l.strip():
            out.append('')
            continue
        pad = len(l) - len(l.lstrip(' _')) - base
        out.append('\u2003' * min(6, (pad + 1) // 3) + re.sub(r' {2,}', ' ', l.strip()))
    return out


def stanzas(lines):
    out, cur = [], []
    for l in lines + ['']:
        if l.strip():
            cur.append(l)
        elif cur:
            out.append('\n'.join(cur))
            cur = []
    return out


def split_verse(blocks, every=10):
    """Long runs of verse in blocks of ten lines, so a reader's place is kept closely."""
    out = []
    for t, x in blocks:
        lines = x.split('\n')
        if t != 'v' or len(lines) <= every + 4:
            out.append([t, x])
            continue
        k = 0
        while k < len(lines):
            end = len(lines) if len(lines) - k <= every + 4 else k + every
            out.append(['v' if k == 0 else 'vc', '\n'.join(lines[k:end])])
            k = end
    return out


# ---------- Block types ----------
def kind(b):
    c, a, tag = b['cls'], b['anc'], b['tag']
    if tag == 'hr':
        return 'br'
    if is_head(b):
        return 'h'
    if tag == 'table':
        return 'tb'
    if 'footnote' in c or 'footnote' in a:
        return 'fn'
    if c & {'right', 'r', 'rt'}:
        return 'sig'
    if c & {'center', 'c', 'caption'}:
        return 'c'
    if 'poem' in c or 'poem' in a or 'stanza' in c or tag == 'pre':
        return 'v' if tag == 'pre' or max(len(l) for l in b['x'].split('\n')) <= 90 else 'q'
    if c & {'letter', 'letter2'} or a & {'blockquote', 'blockquot', 'blkquot', 'letter'}:
        return 'q'
    return 'q' if '\n' in b['x'] else 'p'


def marks(s):
    """Small capitals to ^...^, line by line."""
    out, on = [], False
    for line in s.split('\n'):
        t = '^' if on else ''
        for ch in line:
            if ch == SC_ON:
                on = True
                t += '^'
            elif ch == SC_OFF:
                on = False
                t += '^'
            else:
                t += ch
        if on:
            t += '^'
        out.append(t)
    s = '\n'.join(out).replace('^^', '')
    s = re.sub(r'\^(\s*)\^', r'\1', s)
    return re.sub(r'\^( *)([^^\n]*?)( *)\^', r'\1^\2^\3', s)


def heading(b):
    """A heading's lines: the first is the heading, the rest its second line(s)."""
    lines = b['x'].split('\n')
    m = re.match(r'^(_?(?:CHAPTER|Chapter) [IVXLC\d]+\.?)(?:—_?|\s+)(.+)$', lines[0]) if len(lines) == 1 else None
    return lines, m


def sectionise(blocks, levels, front='Title Page', join=False):
    """Cut the typed blocks into sections.

    blocks  [[type, words, source block], ...]
    levels  [(name, test)]: name 'part' or 'sec'; test(words, block) gives the contents title, True (use the
            heading's own words) or None. The first that answers wins.
    join    add the headings that follow a section's heading to its contents title.
    Everything before the first section is the front matter, set as a title page.
    """
    sections, part, pending = [], '', []
    front_blocks = []
    cur = None
    for i, (t, x, b) in enumerate(blocks):
        hit = None
        if t in ('h', 'c', 'pt'):
            for name, test in levels:
                r = test(flat(x), b)
                if r:
                    hit = (name, toc(x) if r is True else r)
                    break
        if hit and hit[0] == 'part':
            part = hit[1]
            pending.append(['pt', x])
            cur = None
            continue
        if hit:
            title = hit[1]
            if join:
                j = i + 1
                while j < len(blocks) and blocks[j][0] in ('h', 'c', 'br') and not any(n == 'sec' and f(flat(blocks[j][1]), blocks[j][2]) for n, f in levels):
                    if blocks[j][0] != 'br':
                        title += '. ' + toc(blocks[j][1])
                        break
                    j += 1
            cur = {'part': part, 'title': title, 'blocks': pending + [[t, x]]}
            pending = []
            sections.append(cur)
        elif cur is None:
            (pending if sections or part else front_blocks).append([t, x])
        else:
            cur['blocks'].append([t, x])
    if front_blocks:
        sections.insert(0, {'part': '', 'title': front, 'blocks': front_blocks})
    assert not pending, pending
    return sections


def title_page(blocks):
    """The words of the title page, line for line: the title large, the rest centred under it."""
    out = [['tt', blocks[0][1]]]
    rest = '\n'.join(x for t, x in blocks[1:] if t != 'br')
    if rest:
        out.append(['tp', rest])
    return out


def tidy_breaks(blocks):
    """A break (* * *) belongs between two passages, not beside a heading or at either end."""
    out = []
    text = {'p', 'v', 'vc', 'q', 'sig', 'fn', 'tb', 'c', 'n', 'num'}
    for i, b in enumerate(blocks):
        if b[0] == 'br':
            nxt = next((x for x in blocks[i + 1:] if x[0] != 'br'), None)
            if not out or out[-1][0] not in text or nxt is None or nxt[0] not in text:
                continue
            b = ['br', '* * *']
        out.append(b)
    return out


def place_notes(sections, notes, signs=False):
    """Each note goes right under the paragraph that calls it, as at the foot of a printed page.
    signs: call them * and † instead of the source's numbers (page numbers of an edition mean nothing here)."""
    left = dict(notes)
    for s in sections:
        out = []
        for t, x in s['blocks']:
            here = []

            def sub(m):
                k = m.group(1)
                if k in left:
                    here.append((k, '*†‡'[len(here)] if signs else k))
                    return f'⟦{here[-1][1]}⟧'
                return m.group(0)
            x = re.sub(r' ?\[(\d+[a-z]?)\]', sub, x)
            out.append([t, x])
            for k, sign in here:
                out.append(['fn', f'⟦{sign}⟧ {left.pop(k)}'])
        s['blocks'] = out
    assert not left, f'notes never called: {list(left)}'
