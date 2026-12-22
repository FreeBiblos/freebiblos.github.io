"""Classic Books: the novels."""
import re

from shape import flat, is_head, marks, place_notes, sectionise, title_page
from shelf import CUT_CONTENTS, CUT_PICTURES, CUT_PICTURE_LINE, Book, contents, correct, finish, heads, index, typed


def end_notes(raw, form=r'^\[(\w+)\] (.*)$'):
    """Footnotes that the source prints at its end: {mark: words}, and the blocks without them."""
    notes, keep = {}, []
    for b in raw:
        if 'footnote' in b['cls']:
            m = re.match(form, b['x'], re.S)
            notes[m.group(1)] = marks(m.group(2)).strip()
        elif flat(b['x']) not in ('FOOTNOTES:', 'FOOTNOTES'):
            keep.append(b)
    return notes, keep


# ---------- Defoe ----------
def crusoe(raw):
    b = typed(raw, skip=lambda b: contents(b) or 'H. M. Brock' in b['x'])
    return finish(sectionise(b, [('sec', heads(r'^CHAPTER [IVXL]+'))]))


Book('robinson-crusoe', 521, crusoe,
     title='Robinson Crusoe', short='Robinson Crusoe', author='Daniel Defoe', year='1719', group='novels',
     cover=('Robinson Crusoe', 'Daniel Defoe'),
     desc='A sailor is cast away alone on an island and makes a life there for twenty-eight years.',
     about='''<p><b>What you are reading.</b> The whole of the first part of <i>Robinson Crusoe</i>, published in 1719. (Defoe wrote a second part, <i>The Further Adventures</i>, the same year; it is a separate book.)</p>
<p><b>The text</b> is that of the edition of Seeley, Service &amp; Co. (London), transcribed for Project Gutenberg by David Price (eBook #521). Defoe did not divide the story into chapters; the twenty chapters and their names are this edition’s.</p>
<p><b>Left out:</b> the edition’s pictures and the line about them.</p>''',
     rights='Defoe published the book in 1719, so it is in the public domain in the United States.',
     cut=[(r'^_With Illustrations by H\. M\. Brock_$', CUT_PICTURE_LINE),
          (r'^ *Contents\s.*?(?=^CHAPTER I\.)', CUT_CONTENTS)])


# ---------- Swift ----------
def gulliver(raw):
    notes, keep = end_notes(raw)

    def kinds(b):
        if 'letter' in b['cls']:
            return 'a'
        if 'Nec si miserum' in b['x']:
            return 'v'
    s = sectionise(typed(keep, skip=lambda b: contents(b) or b['tag'] == 'table', kinds=kinds),
                   [('part', heads(r'^PART [IV]+')),
                    ('sec', lambda w, b: is_head(b) and ('A Letter from Captain Gulliver' if w.startswith('A LETTER FROM') else bool(re.match(r'^(CHAPTER [IVX]+|THE PUBLISHER)', w))))])
    place_notes(s, notes, signs=True)
    return finish(s)


Book('gullivers-travels', 829, gulliver,
     title='Gulliver’s Travels', short='Gulliver’s Travels', author='Jonathan Swift', year='1726', group='novels',
     cover=('Gulliver’s Travels', 'Jonathan Swift'),
     desc='Four voyages: to tiny people, to giants, to a flying island, and to a country ruled by horses.',
     about='''<p><b>What you are reading.</b> All four parts of <i>Gulliver’s Travels</i>, first published in 1726, complete, with the publisher’s note and the letter from Captain Gulliver that stand before it. Many editions for children cut it; this one does not.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #829, by David Price) of a nineteenth-century edition, which uses the text revised by John Hawkesworth in 1766. The editor’s seven short notes stand under the paragraphs they belong to.</p>''',
     rights='Swift published the book in 1726, and this edition and its notes are from the nineteenth century, so it is in the public domain in the United States.',
     cut=[(r'^cover *$', 'the word “cover”, standing for a picture'),
          (r'^The frame *$', CUT_PICTURES),
          (r'^ *Contents\s.*?(?=^THE PUBLISHER TO THE READER\.\n\n)', CUT_CONTENTS)],
     notes=r'^ *FOOTNOTES:\s*$', signs=1)


