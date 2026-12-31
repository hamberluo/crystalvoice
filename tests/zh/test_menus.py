import re

import names
import pytest
import text

from conftest import DATA, ROOT, continue_game
from gbrun import Runner
from look import faults
from oracle import assert_text, same
from talk import CLOSETEXT, END, OPENTEXT, Talk, command

DAYS = ["星期日", "星期一", "星期二", "星期三", "星期四", "星期五", "星期六"]


@pytest.fixture
def new(rom_zh):
    with Runner(rom_zh) as r:
        yield r
        assert r.read("wZhPoolFail")[0] == 0


@pytest.fixture
def saved(rom_zh):
    with Runner(rom_zh, DATA / "en-3.3.0.sav") as r:
        yield r
        assert r.read("wZhPoolFail")[0] == 0


def tile(r, x, y):
    return r.read_at(0, r.symbols["wTilemap"][1] + 20 * y + x)[0]


def until(r, seen, button=None, tries=60):
    for _ in range(tries):
        if seen():
            return
        if button:
            r.press(button)
        r.wait(20)
    r.shot("build/shots/until.png")
    raise AssertionError("never came up: build/shots/until.png")


def main_menu(r):
    r.wait(600)
    r.press("start")
    r.wait(200)
    if not same(r, 2, 2, "继续游戏", 8) and not same(r, 2, 2, "新的游戏", 8):
        r.press("start")
        r.wait(200)


def test_main_menu(saved):
    main_menu(saved)
    assert_text(saved, 2, 2, "继续游戏\n新的游戏\n设置", 14)
    assert [d for d in DAYS if same(saved, 1, 16, d, 6)]
    assert [t for t in ("早上", "白天", "傍晚", "夜晚") if same(saved, 7, 16, t, 3)]
    assert len({tile(saved, x, 14) for x in range(1, 19)}) == 1, "the box's top"
    before = saved.image()
    saved.press("down", 2)
    saved.press("a")
    saved.wait(150)
    saved.press("b")
    saved.wait(150)
    top = (0, 0, 160, 64)
    assert saved.image().crop(top).tobytes() == before.crop(top).tobytes()


def test_saving_puts_the_menu_away(rom_zh):
    """It is back when refused, never as an empty box."""
    SAVE, BOX, ITEMS = 4, (80, 0, 160, 8), (100, 8, 152, 88)
    with Talk(rom_zh).r as r:
        r.press("start")
        r.wait(60)
        r.press("down", r.read("wMenuItemsList", 9)[1:].index(SAVE))
        r.wait(20)
        box, items = r.image().crop(BOX).tobytes(), r.image().crop(ITEMS).tobytes()
        r.press("a")
        r.wait(100)
        assert_text(r, 1, 14, "要记录游戏吗？", 17)
        assert tile(r, 19, 10) != tile(r, 19, 1)
        r.hold("b")
        after = []
        for i in range(90):
            r.wait(1)
            after.append(r.image())
        assert after[-1].crop(BOX).tobytes() == box and after[-1].crop(ITEMS).tobytes() == items
        assert all(im.crop(ITEMS).tobytes() == items for im in after if im.crop(BOX).tobytes() == box)
        r.hold()
        r.press("a")  # and this time it is saved
        r.wait(100)
        r.press("a")
        r.wait(400)
        assert r.read("hCrashCode")[0] == 0


def test_options(saved):
    main_menu(saved)
    saved.press("down", 2)
    saved.press("a")
    saved.wait(150)
    assert_text(saved, 2, 1, "文字速度\n自动翻页\n边框\n字母字体\n键盘", 8)
    saved.press("right", 1)
    saved.wait(60)
    saved.press("down", 5)
    saved.wait(60)
    saved.press("down", 7)
    saved.wait(60)
    saved.press("up", 3)
    saved.wait(60)
    for _ in range(12):  # every value of every row
        saved.press("right", 3)
        saved.wait(10)
        saved.press("down")
        saved.wait(30)
    saved.press("b")
    saved.wait(150)
    assert saved.read("wZhBank1")[0] == 0
    assert_text(saved, 2, 2, "继续游戏\n新的游戏\n设置", 14)


