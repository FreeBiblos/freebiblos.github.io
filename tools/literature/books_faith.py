"""Classic Books: the Christian classics."""
import os
import re

from build_pilgrims_progress import build, check_part1, part1, part2, title_page_1678
from shape import curl, flat, is_head, marks, place_notes, sectionise, stanzas, toc, verse_lines
from shelf import CUT_CONTENTS, CUT_PICTURES, CUT_PICTURE_LINE, Book, contents, correct, finish, heads, index, typed


# ---------- The Pilgrim's Progress ----------
def pilgrim(sources):
    """The words come from build_pilgrims_progress.py, in the same blocks and order as when it was the only book,
    so a place kept in it still opens where it was."""
    at = lambda name: os.path.join(sources, name)
    p1, p2 = part1(at('pg131.txt')), part2(at('pg6048.txt'))
    same, total = check_part1(p1, at('A30170.xml'))
    assert same / total > 0.9, (same, total)
    sections = build(p1, p2, title_page_1678(at('A30170.xml')))
    for s in sections:
        s['title'] = curl(s['title'])
        s['blocks'] = [[t, curl(x)] for t, x in s['blocks']]
    return sections


def pilgrim_source(sources):
    read = lambda name: open(os.path.join(sources, name), encoding='utf-8-sig').read().replace('\r', '')
    one, two = read('pg131.txt'), read('pg6048.txt')
    one = one[one.index("The Author's Apology for his Book"):one.index('*** END')]
    a = two.rindex("THE PILGRIM'S PROGRESS", 0, two.index("THE AUTHOR'S WAY OF SENDING FORTH HIS SECOND PART"))
    return title_page_1678(os.path.join(sources, 'A30170.xml')) + '\n\n' + one + two[a:two.index('FOOTNOTES:', a)]


Book('pilgrims-progress', None, pilgrim, txt=pilgrim_source,
     title='The Pilgrim’s Progress', short='Pilgrim’s Progress', author='John Bunyan', year='1678–1684', group='faith',
     cover=('The Pilgrim’s Progress', 'John Bunyan'),
     desc='Christian’s journey from the City of Destruction to the Celestial City, and Christiana’s after him. Both parts.',
     reader={'speakers': 1, 'partTitles': 1, 'tpNote': 'Title page of the first edition, 1678'},
     whole_about=1,
     about='''<p><b>What you are reading.</b> The whole of <i>The Pilgrim’s Progress</i> in Bunyan’s own words, both parts, with nothing abridged, retold or modernised in wording. It keeps his verse prefaces (“The Author’s Apology” and “The Author’s Way of Sending Forth His Second Part”), the rhymes he set through the story, his margin notes (shown in small grey type, such as “Christian’s choice”), and his scripture references.</p>
<p><b>The First Part</b> (1678) is the text as Bunyan finished revising it in later editions, which added passages such as Mr. Worldly Wiseman. It comes from Project Gutenberg’s transcription (eBook #131). It was checked word by word against Bunyan’s first edition of 1678 (Nath. Ponder, London), keyed by the Text Creation Partnership (EEBO-TCP A30170, public domain): about 91% of the first edition’s words match in order, and the rest are old spellings (“Countrey”), words the 1678 scan could not show, and Bunyan’s own later revisions. The title page shown at the start is the 1678 one.</p>
<p><b>The Second Part</b> (1684) comes from George Offor’s edition of Bunyan’s Works (1855), transcribed by Project Gutenberg (eBook #6048). Offor’s many footnotes are commentary by later writers, so they are left out. In the Second Part, the few single words in [square brackets] are ones Offor’s edition added for sense.</p>
<p><b>What was changed:</b> layout only. Spelling is as these editions printed it (shew, Saviour, catch’d), “--” is printed as a dash, and straight quotation marks are printed as curved ones. The contents list names stages of the journey so you can find your way around; Bunyan did not divide the book into chapters, and those names are not added to the text.</p>''',
     rights='Bunyan published the book in 1678 and 1684, and the edition of the Second Part is from 1855, so all of it is in the public domain in the United States.',
     cut=[(r'\{\d+\}', 'the transcription’s section numbers'), (r'\[\d+\]', 'the numbers that called Offor’s notes'),
          (r" \{conge'\}", 'a transcriber’s gloss on “congé”'), (r' \{footnote from one edition\}', 'a transcriber’s remark')],
     fix=[('conge;', 'congé;', 'the accent, from the transcriber’s gloss')], mark=r'(?!)', caps_ok='the first word of the Second Part, set in capitals in the source')