# ---------- Austen ----------
def pride(raw):
    def skip(b):
        return flat(b['x']).startswith(('Morning Dress.', 'A VICARAGE HOUSE.', 'MATLOCK', 'DOVE-DALE', "Transcriber's Note:"))

    def kinds(b):
        if 'blockquote' in b['anc'] and '\ue002' in b['x'] and len(flat(b['x'])) < 30 and 'dear' not in b['x'].lower():
            return 'sig'
        if re.match(r'^(END OF|THE END|FINIS)', flat(b['x'])):
            return 'c'
    b = typed(raw, straight=True, skip=skip, kinds=kinds)
    chapter = heads(r'^CHAPTER [IVXL]+\.$')
    starts = [i for i, x in enumerate(b) if flat(x[1]) == 'PRIDE AND PREJUDICE:']
    assert len(starts) == 3, starts
    sections = []
    for v, a in enumerate(starts):                # each volume opens with its own title page, as in 1813
        vb = b[a:starts[v + 1] if v < 2 else len(b)]
        first = next(i for i, x in enumerate(vb) if chapter(flat(x[1]), x[2]))
        page = [[t, x] for t, x, _ in vb[:first] if t != 'br']
        over = page.pop()[1]                      # "PRIDE & PREJUDICE." stands over the first chapter
        s = sectionise(vb[first:], [('sec', chapter)])
        s[0]['blocks'].insert(0, ['c', over])
        for q in [{'title': 'Title Page', 'blocks': title_page(page)}] + s:
            sections.append({'part': f'Volume {"I" * (v + 1)}', 'title': q['title'], 'blocks': q['blocks']})
    return finish(sections)


Book('pride-and-prejudice', 42671, pride,
     title='Pride and Prejudice', short='Pride and Prejudice', author='Jane Austen', year='1813', group='novels',
     cover=('Pride and Prejudice', 'Jane Austen'),
     desc='Elizabeth Bennet, one of five sisters with little money, meets the proud Mr. Darcy.',
     about='''<p><b>What you are reading.</b> The whole novel, in three volumes as it was first published in 1813, with the title page of each.</p>
<p><b>The text</b> comes from R. W. Chapman’s edition (Oxford, 1923), which keeps the early editions’ spelling (“expence”, “staid”, “her’s”), in the transcription of Project Gutenberg’s volunteers (eBook #42671). The transcribers say that they made some spellings and hyphens consistent within the book.</p>
<p><b>Left out:</b> four pictures of the 1923 edition and their captions.</p>''',
     rights='Austen published the novel in 1813, and the edition is from 1923, so it is in the public domain in the United States.',
     cut=[(r'\A\s*Note: Project Gutenberg also has.*?M\^\{rs\}\)\.', 'the transcriber’s note'),
          (r'^\[Illustration.*?\] *$', CUT_PICTURES),
          (r"^Transcriber's note:.*\Z", 'the transcriber’s note at the end')],
     caps_ok='small capitals, which the plain-text file prints as capitals')


# ---------- Dickens ----------
def two_cities(raw):
    raw = correct(raw, [(w, '“' + w) for w in ('Good day!” said Monsieur Defarge, looking', 'You know the Old Bailey well', 'Sydney,” said Mr. Stryver, on that',
                                               'I have saved him.” It was not', 'I, Alexandre Manette, unfortunate physician')])
    # Words Dickens set in capitals: the HTML file has them small and in italics, the plain-text file as printed.
    raw = correct(raw, [('my answer was, _Recalled to life_.', 'my answer was, RECALLED TO LIFE.'), ('muddy wine-lees—_blood_.', 'muddy wine-lees—BLOOD.'),
                        ('the word “_Acquitted_.”', 'the word “ACQUITTED.”'), ('‘_barsad_’', '‘BARSAD’'), ('“_Thou Didst It!_', '“THOU DIDST IT!'),
                        ('“_Dearest_,—Take', '“DEAREST,—Take'), ('“_Monsieur Heretofore The Marquis_.', '“MONSIEUR HERETOFORE THE MARQUIS.')])
    b = typed(raw, skip=lambda b: contents(b) or flat(b['x']) == 'Original')
    return finish(sectionise(b, [('part', heads(r'^Book the ')), ('sec', heads(r'^CHAPTER [IVXL]+'))]))


