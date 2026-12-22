"""The credits page (credits/index.html): every Bible text and other source the site uses, with its licence, holder
and link.

  python tools/credits/build_credits.py read    reads each text's own licence page on eBible.org, and the list of
                                                extra texts, into tools/credits/sources.json (needs the internet)
  python tools/credits/build_credits.py page    writes credits/index.html from sources.json and js/app.js
  python tools/credits/build_credits.py check   fails when a text the reader offers is not on the page

Run read and page after a text is added (js/app.js LANG_TEXTS, or the BibleApp-texts repository). Texts that do not
come from eBible.org, and the sources that are not texts, are written out below with where their licence was read.
"""
import html
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
SOURCES = os.path.join(HERE, "sources.json")
PAGE = os.path.join(ROOT, "credits", "index.html")
REMOTE = "https://freebiblos.com/BibleApp-texts/texts/index.json"
sys.path.insert(0, os.path.join(HERE, "..", "texts"))

CC = {
    "by": "CC BY 4.0", "by-sa": "CC BY-SA 4.0", "by-nd": "CC BY-ND 4.0",
    "by-nc": "CC BY-NC 4.0", "by-nc-nd": "CC BY-NC-ND 4.0",
}
SM = "https://github.com/scrollmapper/bible_databases"
OB = "https://github.com/seven1m/open-bibles"

# Texts that are not from eBible.org: (what the edition is, licence, link). The licence is what the source itself says
# (scrollmapper: sources/<language>/<name>/README.md; open-bibles: README.md), read on 21 December 2026.
PD = "Public domain"
OTHER = {
    "de-elb": ("Elberfelder Bibel, 1905", PD, SM), "es-rv": ("Reina-Valera, 1909", PD, SM),
    "fr-mar": ("Bible de David Martin, 1744", PD, SM), "tl-ab": ("Ang Biblia, 1905", PD, SM),
    "ru-syn": ("Synodal translation, 1876", PD, SM), "nl-sv": ("Statenvertaling, 1637", PD, SM),
    "pl-gd": ("Biblia Gdańska, 1881 edition", PD, SM), "hu-kar": ("Károli Bible, 1908 revision", PD, SM),
    "cs-bkr": ("Bible kralická", PD, SM), "sv-1917": ("Swedish Bible, 1917", PD, SM),
    "no-1930": ("Norwegian Bible, 1930", PD, SM),
    "da-1871": ("Old Testament 1871, New Testament 1907", PD, SM), "fi-1776": ("Biblia, 1776", PD, SM),
    "ja-kougo": ("Kougo-yaku, 1954 and 1955", PD, SM), "el-vam": ("Neophytos Vamvas, 1850", PD, SM),
    "ml-1910": ("Sathyavedapusthakam, 1910", PD, SM), "my-jud": ("Adoniram Judson, 1835", PD, SM),
    "sr-dk": ("Daničić-Karadžić, in Ekavian spelling", PD, SM), "mg-1865": ("Baiboly, 1865", PD, SM),
    "en-ukjv": ("Updated King James Version", PD, SM),
    "de-lut": ("Luther Bible, 1912", PD, OB), "it-riv": ("Riveduta (Luzzi), 1927", PD, OB),
    "zh-cuv": ("Chinese Union Version, 1919, simplified characters", PD, OB),
    "zh-cuvt": ("Chinese Union Version, 1919, traditional characters", PD, OB),
    "vi-1934": ("Cadman Bible, 1934", PD, OB),
    "en-akjv": ("Michael Peter (Stone) Engelbrite, 1999", PD,
                "https://studybible.info/version/AKJV"),
    "bcl-1909": ("New Testament, British and Foreign Bible Society, Manila, 1909; read from the University of "
                 "Michigan’s scan", PD, "https://archive.org/details/ajg9045.0001.001.umich.edu"),
}
# Texts that came as "public domain" and are not: the collection they were taken from has withdrawn them since
# (open-bibles, 6 November 2026: "restricted", or a licence it could not verify). What their holders say, and the link.
# Two more, Bulgarian (Veren) and Albanian (Diodati i Ri), were taken off the site on 21 December 2026.
HELD = {
    "mi": ("The 1952 text. © Bible Society New Zealand, which offers its 2012 edition of it under CC BY-NC 4.0.",
           "https://ebible.org/mri2012/copyright.htm"),
}
# Texts taken from one place that turned out to be another's: read there as well.
ALSO_EBIBLE = {"th": "thaKJV"}
# What else a page says: the holder's own notice there names other terms than the ones eBible.org gives below it.
NOTES = {
    "dwrENT": "The holder’s own notice, on the same page, says CC BY-NC-ND 3.0.",
    "tbzsim": "The holder’s own notice, on the same page, says CC BY-NC-ND 3.0.",
    "yal": "The holder’s own notice, on the same page, says CC BY-NC-ND 3.0.",
    "id-ayt": "The holder’s own notice, on the same page, says Attribution, Non-Commercial and ShareAlike.",
}
ORIGINALS = [
    ("kjv", "English", "King James Version (KJV)", "The 1769 text, public domain. In the United Kingdom its printing is "
     "reserved to the Crown’s licensees by letters patent.", None),
    ("lxx-en", "English", "Septuagint (Brenton English)", "Sir Lancelot C. L. Brenton, 1844 and 1851. Public domain.",
     "https://ebible.org/eng-Brenton/copyright.htm"),
    ("lxx-gr", "Greek", "Septuagint (Greek)", "The Greek printed with Brenton’s Septuagint, 1851. Public domain.",
     "https://ebible.org/grcbrent/copyright.htm"),
    ("tr", "Greek", "New Testament (Textus Receptus)", "F. H. A. Scrivener, 1894, with words and accents restored from Dr. "
     "Maurice Robinson’s files. Public domain.", "https://github.com/byztxt"),
    ("wlc", "Hebrew", "Hebrew (Westminster Leningrad Codex)", "From the Westminster Leningrad Codex; the vowel points are "
     "kept and the cantillation marks left out. Public domain.", "https://www.tanach.us/"),
    ("apoc", "English", "The King James Apocrypha", "The 1769 text, public domain.", None),
]