# ---------- Augustine ----------
def confessions(raw):
    b = typed(raw, straight=True, skip=lambda b: contents(b) or flat(b['x']) == 'AD 401',
              kinds=lambda b: 'c' if 'GRATIAS TIBI' in b['x'] else None)
    return finish(sectionise(b, [('sec', heads(r'^BOOK [IVXLC]+$'))]))


Book('confessions-augustine', 3296, confessions,
     title='Confessions', short='Confessions', author='Augustine of Hippo', year='about 400',
     by='Translated by E. B. Pusey', group='faith', cover=('Confessions', 'Augustine of Hippo'),
     desc='Augustine’s account, addressed to God, of his youth, his searching and his conversion. All thirteen books.',
     about='''<p><b>What you are reading.</b> All thirteen books of Augustine’s <i>Confessions</i>, written in Latin about the year 400, in the English translation of Edward Bouverie Pusey, first published in 1838.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #3296, by Robert S. Munday). It does not say which printing it was made from. It has no footnotes, and no chapter numbers inside the books.</p>''',
     rights='Pusey (1800–1882) published his translation in 1838, so it is in the public domain in the United States.',
     cut=[(r'^ *AD 401$', 'a date the transcription added to the title page')])


# ---------- Thomas à Kempis ----------
def imitation(raw):
    b = typed(raw, skip=contents)
    for x in b:
        if x[0] in ('p', 'fn', 'v'):
            x[1] = re.sub(r'\((\d+)\)', r'⟦\1⟧', x[1])
        if x[0] == 'c' and flat(x[1]).startswith('The Voice of'):
            x[0] = 'sub'

    def part(w, b):
        m = re.match(r'THE (FIRST|SECOND|THIRD|FOURTH) BOOK', w)
        return is_head(b) and m and f'The {m.group(1).title()} Book'
    s = sectionise(b, [('part', part), ('sec', heads(r'^(CHAPTER [IVXLC]+|INTRODUCTORY NOTE)$'))], join=True)
    for sec in s:
        if sec['title'].startswith('Introductory Note'):
            sec['title'] = 'Introductory Note'
        for k, blk in enumerate(sec['blocks']):
            if blk[0] == 'c' and k and sec['blocks'][k - 1][0] == 'h':
                blk[0] = 'sub'
    return finish(s)


Book('imitation-of-christ', 1653, imitation,
     title='The Imitation of Christ', short='The Imitation of Christ', author='Thomas à Kempis', year='about 1420',
     by='Translated by William Benham', group='faith', cover=('The Imitation of Christ', 'Thomas à Kempis'),
     desc='Short chapters on the inner life: humility, patience, prayer. All four books.',
     about='''<p><b>What you are reading.</b> All four books of <i>The Imitation of Christ</i>, written in Latin early in the fifteenth century and usually credited to Thomas à Kempis, in the English translation of the Rev. William Benham (1831–1910).</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #1653), with the short introductory note it prints before the First Book. The scripture references stand at the end of each chapter, where that edition has them; the small raised numbers point to them.</p>''',
     rights='Benham’s translation was in print by 1886, so it is in the public domain in the United States.',
     cut=[(r'^ *Contents\s.*?(?=^INTRODUCTORY NOTE\n)', CUT_CONTENTS)], mark=r'\(\d+\)')


