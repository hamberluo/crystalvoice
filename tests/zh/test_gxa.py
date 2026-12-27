"""Voices and music from packs, played by the core GoGBA ships."""
import json
import re
import zipfile

import pytest
import text
import voice
import voice_pack
from conftest import DATA, ROOT
from gbrun import Runner
from oracle import DONE, assert_text, encode
from talk import CLOSETEXT, END, OPENTEXT, WRITETEXT, Talk, command
from test_menus import main_menu

GAMEVOL, MUSIC_TRACK, MUSIC_STATE, VOICE_TRACK, VOICE_STATE = 0x0A, 0x10, 0x18, 0x20, 0x28
POS = 0x1C  # low half
MAIN_MENU = 3
PLAYING, LONG, SHORT = 1, 16001, 16002  # tracks of voice.gxa: 6 s and 1 s


def cue(track):
    return bytes([0x4C, 0x80 | track >> 7, 0x80 | track & 0x7F])


@pytest.fixture
def packed(rom_zh, tmp_path):
    """The ROM beside the packs asked for."""
    def make(*packs):
        for suffix in (".gbc", ".sym"):
            (tmp_path / f"x{suffix}").symlink_to(rom_zh.with_suffix(suffix))
        for i, pack in enumerate(packs):
            (tmp_path / f"x.{i}.gxa").symlink_to(DATA / f"{pack}.gxa")
        return tmp_path / "x.gbc"
    return make


def say(t, data, wait=60):
    t.prepare("", 3)
    t.r.write_at(0xFF, 0x4100, data + bytes([DONE]))
    t.r.press("a")
    t.r.wait(wait)


def test_a_page_speaks_and_the_next_one_stops_it(packed):
    t = Talk(packed("voice"))
    say(t, cue(LONG) + encode("你好\f再见"))
    assert (t.r.gxa(VOICE_TRACK), t.r.gxa(VOICE_STATE), t.r.gxa(GAMEVOL)) == (LONG, PLAYING, 48)
    t.r.hold("a")
    seen = []
    for _ in range(60):
        t.r.wait(1)
        seen.append(t.r.gxa(GAMEVOL))
    t.r.hold()
    assert seen == sorted(seen) and len(set(seen)) > 20, "the music comes back little by little"
    assert (t.r.gxa(VOICE_STATE) & PLAYING, t.r.gxa(GAMEVOL)) == (0, 256)


def test_the_next_page_speaks_at_full_volume(packed):
    t = Talk(packed("voice"))
    say(t, cue(LONG) + encode("你好\f") + cue(SHORT) + encode("再见"))
    t.r.press("a")
    t.r.wait(30)
    assert (t.r.gxa(VOICE_TRACK), t.r.gxa(VOICE_STATE), t.r.gxa(0x24)) == (SHORT, PLAYING, 256)
    t.r.wait(80)
    assert (t.r.gxa(VOICE_STATE) & PLAYING, t.r.gxa(GAMEVOL)) == (0, 256)  # it ended by itself


def test_a_held_button_waits_for_the_voice(packed):
    """The text that scrolls while a button is held."""
    t = Talk(packed("voice"))
    say(t, cue(SHORT) + encode("你好\f") + cue(LONG) + encode("再见"), 20)
    t.r.write("wOptions1", [t.r.read("wOptions1")[0] | 0b00100])  # Start
    t.r.hold("start")
    t.r.wait(20)
    assert t.r.gxa(VOICE_TRACK) == SHORT
    t.r.wait(60)
    assert (t.r.gxa(VOICE_TRACK), t.r.gxa(VOICE_STATE)) == (LONG, PLAYING)
    t.r.press("a")  # a press still does not wait
    t.r.wait(40)
    assert not t.r.gxa(VOICE_STATE) & PLAYING


FLOW = bytes([0x4C, 0x80, 0x80])


def test_a_sentence_goes_on_by_itself(packed):
    """Its first page turns when it has been said, and not before; the last one waits for a button."""
    t = Talk(packed("voice"))
    say(t, cue(SHORT) + FLOW + encode("你好，\f") + cue(SHORT) + encode("再见。\f") + cue(LONG) + encode("你好"), 40)
    assert_text(t.r, 1, 14, "你好，")
    t.r.wait(90)
    assert_text(t.r, 1, 14, "再见。")
    t.r.wait(200)
    assert_text(t.r, 1, 14, "再见。")
    t.r.press("a")
    t.r.wait(40)
    assert t.r.gxa(VOICE_TRACK) == LONG