# Holders' addresses on eBible.org's pages that no longer answer (tried on 21 December 2026), and what stands for them.
LINKS = {
    "http://https://www.wycliffe.org/": "https://www.wycliffe.org/",
    "http://currah.download/pages/wolof/bible/contact/index.html": "",
    "https://www.belreform.org": "",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; licence reader)"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8-sig")


def app_texts():
    src = open(os.path.join(ROOT, "js", "app.js"), encoding="utf-8").read()
    block = src[src.index("const LANG_TEXTS = ["):]
    block = block[:block.index("\n  ]")]
    out = []
    for m in re.finditer(r"^\s*\[('(?:[^'\\]|\\.)*'|\"[^\"]*\")((?:,\s*(?:'(?:[^'\\]|\\.)*'|\"[^\"]*\"))+)\]", block, re.M):
        parts = [x[1:-1] for x in re.findall(r"'(?:[^'\\]|\\.)*'|\"[^\"]*\"", m.group(0))]
        out.append(parts[:3])   # id, language, name
    return out


def licence_page(ebid):
    """What a text's own page on eBible.org says of it."""
    url = f"https://ebible.org/{ebid}/copyright.htm"
    h = fetch(url)
    body = h[h.index("<body"):]
    plain = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip()
    line = lambda label: next((plain(m) for m in re.findall(label + r":(.*?)<br", body, re.S | re.I)), "")
    r = {"ebible": ebid, "page": url, "title": plain(re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S).group(1)),
         "english": plain(re.search(r"<h2[^>]*>(.*?)</h2>", body, re.S).group(1)) if "<h2" in body else ""}
    lic = re.findall(r"made available to you under the terms of the\s*<a href=['\"]https?://creativecommons.org/licenses/([a-z-]+)/([\d.]+)/", body)
    if lic:
        code, version = lic[-1]
        assert version == "4.0", (ebid, version)
        r["licence"] = CC[code]
        r["licence_url"] = f"https://creativecommons.org/licenses/{code}/4.0/"
        c = re.search(r"<p>\s*(?:copyright)?\s*(©.*?)<br", body, re.S | re.I)
        r["copyright"] = plain(c.group(1))
        link = re.search(r"href=['\"](https?://[^'\"]+)", c.group(1))
        r["link"] = LINKS.get(link.group(1), link.group(1)) if link else ""
        r["by"], r["contributor"] = line("Translation by"), line("Contributor")
        # Biblica's own words for its notice, in English
        text = [plain(x) for x in re.split(r"<br\s*/?>|</p>|</?div[^>]*>", body)]
        text = [re.sub("[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", x).strip() for x in text]
        found = [m.group(0) for x in text for m in [re.match(
            r"Biblica® Open .*|“Biblica” is a trademark registered in the United States Patent and Trademark Office by "
            r"Biblica, Inc\. Used with permission\.|Copyright © [\d, ]+ by Biblica, Inc\.", x)] if m]
        r["notice"] = list(dict.fromkeys(found))
    else:
        assert "Public Domain" in body or "public domain" in body.lower(), ebid
        r["licence"] = PD
    return r