Book('a-tale-of-two-cities', 98, two_cities, mended=1,
     title='A Tale of Two Cities', short='A Tale of Two Cities', author='Charles Dickens', year='1859', group='novels',
     cover=('A Tale of Two Cities', 'Charles Dickens'),
     desc='London and Paris in the French Revolution: a freed prisoner, his daughter, and two men who love her.',
     about='''<p><b>What you are reading.</b> The whole novel, in its three books, first published in 1859.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #98, by Judith Boss and David Widger). It does not say which printing it was made from.</p>''',
     rights='Dickens published the novel in 1859, so it is in the public domain in the United States.',
     cut=[(r'^ *CONTENTS\s.*?(?=^ *Book the First--Recalled to Life\s+CHAPTER I\.)', CUT_CONTENTS)])


def expectations(raw):
    b = typed(raw, skip=contents, kinds=lambda b: 'c' if flat(b['x']).startswith('THIS IS THE END OF THE') else None)
    return finish(sectionise(b, [('sec', heads(r'^Chapter [IVXL]+\.$'))]))


Book('great-expectations', 1400, expectations,
     title='Great Expectations', short='Great Expectations', author='Charles Dickens', year='1861', group='novels',
     cover=('Great Expectations', 'Charles Dickens'),
     desc='Pip, an orphan brought up at a forge, comes into money and goes to London to be a gentleman.',
     about='''<p><b>What you are reading.</b> The whole novel, all fifty-nine chapters, first published in 1860 and 1861.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #1400, by an anonymous volunteer and David Widger), marked “1867 Edition”.</p>''',
     rights='Dickens published the novel in 1861, so it is in the public domain in the United States.',
     cut=[(r'\[Illustration[^\]]*\]', CUT_PICTURES),
          (r'^ *Contents\s.*?(?=^Chapter I\.\n\n+My father)', CUT_CONTENTS)])


# ---------- Melville ----------
# Two of Melville's notes run on for more paragraphs, which the source prints like the story.
MELVILLE_GOES_ON = ('I assert, then, that in the wondrous bodily whiteness of the bird', 'But how had the mystic thing been caught?',
                    'Here are his reflections some time after quitting the ship', 'In another place—p. 45,—he speaks of')


def moby(raw):
    def kinds(b):
        w = b['x'].lstrip()
        if w.startswith('*') and not w.startswith('* *') or flat(w).startswith(MELVILLE_GOES_ON):
            return 'fn'
        if b['tag'] == 'h3':
            return 'sub'
    raw = correct(raw, [('EXTRACTS. (Supplied', 'EXTRACTS.\n(Supplied')])
    b = typed(raw, skip=lambda b: contents(b) or 'mynote' in b['cls'] or 'mynote' in b['anc'], kinds=kinds)
    for x in b:
        if x[0] == 'fn':
            x[1] = re.sub(r'^\*\s*', '⟦*⟧ ', x[1])
        elif x[0] != 'br':                        # a star on a word calls a note; stars in a row are Melville's own
            x[1] = re.sub(r'(?<=[^\s*])\*(?!\*)(?! \*)|(?<=[”.]) \*$', '⟦*⟧', x[1])
    s = sectionise(b, [('sec', lambda w, b: is_head(b) and ('Extracts' if w.startswith('EXTRACTS. (') else bool(re.match(r'^(ETYMOLOGY\.|CHAPTER \d+\.|Epilogue)', w))))])
    return finish(s)


Book('moby-dick', 2701, moby,
     title='Moby-Dick', short='Moby-Dick', author='Herman Melville', year='1851', group='novels',
     cover=('Moby-Dick', 'Herman Melville'),
     desc='Ishmael goes to sea in a whaler whose captain is hunting one white whale.',
     about='''<p><b>What you are reading.</b> The whole novel, first published in 1851: the etymology and the extracts, 135 chapters and the epilogue, with Melville’s own footnotes under the paragraphs they belong to.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #2701, by Daniel Lazarus, Jonesey and David Widger). Its makers say that they joined two earlier transcriptions and compared the result with a printed copy in the public domain; they do not name the printing.</p>''',
     rights='Melville published the novel in 1851, so it is in the public domain in the United States.',
     cut=[(r'^ *Original Transcriber’s Notes:.*?version of the text\.', 'the transcriber’s note'),
          (r'^ *CONTENTS\s.*?(?=^ *ETYMOLOGY\.\n+ *\(Supplied)', CUT_CONTENTS)])


