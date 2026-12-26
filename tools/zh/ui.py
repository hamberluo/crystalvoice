"""Strings of menus and screens: zh/text/ui.tsv (file, en, zh, note), replaced where they stand in the source.

`en` is a whole string literal, its end sign and spaces included. Every such string of the file is replaced.
"""
import csv
import re

TOKEN = re.compile(r"<[^>]*>|[^\x00-\x7f♂♀]|[^<\x80-\U0010ffff]+|[♂♀]")
COMMENT = re.compile(r'^((?:[^";]|"[^"]*")*)(;.*)?$')


def read(root):
    path = root / "zh/text/ui.tsv"
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def encode(zh, glyphs):
    """What goes after `db`."""
    chars = glyphs.index.keys()
    return ", ".join(", ".join(f"${b:02x}" for b in glyphs.encode(t)) if t in chars else f'"{t}"' for t in TOKEN.findall(zh))


def code(line):
    """A line without its comment, and the comment."""
    m = COMMENT.match(line)
    return (m[1], m[2] or "") if m else (line, "")


def replace(root, changed, glyphs):
    """{source file: its text with Chinese strings}. `changed` holds the texts of files other steps changed already."""
    result = {}
    for path in dict.fromkeys(r["file"] for r in read(root)):
        source = changed.get(path) or (root / path).read_text(encoding="utf-8")
        strings = {f'"{r["en"]}"': encode(r["zh"], glyphs) for r in read(root) if r["file"] == path}
        lines = []
        for line in source.split("\n"):
            text, comment = code(line)
            new = re.sub(r'"[^"]*"', lambda m: strings.get(m[0], m[0]), text)
            if new != text and new.lstrip().startswith("li "):
                new = new.replace("li ", "db ", 1).rstrip() + ', "@"\n\tredef list_index += 1'
            if new != text:
                new = re.sub(r"\btext (?=[\"$])", "db ", new)  # `text` takes strings only
            lines.append(new + comment)
        result[path] = "\n".join(lines)
    return result


def problems(root, has_glyph):
    seen = set()
    for r in read(root):
        where = f"ui: {r['file']}"
        if not (root / r["file"]).exists():
            yield f"{where} is gone"
            continue
        source = "\n".join(code(line)[0] for line in (root / r["file"]).read_text(encoding="utf-8").split("\n"))
        if f'"{r["en"]}"' not in source:
            yield f"{where}: no string {r['en']}"
        where += f": {r['en']}"
        if (r["file"], r["en"]) in seen:
            yield f"{where}: twice"
        seen.add((r["file"], r["en"]))
        if not r["zh"]:
            yield f"{where}: not translated"
        elif r["zh"].endswith("@") != r["en"].endswith("@"):
            yield f"{where}: the end sign differs"
        missing = [c for c in r["zh"] if ord(c) > 127 and c not in "♂♀" and not has_glyph(c)]
        if missing:
            yield f"{where}: the font has no {' '.join(missing)}"