# ---------- Milton ----------
TITLE_1674 = """Paradise Lost.
A
POEM
IN
TWELVE BOOKS.
The Author
JOHN MILTON.
The Second Edition
Revised and Augmented by the
Same Author.
LONDON.
Printed by S. Simmons next door to the
Golden Lion in Aldergate-street, 1674."""


def milton(raw):
    raw = raw[next(i for i, b in enumerate(raw) if b['tag'] == 'h1' and flat(b['x']) == 'PARADISE LOST.'):]
    raw = raw[:next(i for i, b in enumerate(raw) if 'Title page of first edition of Paradise Regained' in flat(b['x']))]
    raw = correct(raw, [('in some glad\n', 'in some glade\n'), ('Gardning Tools as art yet', 'Gardning Tools as Art yet')])
    page = next(b for b in raw if b['tag'] == 'pre' and 'TWELVE BOOKS' in flat(b['x']))
    assert re.sub(r'\s*—*\s+', ' ', page['x']).split() == TITLE_1674.split()
    first, rest = TITLE_1674.split('\n', 1)
    b = [['tt', first, page], ['tp', rest, page]]
    # The verse is cut wherever the HTML file has a picture; those cuts are joined again.
    joined = []
    for x in raw:
        w = flat(x['x'])
        if x['tag'] == 'hr' or w.startswith(("Transcriber's Note", 'FULL-SIZE')) or x['tag'] == 'pre' and re.search(r'(TEN|TWELVE) BOOKS', w):
            continue
        if x['tag'] == 'pre' and joined and joined[-1]['tag'] == 'pre':
            joined[-1] = dict(x, x=joined[-1]['x'].rstrip('\n') + '\n' + x['x'].lstrip('\n'))
        else:
            joined.append(x)
    for x in joined:
        w = flat(x['x'])
        if x['tag'] == 'pre':
            # Beeching's lists of variant readings stand after the verse of most books.
            verse = re.sub(r'(?ms)^ *Notes?:.*?(?=^ *The End Of|\Z)', '', x['x'])
            for st in stanzas(verse_lines(verse, numbers=True)):
                st = curl(st, True)
                k = 'c' if re.match(r'^\u2003*The End', st) else 'sig' if st.strip('\u2003') == 'A.M.' else 'v'
                b.append([k, st if k == 'v' else st.strip('\u2003'), x])
        elif w == 'PARADISE LOST.' or re.match(r'^Notes?:', w):
            continue
        else:
            k = 'h' if is_head(x) else 'sub' if w in ('THE ARGUMENT.', 'The Printer to the Reader.') else 'a' if b[-1][1] == 'THE ARGUMENT.' else 'p'
            b.append([k, curl(marks(x['x']), True), x])

    def sec(w, b):
        if is_head(b):
            return toc(w) if w.startswith('BOOK') else {'ON Paradise Lost.': 'On Paradise Lost', 'THE VERSE.': 'The Verse'}.get(w)
    return finish(sectionise(b, [('sec', sec)]))