# ---------- Twain ----------
def sawyer(raw):
    b = typed(raw, skip=lambda b: contents(b) or b['tag'] == 'table', kinds=lambda b: 'fn' if b['x'].startswith('[* If Mr. Harbison') else None)
    for x in b:
        if x[0] == 'fn':
            x[1] = re.sub(r'^\[\*\]\s*', '⟦*⟧ ', re.sub(r'^\[\* (.*)\]$', r'⟦*⟧ \1', x[1], flags=re.S))
        else:
            x[1] = re.sub(r'\[\*\]|(?<=”) \*$', '⟦*⟧', x[1])
    return finish(sectionise(b, [('sec', heads(r'^(PREFACE|CHAPTER [IVXL]+|CONCLUSION)$'))]))


Book('tom-sawyer', 74, sawyer,
     title='The Adventures of Tom Sawyer', short='Tom Sawyer', author='Mark Twain', year='1876', group='novels',
     cover=('The Adventures of Tom Sawyer', 'Mark Twain'),
     desc='A boy’s summer in a village on the Mississippi, with Becky Thatcher and Huckleberry Finn.',
     about='''<p><b>What you are reading.</b> The whole novel, with Mark Twain’s preface and conclusion, first published in 1876.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #74, by David Widger). It has the words of its time, some of them slurs, as Twain wrote them.</p>
<p><b>Left out:</b> the pictures and the list of them.</p>''',
     rights='Twain published the novel in 1876, so it is in the public domain in the United States.',
     caps_ok='the author’s name on the title page, in capitals here as in the HTML file',
     cut=[(r'^ *CONTENTS\s.*?(?=^ *PREFACE\n)', 'the printed contents list, with its summaries, and the list of pictures'),
          (r'^ *\[\* (If Mr\. Harbison.*?)\]$', 'the brackets round a note', r'\1')])


# ---------- Stevenson ----------
def treasure(raw):
    raw = correct(raw, [('No, not I,” said Silver. “Flint', '“No, not I,” said Silver. “Flint'), ('Jim,” said Silver when we were alone', '“Jim,” said Silver when we were alone')])
    b = typed(raw, skip=lambda b: contents(b) or 'caption' in b['cls'] or flat(b['x']) == 'Illustrated by Louis Rhead',
              kinds=lambda b: 'sig' if flat(b['x']) == 'the author.' else None)
    k = next(i for i, x in enumerate(b) if flat(x[1]).startswith('TO THE HESITATING PURCHASER'))
    first, rest = b[k][1].split('\n', 1)
    dedication = []                               # the title is printed again over the dedication, then over Part One
    b[k:k + 1] = [['h', first, dict(b[k][2], tag='h2')], ['v', rest, b[k][2]]]
    s = sectionise(b, [('part', heads(r'^PART ')),
                       ('sec', lambda w, b: is_head(b) and b['tag'] == 'h2' and ('Dedication' if w == 'TREASURE ISLAND' and len(dedication) == 0 and not dedication.append(1)
                                                                                 else bool(re.match(r'^([IVXL]+ \S|TO THE HESITATING PURCHASER)', w))))])
    return finish(s)


Book('treasure-island', 120, treasure, mended=1,
     title='Treasure Island', short='Treasure Island', author='Robert Louis Stevenson', year='1883', group='novels',
     cover=('Treasure Island', 'Robert Louis Stevenson'),
     desc='Jim Hawkins finds a map in a dead man’s sea chest and sails for the treasure.',
     about='''<p><b>What you are reading.</b> The whole novel, in its six parts, with Stevenson’s dedication and his verses “To the Hesitating Purchaser”. First published as a book in 1883.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #120) of an edition illustrated by Louis Rhead.</p>
<p><b>Left out:</b> the pictures and their captions.</p>''',
     rights='Stevenson published the novel in 1883, so it is in the public domain in the United States.',
     caps_ok='capitals in the plain-text file for the names of ships and other words in italics here',
     cut=[(r'^ *CONTENTS\s.*?(?=^TREASURE ISLAND\n)', CUT_CONTENTS)],
     fix=[('62o\n17', '62° 17', 'the sign for degrees'), ('19o 2', '19° 2', 'the sign for degrees'),
          ('I\nThe Old Sea-dog at the Admiral Benbow\n', 'I\nThe Old Sea-dog at the “Admiral Benbow”\n', 'as in the HTML file'), ('XXVII\nNarrative', 'XVII\nNarrative', 'chapter seventeen, misnumbered in the plain-text file')])


