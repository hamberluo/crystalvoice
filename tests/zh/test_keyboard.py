import hashlib

import pytest

import keyboard
from conftest import ROOT, save_in_game, continue_game, to_naming
from gbrun import Runner
from oracle import assert_line, assert_text, encode
from talk import Talk
from test_battle import CYNDAQUIL, EKANS, LINE_1, RATTATA, TACKLE, lead
from test_menus import until
from test_screens import open_summary, same

EMPTY = b"\x53"
CHARACTERS, COMMANDS = 0, 4  # rows
RIVAL1 = 29
RELEASED = 4512, "14e0deb4c12afbb2f7c03a03e994eaa27e22618c"  # characters, and their hash, in the version that first had the keyboard


def kept(name):
    """How a save has it. See zh/keyboard.asm for a name of five characters."""
    chars = keyboard.saved(ROOT)
    data = bytearray(b"\xf6" + b"".join(keyboard.number(chars, c) for c in name) + EMPTY)
    if len(name) == 5:
        first = data.pop(1) - 0x80
        data[0] += first >> 4
        for i in range(4):
            data[2 + 2 * i] += 60 * (first >> 3 - i & 1)
    return bytes(data)


def test_table():
    assert list(keyboard.problems(ROOT)) == []


def test_numbers_in_saves_never_change():
    n, digest = RELEASED
    chars = keyboard.saved(ROOT)
    assert hashlib.sha1(chars[:n].encode()).hexdigest() == digest
    # what a box makes of a byte: see EncodeTempMon
    assert all(0x80 <= b < 0xFA for c in chars for b in keyboard.number(chars, c))


LETTERS = "qwertyuiop", "asdfghjkl", "zxcvbnm"


class Keyboard:
    def __init__(self, r):
        self.r = r
        self.cursor = int.from_bytes(r.read("wNamingScreenCursorObjectPointer", 2), "little") + 12
        self.table = dict(keyboard.read(ROOT))

    def place(self):
        column, row = self.r.read_at(0, self.cursor, 2)
        return row, column

    def go(self, row, column):
        for i, buttons in enumerate((("up", "down"), ("left", "right"))):
            for _ in range(12):
                here, there = self.place()[i], (row, column)[i]
                if here == there:
                    break
                self.r.press(buttons[there > here])
                self.r.wait(6)
        assert self.place() == (row, column)

    def box(self):
        """Left, top, right and bottom of the cursor."""
        for _ in range(12):  # it blinks
            self.r.wait(1)
            oam = self.r.oam()
            at = [(oam[n + 1] - 8, oam[n] - 16) for n in range(0, 160, 4) if oam[n + 2] in (0x7E, 0x7F) and 0 < oam[n] < 160]
            if at:
                (left, *_, right), (top, *_, bottom) = (sorted(v) for v in zip(*at))
                return left, top, right + 8, bottom + 8

    def type(self, pinyin):
        for letter in pinyin:
            row = next(i for i, letters in enumerate(LETTERS) if letter in letters)
            self.go(row + 1, LETTERS[row].index(letter))
            self.r.press("a")
            self.r.wait(20)

    def choose(self, pinyin, ch):
        self.type(pinyin)
        self.r.press("start")
        self.r.wait(10)
        for _ in range(self.table[pinyin].index(ch)):
            self.r.press("right")  # onto the next page too
            self.r.wait(12)
        self.r.press("a")
        self.r.wait(30)


@pytest.fixture
def keys(rom_zh):
    with Runner(rom_zh) as r:
        to_naming(r)
        yield Keyboard(r)
        assert r.read("hCrashCode")[0] == 0
        assert r.read("wZhPoolFail")[0] == 0


def test_type_a_name(keys, rom_zh, tmp_path):
    r = keys.r
    keys.choose("li", "李")
    keys.choose("ming", "命")
    assert_text(r, 5, 4, "李命", 5)
    r.press("b")
    r.wait(20)
    assert r.read("wPlayerName", 8) == kept("李").ljust(8, EMPTY)
    keys.choose("ming", "明")
    keys.choose("xuan", "萱")  # not on the first page
    assert keys.place() == (COMMANDS, 9)
    assert_text(r, 5, 4, "李明萱", 12)
    keys.type("a")  # there is no room for more
    assert r.read("wZhTyped", 1) == EMPTY
    r.press("start")
    r.wait(10)
    r.press("a")
    r.wait(240)
    assert_text(r, 1, 14, "李明萱，准备好了吗？")
    assert r.read("wPlayerName", 11) == kept("李明萱") + bytes(3)
    for _ in range(20):
        r.press("a")
        r.wait(30)
    r.press("b", 4)
    r.wait(60)
    save_in_game(r)
    sav = tmp_path / "typed.sav"
    sav.write_bytes(r.save())
    with Runner(rom_zh, sav) as r:
        continue_game(r)
        assert r.read("wPlayerName", 11) == kept("李明萱") + bytes(3)
        r.press("start")
        r.wait(60)
        assert_text(r, 12, 4, "李明萱", 7)