Book('paradise-lost', 1745, milton, mended=1,
     title='Paradise Lost', short='Paradise Lost', author='John Milton', year='1667–1674',
     by='Edited by H. C. Beeching', group='faith', cover=('Paradise Lost', 'John Milton'),
     desc='The fall of the angels and the first disobedience, a poem in twelve books. In Milton’s own spelling.',
     about='''<p><b>What you are reading.</b> The whole of <i>Paradise Lost</i>, in the twelve books of the second edition (1674), with Milton’s note on the verse, his prose “Argument” before each book, and the poem “On Paradise Lost” signed A. M. (Andrew Marvell) that the second edition added.</p>
<p><b>The text</b> comes from H. C. Beeching’s edition of <i>The Poetical Works of John Milton</i> (Oxford, 1900), in Project Gutenberg’s transcription (eBook #1745, by Donal O’Danachair). Beeching followed the first edition of 1667, in the arrangement of 1674.</p>
<p><b>The spelling is Milton’s own</b>, as his printers set it: “tast” for taste, “thir” for their, “Heav’n” for heaven. The transcription does not show the italics of the printed page, or where a new paragraph of verse begins.</p>
<p><b>Left out:</b> Beeching’s short lists of the words that differ between the two early editions, the title page of the 1667 edition (that of 1674 is kept), and the line numbers in the margin.</p>''',
     rights='Milton published the poem in 1667 and 1674, and Beeching’s edition came out in 1900, so it is in the public domain in the United States.',
     cut=[(r"\A.*^PARADISE LOST\.\n+(?=ON Paradise Lost\.\n+  WHEN I)", 'the rest of Milton’s poems and the preface, printed before Paradise Lost'),
          (r"^[^\n]*Title page of first edition of Paradise\s+Regained.*\Z", 'the poems printed after Paradise Lost'),
          (r'(?<=\S)[ ]{3,}\d+$', 'line numbers in the margin'),
          (r"^ *Notes?:.*?(?=^ *The End Of|^BOOK [IVX]+\.|^THE VERSE|\n\n\n)", 'Beeching’s notes on readings that differ between the early editions')],
     extra=[(TITLE_1674.replace('\n', '\n\n', 1), 'the title page of 1674, from the HTML file')],
     fix=[('From Band and squared', 'From every Band and squared', 'a word the plain-text file dropped'),
          ('To guiltie shame: hee', 'To guiltie shame hee', 'as in the HTML file and the first edition')])


# ---------- Grace Abounding ----------
def grace(raw):
    k = index(raw, r'^FOOTNOTES$')
    notes = {}
    for b in raw[k + 1:]:
        m = re.match(r'^\[(\w+)\] (.*)$', b['x'], re.S)
        if m.group(1) != '7':
            notes[m.group(1)] = marks(m.group(2))

    def skip(b):
        w = flat(b['x'])
        return contents(b) or b['tag'] == 'table' or 'EIGHT COLOURED ILLUSTRATIONS' in w or \
            w.startswith(('Transcribed from', 'The illustrations have been prepared', 'The marginal summary is not part'))

    def kinds(b):
        w = flat(b['x'])
        if w.startswith('In him at once'):
            return 'v'
        if w in ('JOHN BUNYAN.', 'John Bunyan.'):
            return 'sig'
        if w in ('Vale.', 'FINIS'):
            return 'c'
        if 'gutsumm' in b['cls']:
            return 'sub'
    b = typed(raw[:k], skip=skip, kinds=kinds)
    for x in b:
        x[1] = x[1].replace('SOLCIETY', 'SOCIETY')
    names = [('PREFATORY NOTE', 'Prefatory Note'), ('A PREFACE', 'A Preface'), ('POSTSCRIPT', 'Postscript'), ('The Conclusion', 'The Conclusion'),
             ('GRACE ABOUNDING TO THE CHIEF OF SINNERS OR', 'Grace Abounding'),
             ('A brief Account of the Author’s Call', 'The Author’s Call to the Work of the Ministry'),
             ('A Brief Account of the Author’s Imprisonment', 'The Author’s Imprisonment'),
             ('A Relation of my Imprisonment', 'A Relation of My Imprisonment'),
             ('A Continuation of', 'A Continuation of Mr. Bunyan’s Life'),
             ('A brief Character', 'A Brief Character of Mr. John Bunyan')]
    s = sectionise(b, [('sec', lambda w, b: is_head(b) and next((n for start, n in names if w.startswith(start)), None))])
    place_notes(s, notes, signs=True)
    # The book numbers its paragraphs and has no chapters, so the contents list stops at every fortieth.
    out = []
    for q in s:
        if q['title'] != 'Grace Abounding':
            out.append(q)
            continue
        number = [(k, int(m.group(1))) for k, m in ((k, re.match(r'(\d+)\. ', x)) for k, (t, x) in enumerate(q['blocks'])) if m]
        cuts = [(0, 1)] + [(k, n) for k, n in number if n > 1 and n % 40 == 1]
        last = max(n for k, n in number)
        for j, (a, n) in enumerate(cuts):
            z, upto = (cuts[j + 1][0], cuts[j + 1][1] - 1) if j + 1 < len(cuts) else (len(q['blocks']), last)
            out.append({'part': '', 'title': f'Grace Abounding, paragraphs {n}–{upto}', 'blocks': q['blocks'][a:z]})
    return finish(out)


