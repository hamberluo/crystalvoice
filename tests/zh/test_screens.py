import pytest

from oracle import assert_text, same
from talk import Talk
from test_battle import CYNDAQUIL, EKANS, LINE_1, PIDGEY, RATTATA, TACKLE, box, lead, menu
from test_menus import fill_bag, until

HERACROSS, MAGNETON, BULBASAUR = 214, 82, 1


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
