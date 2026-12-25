import pytest

from conftest import ROOT
from oracle import assert_line, assert_text, line_at, same
from talk import Talk
from test_battle import CYNDAQUIL, EKANS, LINE_1, PIDGEY, RATTATA, TACKLE, box, lead, menu
from test_menus import fill_bag, until

HERACROSS, MAGNETON, BULBASAUR, MOLTRES = 214, 82, 1, 146
ADAMANT = 3


@pytest.fixture
def talk(rom_zh):
    t = Talk(rom_zh)
    with t.r as r:
        fill_bag(r)
        t.prepare("好。", 3)
        yield t
        assert r.read("wZhPoolFail")[0] == 0
        assert r.read("hCrashCode")[0] == 0


def give_six(t):
    for species, level in ((CYNDAQUIL, 12), (HERACROSS, 100), (MAGNETON, 45), (RATTATA, 9), (PIDGEY, 3), (BULBASAUR, 33)):
        t.give(species, level)


def open_party(r):
    r.press("start")
    r.wait(60)
    r.press("a")
    r.wait(150)


SIX = ["火球鼠", "赫拉克罗斯", "三合一磁怪", "小拉达", "波波", "妙蛙种子"]


def assert_party(r, names, but=()):
    for i, name in enumerate(names):
        if i not in but:
            assert_text(r, 3, 2 * i + 1, name, 8 if len(name) == 5 else 6)


def test_party(talk):
    r = talk.r
    give_six(talk)
    open_party(r)
    assert_party(r, SIX)
    assert_text(r, 3, 13, "取消", 6)
    assert_text(r, 1, 16, "请选择宝可梦。", 17)
    r.press("a")
    r.wait(60)
    assert_text(r, 8, 10, "查看能力\n替换\n携带道具\n取消", 8)
    # swap the first two
    r.press("down")
    r.wait(20)
    r.press("a")
    r.wait(90)
    assert_text(r, 1, 16, "要移到哪里？", 17)
    r.press("down")
    r.wait(20)
    r.press("a")
    r.wait(150)
    assert_party(r, [SIX[1], SIX[0], *SIX[2:]])
    r.press("b")
    r.wait(150)
    assert_text(r, 12, 2, "宝可梦\n包包", 6)


def test_party_nickname(talk):
    r = talk.r
    talk.give(RATTATA)
    r.write("wPartyMonNicknames", bytes([0x80 + ord(c) - ord("A") for c in "ABCDEFGHIJ"]) + b"\x53")
    open_party(r)
    assert_text(r, 1, 16, "请选择宝可梦。", 17)
    r.shot("build/shots/nickname.png")


def test_potion_in_the_party(talk):
    r = talk.r
    talk.give(CYNDAQUIL, 12)
    talk.give(RATTATA, 9)
    r.write("wPartyMon1HP", [0, 3])
    r.press("start")
    r.wait(60)
    r.press("down")
    r.press("a")
    r.wait(150)
    r.press("right")
    r.wait(60)
    r.press("a", 2)
    r.wait(150)
    assert_text(r, 1, 16, "要对哪只宝可梦使用？", 17)
    r.press("a")
    r.wait(200)
    assert_party(r, ["火球鼠", "小拉达"])
    assert_text(r, 3, 5, "取消", 6)
    assert r.read("wPartyMon1HP", 2)[1] == 23
    until(r, lambda: same(r, 1, 16, "要对哪只宝可梦使用？", 17), "a")
    r.press("b")
    r.wait(200)
    assert_text(r, 7, 2, "伤药", 6)  # back in the bag