Book('grace-abounding', 654, grace, mended=1,
     title='Grace Abounding', short='Grace Abounding', author='John Bunyan', year='1666',
     group='faith', cover=('Grace Abounding', 'John Bunyan'),
     desc='Bunyan’s account of his early life, his fear and his peace, his preaching and his arrest.',
     about='''<p><b>What you are reading.</b> The whole of <i>Grace Abounding</i>, first published in 1666, with <i>A Relation of My Imprisonment</i> (written by Bunyan and first printed in 1765) and the “Continuation”, “Character” and “Postscript” that were added after his death.</p>
<p><b>The text</b> is the Religious Tract Society’s edition (London, 1905), transcribed for Project Gutenberg by David Price (eBook #654). Its prefatory note says that it follows the eighth edition, which Bunyan corrected a few weeks before his death, with the capitals reduced and some spelling modernised.</p>
<p><b>Left out:</b> the 1905 edition’s pictures and margin summaries, and the lines about them. The numbers at the start of the paragraphs are the edition’s own; the contents list uses them, because the book has no chapters.</p>''',
     rights='Bunyan died in 1688 and this edition is from 1905, so it is in the public domain in the United States.',
     cut=[(r'\A\s*Transcribed from the 1905.*?\n\n', 'the transcriber’s credit line'),
          (r'WITH\s+EIGHT COLOURED ILLUSTRATIONS\s+BY HAROLD COPPING', CUT_PICTURE_LINE),
          (r'\[Picture:[^\]]*\]', CUT_PICTURES),
          (r'The marginal summary is not part of.*?much\s+attention\.', 'two paragraphs about the 1905 margin summaries and pictures, which the source does not have'),
          (r'^ *CONTENTS\s.*?(?=^ *A PREFACE\s*$)', CUT_CONTENTS),
          (r'^\{7\}.*?(?=^\{184)', 'a transcriber’s note about the margin summaries')],
     notes=r'^ *FOOTNOTES\s*$', signs=1, fix=[('SOLCIETY', 'SOCIETY', 'a slip in the transcription')],
     caps_ok='small capitals, which the plain-text file prints as capitals')


# ---------- Brother Lawrence ----------
def lawrence(raw):
    k = index(raw, r'^NOTES:$')
    notes = {}
    for b in raw[k + 1:]:
        m = re.match(r'^\[(\d+): (.*)\]$', marks(b['x']), re.S)
        notes[m.group(1)] = curl(m.group(2))
    s = sectionise(typed(raw[:k], straight=True), [('part', heads(r'^(CONVERSATIONS|LETTERS)\.$')),
                                                  ('sec', heads(r'^(PREFACE\.|\w+ (CONVERSATION|LETTER)\.)$'))])
    place_notes(s, notes)
    s[0]['blocks'] = [['tt', '\n'.join(x for t, x in s[0]['blocks'][:3])], ['tp', '\n'.join(x for t, x in s[0]['blocks'][3:])]]
    return finish(s)


