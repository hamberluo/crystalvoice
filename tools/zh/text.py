#!/usr/bin/env python3
"""Moves the game's texts into tables, checks the translations and puts them into the Chinese build.

usage: text.py extract|check [--scope FILE] [--root DIR]

The scope file lists source files, or file:label for single texts ("*" matches, a ! in
front leaves out; # starts a comment). `extract` adds
their texts to zh/text/<file>.tsv and keeps what is translated; a text whose English changed is marked stale and not
used until someone looks at it and copies the hash `check` prints. `check` lists every problem and exits with 1.

A text is a run of text macros up to its end or up to something else, such as text_asm. In the tables:
{BR} next line, {CONT} scroll, {PARA} new page, {NEXT} and {NEXT1} two rows and one row down, {RAM:symbol},
{NUM:symbol,bytes,digits}, {CALC:a sum for the assembler}, {SOUND:sfx}, {WAIT}, {PAUSE}, {DAY}, {PLURAL}, and {PLAYER} for <PLAYER> and so on.
A translation only needs {PARA}: lines are filled and broken between words by themselves. A {BR} forces a break;
where the next word would still have fitted, `check` asks for a note that starts with "break". A note that starts with
"ok" says that a person has looked at the terms and the breaks, one with "whole" that the lines fit as they are.
"""
import argparse
import csv
import fnmatch
import functools
import hashlib
import logging
import re
import sys
from collections import Counter
from pathlib import Path

import font
import jieba
import names as name_tables

ROOT = Path(__file__).resolve().parents[2]
SCOPE = "zh/text/scope.txt"
FIELDS = ("key", "en_hash", "en", "zh", "note")
FIRST_BANK, BANK_SIZE = 0x90, 0x4000
ROW, PAGE_LINES = 18 * 8, 2

BREAKS = {"line": "BR", "cont": "CONT", "para": "PARA", "next": "NEXT", "next1": "NEXT1"}
COMMANDS = {"text_ram": ("RAM", 1), "text_decimal": ("NUM", 3), "text_sound": ("SOUND", 1), "text_pause": ("PAUSE", 0),
            "text_promptbutton": ("WAIT", 0), "text_today": ("DAY", 0), "text_plural": ("PLURAL", 0)}
ENDS = {"done": 0x52, "text_end": 0x53, "prompt": 0x54}
VOICE = 0x4C  # ZH_VOICE: two more bytes follow, the track's number in 7 bits each with bit 7 set. 0: the sentence goes on
CLOSED = re.compile(r"[。！？…”」』♪～~—♥!?.](\{\w+\})*$")  # a page that ends with its sentence
BREAK_BYTES = {"BR": 0x57, "CONT": 0x58, "PARA": 0x59, "NEXT": 0x56, "NEXT1": 0x55}
# Columns a marker can take. A string in RAM: a Pokemon's nickname has 10.
COLUMNS = {"PLAYER": 7, "RIVAL": 7, "TRENDY": 11, "TARGET": 13, "USER": 13, "ENEMY": 18, "DAY": 5, "RAM": 10, "CALC": 3}
NOT_FIRST, NOT_LAST = "%，。！？、：；…—～·”’）》」』,.!?:)", "“‘（《「『(¥"
# one page of two lines
DESCRIPTIONS = ("data/abilities/descriptions.asm:", "data/items/descriptions.asm:", "data/moves/descriptions.asm:")
# trainers' names that are also words, which `check` cannot tell apart
ALSO_WORDS = set("Park Will Hope Rose April Joy Grace Faith Max French Mark Rob Pat Al Day Red Blue Green Yellow Buck Ray Max Rex "
                 "Bill Al Day Kay Jay Mei En Li Lance Olive Holly Heather Brooke Victor Grant Dale Hall Miller Smith Boy boy "
                 "Grunt Luna Dick Dean Sage Ginger Lily Iris Dent Rich Pierce Parker Carter Tucker Leaf Petrel Archer Piers "
                 "Spin Sue Fox Lung Lang Rod Jack Major Troy Cal Ivy Earl Joe Charles Doug Frank Harry Gail Bridget Misty "
                 "Chuck Karen Clair Finch Pete Josh Crystal Kim Nick Sid".split())
PARTICLES = set("的地得了着过们吗呢吧啊呀啦嘛哦")
LAYOUT = {*BREAK_BYTES, "PLURAL"}

LABEL = re.compile(r"^([A-Za-z_]\w*)::?|^(\.\w+):?")
MACRO = re.compile(r"^\s+(\w+)\b[ \t]*(.*)$")
STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')
TOKEN = re.compile(r"\{([^}]*)\}|(.)", re.S)


