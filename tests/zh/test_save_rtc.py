import struct
import time

from conftest import BEDROOM, DATA, continue_game, save_in_game, to_bedroom
from gbrun import Runner
from talk import END, WARP, Talk

YELLOW_FOREST = 27, 10
NAME = bytes([0x80, 0xA0, 0x53])  # "Aa@", in the English save


def place(r):
    return r.read("wMapGroup")[0], r.read("wMapNumber")[0]


def saved_clock_moved(sav, seconds):
    """The save as if it was written `seconds` ago: mGBA ends it with the clock's 10 words and the host time."""
    return sav[:-8] + struct.pack("<Q", int(time.time()) - seconds)


def test_english_save_loads(rom_zh, tmp_path):
    sav = tmp_path / "en.sav"
    sav.write_bytes(saved_clock_moved((DATA / "en-3.3.0.sav").read_bytes(), 0))
    with Runner(rom_zh, sav) as r:
        continue_game(r)
        assert place(r) == BEDROOM
        assert r.read("wPlayerName", 3) == NAME


def test_save_round_trip_keeps_time(rom_zh, tmp_path):
    with Runner(rom_zh) as r:
        name = to_bedroom(r)
        save_in_game(r)
        sav = r.save()
        hour = r.read("hHours")[0]
    for hours_away in (0, 3):
        path = tmp_path / f"{hours_away}.sav"
        path.write_bytes(saved_clock_moved(sav, hours_away * 3600))
        with Runner(rom_zh, path) as r:
            continue_game(r)
            assert place(r) == BEDROOM
            assert r.read("wPlayerName", len(name)) == name
            assert r.read("hHours")[0] == (hour + hours_away) % 24


def test_clock_runs(rom_zh):
    with Runner(rom_zh) as r:
        to_bedroom(r)
        before = r.read("hSeconds")
        time.sleep(2)
        r.wait(120)
        assert r.read("hSeconds") != before


def test_people_of_an_older_versions_save_still_talk(rom_zh, tmp_path):
    """The save has their scripts' addresses, and every version may have them elsewhere."""
    def scripts(r):
        return [r.read(f"wMap{n}ObjectScript", 2) for n in range(1, r.read("wCurMapObjectEventCount")[0] + 1)]

    talk = Talk(rom_zh)
    with talk.r as r:
        talk.script(WARP, *YELLOW_FOREST, 15, 19, END)
        r.press("a")
        r.wait(300)
        right = scripts(r)
        assert len(right) > 10
        for n in range(1, len(right) + 1):
            r.write(f"wMap{n}ObjectScript", b"\x34\x12")
        save_in_game(r)
        sav = tmp_path / "old.sav"
        sav.write_bytes(r.save())
    with Runner(rom_zh, sav) as r:
        continue_game(r)
        assert scripts(r) == right
