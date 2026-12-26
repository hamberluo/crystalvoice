"""Packs the Chinese characters the translation uses: their two-byte codes and their 12x12 bitmaps.

A code is a first byte $0a-$4c, which the game's own character map leaves free, and a second byte $80-$ff, which can
be mistaken for neither a control character nor the end of a string. Codes follow code-point order.
A glyph is 12 rows of 2 bytes, the 12 pixels in the high bits. A first byte's 128 glyphs stay in one bank.
"""
import csv
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FUSION = ROOT.parent / "fusion-pixel-font/2026.10.25/fusion-pixel-12px-proportional-zh_hans.otf"
SIZE, TOP = 12, 3  # the font leaves 3 empty rows above a character
FIRST, LAST, PAGE = 0x0A, 0x4B, 128  # $4c is ZH_VOICE
CAPACITY = (LAST - FIRST + 1) * PAGE
PAGES_PER_BANK = 5
BANK_BYTES = PAGES_PER_BANK * PAGE * 24
MARKER = re.compile(r"\{[^}]*\}")


class MissingGlyph(Exception):
    pass


class Table:
    def __init__(self, chars):
        self.chars = sorted(chars)
        if len(self.chars) > CAPACITY:
            raise ValueError(f"{len(self.chars)} characters, room for {CAPACITY}")
        self.index = {ch: i for i, ch in enumerate(self.chars)}

    def encode(self, ch):
        page, low = divmod(self.index[ch], PAGE)
        return bytes((FIRST + page, 0x80 + low))


def game_chars():
    """{character: byte} of the game's own font. Bytes below the space are parts of the battle screen; @ ends a string."""
    source = (ROOT / "constants/charmap.asm").read_text(encoding="utf-8")
    codes = {ch: int(v, 16) for ch, v in re.findall(r'^\s*charmap "(.)",\s*\$(..)', source, re.M)}
    return {ch: code for ch, code in codes.items() if code >= 0x7F or ch == "@"}


def collect(folder):
    """The characters of every table's translations that need a code."""
    chars = set()
    for path in sorted(Path(folder).rglob("*.tsv")):
        with path.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                chars.update(MARKER.sub("", (row["zh"] or "") + row.get("category", "")))
    return chars - game_chars().keys()


def glyph_test():
    """A function telling whether the font draws a character."""
    font = ImageFont.truetype(str(FUSION), SIZE)
    blank = font.getmask("\U0010FFFD")
    blank = blank.size, bytes(blank)

    def has_glyph(ch):
        mask = font.getmask(ch)
        return mask.getbbox() is not None and (mask.size, bytes(mask)) != blank

    return has_glyph


def bitmap(font, ch):
    image = Image.new("1", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    draw.text((0, -TOP), ch, font=font, fill=1)
    bits = image.tobytes()  # rows are padded to whole bytes: the same 2 bytes a row the game reads
    return bits


def write(path, data):
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def build(chars, out):
    """Writes zh_charmap.inc and zh_font.bin to `out`, leaving files that would not change alone."""
    table, has_glyph = Table(chars), glyph_test()
    font = ImageFont.truetype(str(FUSION), SIZE)
    missing = [ch for ch in table.chars if not has_glyph(ch)]
    glyphs = [bitmap(font, ch) for ch in table.chars]
    if missing:
        raise MissingGlyph("the font has no " + " ".join(missing))
    lines = [f"DEF ZH_GLYPHS EQU {len(glyphs)}\n"]
    lines += ['\tcharmap "{}", ${:02x}, ${:02x}\n'.format(ch, *table.encode(ch)) for ch in table.chars]
    out.mkdir(parents=True, exist_ok=True)
    write(out / "zh_charmap.inc", "".join(lines).encode())
    write(out / "zh_font.bin", b"".join(glyphs))
    return table
