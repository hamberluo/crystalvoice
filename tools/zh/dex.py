"""Pokédex entries: zh/text/dex.tsv (key, en_hash, en, zh, category_en, category, note).

`key` is the entry's label without "PokedexEntry". An entry has two pages of two lines, {PARA} between them; lines are
broken as in the speech box. An empty zh or category leaves the English.
"""
import csv
import hashlib
import re

import text

SOURCE = "data/pokemon/dex_entries.asm"
FIELDS = ("key", "en_hash", "en", "zh", "category_en", "category", "note")
CATEGORY_COLUMNS, CATEGORY_CHARS = 11, 7
LABEL = re.compile(r"^(\w+)PokedexEntry::")
LINE = re.compile(r'^\t(db|text|next|page) "([^"]*)"')
END = 0x53


class Entry:
    def __init__(self, key):
        self.key, self.category, self.en, self.first, self.last, self.category_line = key, "", "", None, None, None

    @property
    def hash(self):
        return hashlib.sha1(self.en.encode()).hexdigest()[:10]


def entries(source):
    result, faithful = [], False
    for i, line in enumerate(source.split("\n")):
        label = LABEL.match(line)
        if label:
            result.append(Entry(label[1]))
        elif line.startswith("if DEF(FAITHFUL)"):
            faithful = True
        elif line.startswith(("else", "endc")):
            faithful = False
        m = LINE.match(line)
        if not m or faithful:
            continue
        entry = result[-1]
        macro, value = m[1], m[2].rstrip("@")
        if macro == "db":
            entry.category, entry.category_line = value, i
            continue
        entry.first = i if entry.first is None else entry.first
        entry.last = i + 1
        entry.en += {"text": "", "next": " ", "page": "{PARA}"}[macro] + value
    return result


def read(root):
    path = root / "zh/text/dex.tsv"
    return text.read_table(path) if path.exists() else []


def inject(root, glyphs):
    """{source file: its text with the Chinese entries}"""
    rows = {r["key"]: r for r in read(root)}
    if not rows:
        return {}
    words = text.glossary_words(root)
    source = (root / SOURCE).read_text(encoding="utf-8")
    lines = source.split("\n")

    def data(zh):
        codes = b"".join(glyphs.encode(c) if c not in text.GAME_CHARS else bytes([text.GAME_CHARS[c]]) for c in zh)
        return [f"${b:02x}" for b in codes]

    for e in reversed(entries(source)):
        row = rows.get(e.key)
        if not row:
            continue
        if row["zh"] and row["en_hash"] == e.hash:
            pages = []
            for page in text.layout(row["zh"], words).split("{PARA}"):
                codes = [c for line in page.split("{BR}") for c in [f"${text.BREAK_BYTES['NEXT']:02x}", *data(line)]][1:]
                pages.append("\tdb " + ", ".join([*codes, f"${END:02x}"]))
            lines[e.first:e.last] = pages
        if row["category"] and row["category_en"] == e.category:
            lines[e.category_line] = "\tdb " + ", ".join([*data(row["category"]), f"${END:02x}"])
    return {SOURCE: "\n".join(lines)}


def problems(root, has_glyph):
    rows = read(root)
    if not rows:
        return
    source = {e.key: e for e in entries((root / SOURCE).read_text(encoding="utf-8"))}
    terms, words = text.glossary(root), text.glossary_words(root)
    for key in source.keys() - {r["key"] for r in rows}:
        yield f"dex: {key} is not in the table"
    for r in rows:
        where, e = f"dex: {r['key']}", source.get(r["key"])
        if not e:
            yield f"{where} is gone"
            continue
        if r["category_en"] != e.category:
            yield f"{where}: the category is now {e.category}"
        if len(r["category"]) > CATEGORY_CHARS:
            yield f"{where}: the category is too long"
        missing = [c for c in r["category"] if not has_glyph(c)]
        if missing:
            yield f"{where}: the font has no {' '.join(missing)}"
        if not r["zh"]:
            continue
        t = text.Text(f"{SOURCE}:{r['key']}#1", 0)
        t.en = e.en
        if r["en_hash"] != e.hash:
            yield f"{where}: stale, the English is now {e.en!r} ({e.hash})"
        # the entry stands beside the Pokémon's own name, and is too short to say "Pokémon" each time
        others = [term for term in terms if term[0] != "#mon" and term[0] not in r["key"]]
        for problem in text.problems(t, {**r, "en_hash": t.hash}, others, words, has_glyph):
            yield f"{where}: {problem}"
        pages = text.layout(r["zh"], words).split("{PARA}")
        if len(pages) != 2:
            yield f"{where}: {len(pages)} pages instead of 2"
        for page in pages:
            if "{CONT}" in page or page.count("{BR}") > 1:
                yield f"{where}: more than two lines on a page"