def test_look_sees_a_box_that_is_too_low(new):
    """The fault that the player found: the last line on the frame."""
    bank, at = new.symbols["NoYesMenuDataHeader"]
    new.write_at(bank, at + 1, [7])  # its top, a row too low
    new.wait(600)
    new.press("start")
    new.wait(100)
    new.hold("left+b")
    new.wait(60)
    new.hold()
    new.wait(200)
    assert faults(new)


@pytest.mark.parametrize("keys, asks", [("left+b", "要重设开头的游戏选项吗？"), ("up+b+select", "要清除所有记录吗？"), ("down+b", "要重设时钟吗？")])
def test_the_title_asks_in_a_box_that_fits(new, keys, asks):
    new.wait(600)
    new.press("start")
    new.wait(100)
    new.hold(keys)
    new.wait(60)
    new.hold()
    until(new, lambda: same(new, 1, 14, asks, 18))
    new.wait(20)
    assert_text(new, 16, 8, "否\n是", 3)
    assert not faults(new)


def test_save_info(saved):
    main_menu(saved)
    saved.press("a")
    saved.wait(100)
    assert_text(saved, 5, 10, "主角\n徽章", 4)
    assert_text(saved, 5, 16, "时间", 4)
    assert same(saved, 9, 10, "   Aa", 6), "the name stands once"


def test_start_menu(saved):
    continue_game(saved)
    saved.wait(60)
    before = saved.image()
    saved.press("start")
    saved.wait(60)
    x = next(x for x in range(20) if tile(saved, x, 0) != tile(saved, x + 1, 0) and tile(saved, x, 1) == 0xFB)
    assert_text(saved, x + 2, 2, "包包\nAa\n记录\n设置\n关闭", 7)
    saved.press("down", 4)
    saved.wait(20)
    saved.press("b")
    saved.wait(60)
    assert saved.image().tobytes() == before.tobytes()


def test_clock(new):
    """The rules, and setting the clock."""
    r = new
    main_menu(r)
    assert_text(r, 2, 2, "新的游戏\n设置", 14)
    r.press("a")
    r.wait(60)
    until(r, lambda: same(r, 2, 1, "性格", 8), "a")
    assert_text(r, 2, 1, "性格\n特性\n物理特殊区分\n努力值\n经验值", 9)
    for _ in range(11):
        r.press("down")
        r.wait(20)
        assert r.read("hCrashCode")[0] == 0
    r.press("start")
    until(r, lambda: same(r, 1, 14, "现在是几点？"), "a")
    r.wait(30)
    assert_text(r, 1, 9, "白天 10 点", 18)
    for _ in range(5):
        r.press("down")
        r.wait(10)
    assert_text(r, 1, 9, "早上 5 点", 18)
    r.press("up", 5)
    until(r, lambda: same(r, 1, 14, "几分？"), "a")
    r.wait(30)
    assert_text(r, 12, 9, "0 分", 7)
    r.press("a")
    until(r, lambda: same(r, 16, 8, "是", 3))
    assert_text(r, 16, 8, "是\n否", 3)
    assert tile(r, 15, 6) == tile(r, 16, 6) != 0x7F, "the box's top"
    assert_text(r, 1, 14, "哇！\n白天 10:00？")