def test_only_syllables_can_be_typed(keys):
    r = keys.r
    keys.type("xvi")  # no syllable begins with xv
    assert r.read("wZhTyped", 3) == encode("xi") + EMPTY
    assert_text(r, 11, 4, "xi", 7)
    r.press("b", 2)
    r.wait(20)
    assert r.read("wZhTyped", 1) == EMPTY


def test_pages_go_round(keys):
    r = keys.r
    keys.type("lv")
    every = keys.table["lv"] + keys.table["lve"]  # it may go on
    pages = [every[i:i + 8] for i in range(0, len(every), 8)]
    assert len(pages) > 1
    for page in pages + pages[:1]:
        for i, ch in enumerate(page):
            assert same(r, 2 + 2 * i, 7, ch, 2), ch
        r.press("select")
        r.wait(30)


def test_every_letter_is_where_the_cursor_goes(keys):
    r = keys.r
    places = [(row, i, x + 2 * i, letter) for row, (x, letters) in enumerate(zip((1, 2, 4), LETTERS), 1)
              for i, letter in enumerate(letters)]
    keys.go(COMMANDS, 0)
    for row, _, x, letter in places:
        assert same(r, x, 7 + 2 * row, letter, 1), letter
    for row, i, x, letter in places:
        keys.go(row, i)
        assert keys.box() == (x * 8 - 1, (7 + 2 * row) * 8 - 1, x * 8 + 8, (7 + 2 * row) * 8 + 8), letter


def test_the_cursor_goes_around_whole_characters(keys):
    keys.type("li")
    for i in range(8):
        keys.go(CHARACTERS, i)
        assert keys.box() == (16 * i + 14, 50, 16 * i + 30, 66)
    for i in range(4):
        keys.go(COMMANDS, 3 * i)
        assert keys.box() == (40 * i + 6, 122, 40 * i + 34, 138)


def test_back_does_not_leave(keys):
    r = keys.r
    r.press("b", 3)
    r.wait(120)
    keys.type("li")
    assert r.read("wZhTyped", 3) == encode("li") + EMPTY


@pytest.fixture
def named(rom_zh):
    """Somebody whose name was typed."""
    t = Talk(rom_zh)
    with t.r as r:
        r.write("wPlayerName", kept("欧阳睿") + bytes(3))
        yield t
        assert r.read("hCrashCode")[0] == 0
        assert r.read("wZhPoolFail")[0] == 0


def test_first_owner_and_battle(named):
    r = named.r
    named.give(CYNDAQUIL, 12)
    open_summary(r)
    assert_line(r, 8, 72, "初训家欧阳睿", 9)
    r.press("b", 3)
    r.wait(120)
    r.press("b", 3)
    r.wait(60)
    r.write("wPartyMon1HP", [0, 1])
    r.write("wPartyMon1Speed", [0, 1])
    named.wild(EKANS, 60)
    until(r, lambda: same(r, 1, LINE_1, "欧阳睿眼前一黑！"), "a", 200)


def test_names_in_a_box(named):
    """A box keeps 7 bits of each letter."""
    r = named.r
    named.give(CYNDAQUIL, 12)
    named.give(RATTATA, 9)
    names, second = r.symbols["wPartyMonNicknames"]
    r.write_at(names, second + 11, kept("睿智小火龙"))
    named.special("PokemonCenterPC")
    r.wait(200)
    for _ in range(4):
        r.press("a")
        r.wait(120)

    def at(place, *buttons):
        r.write("wBillsPC_CursorPos", [place])
        r.wait(30)
        r.press("a")
        r.wait(60)
        for button in buttons:
            r.press(button)
        r.wait(250)

    at(0x31, "a")  # deposit
    assert r.read("wPartyCount")[0] == 1
    bank, first = r.symbols["wPartyMonOTs"]
    r.write_at(bank, first + 11, bytes(11))
    at(0x12, "down", "a")  # its summary
    assert_line(r, 8, 72, "初训家欧阳睿", 9)
    r.press("b")
    r.wait(200)
    at(0x12, "a")  # withdraw
    assert r.read("wPartyCount")[0] == 2
    assert r.read_at(bank, first + 11, 8) == kept("欧阳睿")
    assert r.read_at(names, second + 11, 11) == kept("睿智小火龙")


