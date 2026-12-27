"""Faults that show on any screen, whatever it says: characters cut in half, text that stands in a frame's line, and
text that the LCD looks for in the wrong bank.

With ZH_LOOK=folder every test looks after each step, and leaves a picture of each new fault there. See docs/zh/checks.md.
"""
import hashlib
import json
import os
from pathlib import Path

FIRST, LAST = 0x80, 0xFF
SPACE, ACROSS, DOWN = 0x7F, (0xF9, 0xFE), (0xFB, 0xFC)
LOWER = 0x80
NAMES = 0x7F  # ZH_HUD_TAKEN: the names in battle, which the pool does not follow


def pool(r):
    """[{tile: what it shows} for both VRAM banks]"""
    out, vram = [], r.vram()
    for side, name in enumerate(("wZhPool0", "wZhScreenPool")):
        bank, at = r.symbols[name]
        data = r.read_at(bank, at, 0x400)
        out.append({t: tuple(data[t + 0x100 * i] for i in range(4)) for t in range(0x100)
                    if data[t] not in (0, NAMES) and written(vram, side, t)})
    return out


def picture(vram, bank, tile):
    at = bank * 0x2000 + (0x800 if tile & 0x80 else 0x1000) + (tile & 0x7F) * 16
    return vram[at:at + 16]


def written(vram, side, tile):
    """Whether the tile has two colors, as text does; a map leaves the pool as it was, and loads its own over it."""
    data = picture(vram, side, tile)
    one, two = data[::2], data[1::2]
    return one == two or any(len(set(plane)) == 1 for plane in (one, two))


def faults(r):
    """[(what, column, row)]"""
    tiles, attributes, pools = r.read("wTilemap", 360), r.read("wAttrmap", 360), pool(r)
    shows = [pools[a >> 3 & 1].get(t) for t, a in zip(tiles, attributes)]
    frame = lambda i, signs: tiles[i] in signs and not shows[i]
    out = []
    for i, key in enumerate(shows):
        x, y = i % 20, i // 20
        if not key:
            continue
        if key[0] & 0x7F > 1:
            other = i - 20 if key[0] & LOWER else i + 20
            if 0 <= other < 360 and tiles[other] != SPACE and shows[other] != (key[0] ^ LOWER, *key[1:]):
                out.append(("half", x, y))
        if x and frame(i - 1, ACROSS) or x < 19 and frame(i + 1, ACROSS):
            out.append(("line", x, y))
        if y and frame(i - 20, DOWN) or y < 17 and frame(i + 20, DOWN):
            out.append(("line", x, y))
    out += [("bank", i % 20, i // 20) for i in stale(r, tiles, attributes)]
    if not out:
        return out
    image = r.image()
    plain = lambda x, y: len(image.crop((x * 8, y * 8, x * 8 + 8, y * 8 + 8)).getcolors()) == 1  # such as a box's hidden icons
    out = [f for f in out if not plain(*f[1:])]
    return [f for f in out if not alone(f, out)]


def alone(fault, found):
    """A character is wider than a tile. One tile by itself is the edge of a picture, over a tile that had text before."""
    what, x, y = fault
    return what == "half" and not any((what, x + side, y) in found for side in (-1, 1))


def stale(r, tiles, attributes):
    """The cells whose tile the LCD takes from the other bank, as the new attributes never got there."""
    vram, (lcdc, _, scy, scx) = r.vram(), r.read_at(0, 0xFF40, 4)
    wy, wx = r.read_at(0, 0xFF4A, 2)
    for i in range(360):
        x, y = i % 20 * 8, i // 20 * 8
        if lcdc & 0x20 and y >= wy and x + 7 >= wx:
            at, x, y = 0x1C00 if lcdc & 0x40 else 0x1800, x + 7 - wx, y - wy
        else:
            at, x, y = 0x1C00 if lcdc & 0x08 else 0x1800, x + scx, y + scy
        at += y // 8 % 32 * 32 + x // 8 % 32
        if tiles[i] != SPACE and x % 8 == y % 8 == 0 and vram[at] == tiles[i] and (vram[at + 0x2000] ^ attributes[i]) & 8 \
                and picture(vram, 0, tiles[i]) != picture(vram, 1, tiles[i]):
            yield i


def watch(runner, folder):
    """Makes every Runner look after each step that leaves the screen time to settle."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    wait, press = runner.wait, runner.press

    def look(r):
        if "wZhPool0" not in r.symbols:
            return
        found = faults(r)
        if found:
            name = hashlib.sha1(r.read("wTilemap", 360) + repr(found).encode()).hexdigest()[:12]
            if not (folder / f"{name}.json").exists():
                r.shot(folder / f"{name}.png")
                test = os.environ.get("PYTEST_CURRENT_TEST", "")
                (folder / f"{name}.json").write_text(json.dumps({"test": test, "found": found}))

    def waiting(self, frames):
        wait(self, frames)
        if frames >= 15:
            look(self)

    def pressing(self, button, times=1):
        press(self, button, times)
        look(self)

    runner.wait, runner.press = waiting, pressing