def test_the_rules_change_without_garbage(new):
    """In every frame each cell of the list shows what it showed before, what it shows after, or one color."""
    r = new
    main_menu(r)
    r.press("a")
    r.wait(60)
    until(r, lambda: same(r, 2, 1, "性格", 8), "a")
    r.wait(120)
    cells = [(x, y, x + 8, y + 16) for y in range(0, 96, 16) for x in range(16, 144, 8)]
    steps = dict(d="down", u="up", l="left", r="right", a="a")
    for n, step in enumerate("ddadrrrlddrull"):
        frames = [r.image()]
        r.hold(steps[step])
        for i in range(60):
            if i == 4:
                r.hold()
            r.wait(1)
            frames.append(r.image())
        shown = {f.tobytes(): f for f in frames}.values()
        before, after = ([f.crop(c).tobytes() for c in cells] for f in (frames[0], frames[-1]))
        for frame in shown:
            for c, b, a in zip(cells, before, after):
                cell = frame.crop(c)
                assert cell.tobytes() in (b, a) or len(cell.getcolors()) == 1, (n, step, c)


def test_wrong_version(rom_zh, tmp_path):
    """A or B leads back to the title."""
    sav = tmp_path / "old.sav"
    with Runner(rom_zh, DATA / "en-3.3.0.sav") as r:
        bank, addr = r.symbols["sSaveVersion"]
    data = bytearray((DATA / "en-3.3.0.sav").read_bytes())
    data[bank * 0x2000 + addr - 0xA000 + 1] ^= 1
    sav.write_bytes(data)
    for button in ("a", "b"):
        with Runner(rom_zh, sav) as r:
            main_menu(r)
            r.press("a")
            until(r, lambda: same(r, 1, 2, "存档和这个版本的游戏"))
            r.wait(10)
            assert_text(r, 1, 2, "存档和这个版本的游戏\n对不上。旧存档请按说明\n文档升级后再用。")
            assert_text(r, 1, 12, "游戏版本 00011\n存档版本 00010\n按A或B键返回标题")
            r.press(button)
            main_menu(r)
            assert_text(r, 2, 2, "继续游戏", 14)
            assert r.read("wZhPoolFail")[0] == 0

def fill_bag(r):
    """Something in every pocket."""
    def items(*names):
        out = bytes([len(names)])
        for name, count in names:
            out += bytes([item(name), count])
        return out + b"\xff"

    r.write("wNumItems", items(("REPEL", 12), ("PP_UP", 3), ("NUGGET", 99), ("X_ATTACK", 1), ("ESCAPE_ROPE", 5),
                               ("RARE_CANDY", 2), ("SILK_SCARF", 1)))
    r.write("wNumMedicine", items(("POTION", 9), ("ANTIDOTE", 10)))
    r.write("wNumBalls", items(("POKE_BALL", 20), ("GREAT_BALL", 1)))
    r.write("wNumBerries", items(("ORAN_BERRY", 3)))
    r.write("wKeyItems", bytes([item("S_S_TICKET"), item("TYPE_CHART"), 0]))
    r.write("wTMsHMs", bytes([0b11111111, 1]))


def item(name):
    """An item's number, from the constants in their order."""
    lines = (ROOT / "constants/item_constants.asm").read_text().split("\n")
    n = None
    for line in lines:
        word = line.split(";")[0].split()
        if word[:1] == ["const_def"]:
            n = int(word[1]) if len(word) > 1 else 0
        elif word[:1] == ["const"]:
            if word[1] == name:
                return n
            n += 1
    raise KeyError(name)


