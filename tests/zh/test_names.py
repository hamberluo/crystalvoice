import re
import shutil

import pytest

import font
import names
from conftest import ROOT, continue_game, save_in_game, to_bedroom
from gbrun import Runner
from oracle import DONE, assert_text, encode
from talk import CLOSETEXT, END, OPENTEXT, TEXT, WAITBUTTON, WRITETEXT, Talk

RAM = 0x01  # text_ram
SPECIAL, NAME_RIVAL = 0x0F, 29


@pytest.fixture(scope="module")
def talk(rom_zh):
    t = Talk(rom_zh)
    with t.r:
        yield t


def test_table_is_complete():
    assert list(names.problems(ROOT, font.glyph_test())) == []


def test_every_trainer_has_a_chinese_name():
    parties = "".join((ROOT / f"data/trainers/{n}.asm").read_text(encoding="utf-8") for n in ("parties", "psychic_inver"))
    tower = (ROOT / "data/battle_tower/classes.asm").read_text(encoding="utf-8")
    trainers = {*re.findall(r'def_trainer \w+, "([^"]+)"', parties), *re.findall(r'rawchar "([^"@]+)', tower)}
    assert len(trainers) > 700
    assert trainers - {r["en"] for r in names.read(ROOT) if r["kind"] in names.DRAWN} == {"<RIVAL>"}


def test_every_name_the_game_gives_is_in_the_table():
    """Nicknames of trainers' Pokémon, of gifts and trades, and the people these come from."""
    def found(path, pattern):
        return {n.rstrip("@") for n in re.findall(pattern, (ROOT / path).read_text(encoding="utf-8"))}
    given = {
        "nicknames": found("data/trainers/parties.asm", r'tr_mon [^,"]+, "([^"]+)"'),
        "Wonder Trade": found("data/events/wonder_trade/ot_names.asm", r'rawchar "([^"]+)"'),
        "trades": found("data/events/npc_trades.asm", r'rawchar "([^"]+)"'),
        "Shuckie": found("maps/ManiasHouse.asm", r'rawchar "([^"]+)"'),
        "Kenya": found("maps/Route35GoldenrodGate.asm", r'rawchar "([^"]+)"'),
    }
    known = {r["en"] for r in names.read(ROOT) if r["kind"] in names.DRAWN}
    assert all(given.values())
    assert {place: found - known for place, found in given.items() if found - known} == {}


def test_radio_leaves_out_classes_without_trainers():
    parties = (ROOT / "data/trainers/parties.asm").read_text(encoding="utf-8")
    hidden = (ROOT / "data/radio/pnp_hidden_people.asm").read_text(encoding="utf-8")
    for group in parties.split("def_trainer_class ")[1:]:
        name = group.split(None, 1)[0]
        assert "def_trainer " in group or name == "TRAINER_NONE" or f"db {name}\n" in hidden, name


@pytest.fixture
def tree(tmp_path):
    for path in [p for files, _ in names.KINDS.values() for p in files] + [names.SPECIES]:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, tmp_path / path)
    (tmp_path / "zh/text").mkdir(parents=True)
    shutil.copyfile(ROOT / "zh/text/names.tsv", tmp_path / "zh/text/names.tsv")
    return tmp_path


@pytest.mark.parametrize("old, new, problem", [
    ("mon\tPikachu\t皮卡丘\t", "mon\tPikachu\t皮卡丘皮卡丘\t", "names: mon Pikachu: too long, 12 bytes of 10"),
    ("mon\tPikachu\t皮卡丘\t", "mon\tPikachu\t\t", "names: mon Pikachu: not translated"),
    ("mon\tPikachu\t", "mon\tPikachoo\t", "names: mon Pikachu: missing"),
    ("player\tChris\t克里斯\t", "player\tChris\t克里斯斯\t", "names: player Chris: too long, 8 bytes of 6"),
    ("player\tChris\t", "player\tChristos\t", "names: player Christos: more than 7 letters"),
    ("player\tChris\t", "player\tFalkner\t", "names: player Falkner: also a name shown as 阿速"),
    ("player\tChris\t", "player\tQuill\t", None),
])
def test_problems(tree, old, new, problem):
    path = tree / "zh/text/names.tsv"
    source = path.read_text(encoding="utf-8")
    assert source.count("\n" + old) == 1
    path.write_text(source.replace("\n" + old, "\n" + new), encoding="utf-8")
    found = list(names.problems(tree, font.glyph_test()))
    assert (problem in found) if problem else found == []


