"""Finds English left on screenshots: three or more letters of the game's font in a row.

    scan_latin.py SHOT.png...
"""
import re
import sys
from functools import cache
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / "gfx/font/normal.png"
LETTERS = {**{chr(65 + i): i for i in range(26)}, **{chr(97 + i): 32 + i for i in range(26)}}  # tile in the font
KEPT = {"Shift", "Del", "End", "EXP", "OFF", "PSN", "BRN", "FRZ", "PAR", "SLP", "FNT", "TOX", "POKEMON"}  # docs/zh/style.md


def ink(image, x, y, darkest):
    cell = image.crop((x, y, x + 8, y + 8)).tobytes()
    pick = min(cell) if darkest else max(cell)
    return tuple(v == pick for v in cell)


@cache
def letters():
    font = Image.open(FONT).convert("L")
    across = font.width // 8
    return {ink(font, i % across * 8, i // across * 8, True): c for c, i in LETTERS.items()}


def words(image, kept=KEPT):
    """The English words on a screenshot, with the tile each starts at."""
    image, found = image.convert("L"), []
    for y in range(image.height // 8):
        for darkest in (True, False):
            row = "".join(letters().get(ink(image, x * 8, y * 8, darkest), " ") for x in range(image.width // 8))
            found += [(m[0], m.start(), y) for m in re.finditer(r"[A-Za-z]{3,}", row) if m[0] not in kept]
    return found


def main():
    bad = 0
    for path in sys.argv[1:]:
        for word, x, y in words(Image.open(path)):
            print(f"{path}: {word} at {x}, {y}")
            bad = 1
    return bad


if __name__ == "__main__":
    sys.exit(main())