def read():
    import build_langs as bl
    out = {"read": time.strftime("%Y-%m-%d"), "app": {}, "more": []}
    for tid, (src, name, *_rest) in bl.TEXTS.items():
        if src == "eb":
            out["app"][tid] = licence_page(name)
            time.sleep(0.3)
    for tid, ebid in ALSO_EBIBLE.items():
        out["app"][tid] = licence_page(ebid)
    for e in json.loads(fetch(REMOTE)):
        out["more"].append({"id": e["id"], "group": e["group"], "name": e["name"], **licence_page(e["id"])})
        time.sleep(0.3)
    with open(SOURCES, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(len(out["app"]), "texts in the app and", len(out["more"]), "more read")


esc = lambda s: html.escape(s, quote=True)


def entry(tid, group, name, lines, notes=()):
    c = "".join(f'<span class="c">{x}</span>' for x in lines) + "".join(f'<span class="n">{x}</span>' for x in notes)
    return f'<li id="{esc(tid)}"><span class="l">{esc(group)}</span><span class="t">{esc(name)}</span>{c}</li>'


def ebible_lines(s, tid):
    if s["licence"] == PD:
        return [f'Public domain. From <a href="{s["page"]}">eBible.org</a>.'], []
    holder = esc(s["copyright"])
    if s["link"]:
        who = re.sub(r"^©\s*[\d,–\- ]*", "", s["copyright"]).strip()
        if who and who in s["copyright"]:
            holder = esc(s["copyright"][:-len(who)] if s["copyright"].endswith(who) else "") + f'<a href="{esc(s["link"])}">{esc(who)}</a>'
    lines = [f'{holder}{"" if s["copyright"].endswith(".") else "."} <a href="{s["licence_url"]}" rel="license">{s["licence"]}</a>. '
             f'From <a href="{s["page"]}">eBible.org</a>.']
    notes = [NOTES[tid]] if tid in NOTES else []
    who = lambda x: x and x not in s["copyright"]
    if who(s["by"]):
        notes.append("Translation by " + esc(s["by"]) + ("" if s["by"].endswith(".") else "."))
    if who(s["contributor"]) and s["contributor"] != s["by"]:
        c = esc(s["contributor"]) + ("" if s["contributor"].endswith(".") else ".")
        notes.append(f"<details><summary>Contributors</summary>{c}</details>" if len(c) > 160 else "Contributor: " + c)
    if s["notice"]:
        notes.append(" ".join(esc(x) + ("" if x.endswith(".") else ".") for x in s["notice"]))
    return lines, notes


def left_out():
    """The texts the Android app leaves out: the one setting in js/app-mode.js."""
    src = open(os.path.join(ROOT, "js", "app-mode.js"), encoding="utf-8").read()
    return re.findall(r"'([^']+)'", re.search(r"const LEFT_OUT = \[(.*?)\]", src, re.S).group(1))


def page():
    src = json.load(open(SOURCES, encoding="utf-8"))
    for tid in left_out():
        NOTES[tid] = " ".join(filter(None, [NOTES.get(tid), "On the website; the Android app does not carry it."]))
    free, public, held = [], [], []
    for tid, group, name in app_texts():
        if tid in HELD:
            words, link = HELD[tid]
            held.append((group, entry(tid, group, name, [f'{esc(words)} <a href="{link}">Source</a>.'])))
        elif tid in src["app"]:
            s = src["app"][tid]
            lines, notes = ebible_lines(s, tid)
            (public if s["licence"] == PD else free).append((group, entry(tid, group, name, lines, notes)))
        else:
            what, licence, link = OTHER[tid]
            where = {SM: "scrollmapper/bible_databases", OB: "open-bibles"}.get(link) or re.sub(r"https://([^/]+)/.*", r"\1", link)
            public.append((group, entry(tid, group, name, [f'{esc(what)}. {licence}. From <a href="{link}">{where}</a>.'])))
    for s in src["more"]:
        lines, notes = ebible_lines(s, s["id"])
        (public if s["licence"] == PD else free).append((s["group"], entry(s["id"], s["group"], s["name"], lines, notes)))
    originals = "\n".join(
        entry(tid, lang, name, [esc(words) + (f' <a href="{link}">Source</a>.' if link else "")])
        for tid, lang, name, words, link in ORIGINALS)
    lst = lambda rows: "\n".join(x for _, x in sorted(rows, key=lambda r: r[0].casefold()))
    template = open(os.path.join(HERE, "page.html"), encoding="utf-8").read()
    out = template
    for k, v in {"ORIGINALS": originals, "FREE": lst(free), "PUBLIC": lst(public), "HELD": lst(held),
                 "READ": src["read"]}.items():
        assert "{{" + k + "}}" in out, k
        out = out.replace("{{" + k + "}}", v)
    os.makedirs(os.path.dirname(PAGE), exist_ok=True)
    with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    count = lambda rows: len(rows)
    print(f"free licences {count(free)}, public domain {count(public)}, held {count(held)}")
    # Every text its source, or its holder's own notice, keeps to non-commercial use (js/app-mode.js can leave texts
    # out of the Android app).
    nc = [i for i, s in list(src["app"].items()) + [(s["id"], s) for s in src["more"]]
          if "NC" in s["licence"] or "NC" in NOTES.get(i, "")] + ["mi"]
    print(len(nc), "non-commercial:", " ".join(nc))


def check():
    have = set(re.findall(r'<li id="([^"]+)"', open(PAGE, encoding="utf-8").read()))
    want = {t[0] for t in app_texts()} | {e["id"] for e in json.loads(fetch(REMOTE))} | {"kjv", "lxx-en", "lxx-gr", "wlc"}
    missing = sorted(want - have)
    print(len(want), "texts offered;", "missing from the page: " + ", ".join(missing) if missing else "all on the page")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"read": read, "page": page, "check": check}[sys.argv[1]]()