class Text:
    """One run of text macros: lines[first:last] of its file."""

    def __init__(self, key, first):
        self.key, self.first, self.last, self.en, self.end = key, first, first, "", None

    @property
    def hash(self):
        return hashlib.sha1(f"{self.en}|{self.end}".encode()).hexdigest()[:10]


def split_comment(rest):
    """A macro's arguments without the comment after them."""
    quoted = False
    for i, ch in enumerate(rest):
        if ch == '"' and rest[i - 1:i] != "\\":
            quoted = not quoted
        elif ch == ";" and not quoted:
            return rest[:i].strip()
    return rest.strip()


def literal(args):
    """What the string arguments spell, or None if they are not all plain strings."""
    args = re.sub(r'STRFMT\("([^"%]*)%d([^"%]*)",\s*([^",]+)\)', r'"\1{CALC:\3}\2"', args)
    if STRING.sub("", args).replace(",", "").strip():
        return None
    value = re.sub(r"\{d:(\w+)\}", r"{CALC:\1}", "".join(STRING.findall(args)))
    return re.sub(r"<(\w+)>", r"{\1}", value)


def built(condition):
    """Whether the Chinese build has what depends on DEF(X). It is made without FAITHFUL, DEBUG and the like."""
    found = re.fullmatch(r"(!?)DEF\((\w+)\)", condition.strip())
    return bool(found and found[1]) if found else None


def parse(path, source):
    """The texts of one source file, in order."""
    texts, current, label, local, count = [], None, "", "", Counter()
    fresh = False  # right after a label, where even a `line` starts a text
    branch = None  # inside `if DEF(X)` within a text: whether this part is built
    opening = None  # the `if` that a text starts with
    lines = source.split("\n")
    for i, line in enumerate(lines):
        word, _, condition = split_comment(line).partition(" ")
        if (current or fresh) and word == "if" and built(condition) is not None:
            inside = [split_comment(s).split(" ")[0] for s in lines[i + 1:i + 20]]
            if current or "endc" in inside and all(w in BREAKS or w in ("text", "else") for w in inside[:inside.index("endc")]):
                branch = built(condition)
                opening = None if current else i
                continue
        if branch is not None and word in ("else", "endc"):
            branch = not branch if word == "else" else None
            continue
        if branch is False:
            continue
        name = LABEL.match(line)
        if name:
            current, fresh = None, True
            label, local = (name[1], "") if name[1] else (label, name[2])
            continue
        if not line.split(";")[0].strip():
            continue
        found = MACRO.match(line)
        macro, rest = found.groups() if found else ("", "")
        args = split_comment(rest)
        if macro == "assert" and (current or fresh):
            continue
        starts, fresh = fresh, False
        if macro == "text" or macro in BREAKS or macro in COMMANDS or (current and macro in ENDS):
            if macro in COMMANDS:
                marker, n = COMMANDS[macro]
                values = [v.strip() for v in args.split(",")] if n else []
                piece = "{" + marker + (":" + ",".join(values) if n else "") + "}"
            else:
                piece = literal(args)
                if piece is None:
                    print(f"{path}:{i + 1}: not a plain string, left in English", file=sys.stderr)
                    if current:
                        texts.pop()
                    current = None
                    continue
                if macro in BREAKS:
                    piece = "{" + BREAKS[macro] + "}" + piece
            if current is None:
                if macro in BREAKS and not starts:
                    continue  # the rest of a text that could not be read
                count[label + local] += 1
                current = Text(f"{path}:{label}{local}#{count[label + local]}", i if opening is None else opening)
                opening = None
                texts.append(current)
            current.en += piece
            current.last = i + 1
            if macro in ENDS:
                current.end = macro
                current = None
        elif macro == "stop_compressing_text" and current:
            current.last = i + 1
        else:
            current = None
    return texts