def test_bag(saved):
    r = saved
    continue_game(r)
    r.wait(60)
    fill_bag(r)
    before = r.image()
    r.press("start")
    r.wait(60)
    r.press("a")
    r.wait(120)
    assert_text(r, 7, 2, "除虫喷雾\nPP提升剂\n金珠\n力量强化\n离洞绳", 10)
    for y, n in zip(range(2, 11, 2), ("×12", "× 3", "×99", "× 1", "× 5")):
        assert_text(r, 17, y, n, 3)
    assert_text(r, 1, 14, "走100步之内，弱小的\n宝可梦不会靠近。")
    r.press("a")
    r.wait(30)
    assert_text(r, 15, 3, "使用\n携带\n扔掉\n取消", 4)
    r.press("down", 2)
    r.press("a")
    r.wait(40)
    assert_text(r, 1, 14, "要扔掉多少？\n")
    r.press("a")
    r.wait(60)
    assert_text(r, 16, 8, "是\n否", 3)
    r.press("b")
    r.wait(60)
    r.press("start")
    r.wait(30)
    assert_text(r, 12, 5, "按种类\n按名称\n取消", 7)
    r.press("b")
    r.wait(30)
    r.press("down", 5)
    r.wait(20)
    assert_text(r, 7, 2, "PP提升剂", 10)
    assert_text(r, 7, 10, "神奇糖果", 10)
    assert_text(r, 1, 14, "让宝可梦升1级。\n")
    r.press("down", 2)
    r.wait(20)
    assert_text(r, 7, 10, "取消", 10)
    for name in ("伤药", "精灵球"):
        r.press("right")
        r.wait(40)
        assert_text(r, 7, 2, name, 10)
    r.press("right")
    r.wait(40)
    assert_text(r, 7, 2, "01 爆裂拳\n02 龙爪\n03 咒术\n04 冥想\n05 吼叫", 10)
    r.press("right")
    r.wait(40)
    assert_text(r, 7, 2, "橙橙果", 10)
    r.press("right")
    r.wait(40)
    assert_text(r, 7, 2, "船票\n属性相克表\n取消", 10)
    r.press("right")
    r.wait(40)
    r.press("b")
    r.wait(120)
    r.press("b")
    r.wait(60)
    assert r.image().tobytes() == before.tobytes()


@pytest.fixture
def journal(rom_zh):
    t = Talk(rom_zh)
    with t.r:
        yield t
        assert t.r.read("wZhPoolFail")[0] == 0
        assert t.r.read("hCrashCode")[0] == 0


CYNDAQUIL = 155


def constant(path, name):
    names = [line.split()[1] for line in (ROOT / path).read_text().split("\n") if line.split()[:1] == ["const"]]
    return names.index(name) - (names.index("MART_CHERRYGROVE") if name.startswith("MART_") else 0)


def open_mart(t, kind, mart):
    path = "constants/mart_constants.asm"
    t.script(OPENTEXT, command("pokemart"), constant(path, kind), constant(path, mart), CLOSETEXT, END)
    t.r.press("a")
    t.r.wait(90)


def test_mart(journal):
    r = journal.r
    before = r.image()
    fill_bag(r)
    r.write("wMoney", [0, 0x27, 0x10])
    open_mart(journal, "MARTTYPE_STANDARD", "MART_VIOLET")
    assert_text(r, 2, 2, "买\n卖\n离开", 5)
    r.press("a")
    r.wait(150)
    assert_text(r, 1, 2, "包包 × 20", 8)
    assert_text(r, 6, 5, "精灵球    ¥200\n重复球   ¥1000", 13)
    r.press("down", 6)
    r.wait(30)
    assert_text(r, 6, 11, "解眠药    ¥100", 13)
    r.press("a")
    r.wait(40)
    assert_text(r, 1, 14, "要多少？")
    r.press("up", 2)
    r.press("a")
    r.wait(90)
    assert_text(r, 1, 14, "3个解眠药，一共\n¥300。")
    r.press("a")
    r.wait(90)
    r.press("a")
    r.wait(60)
    assert r.read("wMoney", 3) == bytes([0, 0x25, 0xE4])
    r.press("b")
    r.wait(200)
    assert_text(r, 1, 14, "还需要别的吗？\n")
    until(r, lambda: same(r, 2, 2, "买", 5))
    r.wait(30)
    r.press("down")
    r.wait(10)
    r.press("a")
    r.wait(150)
    assert_text(r, 7, 2, "除虫喷雾    ×12", 13)
    r.press("a")
    r.wait(40)
    r.press("a")
    r.wait(60)
    r.press("a")
    r.wait(90)
    assert_text(r, 1, 14, "可以吗？\n")
    until(r, lambda: same(r, 7, 2, "除虫喷雾    ×11", 13), "a", 8)
    r.press("b")
    r.wait(200)
    r.press("b")
    r.wait(60)
    r.press("b")
    r.wait(60)
    assert r.image().tobytes() == before.tobytes()