Book('practice-of-the-presence-of-god', 13871, lawrence,
     title='The Practice of the Presence of God', short='The Presence of God', author='Brother Lawrence', year='1690s',
     by='English translation, unsigned',
     group='faith', cover=('The Practice of the Presence of God', 'Brother Lawrence'),
     desc='Conversations and letters of a lay brother who worked in a monastery kitchen in Paris.',
     about='''<p><b>What you are reading.</b> The conversations and letters of Nicholas Herman of Lorraine, known as Brother Lawrence, a lay brother of the Carmelites in Paris who died in 1691. They were first published in French after his death; the English translation is unsigned.</p>
<p><b>The text</b> is the edition of the Fleming H. Revell Company (New York, Chicago and Toronto, 1895), transcribed by Project Gutenberg’s volunteers (eBook #13871). GOD and LORD are in capitals where that edition sets them so, and its four notes stand under the paragraphs they belong to.</p>''',
     rights='Revell published this edition in 1895, so it is in the public domain in the United States.',
     notes=r'^NOTES:\s*$')


# ---------- Pascal ----------
GREEK = 'Greek letters, which the plain-text file spells in Latin letters'
# The HTML file's Greek has slips of the keyboard (a Latin c, letters dropped); these follow its own plain-text file.
TA_ZOA = 'Τὰ ζῶα τρέχει.'
EUSEBIUS = ('(Θεὸς) ἐν τῇ ἐπὶ Ναβουχοδόνοσορ αἰχμαλωσίᾳ τοῦ λαοῦ, διαφθαρεισῶν τῶν γραφῶν ... ἐνέπνευσε Ἐσδρᾷ τῷ ἱερεῖ ἐκ τῆς φυλῆς '
            'Λευὶ τοὺς τῶν προγεγονότων προφητῶν πάντας ἀνατάξασθαι λόγους, καὶ ἀποκαταστῆσαι τῷ λαῷ τὴν διὰ Μωυσέως νομοθεσίαν.')
EUSEBIUS_LATIN = '''+(Theos) hen tê hepi Nabouchodonosor aichmalôsia tou laou,
diaphthareisôn tôn graphôn ... henepneuse Esdra tô ierei hek tês phylês
Leui tous tôn progegonotôn prophêtôn pantas hanataxasthai logous, kai
hapokatastêsai tô laô tên dia Môyseôs nomothesian.+'''


def pascal(raw):
    raw = correct(raw, [('Τά ζῶα τρέχει', TA_ZOA),
                        ('(Θεὸς) ἐν τῇ ἐπὶ Ναβουχοδόνοσορ αἰcγμαλωίᾳ τοῦ λαοῦ, διαφθαρεισῶν τῶν γραφῶν ... ἐνέπνευσε Εσδρᾷ τῶ ἱερεἱ ἐκ τῆς φυλῆς Λευὶ '
                         "τοῦς τῶν προγελονότων προφητῶν πα'ντας ἀνατάξασθαι λόγους, καὶ ἀποκαταστῆσαι τῷ λαῳ τὴν διὰ Μωυσέως νομοθεσίαν.", EUSEBIUS)])
    raw = [dict(b, x=re.sub(r'\[\d+\]', '', b['x'])) for b in raw[index(raw, r'^SECTION I$'):index(raw, r'^NOTES$')]]
    b = typed(raw, straight=True, kinds=lambda b: 'num' if b['tag'] == 'h4' and re.match(r'^\d+$', flat(b['x'])) else None)
    for x in b:
        if x[0] == 'tb':                          # its first cell stands beside all four lines
            x[1] = x[1].replace('\n{', '\n\t{')
    s = sectionise(b, [('sec', heads(r'^SECTION [IVX]+$'))], join=True)
    for sec in s:
        for blk in sec['blocks'][1:3]:
            if blk[0] == 'h':
                blk[0] = 'sub'
    return finish(s)