def test_a_button_still_turns_the_page_of_a_sentence(packed):
    t = Talk(packed("voice"))
    say(t, cue(LONG) + FLOW + encode("你好，\f再见。"), 40)
    t.r.press("a")
    t.r.wait(60)
    assert_text(t.r, 1, 14, "再见。")


def test_a_sentence_said_before_its_text_is_out(packed):
    t = Talk(packed("voice"))
    t.prepare("", 0)
    t.r.write("wOptions1", [t.r.read("wOptions1")[0] & ~3 | 2])  # slow
    t.r.write_at(0xFF, 0x4100, cue(SHORT) + FLOW + encode("你好你好你好你好你好，\f再见。") + bytes([DONE]))
    t.r.press("a")
    t.r.wait(330)
    assert_text(t.r, 1, 14, "再见。")


def test_without_a_pack_a_sentence_waits(packed):
    t = Talk(packed())
    say(t, cue(SHORT) + FLOW + encode("你好，\f再见。"), 300)
    assert_text(t.r, 1, 14, "你好，")


def test_a_sentence_waits_for_the_voice_in_fast_forward(packed):
    t = Talk(packed("voice"))
    say(t, cue(SHORT) + FLOW + encode("你好，\f再见。"), 20)
    t.r.speed(4)
    t.r.wait(400)
    t.r.speed(1)
    assert_text(t.r, 1, 14, "再见。")


def two_texts(t, track):
    """The nurse's way: a text, another one and the end, with nothing that waits for a button."""
    t.prepare("", 3)
    t.r.write_at(0xFF, 0x4100, cue(track) + encode("你好") + bytes([DONE]))
    t.script(OPENTEXT, WRITETEXT, "TEXT", WRITETEXT, "TEXT", CLOSETEXT, END)
    t.r.press("a")


def test_a_script_lets_the_voice_finish(packed):
    t = Talk(packed("voice"))
    two_texts(t, SHORT)
    spoken = 0
    for _ in range(300):
        t.r.wait(1)
        spoken += t.r.gxa(VOICE_STATE) & PLAYING
    assert 100 < spoken < 130, "both, one second each"
    assert not t.r.read("wScriptRunning")[0]


def test_a_button_cuts_the_voice_a_script_waits_for(packed):
    t = Talk(packed("voice"))
    two_texts(t, LONG)
    t.r.wait(100)
    for _ in range(2):
        assert t.r.gxa(VOICE_STATE) & PLAYING
        t.r.press("a")
        t.r.wait(40)
    assert not t.r.gxa(VOICE_STATE) & PLAYING
    assert not t.r.read("wScriptRunning")[0]


def test_closing_the_text_stops_the_voice(packed):
    t = Talk(packed("voice"))
    say(t, cue(LONG) + encode("你好"))
    assert t.r.gxa(VOICE_STATE) == PLAYING
    t.close()
    assert (t.r.gxa(VOICE_STATE) & PLAYING, t.r.gxa(GAMEVOL)) == (0, 256)


def test_a_soft_reset_stops_the_voice(packed):
    t = Talk(packed("voice"))
    say(t, cue(LONG) + encode("你好"))
    assert t.r.gxa(VOICE_STATE) == PLAYING
    t.r.hold("a+b+start+select")
    t.r.wait(30)
    t.r.hold()
    t.r.wait(30)
    assert (t.r.gxa(VOICE_STATE) & PLAYING, t.r.gxa(GAMEVOL)) == (0, 256)


def test_a_soft_reset_stops_the_music(packed):
    with Runner(packed("music")) as r:
        r.wait(600)
        r.press("start")
        r.wait(100)
        assert r.gxa(MUSIC_STATE) & PLAYING
        r.hold("a+b+start+select")
        r.wait(30)
        r.hold()
        r.wait(30)
        assert not r.gxa(MUSIC_STATE) & PLAYING


def test_a_line_the_pack_lacks_is_only_silent(packed):
    t = Talk(packed("voice"))
    say(t, cue(5) + encode("你好"))
    assert (t.r.gxa(VOICE_STATE) & PLAYING, t.r.gxa(GAMEVOL)) == (0, 256)


@pytest.mark.parametrize("packs", [(), ("voice",)])
def test_the_cue_shows_nothing(packed, packs):
    t = Talk(packed(*packs))
    say(t, encode("你好，世界"), 90)
    plain = t.r.image()
    t.close()
    say(t, cue(SHORT) + encode("你好，世界"), 90)
    assert t.r.image().crop((0, 96, 160, 144)).tobytes() == plain.crop((0, 96, 160, 144)).tobytes()


