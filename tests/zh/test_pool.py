import csv
import random

import pytest

from conftest import ROOT
from oracle import assert_text, seen
from talk import CLOSETEXT, END, INSTANT, OPENTEXT, WAITBUTTON, WARP, WRITETEXT, YESORNO, Talk

with open(ROOT / "zh/text/test.tsv", encoding="utf-8", newline="") as f:
    CHARS = next(r["zh"] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r["key"] == "pool")
FIRST, SIZE = 0x80, 84


@pytest.fixture
def talk(rom_zh):
    t = Talk(rom_zh)
    with t.r:
        yield t
        assert t.r.read("wZhPoolFail")[0] == 0


def page(rng):
    chars = "".join(rng.sample(CHARS, 24))
    return chars[:12] + "\n" + chars[12:]


def fill_pool(r):
    """Every free tile now belongs to something no longer shown, and the next one taken is the first."""
    used = r.read("wZhPool0", 256)
    bank, addr = r.symbols["wZhPool0"]
    for i in range(FIRST, FIRST + SIZE):
        if not used[i]:
            r.write_at(bank, addr + i, [1])
    r.write("wZhPoolNext", [FIRST])


def test_sixty_pages(talk):
    """In one conversation, so the font is loaded only once."""
    rng = random.Random(1)
    pages = [page(rng) for _ in range(60)]
    talk.say("\f".join(pages))
    for i, text in enumerate(pages):
        assert_text(talk.r, 1, 14, text)
        if i < 59:
            talk.r.press("a")
            talk.r.wait(60)


def test_yes_no_over_a_page(talk):
    rng = random.Random(2)
    talk.script(OPENTEXT, WRITETEXT, "TEXT", YESORNO, WAITBUTTON, CLOSETEXT, END)
    for _ in range(8):
        text = page(rng)
        talk.say(text)
        assert seen(talk.r, 14, 8, 5).getbbox()  # the box is there
        assert_text(talk.r, 1, 14, text)
        talk.r.press("b")
        talk.r.wait(30)
        assert_text(talk.r, 1, 14, text)
        talk.close()


def test_covered_window_keeps_its_tiles(talk):
    """The save prompt covers most of the start menu while the pool runs out."""
    r = talk.r
    bank, addr = r.symbols["StartMenu_Save"]
    code = r.read_at(bank, addr, 32)
    clear = b"\xcd" + r.symbols["ClearMenuBoxInterior"][1].to_bytes(2, "little")
    r.write_at(bank, addr + code.index(clear), [0, 0, 0])  # as if the menu was not emptied first

    def drawing(tiles):
        vram = r.vram()
        return {t: vram[t * 16:t * 16 + 16] for t in tiles}

    r.press("start")
    r.wait(40)
    r.press("down", 2)
    before = drawing(t for t in set(r.read("wTilemap", 360)) if FIRST <= t < FIRST + SIZE)
    assert len(before) > 10
    fill_pool(r)
    r.press("a")
    r.wait(60)
    assert set(before) - set(r.read("wTilemap", 360))
    assert drawing(before) == before


def test_start_menu_fifty_times(talk):
    first = None
    for _ in range(50):
        talk.r.press("start")
        talk.r.wait(30)
        image = talk.r.image().crop((80, 0, 160, 144)).tobytes()
        first = first or image
        assert image == first
        talk.r.press("b")
        talk.r.wait(20)


@pytest.mark.parametrize("place", [None, (24, 2, 6, 5), (10, 5, 5, 15)], ids=["bedroom", "town", "gym"])
def test_map_looks_the_same_after_text(talk, place):
    r = talk.r
    if place:
        r.write("wVioletGymSceneID", [1])  # Falkner is in
        talk.script(WARP, *place, END)
        r.press("a")
        r.wait(200)
        assert (r.read("wMapGroup")[0], r.read("wMapNumber")[0]) == place[:2]
        assert (r.read("wXCoord")[0], r.read("wYCoord")[0]) == place[2:]

    before = []
    for _ in range(40):  # some of the map moves by itself
        r.wait(8)
        before.append(r.image().tobytes())
    r.press("start")
    r.wait(40)
    r.press("b")
    r.wait(60)
    still = [k for k in range(len(before[0])) if len({b[k] for b in before}) == 1]
    assert len(still) > len(before[0]) // 2

    def looks_the_same():
        after = r.image().tobytes()
        return all(after[k] == before[0][k] for k in still)

    for _ in range(150):  # somebody may have turned, and turns back; a broken tile stays
        if looks_the_same():
            return
        r.wait(8)
    assert looks_the_same()
