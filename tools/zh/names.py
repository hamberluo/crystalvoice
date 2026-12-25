"""Names: zh/text/names.tsv (kind, en, zh, source, note), put into the game in one of two ways.

Moves, items, places and the like are replaced in their own tables. Names that can end up in a save (species, for
nicknames; people; the player's presets) stay English in memory and are looked up when drawn, see zh/names.asm.
An English name that needs two Chinese ones has its comment in the table added: "Swimmer (SWIMMERF)".
"""
import csv
import re

KINDS = {  # kind: (files, the longest a name may be)
    "move": (["data/moves/names.asm"], 12),
    "item": ([f"data/items/{n}.asm" for n in ("names", "key_names", "special_names", "apricorn_names", "wing_names",
                                               "exp_candy_names")], 12),
    "ability": (["data/abilities/names.asm"], 12),
    "nature": (["data/natures.asm"], 8),
    "type": (["data/types/names.asm"], 8),
    "badge": (["data/events/badge_names.asm"], 12),
    "class": (["data/trainers/class_names.asm"], 12),
    "place": (["data/maps/landmarks.asm"], 14),
}
DRAWN = {"mon": 10, "person": 10, "player": 6}
SPECIES = "data/pokemon/names.asm"
LOOKS = ["male", "female", "enby", "beta"]  # in the order of the PLAYER_* constants
PRESETS = 4  # for each, as zh/names.asm expects
PLAYER_EN = 7  # letters a save has room for
STRING = re.compile(r'"([^"]*)"')
ENTRY = re.compile(r'^(\s*|\S+:\s*)(li|db|rawchar) "([^"]*)"')


def read(root):
    path = root / "zh/text/names.tsv"
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def size(zh):
    return sum(1 if ord(c) < 128 or c in "♂♀" else 2 for c in zh)


def plain(literal):
    return literal.rstrip("@").replace("¯", " ").strip()


def entries(source):
    """(line number, match) of every name in one of the game's tables."""
    for i, line in enumerate(source.split("\n")):
        if line.startswith("NatureIndicators"):
            return
        m = ENTRY.match(line)
        if m:
            yield i, m


def encode(zh, glyphs):
    """What goes after `db` for a name."""
    parts = []
    for ch in zh:
        if ord(ch) < 128 or ch in "♂♀":
            parts.append(f'"{ch}"')
        else:
            parts += ["${:02x}".format(b) for b in glyphs.encode(ch)]
    return ", ".join(parts)


def tables(root, glyphs):
    """{source file: its text with Chinese names}"""
    changed = {}
    zh = {(r["kind"], r["en"]): r["zh"] for r in read(root)}
    if not zh:
        return changed
    for kind, (files, _) in KINDS.items():
        for path in files:
            source = (root / path).read_text(encoding="utf-8")
            lines = source.split("\n")
            for i, m in entries(source):
                lead, macro = m[1], m[2]
                rest = lines[i][m.end():]
                name = zh.get((kind, f"{plain(m[3])} ({rest.strip(' ;')})")) or zh.get((kind, plain(m[3])))
                if not name:
                    continue
                if macro == "li":
                    lines[i] = f'{lead}db {encode(name, glyphs)}, "@"\n\tredef list_index += 1{rest}'
                else:
                    end = ', "@"' if m[3].endswith("@") else ""
                    lines[i] = f"{lead}{macro} {encode(name, glyphs)}{end}{rest}"
            if lines != source.split("\n"):
                changed[path] = "\n".join(lines)
    return changed


OTHER_FIRST = ["b", "&"]  # as in ZhFindName


def drawn(root, glyphs):
    """The assembly of the names looked up when drawn, by first letter, and of the player's presets."""
    rows = read(root)
    asm = ["\tsetcharmap no_ngrams", "ZhNames:"] + [f"\tdw .{chr(65 + i)}" for i in range(26)] + ["\tdw .other"]
    found = {}
    for r in rows:
        if r["kind"] in DRAWN and r["en"][:1].isascii() and r["zh"] != r["en"]:
            found.setdefault(r["en"], r["zh"])
    capitals = [chr(65 + i) for i in range(26)]
    lost = [en for en in found if en[0] not in capitals + OTHER_FIRST]
    assert not lost, f"ZhFindName does not look for {lost}"
    for letter in capitals + ["other"]:
        asm.append(f".{letter}:")
        asm += [f'\tdb "{en}@", {encode(zh, glyphs)}, "@"' for en, zh in sorted(found.items())
                if en[0] == letter or letter == "other" and en[0] in OTHER_FIRST]
        asm.append('\tdb "@"')
    asm.append("ZhPresetMenus::")
    asm += [f"\tdw .{look}" for look in LOOKS]
    presets = {look: [r for r in rows if r["kind"] == "player" and r["note"] == look] for look in LOOKS}
    for look in LOOKS:
        asm += [f".{look}:", "\tdb STATICMENU_CURSOR | STATICMENU_DISABLE_B", f"\tdb {len(presets[look])}"]
        asm += [f'\tdb {encode(r["zh"], glyphs)}, "@"' for r in presets[look]]
    asm.append("ZhPresets::")
    asm += [f'\tdb "{r["en"].ljust(PLAYER_EN + 1, "@")}"' for look in LOOKS for r in presets[look]]
    asm.append("\tsetcharmap default")
    return "\n".join(asm) + "\n"


def problems(root, has_glyph):
    rows = read(root)
    if not rows:
        return
    seen, drawn_names = set(), {}
    for r in rows:
        key = r["kind"], r["en"]
        where = "names: " + " ".join(key)
        if key in seen:
            yield f"{where}: twice"
        seen.add(key)
        limit = KINDS[r["kind"]][1] if r["kind"] in KINDS else DRAWN.get(r["kind"])
        if limit is None:
            yield f"{where}: unknown kind"
            continue
        if not r["zh"]:
            yield f"{where}: not translated"
        elif size(r["zh"]) > limit:
            yield f"{where}: too long, {size(r['zh'])} bytes of {limit}"
        missing = [c for c in r["zh"] if ord(c) > 127 and c not in "♂♀" and not has_glyph(c)]
        if missing:
            yield f"{where}: the font has no {' '.join(missing)}"
        if r["kind"] in DRAWN and drawn_names.setdefault(r["en"], r["zh"]) != r["zh"]:
            yield f"{where}: also a name shown as {drawn_names[r['en']]}"
        if r["kind"] == "player" and len(r["en"]) > PLAYER_EN:
            yield f"{where}: more than {PLAYER_EN} letters"
        if not r["source"]:
            yield f"{where}: no source"
    for kind, files in [(k, f) for k, (f, _) in KINDS.items()] + [("mon", [SPECIES])]:
        for path in files:
            if not (root / path).exists():
                yield f"names: {path} is gone"
                continue
            for _, m in entries((root / path).read_text(encoding="utf-8")):
                if (kind, plain(m[3])) not in seen:
                    yield f"names: {kind} {plain(m[3])}: missing"
    counts = [sum(r["kind"] == "player" and r["note"] == look for r in rows) for look in LOOKS]
    if set(counts) != {PRESETS}:
        yield f"names: player: every look needs {PRESETS} presets, there are {counts}"