@pytest.fixture
def rater(rom_zh):
    """The Name Rater asks for the name of the first Pokémon."""
    t = Talk(rom_zh)
    with t.r as r:
        t.give(CYNDAQUIL, 12)
        yield t
        assert r.read("hCrashCode")[0] == 0
        assert r.read("wZhPoolFail")[0] == 0


def rename(t):
    r = t.r
    t.special("SpecialNameRater")
    until(r, lambda: same(r, 1, 16, "翻页", 4), "a", 100)
    r.wait(60)
    return Keyboard(r)


def finish(r):
    r.press("start")
    r.wait(20)
    r.press("a")
    r.wait(200)


PINYIN = dict(zip("睿智战斗小火龙", "rui zhi zhan dou xiao huo long".split()))


@pytest.mark.parametrize("name", ["睿智小火龙", "战斗小火龙", "小火龙"])  # the first two have every bit that is moved, set and clear
def test_a_pokemons_name(rater, name):
    r = rater.r
    keys = rename(rater)
    for i, ch in enumerate(name):
        keys.type(PINYIN[ch][0])
        r.press("b")
        r.wait(20)
        keys.choose(PINYIN[ch], ch)
        assert_text(r, 7, 4, name[:i + 1], 12)
    finish(r)
    assert_text(r, 1, 14, f"好的。这只宝可梦现在叫\n{name}了。")
    assert r.read("wPartyMonNicknames", 11) == kept(name).ljust(11, EMPTY)


def test_letters(rater):
    r = rater.r
    keys = rename(rater)
    keys.choose("huo", "火")
    keys.go(COMMANDS, 3)
    r.press("a")
    r.wait(120)
    r.press("a", 2)  # A, then a
    r.wait(20)
    assert r.read("wStringBuffer2", 3) == encode("Aa") + b"\xf5"
    r.press("b", 3)  # once more than there are letters
    r.wait(120)
    assert_text(r, 1, 16, "翻页", 4)
    keys = Keyboard(r)
    keys.choose("huo", "火")
    keys.go(COMMANDS, 3)
    r.press("a")
    r.wait(120)
    r.press("a", 2)
    finish(r)
    assert r.read("wPartyMonNicknames", 3) == encode("Aa") + EMPTY


def test_the_judge_has_one_row_for_a_name(rater):
    """It shows the species there, with a nickname in characters as without any."""
    r = rater.r
    r.write("wStatusFlags3", [r.read("wStatusFlags3")[0] | 1])
    shown = []
    for name in (None, "睿智小火龙"):
        if name:
            r.write("wPartyMonNicknames", kept(name))
        rater.special("JudgeMachine")
        r.wait(60)
        for _ in range(5):
            r.press("a")
            r.wait(150)
        shown.append(r.image())
        r.press("b", 6)
        r.wait(200)
        r.press("b", 2)
        r.wait(100)
    assert r.read("wScriptRunning")[0] == 0
    assert len(set(shown[0].crop((8, 0, 96, 8)).convert("L").tobytes())) == 2
    assert shown[0].tobytes() == shown[1].tobytes()


def test_a_later_versions_character(named):
    """It is not in the table: a question mark, not somebody else's glyph."""
    r = named.r
    r.write("wPlayerName", kept("欧阳睿")[:5] + b"\xf7\xf7" + EMPTY)
    r.press("b")
    r.press("start")
    r.wait(60)
    assert_text(r, 12, 4, "欧阳？", 7)


@pytest.mark.parametrize("name", ["李明萱", ""])
def test_the_rivals_name(rom_zh, name):
    """Asked for as in the original; nothing typed is the default."""
    t = Talk(rom_zh)
    with t.r as r:
        r.write("wRivalName", encode("???") + EMPTY * 8)
        t.special("SpecialNameRival")
        until(r, lambda: same(r, 1, 16, "翻页", 4))
        r.wait(60)
        keys = Keyboard(r)
        for pinyin, ch in zip(("li", "ming", "xuan"), name):
            keys.choose(pinyin, ch)
        finish(r)
        until(r, lambda: not r.read("wScriptRunning")[0])
        assert r.read("wRivalName", 8).split(EMPTY)[0] + EMPTY == (kept(name) if name else encode("Silver") + EMPTY)
        lead(t, 50, TACKLE)
        t.prepare("我认输了。", 3)
        t.trainer(RIVAL1, 1)
        until(r, lambda: same(r, 1, LINE_1, f"劲敌 {name or '小银'}", 17), "a")
        assert r.read("hCrashCode")[0] == 0
