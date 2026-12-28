"""Every translated text of the stage, shown by the game and compared page by page."""
import re

import pytest

import text
from conftest import ROOT
from oracle import encode, same
from talk import CLOSETEXT, END, OPENTEXT, WAITBUTTON, WRITETEXT, Talk

CHUNKS = 16
LETTERS = "ABCDEFGHI"  # as long as fits twice in a line
DIGITS = "1234567"
CALC = {"24 / NO_RTC_SPEEDUP": "4", "MODERN_MAX_EV / 4": "63", "MODERN_MAX_EV": "252", "MODERN_EV_LIMIT": "510",
        "BLUE_CARD_POINT_CAP": "30", "BUG_CONTEST_BALLS": "20", "BUG_CONTEST_MINUTES": "20", "NUM_TMS": "75",
        "NUM_POKEMON_JOURNALS": "40", "ROUTE43GATE_TOLL": "1000"}
ELSEWHERE = ("USER", "TARGET", "ENEMY", "DAY", "LV")  # need a battle, a clock or a sign: their lines are not compared


def translated():
    words = text.glossary_words(ROOT)
    for path, found in text.in_scope(ROOT, ROOT / text.SCOPE):
        if not found:
            continue
        rows = {r["key"]: r for r in text.read_table(text.table_path(ROOT, path))}
        for t in found:
            if "ApricornBox" in t.key:  # a box of its own, see test_screens
                continue
            yield t.key, text.finished(t, rows[t.key], words)


def value(name, args):
    """What the test puts into a marker."""
    if name in ("RAM", "TRENDY"):
        return LETTERS
    if name == "NUM":
        return DIGITS[:int(args.split(",")[2])]
    if name == "CALC":
        return CALC[args]
    if name in ("PLAYER", "RIVAL"):
        return LETTERS[:7]
    return ""


def states(zh):
    """The box's two lines each time the game waits for a button, None for a line that is not compared."""
    lines, unknown, result = [""], [False], []

    def stop():
        shown = [None if u else line for line, u in zip(lines, unknown)][-2:]
        result.append((shown + [""])[:2])

    for marker, ch in text.TOKEN.findall(zh):
        name, _, args = marker.partition(":")
        if ch == "@":
            continue
        if name in ("CONT", "PARA", "WAIT"):
            stop()
        if name == "PARA":
            lines, unknown = [""], [False]
        elif name in ("BR", "NEXT", "CONT"):
            if name == "CONT" or len(lines) == 2:
                lines, unknown = lines[-1:], unknown[-1:]
            lines.append("")
            unknown.append(False)
        else:
            unknown[-1] |= name in ELSEWHERE
            lines[-1] += ch or value(name, args)
    stop()
    return result


def fill(r, zh):
    """Puts the values into the game's variables."""
    for name, args in re.findall(r"\{(RAM|NUM):([^}]*)\}", zh):
        symbol, *rest = args.replace("MON_NAME_LENGTH * 2", "22").replace("MON_NAME_LENGTH", "11").split(",")
        symbol, _, offset = symbol.replace(" ", "").partition("+")
        bank, addr = r.symbols[symbol]
        if name == "RAM":
            data = encode(LETTERS) + b"\x53"
        else:
            data = int(DIGITS[:int(rest[1])]).to_bytes(int(rest[0]), "big")
        r.write_at(bank, addr + int(offset or 0), data)


def show(talk, label, zh):
    """What is wrong with one text, or None."""
    r = talk.r
    bank, addr = r.symbols[label]
    talk.far = bytes([0x08, addr >> 8 | 0x80, addr & 0xFF, bank])
    talk.script(OPENTEXT, WRITETEXT, "TEXT", WAITBUTTON, CLOSETEXT, END)
    fill(r, zh)
    for n, expected in enumerate(states(zh)):
        r.press("a")
        for _ in range(50):
            r.wait(4)
            if all(line is None or same(r, 1, 14 + 2 * i, line) for i, line in enumerate(expected)):
                break
        else:
            path = ROOT / f"build/zh-{label}.png"
            r.shot(path)
            return f"{label}, page {n + 1}: {expected} looks different: {path}"
        r.wait(14)
    for _ in range(20):
        r.press("b")
        r.wait(20)
        if box_is_closed(r):
            return None
    return f"{label}: does not close"


def box_is_closed(r):
    return r.read("wTilemap", 360)[12 * 20] != 0xF8


def test_states():
    assert states("一{BR}二{CONT}三{PARA}四") == [["一", "二"], ["二", "三"], ["四", ""]]
    assert states("{BR}{RAM:wX}！") == [["", LETTERS + "！"]]


@pytest.mark.parametrize("chunk", range(CHUNKS))
def test_every_text(rom_zh, chunk):
    talk = Talk(rom_zh)
    with talk.r as r:
        r.write("wOptions1", [r.read("wOptions1")[0] | 3])
        r.write("wPlayerName", encode(LETTERS[:7]) + b"\x53")
        r.write("wRivalName", encode(LETTERS[:7]) + b"\x53")
        r.write("wTrendyPhrase", encode(LETTERS) + b"\x53")
        r.write("wOtherTrainerClass", [33])  # <ENEMY> needs one that exists: a Youngster
        r.write("wOtherTrainerID", [1])
        r.write("wOTClassName", b"\x53")
        found = [show(talk, text.label(key), zh) for key, zh in list(translated())[chunk::CHUNKS]]
        assert not any(found), "\n".join(filter(None, found))
        assert r.read("wZhPoolFail")[0] == 0