# ---------- Dumas ----------
def monte_cristo(raw):
    notes, keep = end_notes(raw)
    s = sectionise(typed(keep, skip=contents), [('part', heads(r'^VOLUME \w+$')), ('sec', heads(r'^Chapter \d+\.'))])
    place_notes(s, notes)
    return finish(s)


Book('the-count-of-monte-cristo', 1184, monte_cristo,
     title='The Count of Monte Cristo', short='Monte Cristo', author='Alexandre Dumas', year='1844–1846', group='novels',
     by='English translation, its translator not named',
     cover=('The Count of Monte Cristo', 'Alexandre Dumas'),
     desc='A young sailor, locked up for a crime he did not commit, escapes, finds a fortune, and goes back.',
     about='''<p><b>What you are reading.</b> All 117 chapters, in five volumes, in English. Dumas wrote the novel in French with Auguste Maquet, and it came out in parts between 1844 and 1846. This is the long English translation of the nineteenth century; the source does not name the translator.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #1184, by anonymous volunteers, Dan Muller and David Widger). Its thirty notes, some of them signed “Ed.”, explain names and customs, and stand under the paragraphs they belong to.</p>''',
     rights='The translation and its notes are from the nineteenth century, so they are in the public domain in the United States.',
     cut=[(r'^ *\d{4,6}m *$', 'the file name of a picture'), (r'\.{4,}(?: \.{4,})*', 'rows of dots in a list of sums', ' '),
          (r'^ *Contents\s.*?(?=^VOLUME ONE\n+ Chapter 1\. Marseilles)', CUT_CONTENTS)],
     notes=r'^ *FOOTNOTES:\s*$', mark=r'(?:(?<=[^\W\d]|[.,;:!?”])|(?<=[.,;:!?]’))\d{1,2}(?=[\s.,;:!?—]|$)')


# ---------- Chesterton ----------
def thursday(raw):
    a = next(i for i, b in enumerate(raw) if is_head(b) and flat(b['x']).startswith('A WILD, MAD'))
    raw = raw[:a] + raw[index(raw, r'^THE MAN WHO WAS THURSDAY A NIGHTMARE$'):]
    s = sectionise(typed(raw, skip=contents),
                   [('sec', lambda w, b: is_head(b) and (bool(re.match(r'^CHAPTER [IVX]+\.', w)) or w == 'THE MAN WHO WAS THURSDAY A NIGHTMARE' and 'To Edmund Clerihew Bentley'))])
    return finish(s)


Book('the-man-who-was-thursday', 1695, thursday,
     title='The Man Who Was Thursday', short='The Man Who Was Thursday', author='G. K. Chesterton', year='1908', group='novels',
     cover=('The Man Who Was Thursday', 'G. K. Chesterton'),
     desc='A poet turned policeman joins a council of anarchists named for the days of the week.',
     about='''<p><b>What you are reading.</b> The whole novel, all fifteen chapters, with Chesterton’s verses to Edmund Clerihew Bentley. First published in 1908.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #1695, by Harry Plantinga and David Widger).</p>
<p><b>Left out:</b> a short introduction, headed “A Wild, Mad, Hilarious and Profoundly Moving Tale”, which a later publisher added and which is not Chesterton’s.</p>''',
     rights='The novel was published in 1908, so it is in the public domain in the United States.',
     cut=[(r'^ *Contents\s.*?(?=^A WILD, MAD, HILARIOUS AND PROFOUNDLY MOVING TALE\n\n)', CUT_CONTENTS),
          (r'^A WILD, MAD, HILARIOUS AND PROFOUNDLY MOVING TALE\n\n.*?(?=^THE MAN WHO WAS THURSDAY\n)', 'a later publisher’s introduction, not by Chesterton')])