@pytest.mark.parametrize("save", [None, DATA / "en-3.3.0.sav"])
@pytest.mark.parametrize("version, shown", [(None, ""), ("1.10.2", "1.10.2"), ("2.0 beta", "2.0")])
def test_the_main_menu_shows_the_versions(packed, tmp_path, save, version, shown):
    if version:
        with zipfile.ZipFile(tmp_path / "x.0.gxa", "w") as z:
            z.writestr("manifest.json", json.dumps({"spec": 1, "title": "voice", "version": version, "tracks": {"1000": {"file": "a.ogg"}},
                                                    "match": [{"code": "PKPC", "title": "PKPCRYSTAL"}]}))
            z.writestr("a.ogg", zipfile.ZipFile(DATA / "voice.gxa").read("a.ogg"))
    with Runner(packed(), save) as r:
        main_menu(r)
        assert_text(r, 7, 11, "中文版", 5, white=True)
        assert_text(r, 7, 13, "语音包" if version else "", 5, white=True)
        assert_text(r, 13, 11, voice_pack.ZH_VERSION, 7, white=True)
        assert_text(r, 13, 13, shown, 7, white=True)


def test_the_versions_appear_and_go_without_a_flash(packed):
    with Runner(packed("voice"), DATA / "en-3.3.0.sav") as r:
        main_menu(r)
        r.press("down", 2)
        for button in "a", "b":  # into the options and back
            r.hold(button)
            for frame in range(200):
                r.wait(1)
                if frame == 4:
                    r.hold()
                screen = r.image().convert("L")
                if screen.crop((0, 72, 40, 104)).getextrema() == (0, 0):  # beside them, the menu's black
                    assert sum(screen.crop((56, 72, 160, 104)).histogram()[128:]) < 1000, (button, frame)
        assert_text(r, 7, 11, "中文版", 5, white=True)


def test_the_title_plays_the_packs_music(packed):
    with Runner(packed("music")) as r:
        r.wait(600)
        r.press("start")  # skips the opening
        r.wait(100)
        assert (r.gxa(MUSIC_TRACK), r.gxa(MUSIC_STATE), r.gxa(0x14), r.gxa(0x60)) == (2, PLAYING, 256, 1)
        for _ in range(20):
            r.wait(7)
            assert r.read_at(0, 0xFF12)[0] & 0xF0 == 0 and r.read_at(0, 0xFF17)[0] & 0xF0 == 0  # the game's is mute
        r.press("start")
        for _ in range(30):
            r.press("a")
            r.wait(20)
            if not r.gxa(MUSIC_STATE) & PLAYING:
                break
        assert not r.gxa(MUSIC_STATE) & PLAYING


@pytest.mark.parametrize("pack, seconds", [("music", 86), ("voice", 74)])
def test_the_title_waits_for_the_packs_song(packed, pack, seconds):
    with Runner(packed(pack)) as r:
        r.wait(600)
        r.press("start")
        r.wait(60)
        low, high = r.read("wTitleScreenTimer", 2)
        assert abs((high * 256 + low + 60) / 59.73 - seconds) < 2
        r.wait(4600)  # the game's song has ended at 73 s, the pack's has not
        assert r.gxa(MUSIC_STATE) & PLAYING == (pack == "music")


@pytest.mark.parametrize("skip", [False, True])
def test_the_title_goes_on_with_the_openings_song(packed, skip):
    with Runner(packed("music")) as r:
        for _ in range(60):
            r.wait(60)
            if r.gxa(MUSIC_STATE) & PLAYING:
                break
        assert r.gxa(MUSIC_TRACK) == 2
        r.wait(240)
        if skip:
            r.press("start")
        before = r.gxa(POS)
        for _ in range(600):
            r.wait(10)
            now, before = (r.gxa(POS), r.gxa(MUSIC_TRACK), r.gxa(MUSIC_STATE)), (before, 2, PLAYING)
            assert now[1:] == before[1:] and now[0] > before[0]
            before = now[0]
            low, high = r.read("wTitleScreenTimer", 2)
            if r.read("hWY")[0] == 0x88 and r.read("wJumptableIndex")[0] == 2:
                break
        assert abs((high * 256 + low) / 59.73 + now[0] / 1000 - 86) < 2


