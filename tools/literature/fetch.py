#!/usr/bin/env python3
"""Downloads the sources of the shelf into tools/literature/sources/ (kept out of git), one at a time with a pause.

  python -I tools/literature/fetch.py           fetch what is missing, and check every file against sources.json
  python -I tools/literature/fetch.py --record  also write the size and SHA-256 of new files into sources.json

Project Gutenberg's files come from its own mirror host for programs, gutenberg.pglaf.org; its main site is for people.
The files are only read, never run. A file whose SHA-256 is not the recorded one means the transcription was corrected
since: run build.py and check.py, read what changed, and record it.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = os.path.join(HERE, 'sources')
LIST = os.path.join(HERE, 'sources.json')
MIRROR = 'https://gutenberg.pglaf.org/cache/epub/{n}/{f}'
OTHER = {
    'A30170.xml': 'https://raw.githubusercontent.com/textcreationpartnership/A30170/master/A30170.xml',
    'ia-thoughts-trotter-1910_djvu.txt': 'https://archive.org/download/thoughtstrbywftr00pascuoft/thoughtstrbywftr00pascuoft_djvu.txt',
}


def wanted():
    numbers = set()
    for f in ('books_faith.py', 'books_novels.py', 'books_stories.py'):
        numbers |= {int(n) for n in re.findall(r"^Book\('[\w-]+', (\d+),", open(os.path.join(HERE, f), encoding='utf-8').read(), re.M)}
    files = {f'pg{n}{end}': MIRROR.format(n=n, f=f'pg{n}{end}') for n in sorted(numbers) for end in ('-images.html', '.txt')}
    files.update({f'pg{n}.txt': MIRROR.format(n=n, f=f'pg{n}.txt') for n in (131, 6048)})      # The Pilgrim's Progress
    files.update(OTHER)
    return files


def main():
    os.makedirs(SOURCES, exist_ok=True)
    known = json.load(open(LIST, encoding='utf-8')) if os.path.exists(LIST) else {}
    record, bad = '--record' in sys.argv, 0
    for name, url in wanted().items():
        path = os.path.join(SOURCES, name)
        if not os.path.exists(path):
            print('fetching', url)
            req = urllib.request.Request(url, headers={'User-Agent': 'classics-shelf-builder'})
            data = urllib.request.urlopen(req, timeout=120).read()
            with open(path, 'wb') as f:
                f.write(data)
            time.sleep(3)
        data = open(path, 'rb').read()
        sha = hashlib.sha256(data).hexdigest()
        if name in known and known[name]['sha256'] == sha:
            continue
        if record:
            known[name] = {'url': url, 'bytes': len(data), 'sha256': sha, 'fetched': datetime.date.today().isoformat()}
            print('recorded', name)
        else:
            bad += 1
            print('CHANGED' if name in known else 'NOT RECORDED', name)
    if record:
        with open(LIST, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(dict(sorted(known.items())), f, indent=1)
            f.write('\n')
    print(f'{len(wanted())} files, {bad} not as recorded')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