def test_next_after_fainting(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    r.write("wPartyMon1HP", [0, 1])
    r.write("wPartyMon1Speed", [0, 1])
    talk.wild(EKANS, 20)
    menu(r)
    r.press("a")
    r.wait(90)
    until(r, box(r, "要派出下一只宝可梦吗？"), "a")
    r.press("a")
    r.wait(150)
    assert_party(r, ["火球鼠", "小拉达"])
    assert_text(r, 1, 16, "选择哪只宝可梦？", 17)
    r.press("a")
    r.wait(60)
    assert_text(r, 1, LINE_1, "没有战斗的意志！", 17)
    r.press("a")
    r.wait(100)
    r.press("down")
    r.wait(20)
    r.press("a")
    until(r, box(r, "上吧！小拉达！"))
    menu(r)
    assert_text(r, 0, 1, "阿柏蛇", 6)
    assert_text(r, 11, 8, "小拉达", 5)


def open_summary(r):
    open_party(r)
    r.press("a")
    r.wait(60)
    r.press("a")
    r.wait(300)


def next_page(r):
    r.press("right")
    r.wait(120)


def potion():
    """The item's number, from the list of constants."""
    lines = (ROOT / "constants/item_constants.asm").read_text().split("\n")
    names = [line.split()[1] for line in lines if line.split()[:1] == ["const"]]
    return names.index("POTION")


def test_summary(talk):
    r = talk.r
    talk.give(CYNDAQUIL, 12)
    r.write("wPartyMon1Item", [potion()])
    r.write("wPartyMon1DVs", [0xFF, 0xFF, 0xFF])
    r.write("wPartyMon1Nature", [r.read("wPartyMon1Nature")[0] & 0x60 | ADAMANT])
    r.write("wPartyMon1Moves", [TACKLE])
    open_summary(r)
    assert_line(r, 8, 28, "火球鼠", 12)
    assert_line(r, 8, 44, " /火球鼠", 12)
    assert_line(r, 8, 72, "初训家", 5)
    assert_line(r, 1, 104, "经验值", 6)
    assert_line(r, 1, 120, "升级还需", 6)
    next_page(r)
    for x, y, name in ((8, 40, "攻击"), (12, 40, "防御"), (16, 40, "速度"), (8, 68, "特攻"), (12, 68, "特防")):
        assert_line(r, x, y, name, 3)
    said = {"猛火": "陷入危机时，火属性招式的", "火焰之躯": "碰到它的对手有时会灼伤。", "引火": "被火属性招式击中后，自己的"}
    ability = next(a for a in said if line_at(r, 1, 108, a, 12))
    assert_line(r, 1, 120, said[ability], 18)
    next_page(r)
    assert_line(r, 8, 20, "撞击", 3)
    assert_line(r, 1, 108, "伤药", 12)
    assert_line(r, 1, 120, "让宝可梦回复20点HP。", 18)
    r.press("a")
    r.wait(60)
    assert_line(r, 1, 120, "用整个身体撞向对手。", 18)
    r.press("b")
    r.wait(60)
    assert_line(r, 1, 108, "伤药", 12)
    next_page(r)
    assert_line(r, 8, 20, "性格／", 12)
    assert_line(r, 9, 36, "固执", 11)
    assert_line(r, 8, 58, "个性／", 12)
    assert_line(r, 8, 74, "喜欢胡闹", 12)
    assert_line(r, 1, 124, "若叶镇", 18)
    r.press("b")
    r.wait(200)
    assert_party(r, ["火球鼠"])
    r.press("b")
    r.wait(150)
    assert_text(r, 12, 2, "宝可梦\n包包", 6)  # covered all the while


def covered_text(r):
    """{tile: what VRAM has for it} for the text of the start menu, which the party's window covers."""
    bank, bottom = r.symbols["wWindowStackBottom"]
    top = int.from_bytes(r.read("wWindowStackPointer", 2), "little")
    used = set()
    while top + 3 < bottom:
        end = int.from_bytes(r.read_at(bank, top + 1, 2), "little")
        cells = (end - top - 3 - 15) // 2
        data = r.read_at(bank, top + 3, 2 * cells)
        used |= {tile for attr, tile in zip(data, data[cells:]) if 0x80 <= tile < 0xD4 and not attr & 8}
        top = end
    vram = r.vram()
    return {tile: vram[tile * 16:tile * 16 + 16] for tile in used}


def test_summary_gives_the_tiles_back(talk):
    r = talk.r
    talk.give(CYNDAQUIL, 12)
    open_party(r)
    before = covered_text(r)
    assert len(before) > 20
    r.press("a")
    r.wait(60)
    r.press("a")
    r.wait(300)
    next_page(r)
    assert covered_text(r) != before
    r.press("b")
    r.wait(200)
    assert covered_text(r) == before


def test_summary_of_others(talk):
    """The next Pokémon's texts replace the last one's, whatever its picture leaves of the tiles."""
    r = talk.r
    for species, level in ((HERACROSS, 40), (MOLTRES, 50), (MAGNETON, 45)):
        talk.give(species, level)
    open_summary(r)
    for _ in range(3):
        next_page(r)
        r.press("down")
        r.wait(300)
    for _ in range(2):
        r.press("up")
        r.wait(300)
    next_page(r)
    assert_line(r, 8, 28, "赫拉克罗斯", 9)
    assert_line(r, 1, 104, "经验值", 6)


def test_summary_of_an_egg(talk):
    r = talk.r
    talk.give(CYNDAQUIL, 5)
    r.write("wPartyMon1IsEgg", [r.read("wPartyMon1IsEgg")[0] | 0x40])
    r.write("wPartyMon1Happiness", [3])
    open_summary(r)
    assert_line(r, 8, 28, "蛋", 12)
    assert_line(r, 1, 108, "里面传来了声音！", 18)
    assert_line(r, 1, 124, "看来马上就要孵化了！", 18)


def test_summary_in_battle(talk):
    """The battle's own texts are whole again afterwards."""
    r = talk.r
    lead(talk, 5, TACKLE)
    talk.wild(EKANS, 5)
    menu(r)
    r.press("right")
    r.wait(20)
    r.press("a")
    r.wait(150)
    r.press("a")
    r.wait(60)
    r.press("down")
    r.wait(20)
    r.press("a")
    r.wait(300)
    assert_line(r, 8, 28, "火球鼠", 12)
    r.press("b")
    r.wait(200)
    assert_party(r, ["火球鼠", "小拉达"])
    r.press("b")
    r.wait(200)
    assert_text(r, 0, 1, "阿柏蛇", 6)
    assert_text(r, 11, 8, "火球鼠", 5)


def moves(*names):
    lines = (ROOT / "constants/move_constants.asm").read_text().split("\n")
    consts = [line.split()[1] for line in lines if line.split()[:1] == ["const"]]
    return [consts.index(name) for name in names]


def test_forget_a_move(talk):
    r = talk.r
    talk.give(CYNDAQUIL, 12)
    r.write("wPartyMon1Moves", moves("TACKLE", "LEER", "SMOKESCREEN", "EMBER"))
    r.press("start")
    r.wait(60)
    r.press("down")
    r.press("a")
    r.wait(150)
    r.press("right", 3)
    r.wait(60)
    r.press("down", 2)  # TM03
    r.wait(60)
    r.press("a")
    r.wait(60)
    r.press("a")
    r.wait(150)
    for _ in range(12):
        if same(r, 2, 5, "瞪眼", 4):
            break
        r.press("a")
        r.wait(60)
    assert_text(r, 5, 1, "火球鼠", 5)
    for i, name in enumerate(("撞击", "瞪眼", "烟幕", "火花")):
        assert_line(r, 2, 20 + 16 * i, name, 8)  # the icon's feet reach into the empty rows above
    assert_text(r, 1, 14, "用整个身体撞向对手。", 17)
    r.press("down", 4)
    r.wait(60)
    assert_text(r, 2, 9, "咒术", 8)
    assert_text(r, 1, 14, "幽灵属性的宝可梦使用时，\n效果会不同。", 18)
    r.press("up")
    r.wait(30)
    r.press("a")
    r.wait(100)
    assert_text(r, 3, 1, "火球鼠", 6)