def read_table(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def write_table(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def table_path(root, source):
    return root / "zh/text" / Path(source).with_suffix(".tsv")


def read_scope(root, scope):
    """{source file: label patterns}"""
    files = {}
    for line in Path(scope).read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if line:
            path, _, label = line.partition(":")
            if "*" in path:
                for found in sorted(root.glob(path)):
                    name = str(found.relative_to(root))
                    if parse(name, found.read_text(encoding="utf-8")):
                        files.setdefault(name, []).append(label or "*")
            else:
                files.setdefault(path, []).append(label or "*")
    return files


def in_scope(root, scope):
    """[(source file, its texts in the scope)]"""
    result = []
    for path, patterns in read_scope(root, scope).items():
        wanted = [p for p in patterns if p[0] != "!"] or ["*"]
        unwanted = [p[1:] for p in patterns if p[0] == "!"]
        texts = []
        for t in parse(path, (root / path).read_text(encoding="utf-8")):
            name = t.key.split(":")[1].split("#")[0]
            if any(fnmatch.fnmatchcase(name, p) for p in wanted) and \
                    not any(fnmatch.fnmatchcase(name, p) for p in unwanted):
                texts.append(t)
        if wanted != ["*"] and not texts:
            sys.exit(f"{path}: no text matches {' '.join(patterns)}")
        result.append((path, texts))
    return result


def extract(root, scope):
    for path, texts in in_scope(root, scope):
        file = table_path(root, path)
        old = {r["key"]: r for r in read_table(file)} if file.exists() else {}
        rows = []
        for t in texts:
            row = old.pop(t.key, None) or {"key": t.key, "en_hash": t.hash, "en": t.en, "zh": "", "note": ""}
            if row["en"] != t.en or row["en_hash"] not in (t.hash, ""):
                row.update(en=t.en, en_hash="" if row["zh"] else t.hash, note="stale" if row["zh"] else row["note"])
            rows.append(row)
        rows += [r for r in old.values() if r["zh"]]  # out of the scope, or gone from the source: `check` says so
        if rows:
            write_table(file, rows)


def width(line):
    """Pixels, with every marker at its longest."""
    x = 0
    for marker, ch in TOKEN.findall(line):
        if marker or len(ch.encode()) < 2 or ch in GAME_CHARS:
            name, _, args = marker.partition(":")
            columns = int(args.split(",")[2]) if name == "NUM" else COLUMNS.get(name, 0 if marker else 1)
            x = ((x + 7) // 8 * 8 if ch in " ★▼▲◀▶▷" and ch else x) + 8 * columns
        else:
            x += 12
    return x


GAME_CHARS = font.game_chars()


def pieces(line, words):
    """What may not be broken: words, markers, and the particles and punctuation that have to stay with them."""
    found = []
    for part in re.split(r"(\{[^}]*\})", line):
        if part.startswith("{"):
            found.append(part)
        elif part:
            found += tokenizer(tuple(words)).cut(part, HMM=False)
    result = []
    for piece in found:
        if result and (piece[0] in NOT_FIRST or piece in PARTICLES or result[-1][-1] in NOT_LAST):
            result[-1] += piece
        else:
            result.append(piece)
    return result


@functools.cache
def tokenizer(words):
    jieba.setLogLevel(logging.WARNING)
    t = jieba.Tokenizer()
    for word in words:
        t.add_word(word, 10 ** 7)
    return t


def fill(parts, carry):
    """Lines of whole pieces. With `carry`, no sentence leaves its first character alone at the end of a line."""
    lines = [[]]
    for piece in parts:
        line = lines[-1]
        if line and width("".join(line) + piece) > ROW:
            lone = carry and len(line) > 1 and len(line[-1]) == 1 and line[-2][-1] in "。！？…"
            lines.append([line.pop()] if lone else [])
        lines[-1].append(piece)
    return ["".join(line) for line in lines]


def layout(zh, words):
    """The translation with every line filled. `words` (names, terms) are kept whole."""
    pages = []
    for page in zh.split("{PARA}"):
        parts = [pieces(forced, words) for forced in re.split(r"\{(?:BR|CONT)\}", page)]
        lines, loose = ([line for part in parts for line in fill(part, carry)] for carry in (True, False))
        if len(lines) > len(loose):
            lines = loose
        pages.append("".join(line + ("" if i == len(lines) - 1 else "{BR}" if i == 0 else "{CONT}")
                             for i, line in enumerate(lines)))
    return "{PARA}".join(pages)


def finished(text, row, words):
    """The translation as it is shown. A note that starts with "whole" keeps its lines as they are."""
    return layout(row["zh"], words) if in_box(text) and not row["note"].startswith("whole") else row["zh"]


def in_box(text):
    """Whether a text is for the speech box, not a layout of its own."""
    return text.key.startswith(DESCRIPTIONS) or "{NEXT}" not in text.en and "{NEXT1}" not in text.en


def glossary(root):
    """[(English, its Chinese names)], from the glossary and from the names that texts mention."""
    path = root / "zh/glossary.tsv"
    terms = {r["en"]: r["zh"].split("/") for r in read_table(path)} if path.exists() else {}
    for r in name_tables.read(root):
        if r["kind"] in ("mon", "item", "place", "person") and r["zh"] and r["en"] not in ALSO_WORDS:
            terms.setdefault(r["en"], [r["zh"]])
    return sorted((t for t in terms.items() if re.search("[A-Za-z]", t[0])), key=lambda t: -len(t[0]))


def glossary_words(root):
    return tuple(name for _, names in glossary(root) for name in names)


def markers(value):
    return Counter(m for m, _ in TOKEN.findall(value) if m and m not in LAYOUT)


def problems(text, row, terms, words, has_glyph):
    zh = row["zh"]
    if not zh:
        yield "not translated"
        return
    if row["en_hash"] != text.hash:
        yield f"stale, the English is now {text.en!r} ({text.hash})"
    missing, added = markers(text.en) - markers(zh), markers(zh) - markers(text.en)
    for written_out in ("PK", "MN", "BOLDP", "LV"):
        del missing[written_out]
    if missing or added:
        yield f"markers differ: {sorted(missing.elements())} missing, {sorted(added.elements())} added"
    box = in_box(text)
    if text.key.startswith(DESCRIPTIONS) and re.search(r"\{(PARA|CONT)\}", layout(zh, words)):
        yield "more than two lines"
    for page in zh.split("{PARA}"):
        used = 1
        for mark in re.findall(r"\{(BR|CONT)\}", page):
            if mark == "BR":
                used += 1
            elif used < PAGE_LINES:
                yield "lines: {CONT} before the second line is used"
        if box and used > PAGE_LINES:
            yield f"lines: {used} on a page"
        forced = re.split(r"\{(?:BR|CONT)\}", page)
        for line, rest in zip(forced, forced[1:]):
            last = re.split(r"\{(?:BR|CONT)\}", layout(line, words))[-1]
            if box and rest and not row["note"].startswith(("break", "whole", "ok")) and width(last + pieces(rest, words)[0]) <= ROW:
                yield f"breaks early, there is room after: {last}"
    for line in re.split(r"\{(?:BR|CONT|PARA|NEXT|NEXT1)\}", finished(text, row, words)):
        if width(line) > ROW and not row["note"].startswith("whole"):
            yield f"too wide: {width(line)} px of {ROW}: {line}"
    missing = sorted({c for m, c in TOKEN.findall(zh) if c and c not in GAME_CHARS and not has_glyph(c)})
    if missing:
        yield f"the font has no {' '.join(missing)}"
    if row["note"].startswith("ok"):
        return
    plain = re.sub(r"\{[^}]*\}", " ", text.en)
    for en, names in terms:
        if en not in plain:
            continue
        plain, found = re.subn(rf"(?<![A-Za-z]){re.escape(en)}(?![a-z0-9]|'t)", " ", plain)
        if found and not any(n in zh for n in names):
            yield f"{en} is {'/'.join(names)} in the glossary"


def check(root, scope):
    terms = glossary(root)
    words, has_glyph, bad = glossary_words(root), font.glyph_test(), 0
    for path, texts in in_scope(root, scope):
        file = table_path(root, path)
        rows = {r["key"]: r for r in read_table(file)} if file.exists() else {}
        for t in texts:
            for problem in problems(t, rows.pop(t.key, {"zh": ""}), terms, words, has_glyph):
                print(f"{t.key}: {problem}")
                bad += 1
    import dex  # which needs this module
    for problem in [*name_tables.problems(root, has_glyph), *dex.problems(root, has_glyph)]:
        print(problem)
        bad += 1
    return 1 if bad else 0


def label(key):
    return "ZhText_" + re.sub(r"\W+", "_", key.replace(".asm:", "_"))


def names():
    source = (ROOT / "constants/charmap.asm").read_text(encoding="utf-8")
    return {n: int(v, 16) for n, v in re.findall(r'^\s*charmap "<(\w+)>",\s*\$(..)', source, re.M)}


def assemble(zh, end, glyphs, voices=None):
    """(assembly lines, size) of one translated text. voices: {page: the track that is its voice}"""
    game = GAME_CHARS
    special = names()
    lines, data, size = [], [], 0

    def flush():
        if data:
            lines.append("\tdb " + ", ".join(f"${b:02x}" for b in data))
            data.clear()

    def cue():
        track = (voices or {}).get(page)
        if track is None:
            return 0
        data.extend((VOICE, 0x80 | track >> 7, 0x80 | track & 0x7F))
        if page == len(pages) or CLOSED.search(pages[page - 1]):
            return 3
        data.extend((VOICE, 0x80, 0x80))
        return 6

    pages, page = zh.split("{PARA}"), 1
    size += cue()
    for marker, ch in TOKEN.findall(zh):
        name, _, args = marker.partition(":")
        if ch:
            code = bytes([game[ch]]) if ch in game else glyphs.encode(ch)
            data += code
            size += len(code)
        elif name == "PLURAL":
            continue
        elif name == "CALC":
            flush()
            lines.append(f'\tdb STRFMT("%d", {args})')
            size += 3
        elif name in BREAK_BYTES or name in special and name not in ("RAM", "NUM", "SOUND", "PAUSE", "WAIT", "DAY"):
            data.append(BREAK_BYTES.get(name) or special[name])
            size += 1
            if name == "PARA":
                page += 1
                size += cue()
        else:
            flush()
            lines.append(f'\tdb "<{name}>"')
            size += 1
            if name == "RAM":
                lines.append(f"\tdw {args}")
                size += 2
            elif name == "NUM":
                symbol, count, digits = args.split(",")
                lines += [f"\tdw {symbol}", f"\tdn {count}, {digits}"]
                size += 3
            elif name == "SOUND":
                lines.append(f"\tdb {args}")
                size += 1
    ends = [ENDS[end]] if end else [ENDS["text_end"]] * 2  # the string's own, then the text's
    data += ends
    flush()
    return lines, size + len(ends)


def spoken(row):
    """What a track number stands for: the page and its words, as other words need another recording."""
    return row["key"], row["page"], hashlib.sha1(row["say"].encode()).hexdigest()[:10]


def tracks(root):
    """{text: {page: track}} of the pages that are recorded."""
    out = {}
    if not (root / "zh/voice/tracks.tsv").exists():
        return out
    number = {(r["key"], r["page"], r["line"]): int(r["track"]) for r in read_table(root / "zh/voice/tracks.tsv")}
    for r in read_table(root / "zh/voice/script.tsv"):
        page = spoken(r)
        if page not in number:
            sys.exit(f"{r['key']}, page {r['page']}: no track says this line, run tools/zh/voice_pack.py number")
        out.setdefault(r["key"], {})[int(r["page"])] = number[page]
    return out


def inject(root, glyphs):
    """({source file: its text with the translations called for}, the assembly of the translations).

    Texts that are not translated, or whose English changed, stay English.
    """
    changed, asm, bank, room = {}, [], FIRST_BANK - 1, 0
    base, words, voices = root / "zh/text", glossary_words(root), tracks(root)
    for file in sorted(base.rglob("*/*.tsv")):
        path = file.relative_to(base).with_suffix(".asm").as_posix()
        rows = {r["key"]: r for r in read_table(file)}
        source = (root / path).read_text(encoding="utf-8")
        lines = source.split("\n")
        local = dict(re.findall(r"(?m)^DEF (\w+) EQU (.+)$", source))  # the map's own constants
        for t in reversed(parse(path, source)):
            row = rows.get(t.key)
            if not row or not row["zh"] or row["en_hash"] != t.hash:
                if row and row["zh"]:
                    print(f"left in English, the source changed: {t.key}", file=sys.stderr)
                continue
            zh = finished(t, row, words)
            body, size = assemble(zh, t.end, glyphs, voices.get(t.key))
            for name in set(re.findall(r"\w+", " ".join(re.findall(r"\{CALC:([^}]*)\}", zh)))) & local.keys():
                asm.append(f"DEF {name} EQU {local.pop(name)}\n")
            if size > room:
                bank, room = bank + 1, BANK_SIZE
                asm.append(f'\nSECTION "Zh Text {bank:02x}", ROMX[$4000], BANK[${bank:02x}]\n')
            room -= size
            asm.append(f"{label(t.key)}::\n" + "\n".join(body) + "\n")
            lines[t.first:t.last] = [f"\t{'text_farend' if t.end else 'text_far'} {label(t.key)}"]
            if t.end:  # as after "done", or a radio line that follows is compressed, which the radio cannot read
                lines.insert(t.first + 1, "\tDEF _stopped_compressing_text = 0")
        if lines != source.split("\n"):
            changed[path] = "\n".join(lines)
    return changed, "\n".join(asm)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("extract", "check"))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--scope", type=Path)
    args = parser.parse_args()
    scope = args.scope or args.root / SCOPE
    if args.command == "extract":
        return extract(args.root, scope)
    return check(args.root, scope)


if __name__ == "__main__":
    sys.exit(main())