Book('thoughts-pascal', 18269, pascal, mended=1,
     title='Thoughts', short='Thoughts', author='Blaise Pascal', year='1670',
     by='Translated by W. F. Trotter', group='faith', cover=('Thoughts', 'Blaise Pascal'),
     desc='Notes for a defence of the Christian faith: reason and the heart, greatness and misery, the wager.',
     about='''<p><b>What you are reading.</b> Pascal’s <i>Pensées</i>, the notes he left at his death in 1662 for a book in defence of the Christian faith, first published in 1670. All the numbered passages of this edition, in its fourteen sections, in the English translation of William Finlayson Trotter, which follows the order of Léon Brunschvicg.</p>
<p><b>The text</b> is Project Gutenberg’s transcription (eBook #18269) of a later printing of Trotter’s translation. The words were compared by a program with the printing of 1910 (The Harvard Classics, volume 48).</p>
<p><b>Square brackets</b> are the edition’s: passages Pascal crossed out are printed inside them, and single words in italics inside them were added or corrected by the editor.</p>
<p><b>Left out:</b> the later printing’s introduction by T. S. Eliot, its notes and its index, which are newer than the translation and may be under copyright.</p>''',
     rights='Trotter’s translation was published in the United States in 1910, so it is in the public domain there.',
     cut=[(r'\A.*?(?=^SECTION I\n+THOUGHTS ON MIND)', 'the later introduction by T. S. Eliot, the contents list and a note on the brackets (told in About this text)'),
          (r'^NOTES\s+The following brief notes.*\Z', 'the later edition’s notes and index'),
          (r'\[\d+\]', 'the numbers that called those notes')],
     fix=[('+Ta\nzôa trechei.+', TA_ZOA, GREEK),
          (EUSEBIUS_LATIN, EUSEBIUS, GREEK),
          ('{The one _Siphra_.\n_Barajetot_. _Talmud Hierosol_. _Tosiphtot_.}', '{The one Siphra. {Barajetot. {Talmud Hierosol. {Tosiphtot.', 'a brace beside four lines, drawn on each line'),
          ])


# ---------- Chesterton ----------
def orthodoxy(raw):
    raw = correct(raw, [('thou art I,"', 'thou art I."')])
    def skip(b):
        w = flat(b['x'])
        return contents(b) or b['tag'] == 'text' and w.startswith('CHAPTER I.') or bool(re.match(r'^(First published|Reprinted)', w))
    b = typed(raw, straight=True, skip=skip, kinds=lambda b: 'v' if 'stanza' in b['cls'] else None)
    s = sectionise(b, [('sec', lambda w, b: is_head(b) and ('Dedication' if w == 'TO MY MOTHER' else bool(re.match(r'^CHAPTER [IVX]+', w))))])
    return finish(s)


Book('orthodoxy', 16769, orthodoxy, mended=1,
     title='Orthodoxy', short='Orthodoxy', author='G. K. Chesterton', year='1908', group='faith',
     cover=('Orthodoxy', 'G. K. Chesterton'),
     desc='How Chesterton came to believe that the Christian creed fits the world.',
     about='''<p><b>What you are reading.</b> The whole of <i>Orthodoxy</i>, all nine chapters, first published in 1908.</p>
<p><b>The text</b> is that of John Lane, The Bodley Head (London), whose title page is kept, transcribed by Project Gutenberg’s volunteers (eBook #16769) from a later printing of the 1908 book.</p>
<p><b>Left out:</b> the publisher’s list of reprint dates.</p>''',
     rights='The book was published in 1908, so it is in the public domain in the United States.',
     fix=[('[Greek: meson]', 'μεσον', GREEK), ('\nProfligates."', '\nprofligates."', 'as in the HTML file')],
     cut=[(r'\A\s*Produced by.*?http[^\n]*', 'the transcribers’ credit line'),
          (r'^ *_First published in_.*?1934', 'the publisher’s list of reprint dates'),
          (r'^ *_?CONTENTS_?\s.*?(?=^ *_?CHAPTER I\.\S*\s*_?Introduction[^\n]*\n+\s*The only)', CUT_CONTENTS)])
