"""The characters a player can type for a name.

zh/text/keyboard.tsv has what each syllable offers, the likeliest first.
zh/saved_chars.txt says how a save writes them: a character's place in it is its number (see zh/keyboard.asm), so
it may only ever grow at the end.
"""
import csv

LETTERS = 6
BASE = 120  # both halves of a number are $80 + 0-119


def read(root):
    path = root / "zh/text/keyboard.tsv"
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return [(r["pinyin"], r["zh"]) for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]


def saved(root):
    path = root / "zh/saved_chars.txt"
    return path.read_text(encoding="utf-8").replace("\n", "") if path.exists() else ""


def number(chars, ch):
    high, low = divmod(chars.index(ch), BASE)
    return bytes((0x80 + high, 0x80 + low))


def asm(root, glyphs):
    rows, chars = read(root), saved(root)
    numbers = {ch: number(chars, ch) for ch in chars}
    out, n = ["\tsetcharmap no_ngrams", "ZhSyllables:"], 0
    for pinyin, zh in rows:
        out += [f'\tdb "{pinyin.ljust(LETTERS, "@")}"', f"\tdw {n}"]
        n += len(zh)
    out += [f'\tdb "{"@" * LETTERS}"', f"\tdw {n}", "ZhCandidates:"]
    out += ["\tdb " + ", ".join(f"${b:02x}" for ch in zh for b in numbers[ch]) for _, zh in rows]
    out += ["\tsetcharmap default", 'SECTION "Zh Saved", ROMX', f"DEF ZH_SAVED_CHARS EQU {len(chars)}", "ZhSavedGlyphs:"]
    out += ["\tdb " + ", ".join(f"${b:02x}" for b in glyphs.encode(ch)) for ch in chars]
    return "\n".join(out) + "\n"


def problems(root):
    rows, chars = read(root), saved(root)
    if len(set(chars)) != len(chars):
        yield "saved_chars: a character is there twice"
    if len(chars) > BASE // 2 * BASE:
        yield "saved_chars: too many"
    syllables = [p for p, _ in rows]
    if syllables != sorted(set(syllables)):
        yield "keyboard: syllables out of order or twice"  # a prefix must match one run of them
    for pinyin, zh in rows:
        if not (0 < len(pinyin) <= LETTERS and pinyin.isascii() and pinyin.islower()):
            yield f"keyboard: {pinyin}: not a syllable"
        if len(set(zh)) != len(zh):
            yield f"keyboard: {pinyin}: a character twice"
    typed = {ch for _, zh in rows for ch in zh}
    if typed != set(chars):
        yield "keyboard: not the same characters as saved_chars: " + "".join(sorted(typed ^ set(chars)))