def nth(r, symbol, n):
    bank, addr = r.symbols[symbol]
    return b"".join(r.read_at(bank, addr + i, 0x400) for i in range(0, 0x1000, 0x400)).split(b"\x53")[n]


def test_tables_hold_chinese(rom_zh):
    with Runner(rom_zh) as r:
        for symbol, n, name in (("MoveNames", 1, "空手劈"), ("ItemNames", 1, "精灵球"), ("TrainerClassNames", 4, "道馆馆主"),
                                ("TrainerClassNames", 73, "泳裤小伙子"), ("TrainerClassNames", 74, "比基尼姐姐")):
            assert nth(r, symbol, n) == encode(name), name
        assert nth(r, "VioletCityName", 0) == encode("桔梗市")
        bank, addr = r.symbols["PokemonNames"]
        assert r.read_at(bank, addr + 10, 9) == encode("Bulbasaur")  # species stay English


def ram_text(t, name, after):
    """The journal says what is in wStringBuffer5, then `after`."""
    bank, addr = t.r.symbols["wStringBuffer5"]
    t.r.write("wStringBuffer5", encode(name) + b"\x53")
    t.r.write("wOptions1", [t.r.read("wOptions1")[0] & ~0x2F | 3])
    t.r.write_at(*TEXT, bytes([RAM, addr & 255, addr >> 8, 0]) + encode(after) + bytes([DONE]))
    t.script(OPENTEXT, WRITETEXT, "TEXT", WAITBUTTON, CLOSETEXT, END)
    t.r.press("a")
    t.r.wait(60)


@pytest.mark.parametrize("name, shown", [
    ("Chikorita", "菊草叶"), ("Charmander", "小火龙"), ("Nidoran♂", "尼多朗"), ("Nidoran♀", "尼多兰"), ("Mew", "梦幻"),
    ("Mewtwo", "超梦"), ("Falkner", "阿速"), ("Silver", "小银"), ("boy", "少年"), ("& James", "和小次郎"),
    ("ABCDEFGHIJ", "ABCDEFGHIJ"), ("Mewt", "Mewt"), ("Zz♂", "Zz♂"), ("Chikoritas", "Chikoritas"), ("A", "A"),
])
def test_names_in_ram_are_drawn_in_chinese(talk, name, shown):
    ram_text(talk, name, "你好。")
    assert_text(talk.r, 1, 14, shown + "你好。")
    assert talk.r.read("wStringBuffer5", len(name) + 1) == encode(name) + b"\x53"
    talk.close()


def test_rival_is_not_asked_for(rom_zh):
    t = Talk(rom_zh)
    with t.r as r:
        r.write("wRivalName", encode("???") + b"\x53" * 8)
        t.prepare("你好。", 3)
        t.script(OPENTEXT, SPECIAL, NAME_RIVAL, WRITETEXT, "TEXT", WAITBUTTON, CLOSETEXT, END)
        r.press("a")
        r.wait(120)
        assert r.read("wRivalName", 7) == encode("Silver") + b"\x53"
        assert_text(r, 1, 14, "你好。")


def test_names_of_older_saves_stay():
    """Up to 1.0.10 the player picked one of these. The first four are the game's own."""
    assert {r["en"] for r in names.read(ROOT) if r["kind"] == "player"} == {
        "Chris", "Kris", "Crys", "Krys", "Mat", "Allan", "Jon", "Amanda", "Juana", "Jodi", "Gold", "Hiro", "Taylor",
        "Mina", "Momo", "Paula"}


def test_player_without_a_name(rom_zh, rom_en, tmp_path):
    """They get the look's own, as in the English game, which reads the save too."""
    with Runner(rom_en) as r:
        assert to_bedroom(r) == encode("Kris") + b"\x53"
        whole = r.read("wPlayerName", 11)
    with Runner(rom_zh) as r:
        to_bedroom(r)
        assert r.read("wPlayerName", 11) == whole
        r.press("start")
        r.wait(60)
        assert_text(r, 12, 4, "克丽丝", 7)
        r.press("b")
        r.wait(60)
        save_in_game(r)
        sav = tmp_path / "zh.sav"
        sav.write_bytes(r.save())
    for rom in (rom_zh, rom_en):
        with Runner(rom, sav) as r:
            continue_game(r)
            assert r.read("wPlayerName", 11) == whole
