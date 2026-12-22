#!/usr/bin/env python3
"""The Pilgrim's Progress, from public-domain transcriptions. books_faith.py calls build() for the shelf
(build.py); run by itself, this writes the whole book into one JSON file.

Sources (download them first, then pass their paths):
  part1  Project Gutenberg #131, plain text:  https://www.gutenberg.org/cache/epub/131/pg131.txt
         Part I complete as Bunyan last revised it: the Author's Apology, the
         verses, the scripture references and the Conclusion.
  part2  Project Gutenberg #6048, plain text: https://www.gutenberg.org/cache/epub/6048/pg6048.txt
         George Offor's 1855 edition of Bunyan's Works, vol. 3, which prints the
         Second Part (Ponder, 1684) with its verse preface.
  tcp    EEBO-TCP A30170 (CC0), the 1678 first edition of Part I:
         https://raw.githubusercontent.com/textcreationpartnership/A30170/master/A30170.xml
         Used for the 1678 title page, and to check Part I word by word.

Nothing is reworded. The only changes are layout: Gutenberg's section numbers
"{n}" and Offor's footnote markers "[n]" (his notes are commentary, not
Bunyan's) are taken out, "--" is printed as a dash, and one transcriber's
gloss "conge {conge'}" is printed as "congé".

Usage: build_pilgrims_progress.py pg131.txt pg6048.txt A30170.xml out.json
"""
import difflib
import json
import re
import sys


def blocks(text):
    return [b.rstrip('\n') for b in re.split(r'\n\s*\n', text.replace('\r', '')) if b.strip()]


def is_verse(lines):
    ls = [l.strip() for l in lines if l.strip()]
    if len(ls) < 2 or re.match(r'[A-Z]{3,}\. ', ls[0]):   # "CHR. ..." is a speech in prose
        return False
    longest = max(len(l) for l in ls[:-1])
    caps = sum(1 for l in ls if re.match(r"[A-Z0-9'\"(]", l)) / len(ls)
    return longest <= 56 and caps >= 0.7


def tidy(s):
    s = s.replace("conge {conge'}", 'congé').replace(' {footnote from one edition}', '')
    return s.replace('--', '—')


def to_blocks(raw, margin_notes=False):
    out = []
    for b in blocks(raw):
        lines = b.split('\n')
        flat = ' '.join(l.strip() for l in lines)
        if b.startswith(' ') or is_verse(lines):
            out.append(['v', tidy('\n'.join(l.strip() for l in lines if l.strip()))])
        elif flat.startswith('*'):
            out.append(['n', tidy(flat)])      # Bunyan's own marginal notes, marked * in the text
        elif margin_notes and len(flat) < 120 and not re.search(r'[.?!:;"\')\]—,-]$', flat):
            out.append(['n', tidy(flat)])      # Bunyan's marginal notes, e.g. "Christian's choice"
        else:
            out.append(['p', tidy(flat)])
    return out


def part1(path):
    t = open(path, encoding='utf-8').read()
    t = t[t.index("The Author's Apology for his Book"):t.index('*** END')]
    t = re.sub(r'\{\d+\}\s*', '', t)
    return to_blocks(t, margin_notes=True)


def part2(path):
    lines = open(path, encoding='utf-8').read().replace('\r', '').split('\n')
    start = next(i for i, l in enumerate(lines) if l.startswith("THE AUTHOR'S WAY OF SENDING FORTH HIS SECOND PART"))
    while not lines[start].startswith("THE PILGRIM'S PROGRESS"):   # back up to the 1684 title page
        start -= 1
    end = next(i for i in range(start, len(lines)) if lines[i].startswith('FOOTNOTES:'))
    t = re.sub(r'\[\d+\]', '', '\n'.join(lines[start:end]))
    return to_blocks(t)


