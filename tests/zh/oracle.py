"""What Chinese text must look like, drawn from the same fonts without the game's code."""
import re
import tempfile
from functools import cache
from pathlib import Path

from PIL import Image, ImageChops

import font
from conftest import ROOT

BUILT = ROOT / "build/zh"
CONTROL = {"\n": 0x57, "\v": 0x58, "\f": 0x59}  # <LINE> <CONT> <PARA>
DONE = 0x52
LV = "\ue000"  # <LV>, a single character
GLYPH_Y = 4  # in the 16 px of a line


@cache
def codes():
    """Every character's bytes, as the build's own maps have them."""
    game = (ROOT / "constants/charmap.asm").read_text(encoding="utf-8")
    table = {c: bytes([int(v, 16)]) for c, v in re.findall(r'^\s*charmap "(.)",\s*\$(..)\s*$', game, re.M)}
    zh = (BUILT / "zh/zh_charmap.inc").read_text(encoding="utf-8")
    table.update({c: bytes([int(a, 16), int(b, 16)]) for c, a, b in re.findall(r'"(.)", \$(..), \$(..)', zh)})
    table[LV] = b"\xD6"
    return table


def encode(text):
    return b"".join(bytes([CONTROL[c]]) if c in CONTROL else codes()[c] for c in text)


def mask(rows, width):
    image = Image.new("1", (width, len(rows)))
    image.putdata([row >> (width - 1 - x) & 1 for row in rows for x in range(width)])
    return image


def render(line, cols):
    """One line of text, 16 px high."""
    image, x = Image.new("1", (cols * 8, 16)), 0
    glyphs, latin = (BUILT / "zh/zh_font.bin").read_bytes(), (BUILT / "gfx/font/narrow.1bpp").read_bytes()
    for ch in line:
        code = codes()[ch]
        if len(code) == 2:
            i = ((code[0] - font.FIRST) * font.PAGE + code[1] - 0x80) * 24
            rows = [int.from_bytes(glyphs[i + y * 2:i + y * 2 + 2], "big") >> 4 for y in range(12)]
            image.paste(mask(rows, 12), (x, GLYPH_Y))
            x += 12
        else:
            if ch in " ★▼▲◀▶▷":
                x = (x + 7) // 8 * 8
            if ch != " ":
                i = (code[0] - 0x80) * 8
                image.paste(mask(latin[i:i + 8], 8), (x, 8))
            x += 8
    assert x <= cols * 8, f"{line} is too wide for {cols}"
    return image


def seen(r, x, y, cols, white=False):
    """The ink, dark or white, on the screen where a line written at tile (x, y) belongs."""
    box = (x * 8, y * 8 - 8, (x + cols) * 8, y * 8 + 8)
    return r.image().crop(box).convert("L").point(lambda v: 255 * (v > 240 if white else v < 100), "1")


def same(r, x, y, line, cols=18, white=False):
    return ImageChops.logical_xor(seen(r, x, y, cols, white), render(line, cols)).getbbox() is None


def assert_text(r, x, y, text, cols=18, white=False):
    """`text`'s lines, two tiles apart from (x, y) on, and nothing else in their rows."""
    for i, line in enumerate(text.split("\n")):
        if not same(r, x, y + 2 * i, line, cols, white):
            sheet = Image.new("L", (cols * 8, 34), 128)
            sheet.paste(seen(r, x, y + 2 * i, cols, white), (0, 0))
            sheet.paste(render(line, cols), (0, 18))
            path = Path(tempfile.mkdtemp(prefix="zh-text-")) / "seen-over-expected.png"
            sheet.resize((cols * 32, 136)).save(path)
            r.shot(path.with_name("screen.png"))
            raise AssertionError(f"line {i + 1} of {text!r} looks different: {path}")


def line_at(r, x, top, text, cols):
    """Whether the 12 pixel rows from `top` on say `text`, for screens whose lines are not two tiles apart."""
    ink = r.image().crop((x * 8, top, (x + cols) * 8, top + 12)).convert("L").point(lambda v: 255 * (v < 100), "1")
    return ImageChops.logical_xor(ink, render(text, cols).crop((0, GLYPH_Y, cols * 8, 16))).getbbox() is None


def assert_line(r, x, top, text, cols):
    if not line_at(r, x, top, text, cols):
        path = Path(tempfile.mkdtemp(prefix="zh-line-")) / "screen.png"
        r.shot(path)
        raise AssertionError(f"no {text!r} at column {x}, line {top}: {path}")