def test_the_openings_song_goes_on_in_the_menu(packed):
    """There, back in the title screen, and until a new game's own music."""
    with Runner(packed("music")) as r:
        for _ in range(60):
            r.wait(60)
            if r.gxa(MUSIC_STATE) & PLAYING:
                break
        before = r.gxa(POS)

        def goes_on(frames):
            nonlocal before
            for _ in range(frames // 5):
                r.wait(5)
                now = r.gxa(POS)
                assert (r.gxa(MUSIC_TRACK), r.gxa(MUSIC_STATE)) == (2, PLAYING) and now > before
                before = now

        for button in ("start", "start", "b", "start"):
            r.press(button)
            goes_on(200)
        r.press("a")
        goes_on(60)
        r.press("a")
        r.wait(90)
        assert r.read("wChannel1MusicID")[0] == 0 and not r.gxa(MUSIC_STATE) & PLAYING  # the options: silent


def test_without_the_song_the_music_is_as_before(packed):
    with Runner(packed("voice")) as r:
        r.wait(1900)
        songs = [r.read("wChannel1MusicID")[0]]
        for _ in range(3):  # to the title screen, to the menu, and back
            r.press("start" if len(songs) < 3 else "b")
            r.wait(200)
            songs.append(r.read("wChannel1MusicID")[0])
        assert songs == [1, 2, MAIN_MENU, 2] and not r.gxa(MUSIC_STATE) & PLAYING


def play(t, kind, number):
    t.script(command(f"play{kind}"), number, END)
    t.r.press("a")
    t.r.wait(100)


def test_only_songs_choose_the_packs_music(packed):
    """Sound effects and cries put their numbers in wMusicID too."""
    t = Talk(packed("music"))
    for sound in (2, 0x20):  # SFX_CAUGHT_MON has the number of MUSIC_TITLE
        play(t, "sound", sound)
        assert not t.r.gxa(MUSIC_STATE) & PLAYING
    play(t, "music", 2)
    assert t.r.gxa(MUSIC_STATE) & PLAYING
    for sound in (2, 0x20):
        play(t, "sound", sound)
        assert t.r.gxa(MUSIC_STATE) & PLAYING
    t.script(command("cry"), 25, 1, END)
    t.r.press("a")
    t.r.wait(100)
    assert t.r.gxa(MUSIC_STATE) & PLAYING


@pytest.mark.parametrize("song", [5, 1, 0])  # MUSIC_MOM does not use channel 1
def test_another_song_ends_the_packs(packed, song):
    t = Talk(packed("music"))
    play(t, "music", 2)
    assert t.r.gxa(MUSIC_STATE) & PLAYING
    play(t, "music", song)
    assert not t.r.gxa(MUSIC_STATE) & PLAYING and not t.r.read("wZhMusicOn")[0]


def test_the_games_own_music_goes_on_without_a_pack_for_it(packed):
    with Runner(packed("voice")) as r:
        r.wait(600)
        r.press("start")
        r.wait(100)
        heard = set()
        for _ in range(40):
            r.wait(3)
            heard.add(r.read_at(0, 0xFF12)[0] & 0xF0)
        assert not r.gxa(MUSIC_STATE) & PLAYING and heard - {0}


@pytest.mark.parametrize("pack", ["music", "voice"])
@pytest.mark.parametrize("since", [0, 120, 2400])  # before the RAM is cleared, before the song and during it
def test_fast_forward_plays_what_1x_does(packed, pack, since):
    """The core's 1x lane runs the sound engine on a copy of the RAM: the pack's song alone, then the game's own."""
    with Runner(packed(pack), DATA / "en-3.3.0.sav") as r:
        r.wait(since)
        r.speed(4)
        r.wait(600)
        r.press("start")
        r.wait(200)
        r.press("start")
        r.wait(400)
        r.lane()
        r.wait(400)  # the main menu
        assert (r.gxa(MUSIC_STATE) & PLAYING, r.lane() > 50) == ((1, False) if pack == "music" else (0, True))
        for _ in range(3):
            r.press("a")
            r.wait(200)
        r.lane()
        r.wait(600)  # in the save
        assert r.lane() > 90 and not r.gxa(MUSIC_STATE) & PLAYING


def test_every_recorded_page_has_its_cue():
    asm = (ROOT / "build/zh/zh/zh_text.asm").read_text(encoding="utf-8")
    code = "".join(re.findall(r"\$(4c, \$[89a-f]., \$[89a-f].)", asm)).replace(", $", "")
    found = [((int(code[i + 2:i + 4], 16) & 0x7F) << 7) | int(code[i + 4:i + 6], 16) & 0x7F for i in range(0, len(code), 6)]
    track = voice_pack.known()
    found = [n for n in found if n]  # 0: the sentence goes on
    assert sorted(found) == sorted(track[text.spoken(r)] for r in voice.script(ROOT))