TITLE_1678 = """THE
Pilgrims Progress
FROM
THIS WORLD,
TO
That which is to come:
Delivered under the Similitude of a
DREAM
Wherein is Discovered,
The manner of his setting out,
His Dangerous Journey; And safe
Arrival at the Desired Countrey.

I have used Similitudes, Hos. 12. 10.

By John Bunyan.

Licensed and Entred according to Order.

LONDON,
Printed for Nath. Ponder at the Peacock
in the Poultrey near Cornhil, 1678."""


def title_page_1678(path):
    """The 1678 title page, laid out line by line. Its words are checked against the TCP
    transcription; the first two letters of "Licensed" are unreadable in the scan."""
    t = open(path, encoding='utf-8').read()
    i = t.index('<front')
    front = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t[i:t.index('</div>', i)]))
    for w in re.findall(r"[A-Za-z]{3,}|\d+", TITLE_1678.replace('Licensed', 'censed')):
        assert w in front, w
    return TITLE_1678


def check_part1(blocks_, tcp_path):
    """Share of the 1678 first edition's words found, in order, in our Part I."""
    t = open(tcp_path, encoding='utf-8').read()
    t = t[t.index('<body'):]
    t = re.sub(r'<note.*?</note>', '', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    norm = lambda s: re.findall(r"[a-z]+", s.lower().replace('ſ', 's'))
    first, ours = norm(t), norm(' '.join(b[1] for b in blocks_))
    sm = difflib.SequenceMatcher(None, first, ours, autojunk=False)
    same = sum(b.size for b in sm.get_matching_blocks())
    return same, len(first)


def at(bl, i, prefix):
    assert bl[i][1].startswith(prefix), (i, prefix, bl[i][1][:60])
    return i


def build(p1, p2, title1678):
    # Contents: where each stage of the journey starts. The book itself has no chapters;
    # these are reading stops only and add nothing to the text.
    s1 = [
        ("The Author's Apology for His Book", at(p1, 0, "The Author's Apology")),
        ('The City of Destruction', at(p1, 38, "THE PILGRIM'S PROGRESS")),
        ('The Slough of Despond', at(p1, 84, 'Now I saw in my dream, that just as')),
        ('Mr. Worldly Wiseman', at(p1, 97, 'Now, as Christian was walking solitarily')),
        ('The Wicket Gate', at(p1, 149, 'EVAN. Then said Evangelist to him, Thy sin')),
        ('The House of the Interpreter', at(p1, 181, 'Then he went on till he came to the house')),
        ('The Cross', at(p1, 237, 'Now I saw in my dream, that the highway')),
        ('The Hill Difficulty', at(p1, 258, 'I beheld, then, that they all went on')),
        ('The Palace Beautiful', at(p1, 267, 'Now, by this time he was come to the arbour')),
        ('Apollyon', at(p1, 348, 'But now, in this Valley of Humiliation')),
        ('The Valley of the Shadow of Death', at(p1, 383, 'Now, at the end of this valley')),
        ('Faithful', at(p1, 411, 'Now, as Christian went on his way, he came to a little ascent')),
        ('Talkative', at(p1, 476, 'Moreover, I saw in my dream')),
        ('Vanity Fair', at(p1, 564, 'Then I saw in my dream, that when they were got out')),
        ('Hopeful and By-ends', at(p1, 612, 'Now I saw in my dream, that Christian went not forth alone')),
        ('Doubting Castle', at(p1, 707, 'Neither could they, with all the skill')),
        ('The Delectable Mountains', at(p1, 723, 'They went then till they came to the Delectable')),
        ('Ignorance and Little-faith', at(p1, 749, 'And I slept, and dreamed again')),
        ('The Enchanted Ground', at(p1, 815, 'I saw then in my dream, that they went till')),
        ('Beulah and the River', at(p1, 1003, 'Now I saw in my dream, that by this time')),
        ('The Conclusion', at(p1, 1028, 'The Conclusion')),
    ]
    s2 = [
        ("The Author's Way of Sending Forth His Second Part", at(p2, 0, "THE PILGRIM'S PROGRESS")),
        ('Christiana Sets Out', at(p2, 48, "THE PILGRIM'S PROGRESS;")),
        ('The Slough and the Gate', at(p2, 112, 'Now my old friend proceeded')),
        ('The House of the Interpreter', at(p2, 165, 'Thus, now when they had talked')),
        ('Great-heart', at(p2, 218, 'The Interpreter then called for a man-servant')),
        ('The Hill Difficulty and the Lions', at(p2, 248, 'Thus they went on, till they came at the foot')),
        ('The House Beautiful', at(p2, 270, 'PORTER. Will you not go in')),
        ('The Valley of Humiliation', at(p2, 402, 'Now they began to go down the hill')),
        ('The Valley of the Shadow of Death', at(p2, 419, 'When they had passed by this place')),
        ('Old Honest', at(p2, 442, 'Then they got up and went forward')),
        ("Gaius's Inn", at(p2, 519, 'Christiana then wished for an inn')),
        ('Vanity and Mr. Mnason', at(p2, 612, 'Now, by this time, they were come within sight')),
        ('Doubting Castle Destroyed', at(p2, 657, 'Now they went on; and when they were come to By-path')),
        ('The Delectable Mountains', at(p2, 667, 'When these men had thus bravely')),
        ('Valiant-for-truth', at(p2, 689, 'Then they went on; and just at the place where Little-faith')),
        ('The Enchanted Ground', at(p2, 744, 'By this time they were got to the Enchanted Ground')),
        ('Beulah and the River', at(p2, 779, 'After this, I beheld until they were come unto the Land of Beulah')),
    ]

    # Headings and title lines.
    for i in (0, 1028):
        p1[i][0] = 'h'
    p1[37][0] = 'sig'                            # JOHN BUNYAN.
    p1[38][0] = 'h'
    p1[39][0] = 'sub'
    for i in range(0, 9):
        p2[i][0] = 'tp'
    p2[9][0] = 'h'
    for i in (48, 50):
        p2[i][0] = 'h'
    p2[49][0] = 'sub'
    p2[51][0] = 'sub'
    p2[52][1] = 'Some' + p2[52][1][4:]          # Offor sets the first word in capitals
    for b in p2[10:48]:                         # the verse preface: OBJECTION / ANSWER lines
        if b[0] == 'p' and re.match(r'(OBJECTION|ANSWER)', b[1]):
            b[0] = 'sub'
    # "Is the hearty prayer of / The Author, / JOHN BUNYAN." ends the verse preface
    sections = []
    for part, stops, bl in (('The First Part', s1, p1), ('The Second Part', s2, p2)):
        for k, (name, i) in enumerate(stops):
            j = stops[k + 1][1] if k + 1 < len(stops) else len(bl)
            sections.append({'part': part, 'title': name, 'blocks': bl[i:j]})
    sections[0]['blocks'] = [['tp', title1678]] + sections[0]['blocks']
    return sections


def main():
    pg131, pg6048, tcp, out = sys.argv[1:5]
    p1, p2 = part1(pg131), part2(pg6048)
    same, total = check_part1(p1, tcp)
    print(f'Part I: {same:,} of the 1678 first edition\'s {total:,} words found in order ({same / total:.1%}).'
          ' The rest are mostly spelling (Countrey/country) and words the 1678 scan could not read.', file=sys.stderr)
    sections = build(p1, p2, title_page_1678(tcp))
    book = {
        'id': 'pilgrims-progress',
        'title': "The Pilgrim's Progress",
        'subtitle': 'From This World to That Which Is to Come',
        'author': 'John Bunyan',
        'year': '1678 & 1684',
        'sections': sections,
    }
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, separators=(',', ':'))
    words = sum(len(b[1].split()) for s in sections for b in s['blocks'])
    print(f'{len(sections)} sections, {words:,} words -> {out}', file=sys.stderr)


if __name__ == '__main__':
    main()
