"""Turns a Project Gutenberg HTML file into a flat list of blocks, in reading order.

Each block is a dict:
  tag   h1..h6, p, pre, hr, table, li, text (loose words outside a paragraph)
  cls   the classes on the element itself
  anc   the tags and classes of everything it sits inside
  x     its words: _italics_ between underscores, a line break as \n, footnote marks as [1]

Page numbers, pictures and links are dropped; nothing else is. The licence and header that wrap the
book (class pg-boilerplate) are cut off here, so no book on the shelf carries them.
"""
import re
from bs4 import BeautifulSoup, NavigableString, Comment, Tag

BLOCKS = {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'hr', 'table', 'li', 'dt', 'dd'}
BOXES = {'div', 'body', 'section', 'blockquote', 'ul', 'ol', 'dl', 'center', 'article', 'header', 'footer', 'figure', 'figcaption'}
DROP_CLASS = {'pagenum', 'indexpageno', 'pageno', 'GutSmall-page', 'pg-boilerplate'}
I_ON, I_OFF = '\ue000', '\ue001'      # italics, turned into underscores once a block is whole
SC_ON, SC_OFF = '\ue002', '\ue003'    # small capitals


def classes(el):
    c = el.get('class') or []
    return set(c if isinstance(c, list) else c.split())


def inline(el, pre=False):
    out = []
    for n in el.children:
        if isinstance(n, Comment):
            continue
        if isinstance(n, NavigableString):
            s = str(n)
            out.append(s if pre else re.sub(r'[ \t\r\n]+', ' ', s))
            continue
        cl = classes(n)
        if cl & DROP_CLASS or n.name in ('img', 'script', 'style'):
            continue
        if n.name == 'br':
            out.append('\n')
            continue
        s = inline(n, pre)
        if n.name in ('i', 'em', 'cite') or 'italic' in cl:
            s = I_ON + s + I_OFF
        elif cl & {'smcap', 'sc', 'caps'}:
            s = SC_ON + s + SC_OFF
        out.append(s)
    return ''.join(out)


def tidy(s, pre=False):
    s = s.replace('\u200b', '').replace('\ufeff', '').replace('\u00ad', '')
    s = s.replace('\u00a0', ' ').replace('\u2002', ' ').replace('\u2003', ' ').replace('\u2009', ' ')
    if not pre:
        s = re.sub(r'[ \t]+', ' ', s)
    s = '\n'.join(l.rstrip() if pre else l.strip() for l in s.split('\n'))
    s = re.sub(r'\n{2,}', '\n', s) if not pre else s
    return s.strip('\n') if pre else s.strip()


def italics(s):
    """Private marks to underscores: balanced on every line, no spaces just inside them."""
    out, depth = [], 0
    for line in s.split('\n'):
        t, on, buf = '', depth > 0, ''
        def flush():
            nonlocal t, buf
            if buf:
                core = buf.strip(' ')
                lead, trail = buf[:len(buf) - len(buf.lstrip(' '))], buf[len(buf.rstrip(' ')):]
                t += buf if not core else lead + '_' + core + '_' + trail
            buf = ''
        for c in line:
            if c == I_ON:
                depth += 1
                on = True
            elif c == I_OFF:
                depth -= 1
                if depth == 0:
                    flush()
                    on = False
            elif on:
                buf += c
            else:
                t += c
        flush()
        out.append(t)
    s = '\n'.join(out)
    return s.replace('__', '')      # two italic runs that touch are one run


def table_text(t):
    rows = []
    for tr in t.find_all('tr'):
        cells = [tidy(inline(td)).replace('\n', ' ') for td in tr.find_all(['td', 'th'])]
        if any(cells):
            rows.append('\t'.join(cells))
    return '\n'.join(rows)


def flatten(html_path):
    soup = BeautifulSoup(open(html_path, encoding='utf-8').read(), 'lxml')
    body = soup.body
    for b in body.select('.pg-boilerplate'):
        b.extract()
    out = []

    def emit(tag, el, anc, x, links=0):
        x = italics(x)
        if x or tag == 'hr':
            out.append({'tag': tag, 'cls': classes(el), 'anc': frozenset(anc), 'x': x, 'links': links,
                        'id': el.get('id') or ''})

    def walk(el, anc):
        loose = []

        def flush():
            s = tidy(''.join(loose))
            loose.clear()
            if s:
                emit('text', el, anc, s)
        for n in el.children:
            if isinstance(n, Comment):
                continue
            if isinstance(n, NavigableString):
                loose.append(re.sub(r'\s+', ' ', str(n)))
                continue
            cl = classes(n)
            if cl & DROP_CLASS or n.name in ('img', 'script', 'style'):
                continue
            here = anc | {el.name} | classes(el)
            if n.name in BLOCKS:
                flush()
                if n.name == 'hr':
                    emit('hr', n, here, '')
                elif n.name == 'table':
                    emit('table', n, here, table_text(n), len(n.find_all('a')))
                else:
                    pre = n.name == 'pre'
                    emit(n.name, n, here, tidy(inline(n, pre), pre), len(n.find_all('a', href=True)))
            elif n.name in BOXES or n.find(list(BLOCKS)):
                flush()
                walk(n, here)
            elif n.name == 'br':
                loose.append('\n')
            else:
                wrap = Tag(name='span')
                s = inline(n)
                if n.name in ('i', 'em', 'cite'):
                    s = I_ON + s + I_OFF
                elif 'smcap' in cl:
                    s = SC_ON + s + SC_OFF
                loose.append(s)
        flush()
    walk(body, frozenset())
    return out