def test_long_names_make_room_for_the_price(journal):
    open_mart(journal, "MARTTYPE_STANDARD", "MART_GOLDENROD_HARBOR")
    journal.r.press("a")
    journal.r.wait(150)
    assert_text(journal.r, 6, 5, "PP单项小补¥1200\nPP多项小补¥3000\n模仿香草  ¥4000", 13)


def test_prices_fit():
    """In every shop a name ends before its price."""
    zh = {r["en"]: r["zh"] for r in names.read(ROOT) if r["kind"] == "item"}
    listed = re.findall(r'li "([^"]*)"', (ROOT / "data/items/names.asm").read_text())
    prices = re.findall(r"^\s*item_attribute (\d+|\$[0-9A-F]+)", (ROOT / "data/items/attributes.asm").read_text(), re.M)
    assert len(listed) >= len(prices) > 200
    for name, given in re.findall(r"^\s*dbw? ([A-Z]\w+)(?:,\s*(\d+))?$", (ROOT / "data/items/marts.asm").read_text(), re.M):
        if name.startswith("TM_"):
            continue
        i = item(name)  # the first price is item 1's
        price = given or str(int(prices[i - 1].replace("$", ""), 16 if "$" in prices[i - 1] else 10))
        width = (text.width(zh[listed[i]].removesuffix("剂")) + 7) // 8
        assert width + len(price) + (2 if given else 1) <= 13, (name, price)  # BP, or the sign of money


def test_players_pc(journal):
    r = journal.r
    fill_bag(r)
    r.write("wNumPCItems", bytes([5]) + b"".join(bytes([item(n), 7]) for n in
            ("POTION", "ETHER", "GREAT_BALL", "HYPER_POTION", "HARD_STONE")) + b"\xff")
    journal.give(CYNDAQUIL)
    journal.special("PokemonCenterPC")
    r.wait(120)
    until(r, lambda: same(r, 2, 2, "正辉的电脑", 12), "a")
    assert_text(r, 2, 2, "正辉的电脑\nAa的电脑\n关闭电源", 12)
    r.press("down")
    r.press("a")
    r.wait(60)
    until(r, lambda: same(r, 2, 2, "取出道具", 12), "a")
    assert_text(r, 2, 2, "取出道具\n存放道具\n扔掉道具\n信箱\n断开连接", 12)
    r.wait(30)
    before = r.image()
    r.press("a")
    r.wait(120)
    assert_text(r, 5, 2, "伤药\nPP单项小补剂\n超级球\n厉害伤药", 10)
    assert_text(r, 15, 2, "\n".join(["× 7"] * 4), 3)
    r.press("down", 4)
    r.wait(30)
    assert_text(r, 1, 14, "提高岩石属性招式的威力。\n（携带）")
    r.press("b")
    r.wait(150)
    assert r.image().tobytes() == before.tobytes()
    r.press("b")
    r.wait(100)
    assert_text(r, 2, 2, "正辉的电脑\nAa的电脑\n关闭电源", 12)


def test_no_menu_is_left_empty(journal):
    """The pool cannot hold the PC's menus and what comes next: then the menu goes away, box and all."""
    r = journal.r
    corner = lambda: tile(r, 0, 0)
    journal.give(CYNDAQUIL)
    floor = corner()
    journal.special("PokemonCenterPC")
    until(r, lambda: same(r, 2, 2, "正辉的电脑", 12), "a")
    assert corner() != floor
    until(r, lambda: same(r, 1, 14, "打开了宝可梦寄放系统。"), "a")
    assert corner() == floor


