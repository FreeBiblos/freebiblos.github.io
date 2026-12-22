"""Classic Books: stories and fables."""
import re

from books_novels import end_notes
from shape import flat, is_head, place_notes, sectionise
from shelf import CUT_CONTENTS, Book, contents, finish, heads, typed


AS_HTML = 'as in the HTML file of the first edition'


# ---------- Dickens ----------
def carol(raw):
    raw = raw[next(i for i, b in enumerate(raw) if b['tag'] == 'h1'):]
    captions = {'Marley’s Ghost', 'Mr. Fezziwig’s Ball', 'Scrooge’s Third Visitor', 'The Last of the Spirits', 'WITH ILLUSTRATIONS BY JOHN LEECH'}

    def kinds(b):
        if b['tag'] == 'table':
            return 'v'
        if b['cls'] & {'preface1', 'preface2'}:
            return 'sig'
    b = typed(raw, skip=lambda b: contents(b) or b['cls'] & {'contents', 'illus'} or flat(b['x']) in captions, kinds=kinds)
    for x in b:
        if x[0] == 'v':
            x[1] = x[1].replace('gentleman! May', 'gentleman!\nMay')
    s = sectionise(b, [('sec', heads(r'^(PREFACE|STAVE \w+\.)$'))], join=True)
    for q in s[1:]:
        if q['title'].startswith('Preface'):
            q['title'] = 'Preface'
        for blk in q['blocks'][1:]:
            if blk[0] == 'h':
                blk[0] = 'sub'
    return finish(s)


Book('a-christmas-carol', 46, carol,
     title='A Christmas Carol', short='A Christmas Carol', author='Charles Dickens', year='1843', group='stories',
     cover=('A Christmas Carol', 'Charles Dickens'),
     desc='On Christmas Eve the miser Scrooge is visited by his old partner’s ghost and by three spirits.',
     about='''<p><b>What you are reading.</b> The whole story, in its five “staves”, with Dickens’s preface, first published in December 1843.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #46, by Jose Menendez and David Widger) of the first edition, which John Leech illustrated.</p>
<p><b>Left out:</b> the pictures, their captions and the list of them.</p>''',
     rights='Dickens published the story in 1843, so it is in the public domain in the United States.',
     caps_ok='small capitals at the start of each stave and the author’s name on the title page',
     cut=[(r'^ *CONTENTS\s.*?(?=^STAVE I: )', CUT_CONTENTS)],
     fix=[('grind-stone', 'grindstone', AS_HTML)] + [(a, b, AS_HTML) for a, b in (
         ("STAVE I:  MARLEY'S GHOST", "STAVE ONE. MARLEY'S GHOST."), ('STAVE II:  THE FIRST OF THE THREE SPIRITS', 'STAVE TWO. THE FIRST OF THE THREE SPIRITS.'),
         ('STAVE III:  THE SECOND OF THE THREE SPIRITS', 'STAVE THREE. THE SECOND OF THE THREE SPIRITS.'),
         ('STAVE IV:  THE LAST OF THE SPIRITS', 'STAVE FOUR. THE LAST OF THE SPIRITS.'), ('STAVE V:  THE END OF IT', 'STAVE FIVE. THE END OF IT.'))])


# ---------- Conan Doyle ----------
def holmes(raw):
    raw = raw[next(i for i, b in enumerate(raw) if b['tag'] == 'h1'):]
    s = sectionise(typed(raw, skip=contents, kinds=lambda b: 'num' if b['tag'] == 'h3' else None),
                   [('sec', lambda w, b: b['tag'] == 'h2' and bool(re.match(r'^[IVX]+\. [A-Z]', w)))])
    return finish(s)


Book('the-adventures-of-sherlock-holmes', 1661, holmes,
     title='The Adventures of Sherlock Holmes', short='Sherlock Holmes', author='Arthur Conan Doyle', year='1892', group='stories',
     cover=('The Adventures of Sherlock Holmes', 'Arthur Conan Doyle'),
     desc='The first twelve short stories, from A Scandal in Bohemia to The Copper Beeches.',
     about='''<p><b>What you are reading.</b> All twelve stories of <i>The Adventures of Sherlock Holmes</i>, which came out in <i>The Strand Magazine</i> in 1891 and 1892 and as a book in 1892.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #1661, by an anonymous volunteer and Jose Menendez). It does not say which printing it was made from.</p>''',
     rights='The stories were published in 1891 and 1892, so they are in the public domain in the United States.',
     cut=[(r'^ *Contents\s.*?(?=^I\. A SCANDAL IN BOHEMIA\n)', CUT_CONTENTS)])


# ---------- Aesop ----------
def aesop(raw):
    notes, keep = end_notes(raw, r'^(\d+) \(return\)\n\[ ?(.*)\]$')

    def skip(b):
        return contents(b) or b['tag'] == 'table' or is_head(b) and flat(b['x']).upper().startswith(('INDEX', 'ALPHABETICAL'))
    b = typed(keep, skip=skip)
    s = sectionise(b, [('sec', lambda w, b: 'chapter' in b['anc'] and b['tag'] == 'h2' and w != 'AESOP’S FABLES')])
    for q in s:
        if q['title'] not in ('Title Page', 'Preface', 'Life of Aesop'):
            q['part'] = 'The Fables'
    place_notes(s, notes)
    return finish(s)


Book('aesops-fables', 21, aesop,
     title='Æsop’s Fables', short='Æsop’s Fables', author='Æsop', year='translated 1867',
     by='Translated by George Fyler Townsend', group='stories', cover=('Æsop’s Fables', 'Tr. G. F. Townsend'),
     desc='Three hundred short fables: the lion and the mouse, the hare and the tortoise, and the rest.',
     about='''<p><b>What you are reading.</b> <i>Three Hundred Æsop’s Fables</i>, “literally translated from the Greek” by the Rev. George Fyler Townsend, with his preface and his “Life of Æsop”.</p>
<p><b>The text</b> is the edition of George Routledge and Sons (London and New York), in Project Gutenberg’s transcription (eBook #21, by David Widger). Townsend’s notes to the preface and the life stand under the paragraphs they belong to.</p>
<p><b>Left out:</b> the alphabetical list at the end. The contents list has the fables in the book’s own order.</p>''',
     rights='Townsend (1814–1900) published his translation in 1867, so it is in the public domain in the United States.',
     cut=[(r'^ *CONTENTS\s.*?(?=^PREFACE\n)', CUT_CONTENTS), (r'^ *INDEX\s.*\Z', 'the alphabetical list of the fables')],
     notes=r'^ *FOOTNOTES:?\s*$')