def test_decorating_leaves_no_empty_menu(journal):
    r = journal.r
    bank, attributes = r.symbols["DecorationAttributes"]
    bed = int.from_bytes(r.read_at(bank, attributes + 2 * 6 + 3, 2), "little")
    bank, flags = r.symbols["wEventFlags"]
    r.write_at(bank, flags + bed // 8, [0xFF] * 7)  # owns nearly all there are
    floor = tile(r, 0, 0)
    journal.special("Special_PlayersHousePC")
    until(r, lambda: same(r, 2, 2, "取出道具", 12), "a")
    assert_text(r, 1, 16, "要做什么？")
    r.press("up", 2)
    r.press("a")
    r.wait(60)
    assert_text(r, 7, 2, "床", 6)
    assert tile(r, 0, 0) == floor
    r.press("a")
    r.wait(60)
    r.press("a")
    r.wait(60)
    assert tile(r, 0, 0) == floor
    assert not same(r, 2, 2, " " * 12, 12)
    r.press("a")
    r.wait(60)
    r.press("b")
    r.wait(60)
    assert_text(r, 2, 2, "取出道具", 12)
    assert_text(r, 1, 16, "要做什么？")


def test_every_pc_owner_fits(journal):
    """All five owners with the longest player's name, and the longest texts over them."""
    r = journal.r
    journal.give(CYNDAQUIL)
    r.write("wHallOfFameCount", [1, 1])
    flags = r.read("wStatusFlags")[0]
    r.write("wStatusFlags", [flags | 1])  # has the Pokédex
    journal.special("PokemonCenterPC")
    until(r, lambda: same(r, 2, 2, "正辉的电脑", 12), "a")
    r.press("down", 2)
    r.press("a")
    for _ in range(12):
        r.wait(60)
        r.press("a")


@pytest.mark.parametrize("case, amounts, first, last, does", [
    ("CANDY_JAR", "wCandyAmounts", "XS", None, "获得100点经验值。"), ("WING_CASE", "wWingAmounts", "体力之羽", "瞬发之羽", "提高HP。")])
def test_candy_jar_and_wing_case(journal, case, amounts, first, last, does):
    r = journal.r
    journal.give(CYNDAQUIL)
    fill_bag(r)
    number = re.search(rf"const {case}\s*; (\w+)", (ROOT / "constants/item_constants.asm").read_text())[1]
    r.write("wKeyItems", [int(number, 16), 0])
    r.write(amounts, [0, 9] * 6 if last else [9] * 5)
    r.press("start")
    r.wait(60)
    r.press("down", next(row for row in range(7) if same(r, 12, 2 + 2 * row, "包包", 7)))
    r.press("a")
    r.wait(90)
    r.press("left")  # from the first pocket to the last
    r.wait(60)
    for wait in (40, 90, 90):
        r.press("a")
        r.wait(wait)
    if last:
        assert_text(r, 8, 2, first, 6)
        assert_text(r, 15, 2, "×  9", 4)  # beside the name
    assert_text(r, 1, 16, does, 17)
    r.press("down", 6)
    r.wait(40)
    assert_text(r, 1, 16, "不使用。", 17)
    if last:
        assert_text(r, 8, 8, last, 6)


def test_hm_numbers(journal):
    r = journal.r
    journal.give(CYNDAQUIL)
    r.write("wTMsHMs", [0] * 9 + [0xF8, 1])
    r.press("start")
    r.wait(60)
    r.press("down", next(row for row in range(7) if same(r, 12, 2 + 2 * row, "包包", 7)))
    r.press("a")
    r.wait(90)
    for _ in range(3):
        r.press("right")
        r.wait(60)
    for row in range(2, 11, 2):
        assert_text(r, 7, row, f"H{row // 2}", 2)


def test_changing_the_box(journal):
    """The menu covers the first line of the question from the ninth tile on."""
    r = journal.r
    journal.give(CYNDAQUIL)
    journal.special("PokemonCenterPC")
    r.wait(150)
    until(r, lambda: same(r, 2, 2, "正辉的电脑", 12), "a")
    for wait in (100, 100, 150):
        r.press("a")
        r.wait(wait)
    r.press("up")
    r.wait(40)
    r.press("a")
    r.wait(60)
    r.press("a")
    r.wait(90)
    assert_text(r, 1, 14, "请选择", 6)
    assert_text(r, 1, 16, "要切换的盒子。", 17)


def test_box_menu_and_naming(journal):
    r = journal.r
    journal.give(CYNDAQUIL)
    journal.special("PokemonCenterPC")
    r.wait(150)
    until(r, lambda: same(r, 2, 2, "正辉的电脑", 12), "a")
    for wait in (100, 100, 150):
        r.press("a")
        r.wait(wait)
    r.press("up")
    r.wait(40)
    r.press("a")
    r.wait(60)
    assert_text(r, 12, 8, "切换\n改名\n主题\n放生\n取消", 6)
    r.press("down")
    r.press("a")
    r.wait(120)
    keyboard = r.image().crop((8, 0, 152, 120))
    for _ in range(4):  # typing turns the capitals into small letters, deleting back again
        r.press("a")
        r.wait(20)
        r.press("b")
        r.wait(20)
    assert r.image().crop((8, 0, 152, 120)).tobytes() == keyboard.tobytes()
    r.press("a")
    r.press("right")
    r.press("a")
    r.wait(20)
    r.press("start")
    r.wait(10)
    r.press("a")
    r.wait(150)
    bank, addr = r.symbols["wStringBuffer1"]
    assert r.read("wStringBuffer1", 3) == bytes([0x80, 0xA1, 0x53])  # "Ab@"


def test_box_with_a_pokemon(journal):
    """The menu over a Pokémon that holds the item with the longest name."""
    r = journal.r
    journal.give(CYNDAQUIL)
    r.write("wPartyMon1Item", [item("ETHER")])
    journal.special("PokemonCenterPC")
    r.wait(150)
    until(r, lambda: same(r, 2, 2, "正辉的电脑", 12), "a")
    for wait in (100, 100, 150):
        r.press("a")
        r.wait(wait)
    r.press("down", 2)
    for _ in range(2):  # past the empty slot beside it
        r.press("left")
        r.wait(60)
    assert_text(r, 8, 1, "火球鼠", 12, white=True)
    assert_text(r, 10, 3, "PP单项小补剂", 10, white=True)
    r.press("a")
    r.wait(60)
    assert_text(r, 12, 6, "寄放\n查看能力\n替换\n道具\n放生\n取消", 7)
    r.press("b")
    r.wait(30)
    for _ in range(3):
        r.press("b")
        r.wait(90)
    until(r, lambda: same(r, 2, 2, "正辉的电脑", 12), "a")
    assert_text(r, 1, 14, "要连接谁的电脑？")


def test_moms_bank(journal):
    r = journal.r
    r.write("wMoney", [0, 0x0B, 0xB8])
    r.write("wMomsMoney", [0, 0x01, 0xF4])
    r.write("wMomSavingMoney", [0x80])
    journal.special("Special_BankOfMom")
    until(r, lambda: same(r, 2, 2, "取钱", 8), "a")
    assert_text(r, 2, 2, "取钱\n存钱\n更改\n取消", 8)
    r.wait(30)
    r.press("down")
    r.press("a")
    r.wait(90)
    assert_text(r, 1, 2, "存款", 6)
    assert_text(r, 1, 4, "持有", 6)
    assert_text(r, 1, 6, "存入", 6)
    r.press("b")
    r.wait(60)


def test_the_arrow_stands_before_the_pocket(rom_zh):
    """In the blank tile there, so that no name moves."""
    talk = Talk(rom_zh)
    with talk.r as r:
        bank, address = r.symbols["Pack"]
        talk.script(command("reanchormap"), command("callasm"), bank, address & 0xFF, address >> 8, END)
        r.press("a")
        r.wait(150)
        names = [2, *range(3, 21), 2]
        for col in (0, 3, 6, 10, 13, 16):
            assert list(r.read("wTilemap", 20)) == names[:col] + [1] + names[col + 1:]
            r.press("right")
            r.wait(60)
