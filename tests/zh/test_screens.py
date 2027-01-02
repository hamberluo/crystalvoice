import re

import pytest
from PIL import ImageChops

import dex
import scan_latin
import text
from conftest import ROOT
from gbrun import load_symbols
from oracle import assert_line, assert_text, codes, encode, line_at, render, same
from talk import CLOSETEXT, END, OPENTEXT, WAITBUTTON, WARP, WRITETEXT, Talk, command
from test_battle import CYNDAQUIL, EKANS, LINE_1, PIDGEY, RATTATA, TACKLE, almost_next_level, box, lead, menu
from test_menus import constant, fill_bag, item, open_mart, until
from tour import map_ids

HERACROSS, MAGNETON, BULBASAUR, MOLTRES, WEEDLE, ABRA = 214, 82, 1, 146, 13, 63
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


def test_levels_look_the_same_in_every_font(talk):
    """And leave a gap before the number: some fonts begin theirs at the very left."""
    r = talk.r
    font = r.symbols["FontNarrow"]
    glyph = bytes(r.rom_byte(font[0], font[1] + (0xD6 - 0x80) * 8 + y) for y in range(8))
    assert any(glyph) and not any(row & 1 for row in glyph)
    talk.give(CYNDAQUIL, 12)
    for font in range(8):
        r.write("wOptions2", [r.read("wOptions2")[0] & 0xF8 | font])
        open_party(r)
        assert r.read_at(0, 0x8D60, 16)[::2] == glyph, font
        r.press("b")
        r.wait(100)
        r.press("b")
        r.wait(60)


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


def test_a_long_name_leaves_room_for_the_hp(talk):
    r = talk.r
    give_six(talk)
    r.write("wPartyMon3HP", [0, 0, 0, 108])
    r.write("wPartyMon2HP", [0, 103, 1, 17])
    r.write("wPartyMon2Status", [1 << 3])
    r.write("wPartyMon4HP", [0, 25, 0, 25])
    open_party(r)
    digits = lambda i: r.image().crop((128, 16 * i, 160, 16 * i + 7)).convert("L").point(lambda v: 255 * (v < 60), "1")
    rows = lambda i: ["".join(".#"[digits(i).getpixel((x, y)) > 0] for x in range(32)) for y in range(7)]
    assert rows(1)[0] == ".....#..###.###...#.###.###.###."  # 103/273
    assert rows(2)[0].count("#") == 3 + 1 + 1 + 3 + 3  # 0/108
    status = r.image().crop((112, 16, 128, 24)).getcolors()
    assert len(status) > 1
    # and a short name has it in the same place
    assert rows(3)[0] == "........###.###...#.....###.###."  # 25/25


def painted_over(r, button, frames=150):
    """Presses a button; the cells of text that lost ink while they were still on the screen: {(x, y): frame}."""
    def shown():
        vram, (lcdc,) = r.vram(), r.read_at(0, 0xFF40)
        x0, y0 = r.read("hSCX")[0] // 8, r.read("hSCY")[0] // 8
        cells = {}
        for y in range(18):
            for x in range(20):
                at = (0x1C00 if lcdc & 8 else 0x1800) + (y + y0) % 32 * 32 + (x + x0) % 32
                tile, bank = vram[at], vram[0x2000 + at] >> 3 & 1
                data = bank * 0x2000 + (0x1000 if tile < 0x80 else 0) + tile * 16
                cells[x, y] = (tile, bank), int.from_bytes(vram[data:data + 16], "big")
        return cells
    out = {}
    before = shown()
    r.hold(button)
    for frame in range(frames):
        r.wait(1)
        if frame == 4:
            r.hold()
        now = shown()
        for at, (tile, ink) in now.items():
            if before[at][0] == tile and before[at][1] & ~ink and (tile[0] >= 0x80 or tile[1]):
                out.setdefault(at, frame)
        before = now
    return out


def test_swapping_leaves_the_names_alone(talk):
    r = talk.r
    give_six(talk)
    open_party(r)
    r.press("a")
    r.wait(60)
    r.press("down")
    r.wait(20)
    r.press("a")
    r.wait(90)
    r.press("down")
    r.wait(20)
    assert painted_over(r, "a") == {}


def test_choosing_for_the_battle_tower_leaves_the_names_alone(talk):
    r = talk.r
    give_six(talk)
    call_and_stay(talk, "BT_PartySelect")
    for _ in range(3):
        assert painted_over(r, "a", 60) == {}
        assert painted_over(r, "a", 100) == {}
        r.press("down")
        r.wait(20)


def test_the_pokedex_changes_pages_without_garbage(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    r.write("wStatusFlags", [r.read("wStatusFlags")[0] | 2])
    open_dex(r)
    seen = {}
    for button in ("select", "b", "start", "b", "select", "down", "down", "a", "b", "b", "a", "right", "right", "b"):
        seen[button, len(seen)] = painted_over(r, button)
    assert {k: v for k, v in seen.items() if v} == {}


def test_the_pokedex_turns_to_another_page_at_once(talk):
    """The list's icons are sprites; the rows with the Unown mode would jump if the lines' interrupts came late."""
    r = talk.r
    lead(talk, 5, TACKLE)
    r.write("wStatusFlags", [r.read("wStatusFlags")[0] | 2])
    open_dex(r)

    def looks(button, area):
        r.hold(button)
        images = []
        for frame in range(80):
            r.wait(1)
            if frame == 4:
                r.hold()
            image = r.image().crop(area).tobytes()
            if image not in images[-1:]:
                images.append(image)
        r.wait(40)
        return len(images)

    icons, modes = (0, 72, 150, 134), (0, 16, 160, 88)
    assert looks("select", icons) == 2
    dex_press(r, "down", "down")
    assert looks("a", modes) == 2
    dex_press(r, "b", "b")
    assert looks("start", icons) == 2


def test_closing_a_menu_shows_no_wrong_colors(talk):
    """The tiles and their attributes have to change in the same frame."""
    r = talk.r
    give_six(talk)

    def odd_frames(area, *buttons):
        """Colors in the area that are there neither before nor after."""
        for button in buttons[:-1]:
            r.press(button)
            r.wait(150)
        shown = [r.image().convert("RGB").crop(area)]
        r.hold(buttons[-1])
        for frame in range(60):
            r.wait(1)
            if frame == 4:
                r.hold()
            shown.append(r.image().convert("RGB").crop(area))
        colors = [{c for _, c in i.getcolors(9999)} for i in shown]
        return [i for i, c in enumerate(colors) if c - colors[0] - colors[-1]]

    assert odd_frames((112, 72, 152, 108), "start", "a", "a", "b") == []
    r.press("b")
    r.wait(150)
    call_and_stay(talk, "BT_PartySelect")
    assert odd_frames((104, 90, 152, 136), "a", "b") == []


def test_saving_shows_the_room_as_it_was(talk):
    r = talk.r
    look = lambda: r.image().crop((88, 0, 160, 96)).tobytes()
    room = look()
    r.press("start")
    r.wait(60)
    r.press("down", 2)
    r.wait(30)
    menu = look()
    r.hold("a")
    for _ in range(60):
        r.wait(1)
        if look() != menu:
            break
    r.hold()
    assert look() == room
    r.wait(60)
    assert_text(r, 1, 2, "主角", 3)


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
    r.press("a", 2)
    bar = lambda: sum(r.image().convert("L").getpixel((x, 12)) < 200 for x in range(104, 152))
    seen = set()
    for _ in range(200):
        seen.add(bar())
        r.wait(1)
    assert len(seen) > 8  # it grows by the pixel, with the digits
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
    until(r, box(r, "要派出下一只宝可梦吗？"), "a", 300)  # Ekans may waste turns first
    r.wait(40)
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
    assert_text(r, 1, 1, "阿柏蛇", 6)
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


def test_summary_hidden_ability(talk):
    r = talk.r
    talk.give(CYNDAQUIL, 12)
    r.write("wPartyMon1Personality", [r.read("wPartyMon1Personality")[0] | 0x60])
    open_summary(r)
    next_page(r)
    assert_line(r, 1, 108, "引火", 12)
    assert_line(r, 18, 108, "H", 1)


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
    assert_line(r, 8, 72, "初训家Aa", 7)
    assert_line(r, 1, 104, "经验值", 6)
    assert_line(r, 1, 120, "升级还需", 6)
    next_page(r)
    for x, y, name in ((8, 40, "攻击"), (12, 40, "防御"), (16, 40, "速度"), (8, 68, "特攻"), (12, 68, "特防")):
        assert_line(r, x, y, name, 3)
    said = {"猛火": "陷入危机时，火属性招式的", "火焰之躯": "碰到它的对手有时会灼伤。", "引火": "被火属性招式击中后，"}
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
    assert_line(r, 4, 108, "在Lv12时相遇", 14)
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


GROWLITHE, ARCANINE, GEODUDE, GRAVELER, STARYU, STARMIE = 0x3A, 0x3B, 0x4A, 0x4B, 0x78, 0x79


def use_on_first(r, name, press=True):
    """Uses the bag's first item, made to be this one, on the first Pokémon."""
    r.write("wNumItems", bytes([2, item(name), 3, item("REPEL"), 2, 0xFF]))
    r.press("start")
    r.wait(60)
    r.press("down")
    r.wait(20)
    for _ in range(3):
        r.press("a")
        r.wait(120)
    if press:
        r.press("a")


def evolving(r, name, then, button=None, asked=False):
    """The words stay whole under the pictures, from the first to the last."""
    asks = box(r, f"什么？{name}要", "进化了！")
    until(r, asks, None if asked else "a")
    for frame in range(400):
        r.wait(4)
        if button and frame == 60:
            r.hold(button)
        if not asks():
            break
    else:
        raise AssertionError("never ends")
    r.hold()
    until(r, then)


@pytest.mark.parametrize("species, form, into, tool, name, new", [
    (GROWLITHE, 1, ARCANINE, "FIRE_STONE", "卡蒂狗", "风速狗"),
    (GEODUDE, 2, GRAVELER, "RARE_CANDY", "小拳石", "隆隆石"),  # the longest animation
    (STARYU, 1, STARMIE, "WATER_STONE", "海星星", "宝石海星"),  # a dorepeat without its setrepeat: stood for 34 seconds
])
def test_evolving_from_the_bag(talk, species, form, into, tool, name, new):
    """The pictures went into the tiles that the bag and the party have their text in, and the words were pieces of them."""
    r = talk.r
    talk.give(species, 24)
    r.write("wPartyMon1Form", [form])
    use_on_first(r, tool)
    evolving(r, name, box(r, f"恭喜！你的{name}"), asked=tool != "RARE_CANDY")
    until(r, box(r, f"进化成了{new}！"), "a")
    if species == GROWLITHE:  # has four moves
        until(r, box(r, "风速狗想学习", "神速！"))
        until(r, lambda: same(r, 1, 14, "要忘记一个旧招式，来学习", 18) and same(r, 16, 10, "否", 2), "a")
        assert_text(r, 16, 8, "是", 2)
        r.press("b")
    for _ in range(12):
        r.press("b")
        r.wait(60)
        assert r.read("wZhPoolFail")[0] == 0
    assert r.read("wPartyMon1Species")[0] == into


def test_evolving_starts_without_a_flash(talk):
    """The party's words were shown for two frames as pieces of pictures, which have colors, and its names in the light."""
    r = talk.r
    talk.give(STARYU, 26)
    use_on_first(r, "WATER_STONE", press=False)
    r.hold("a")
    for frame in range(40):
        r.wait(1)
        box_of_words = r.image().convert("RGB").crop((8, 104, 152, 136))
        assert all(max(color) - min(color) < 16 for _, color in box_of_words.getcolors(9999)), frame
    r.hold()
    assert box(r, "什么？海星星要", "进化了！")()  # before the pictures come

    def rows():
        """The rows of the cells where the party has its second column."""
        screen = r.image().convert("L")
        return {(x, y): screen.crop((x, y, x + 8, y + 1)).tobytes() for x in range(128, 160, 8) for y in range(72)}

    names = rows()
    for frame in range(40):
        assert all(len(set(row)) == 1 or row == names[at] for at, row in rows().items()), frame
        r.wait(1)
    assert rows() != names


def test_level_up_from_the_bag(talk):
    """The box with the stats goes over the icons of the party, which are sprites and stayed in front of it."""
    r = talk.r
    for species in (CYNDAQUIL, PIDGEY, RATTATA, GEODUDE, PIDGEY, RATTATA):
        talk.give(species, 10)
    use_on_first(r, "RARE_CANDY")
    shown = lambda: [y for y in r.oam()[::4] if 0 < y < 160]
    until(r, box(r, "火球鼠的等级"))
    assert max(shown()) > 100  # all six
    until(r, lambda: same(r, 1, 6, "HP", 2) and same(r, 10, 6, "特攻", 3), "a")
    for _ in range(2):  # what is gained, then what it has
        r.wait(20)
        assert_text(r, 1, 8, "攻击\n防御", 3)
        assert_text(r, 10, 6, "特攻\n特防\n速度", 3)
        assert shown() and max(shown()) < 48
        r.press("a")
    until(r, lambda: same(r, 1, 14, "让宝可梦升1级。", 18), "b")
    assert r.read("wZhPoolFail")[0] == 0


@pytest.mark.parametrize("button, then", [(None, ("恭喜！你的火球鼠",)), ("b", ("咦？火球鼠停止了", "进化！"))])
def test_evolving_after_a_battle(talk, button, then):
    r = talk.r
    lead(talk, 13, TACKLE)
    almost_next_level(r, 13)
    talk.wild(PIDGEY, 6)
    menu(r)
    r.write("wEnemyMonHP", [0, 1])
    evolving(r, "火球鼠", box(r, *then), button)
    if not button:
        until(r, box(r, "进化成了火岩鼠！"), "a")


def test_registered_items(talk):
    """Four names in four rows were written over each other, the first above the screen."""
    r = talk.r
    keys = [item(n) for n in ("BICYCLE", "OLD_ROD", "SILPHSCOPE2", "SQUIRTBOTTLE")]
    places = [(1, 15), (1, 17), (11, 15), (11, 17)]

    def shown(*names):
        r.press("select")
        r.wait(90)
        for place, name in zip(places, names):
            assert_text(r, *place, name, 9, white=True)
        r.press("b")
        r.wait(60)

    r.write("wKeyItems", bytes(keys + [0]))
    r.write("wRegisteredItems", bytes(keys))
    shown("自行车", "破旧钓竿", "西尔佛检视镜", "杰尼龟喷壶")
    r.write("wRegisteredItems", bytes([keys[0], 0, 0, keys[3]]))
    shown("自行车", "-", "-", "杰尼龟喷壶")


WATER_GUN, LEER, SCRATCH, RAGE = 55, 43, 10, 99


def open_moves(t):
    """The summary's moves, with the cursor on the first."""
    r = t.r
    t.give(CYNDAQUIL, 12)
    r.write("wPartyMon1Moves", [WATER_GUN, LEER, SCRATCH, RAGE])
    r.write("wPartyMon1PP", [25, 30, 35, 20])
    open_summary(r)
    next_page(r)
    next_page(r)
    r.press("a")
    r.wait(60)


def test_moves_that_change_places_leave_nothing_behind(talk):
    """The lower half of the longer name stayed beside the shorter one."""
    r = talk.r
    open_moves(talk)
    names = ["水枪", "瞪眼", "抓", "愤怒"]
    for i in range(3):
        r.press("a")
        r.wait(20)
        r.press("down")
        r.wait(60)
        r.press("a")
        r.wait(100)
        names[i], names[i + 1] = names[i + 1], names[i]
        for y, name in enumerate(names):
            assert_line(r, 8, 20 + 20 * y, name, 5)


def taps(r, place, buttons):
    """How many of the quick taps moved the cursor."""
    moved, last = 0, place()
    for button in buttons:
        r.hold(button)
        for frame in range(12):
            r.wait(1)
            if frame == 6:
                r.hold()
            now = place()
            moved += now != last
            last = now
    return moved


@pytest.mark.parametrize("speed", [0, 3])
def test_descriptions_do_not_hold_up_the_cursor(talk, speed):
    """They came letter by letter, at the speed of the texts, and buttons were lost meanwhile."""
    r = talk.r
    talk.prepare("好。", speed)
    open_mart(talk, "MARTTYPE_STANDARD", "MART_VIOLET")
    r.wait(150)
    r.press("a")
    r.wait(200)
    assert taps(r, lambda: r.read("wMenuCursorY") + r.read("wMenuScrollPosition"), ["down", "down", "down", "up"] * 2) == 8
    r.wait(60)
    for _ in range(3):
        r.press("b")
        r.wait(150)
    open_moves(talk)
    assert taps(r, lambda: r.read("wSummaryScreenPage"), ["down"] * 8) == 8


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


@pytest.mark.parametrize("wait", [30, 300])
def test_summary_of_a_long_animation(talk, wait):
    """Its tiles are those of the next page's description, also when the page is turned half-way."""
    r = talk.r
    talk.give(MOLTRES, 50)
    open_party(r)
    r.press("a")
    r.wait(60)
    r.press("a")
    r.wait(40)
    seen = set()
    for _ in range(wait // 2):
        r.wait(2)
        seen.add(r.image().crop((0, 8, 56, 64)).tobytes())
    assert len(seen) > (5 if wait > 60 else 1)
    r.press("right")
    after = []
    for _ in range(120):
        r.wait(1)
        after.append(r.image().crop((0, 8, 56, 64)).tobytes())
    still = after[-1]
    assert set(after) == {still}
    said = {"压迫感": "对手使用招式时，会消耗", "日照": "出场时，会将天气变为", "火焰之躯": "碰到它的对手有时会灼伤。"}
    ability = next(a for a in said if line_at(r, 1, 108, a, 12))
    assert_line(r, 1, 120, said[ability], 18)
    r.press("left")
    r.wait(120)
    assert r.image().crop((0, 8, 56, 64)).tobytes() == still
    assert_line(r, 1, 104, "经验值", 6)


def test_summary_of_an_egg(talk):
    r = talk.r
    talk.give(CYNDAQUIL, 5)
    r.write("wPartyMon1IsEgg", [r.read("wPartyMon1IsEgg")[0] | 0x40])
    r.write("wPartyMon1Happiness", [3])
    open_summary(r)
    assert_line(r, 8, 28, "蛋", 12)
    assert_line(r, 8, 72, "初训家?????", 10)
    assert_line(r, 1, 108, "里面传来了声音！", 18)
    assert_line(r, 1, 124, "看来马上就要孵化了！", 18)


def test_summary_in_battle(talk):
    """The battle's own texts are whole again afterwards, and nothing is left below the screen, where animations look."""
    r = talk.r
    lead(talk, 5, TACKLE)
    r.write("wPartyMon1Personality", [r.read("wPartyMon1Personality")[0] | 0x60])  # its text has three lines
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
    next_page(r)
    r.press("b")
    r.wait(200)
    assert_party(r, ["火球鼠", "小拉达"])
    r.press("b")
    r.wait(200)
    assert_text(r, 1, 1, "阿柏蛇", 6)
    assert_text(r, 11, 8, "火球鼠", 5)
    vram, below = r.vram(), 0x1800 + 18 * 32
    assert vram[below:below + 20] == codes()[" "] * 20
    assert vram[0x2000 + below:0x2000 + below + 20] == bytes(20)


def moves(*names):
    lines = (ROOT / "constants/move_constants.asm").read_text().split("\n")
    consts = [line.split()[1] for line in lines if line.split()[:1] == ["const"]]
    return [consts.index(name) for name in names]


@pytest.mark.parametrize("name", ("PP_MAX", "ETHER"))
def test_choosing_a_move_over_the_party(talk, name):
    """The names are in another bank than the party's, and the icons would hide the arrow."""
    r = talk.r
    give_six(talk)
    r.write("wPartyMon1Moves", moves("THUNDERBOLT", "THUNDER", "SMOKESCREEN", "EMBER"))
    r.write("wPartyMon1PP", [1] * 4)
    use_on_first(r, name)
    r.wait(150)
    assert_text(r, 2, 8, "十万伏特", 7)
    assert_text(r, 11, 8, "打雷", 7)
    assert_text(r, 2, 10, "烟幕", 7)
    assert_text(r, 11, 10, "火花", 7)
    arrow = lambda: r.image().crop((8, 64, 16, 80)).convert("L").getextrema()[0] < 40
    assert arrow()
    r.press("down")
    r.wait(20)
    assert not arrow()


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


def dex_line(r, col, row, text, cols, scy=4):
    """The Pokédex scrolls its map by a few pixels."""
    assert_line(r, col - 0.5, row * 8 - 4 - scy, text, cols)


def open_dex(r, caught=True):
    size = r.symbols["wEndPokedexSeen"][1] - r.symbols["wPokedexSeen"][1]
    r.write("wPokedexCaught", [0xFF if caught else 0] * size)
    r.write("wPokedexSeen", [0xFF] * size)
    r.write("wStatusFlags", [r.read("wStatusFlags")[0] | 1])
    r.write("wDexCacheValid", [0])
    r.press("start")
    r.wait(60)
    r.press("a")
    r.wait(250)


def dex_press(r, *buttons):
    for button in buttons:
        r.press(button)
        r.wait(100)


def test_pokedex_list(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    open_dex(r)
    dex_line(r, 9, 3, "菊草叶", 8)
    dex_line(r, 9, 7, "见", 2)
    dex_line(r, 15, 7, "捕", 2)
    dex_press(r, "right", "right", "right", "down", "up", "left")
    dex_line(r, 9, 3, "大竺葵", 8)
    r.press("b")
    r.wait(150)
    assert_text(r, 12, 2, "图鉴", 7)  # the start menu is as it was


def test_pokedex_entry(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    open_dex(r)
    dex_press(r, "a")
    rows = {row["key"]: row["zh"] for row in dex.read(ROOT)}
    for name, key in (("菊草叶", "Chikorita"), ("月桂叶", "Bayleef")):
        category = "叶子宝可梦"
        pages = [page.split("{BR}") for page in text.layout(rows[key], text.glossary_words(ROOT)).split("{PARA}")]
        dex_line(r, 9, 2, name, 9)
        dex_line(r, 9, 5, category, 11)
        dex_line(r, 9, 7, "身高", 3)
        dex_line(r, 9, 9, "体重", 3)
        for _ in range(2):  # and back again
            for page in pages:
                for i, line in enumerate([*page, ""][:2]):
                    dex_line(r, 1, 13 + 2 * i, line, 18, 8)
                dex_press(r, "a")
        dex_press(r, "down")
    assert r.read("wZhPoolFail")[0] == 0


def test_every_pokedex_entry_is_drawn_where_it_belongs(talk):
    """Digits were missing, and an entry that began with one was a line too high and cut."""
    r = talk.r
    lead(talk, 5, TACKLE)
    open_dex(r)
    dex_press(r, "a")
    rows = {row["key"].lower(): row["zh"] for row in dex.read(ROOT)}
    order = re.findall(r"^\tdp (\w+)", (ROOT / "data/pokemon/dex_order_new.asm").read_text(), re.M)
    words, wrong, seen = text.glossary_words(ROOT), [], 0
    for mon in order:
        key = mon.lower().replace("_", "")
        zh = rows.get(key) or rows.get(key + "plain")
        if zh:
            seen += 1
            for page in text.layout(zh, words).split("{PARA}"):
                lines = [*page.split("{BR}"), ""][:2]
                if not all(line_at(r, 0.5, (13 + 2 * i) * 8 - 12, line, 18) for i, line in enumerate(lines)):
                    wrong.append((mon, page))
                r.press("a")
                r.wait(40)
        r.press("down")
        r.wait(60)
    assert wrong == []
    assert seen > 240


def test_pokedex_unseen_details(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    open_dex(r, caught=False)
    dex_press(r, "a")
    dex_line(r, 9, 2, "菊草叶", 9)
    dex_line(r, 9, 5, "???宝可梦", 11)


def test_pokedex_other_pages(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    open_dex(r)
    dex_press(r, "a", "right")
    dex_line(r, 4, 2, "菊草叶", 9)
    dex_line(r, 4, 4, "叶子宝可梦", 11)
    for row, label in ((6, "捕获率"), (8, "经验值"), (10, "性别"), (12, "蛋群"), (14, "孵化"), (16, "成长")):
        dex_line(r, 1, row, label, 6)
    dex_line(r, 8, 14, "较快", 8)
    dex_line(r, 8, 16, "较慢", 8)
    dex_press(r, "right")
    dex_line(r, 4, 2, "菊草叶", 9)
    for col, row, label in ((1, 7, "攻击"), (1, 9, "防御"), (11, 5, "特攻"), (11, 7, "特防"), (11, 9, "速度"), (1, 11, "特性")):
        dex_line(r, col, row, label, 3)
    for number, name in (("1", "茂盛"), ("2", "自然回复"), ("H", "叶子防守"), ("1", "茂盛")):
        dex_line(r, 8, 11, name, 11)
        dex_line(r, 1, 11, "特性" + number, 4)
        dex_press(r, "a")
    dex_press(r, "right")
    dex_line(r, 4, 2, "菊草叶", 9)
    assert r.read("wZhPoolFail")[0] == 0


def test_pokedex_mode_and_search(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    open_dex(r)
    dex_press(r, "select")
    for row, text in ((4, "城都图鉴"), (6, "全国图鉴"), (10, "取消")):
        dex_line(r, 2, row, text, 12, 8)
    dex_line(r, 1, 14, "按城都图鉴的顺序排列。", 18, 9)
    dex_press(r, "down")
    dex_line(r, 1, 14, "按全国图鉴的顺序排列。", 18, 9)
    dex_press(r, "b", "start")
    for row, text in ((4, "顺序"), (6, "属性1"), (8, "属性2")):
        dex_line(r, 2, row, text, 5, 12)
    for row, text in ((10, "蛋群1"), (12, "蛋群2"), (14, "颜色"), (16, "体形")):
        dex_line(r, 2, row, text, 5, 8)
    dex_line(r, 15, 12, "开始", 3, 8)
    dex_line(r, 7, 4, "按编号", 7, 12)
    dex_press(r, "right")
    dex_line(r, 7, 4, "按英文名", 7, 12)
    dex_press(r, "left", "down", "right")
    dex_line(r, 7, 6, "一般", 7, 12)
    r.press("start")
    r.wait(300)
    dex_line(r, 9, 7, "结果", 3)
    assert r.read("wZhPoolFail")[0] == 0


def test_pokedex_unown_page(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    r.write("wStatusFlags", [r.read("wStatusFlags")[0] | 2])
    open_dex(r)
    dex_press(r, "a", "b", "select", "down", "down")
    dex_line(r, 2, 8, "未知图腾图鉴", 12, 8)
    dex_line(r, 1, 14, "查看未知图腾的信息。", 18, 9)
    dex_press(r, "a")
    dex_line(r, 10, 4, "未知图腾", 6)
    glyph = (ROOT / "gfx/font/unown.1bpp").read_bytes()[:8]  # A, in the table of letters
    tile = r.vram()[0x2000 + 0x800:][:16]
    assert tile[::2] == glyph
    dex_press(r, "b")
    dex_line(r, 1, 14, "查看未知图腾的信息。", 18, 9)


def test_new_entry_after_catching(talk):
    r = talk.r
    lead(talk, 14, TACKLE)
    r.write("wStatusFlags", [r.read("wStatusFlags")[0] | 1])
    r.write("wNumBalls", bytes([1, item("MASTER_BALL"), 1, 0xFF]))
    talk.wild(PIDGEY, 3)
    menu(r)
    r.press("down")
    r.wait(20)
    r.press("a")
    r.wait(150)
    for _ in range(2):
        r.press("right")
        r.wait(60)
    for _ in range(2):
        r.press("a")
        r.wait(60)
    until(r, box(r, "太好了！捉到了", "波波！"))
    until(r, lambda: line_at(r, 8.5, 48 - 16, "小鸟宝可梦", 11), "a")
    r.wait(60)
    dex_line(r, 9, 2, "波波", 9)
    dex_line(r, 1, 13, "在草丛里用力地拍打翅膀，", 18, 8)
    r.press("a")
    r.wait(60)
    dex_line(r, 1, 13, "把藏在里面的虫子赶出来", 18, 8)
    until(r, box(r, "要给波波取", "昵称吗？"), "a")


def open_menu(r, down):
    r.press("start")
    r.wait(60)
    r.press("down", down)
    r.wait(30)
    r.press("a")
    r.wait(200)


def sign(r):
    """The ink on the sign with the place's name, cut out."""
    ink = r.image().crop((8, 120, 152, 136)).convert("L").point(lambda v: 255 * (v < 60), "1")
    return ink.crop(ink.getbbox())


@pytest.mark.parametrize("place, x, y, name", [
    ("CHERRYGROVE_CITY", 29, 6, "吉花市"), ("ROUTE_35_COAST_NORTH", 5, 10, "35号道路海岸"), ("SPROUT_TOWER_1F", 7, 14, "喇叭芽之塔")])
def test_sign_with_the_place(talk, place, x, y, name):
    r = talk.r
    group, number = map_ids()[place]
    talk.script(WARP, group, number, x, y, END)
    r.press("a")
    expected = render(name, 18)
    expected = expected.crop(expected.getbbox())
    until(r, lambda: r.read("hWY")[0] == 112)
    r.wait(10)
    r.shot("build/shots/sign.png")
    assert ImageChops.logical_xor(sign(r), expected).getbbox() is None
    r.wait(160)
    r.press("start")  # the text's tiles are drawn again
    r.wait(60)
    assert_text(r, 12, 2, "包包\nAa\n记录\n设置\n关闭", 7)


def test_names_of_the_boxes(talk):
    """What the save calls "Box 1" is shown in Chinese, between the lines of its bar; a name of one's own stays as it is."""
    r = talk.r
    bar = lambda top, bottom: r.image().crop((72, top, 144, bottom)).convert("L").point(lambda v: 255 * (v < 100), "1")
    bank, first = r.symbols["sNewBox1Name"]
    second = r.symbols["sNewBox2Name"][1]
    talk.give(CYNDAQUIL, 12)
    talk.special("PokemonCenterPC")
    r.wait(200)
    for _ in range(4):
        r.press("a")
        r.wait(120)
    r.write_at(bank, second, encode("Silver") + b"\x53")  # also the name of a person
    r.write_at(bank, second + second - first, encode("HELLO") + b"\x53")
    r.write("wBillsPC_CursorPos", [0x02])
    for button, name in (("left", "盒子20"), ("right", "盒子1"), ("right", "小银"), ("right", "HELLO")):
        r.press(button)
        r.wait(60)
        seen, expected = bar(37, 50), render(name, 9)
        assert ImageChops.logical_xor(seen.crop(seen.getbbox()), expected.crop(expected.getbbox())).getbbox() is None, name
        image = r.image()
        for y in (*range(32, 37), *range(50, 56)):  # as left of the name; the cursor is in the middle
            assert {image.getpixel((x, y)) for x in (*range(72, 98), *range(118, 144))} == {image.getpixel((70, y))}, (name, y)


def test_music_player_from_the_bag(talk):
    """It writes letters without PlaceString, and its list goes through a buffer. The bag's text is in bank 1."""
    r = talk.r

    def shows(x, y, line):
        cells = r.image().convert("L").crop((x * 8, y * 8, (x + len(line)) * 8, y * 8 + 8)).point(lambda v: 255 * (v > 200), "1")
        return ImageChops.logical_xor(cells, render(line, len(line)).crop((0, 8, len(line) * 8, 16))).getbbox() is None

    titles = re.findall(r'song_info "(.*?)"', (ROOT / "data/music_player/song_info.asm").read_text(encoding="utf-8"))
    titles = [title.replace("#mon", "Pokémon").split("'")[0][:13] for title in titles]
    talk.give(CYNDAQUIL, 12)
    r.write("wKeyItems", bytes([item("GBC_SOUNDS"), 0]))
    for button, pause in (("start", 60), ("down", 30), ("a", 120), ("left", 90), ("a", 90), ("a", 250)):
        r.press(button)
        r.wait(pause)
    assert shows(0, 3, titles[r.read("wSongSelection")[0] - 1])
    assert shows(0, 6, "Composer:")
    for _ in range(20):
        for x in (0, 5, 10):
            assert any(shows(x, 16, note) for note in "ABCDEFG-"), x
        r.wait(7)
    r.press("select")
    for _ in range(4):
        r.wait(20)
        r.press("right")
    r.wait(20)
    r.press("down")
    r.wait(20)
    assert shows(15, 1, "P-")
    r.press("b")
    r.wait(20)
    r.press("start")
    r.wait(60)
    for _ in range(len(titles) // 10 + 1):
        first = r.read("wSongSelection")[0] - 1
        for row in range(16):
            title = titles[(first + row) % len(titles)]
            assert shows(5, 1 + row, title), title
        r.press("right")
        r.wait(30)


def test_sign_while_people_come_into_view(talk):
    """The steps of whoever comes into view were drawn over its borders."""
    r = talk.r
    talk.script(WARP, *map_ids()["CHERRYGROVE_CITY"], 30, 8, END)
    r.press("a")
    until(r, lambda: r.read("hWY")[0] == 112)

    def people():
        return sum(sprite > 0 for sprite in r.read("wObjectStructs", 13 * 34)[::34])

    def whole_sign():
        return r.image().crop((0, 112, 160, 144)).tobytes()

    before, expected = people(), whole_sign()
    r.hold("left")
    while r.read("hWY")[0] == 112:
        assert whole_sign() == expected
        most = people()
        r.wait(1)
    r.hold()
    assert most > before


def test_signs_fit_their_tiles():
    limit = int(re.search(r"ZH_SIGN_MAX_COLUMNS EQU (\d+)", (ROOT / "constants/text_constants.asm").read_text())[1])
    names = [row.split("\t")[2] for row in (ROOT / "zh/text/names.tsv").read_text().split("\n") if row.startswith("place\t")]
    assert len(names) > 100
    for name in names:
        width = sum(8 * len(encode(c)) if len(encode(c)) == 1 else 12 for c in name)
        left = (144 - width) // 2
        assert (left + width - 1) // 8 - left // 8 < limit, name
        assert render(name, 18).crop((0, 15, 144, 16)).getbbox() is None, name  # the row that is not drawn


def test_all_have_fainted(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    r.write("wPartyCount", [1])
    r.write("wPartyMon1HP", [0, 1])
    r.write("wPartyMon1Speed", [0, 1])
    talk.wild(EKANS, 20)
    until(r, lambda: same(r, 1, LINE_1, "Aa眼前一黑！"), "a", 200)
    assert_text(r, 1, 1, "阿柏蛇", 6)


def test_save_with_everything_in_the_menu(talk):
    r = talk.r
    lead(talk, 5, TACKLE)
    r.write("wPokegearFlags", [0xFF])
    r.write("wStatusFlags", [r.read("wStatusFlags")[0] | 1])
    r.write("wPlayerName", encode("Kris") + b"\x53")
    items = "图鉴\n宝可梦\n包包\n宝可装置\n克丽丝\n记录\n设置\n关闭"
    r.press("start")
    r.wait(60)
    assert_text(r, 12, 2, items, 7)
    r.press("down", 5)
    for _ in range(2):  # the second time after a no
        r.press("a")
        until(r, box(r, "要记录游戏吗？"))
        r.wait(30)
        assert_text(r, 1, 2, "主角    克丽丝\n徽章", 12)
        assert_text(r, 16, 8, "是\n否", 3)
        r.press("b")
        r.wait(60)
        assert_text(r, 12, 2, items, 7)


def test_pokegear(talk):
    r = talk.r
    r.write("wPokegearFlags", [0xFF])
    r.write("wPhoneList", [0xFF] * 5)
    open_menu(r, 1)
    assert_line(r, 14, 4, "切换▶", 5)
    assert_text(r, 1, 14, "按任意键离开。")
    dex_press(r, "right")
    assert_line(r, 9, 4, "若叶镇", 11)
    dex_press(r, "up")
    assert_line(r, 9, 4, "29号道路", 11)
    dex_press(r, "down", "right")
    assert_text(r, 1, 14, "要打给谁？")
    for i, line in enumerate(("妈妈", "自行车店", "正辉", "空木博士")):
        assert_line(r, 2, 28 + 16 * i, line, 7)  # the arrow above reaches into the empty rows
    assert_text(r, 9, 8, "怪兽狂", 9)
    assert_text(r, 9, 10, "", 9)  # his name says it
    dex_press(r, "down", "a")
    for i, line in enumerate(("打电话", "删除", "取消")):
        assert_text(r, 11, 6 + 2 * i, line, 7)
    dex_press(r, "down", "a")
    assert_text(r, 1, 14, "要删除这个电话号码吗？")
    dex_press(r, "b")
    r.press("down", 30)
    r.wait(60)
    assert r.read("wPokegearPhoneScrollPosition")[0]
    dex_press(r, "right")
    for _ in range(20):
        if line_at(r, 2, 68, "大木博士的宝可梦讲座", 17):
            break
        r.press("up")
        r.wait(20)
    assert_line(r, 2, 68, "大木博士的宝可梦讲座", 17)
    dex_press(r, "b")
    assert_text(r, 12, 4, "宝可装置", 7)


@pytest.mark.parametrize("group, words", [
    (6, "若叶镇 吉花市 桧皮镇"), (7, "飞行 虫 草"), (10, "宝可梦讲座 宝可梦音乐 幸运频道")])
def test_the_passwords_of_the_radio(rom_zh, group, words):
    """Which one is on air depends on the day."""
    bank, table = load_symbols(rom_zh.with_suffix(".sym"))["BuenasPasswordTable"]
    data = rom_zh.read_bytes()[bank * 0x4000 + table - 0x4000 + group:]
    assert data[data[0] + 2:].startswith(b"".join(encode(w) + b"\x53" for w in words.split()))


@pytest.mark.parametrize("station, landmark, line", [
    (16, None, "由我胡桃主持！"), (28, None, None), (32, None, None), (40, None, None),
    (64, "PALLET_TOWN", None), (72, "PALLET_TOWN", None), (78, "PALLET_TOWN", None), (80, "MAHOGANY_TOWN", None)])
def test_radio(talk, station, landmark, line):
    """The shows go on for a while."""
    r = talk.r
    r.write("wPokegearFlags", [0xFF])
    r.write("wStatusFlags", [r.read("wStatusFlags")[0] | 1 << 4])
    open_menu(r, 1)
    dex_press(r, "right", "right", "right")
    if landmark:
        r.write("wPokegearMapPlayerIconLandmark", [constant("constants/landmark_constants.asm", landmark)])
    # Buena's show airs only in the evening, and the clock follows the computer's
    r.write("wStartHour", [(r.read("wStartHour")[0] + 20 - r.read("hHours")[0]) % 24])
    r.write("wRadioTuningKnob", [station - 2])
    r.press("up")
    if line:
        until(r, lambda: same(r, 1, 16, line), tries=100)
    pages = set()
    for _ in range(150):
        r.wait(30)
        pages.add(r.image().crop((0, 104, 160, 144)).tobytes())
        assert r.read("hCrashCode")[0] == 0
        assert r.read("wZhPoolFail")[0] == 0
        # IMAKUNI is that trainer's name in Chinese too
        assert not [w for w in scan_latin.words(r.image()) if w[2] > 11 and w[0] != "IMAKUNI"]
    r.shot(f"build/shots/radio{station}.png")
    assert len(pages) > 5 or station > 72  # only music
    dex_press(r, "b")
    assert_text(r, 12, 4, "宝可装置", 7)


def test_call_from_the_pokegear(talk):
    r = talk.r
    r.write("wPokegearFlags", [0xFF])
    r.write("wPhoneList", [1, 0, 0, 0, 0])
    open_menu(r, 1)
    dex_press(r, "right", "right")
    assert_line(r, 2, 28, "妈妈", 16)
    dex_press(r, "a", "a")
    until(r, lambda: same(r, 1, 14, "要打给谁？", 18), "a", 60)


def test_moving_in_the_pc_leaves_the_icons_alone(talk):
    """Their colors change at certain lines, and drawing the names must not hold that up."""
    r = talk.r
    give_six(talk)
    for species in (EKANS, WEEDLE, ABRA, PIDGEY, MOLTRES, RATTATA):
        talk.script(OPENTEXT, command("givepoke"), species, 1, 20, 0, 1, 0, 0, CLOSETEXT, END)
        r.press("a")
        for _ in range(14):
            r.wait(30)
            r.press("b")
    r.wait(60)
    talk.special("PokemonCenterPC")
    for wait in (200, 100, 100, 150):
        r.wait(wait)
        r.press("a")
    r.wait(200)
    icons = lambda: [r.image().crop(box).tobytes() for box in ((64, 56, 160, 136), (0, 80, 56, 136))]
    seen = [icons()]
    for button in "right right right down down left up up right right down left left left left".split():
        r.hold(button)
        for i in range(50):
            r.wait(1)
            seen.append(icons())
            if i == 3:
                r.hold()
    # What changes must not be back in a moment.
    assert not [i for i in range(1, len(seen) - 5) if seen[i] != seen[i - 1] and seen[i - 1] in seen[i + 1 : i + 5]]


def test_town_map(talk):
    r = talk.r
    talk.special("Special_TownMap")
    r.wait(200)
    assert_line(r, 1, 4, "若叶镇", 11)
    dex_press(r, "up")
    assert_line(r, 1, 4, "29号道路", 11)
    dex_press(r, "b")


def call(talk, routine):
    """Presses A on a journal that calls a routine."""
    bank, address = talk.r.symbols[routine]
    talk.script(command("reanchormap"), command("callasm"), bank, address & 0xFF, address >> 8, END)
    talk.r.press("a")


def test_the_question_stays_whole(talk):
    """The party is drawn again under it: its tiles and attributes change together, or it shows from the wrong bank."""
    r = talk.r
    talk.give(CYNDAQUIL)
    r.write("wWingAmounts", [9, 0] * 7)
    call(talk, "WingCase")
    for wait, button in ((150, "a"), (120, "a"), (60, "up"), (60, "a")):
        r.wait(wait)
        r.press(button)
    r.wait(120)
    r.hold("a")
    for _ in range(80):
        r.wait(1)
        colors = r.image().convert("RGB").crop((8, 104, 152, 136)).getcolors()
        assert all(max(c) - min(c) < 16 for _, c in colors)


POKEMON_LEAGUE = 29  # in Flypoints


def test_fly_map(talk):
    r = talk.r
    r.write("wVisitedSpawns", [0xFF] * 4)
    call(talk, "_FlyMap")
    r.wait(200)
    assert_line(r, 2, 4, "飞往", 3)
    assert_line(r, 6, 4, "若叶镇", 11)
    dex_press(r, "up")
    assert_line(r, 6, 4, "吉花市", 11)
    r.write("wTownMapPlayerIconLandmark", [POKEMON_LEAGUE - 1])
    dex_press(r, "up")
    assert_line(r, 6, 4, "联盟大门", 11)


def test_fly_map_shows_the_icon_of_the_party(talk):
    r = talk.r
    give_six(talk)
    colors = lambda palette: r.read_at(5, r.symbols["wOBPals2"][1] + 8 * palette + 2, 6)
    open_party(r)
    expected = colors(2 + 2)
    for _ in range(2):
        r.press("b")
        r.wait(60)
    r.write("wVisitedSpawns", [0xFF] * 4)
    r.write("wCurPartyMon", [2])
    call(talk, "_FlyMap")
    r.wait(200)
    dex_press(r, "up")
    assert colors(3) == expected
    icon, white = (r.read("wShadowOAM", 40)[start : start + 20] for start in (0, 20))
    assert [white[i : i + 2] for i in range(0, 20, 4)] == [icon[i : i + 2] for i in range(0, 20, 4)]  # they move together
    assert {icon[i] & 7 for i in range(3, 20, 4)} == {3} and {white[i] & 7 for i in range(3, 20, 4)} == {4}


def test_flying_looks_as_in_the_party(talk):
    r = talk.r
    give_six(talk)
    color = lambda palette, n: r.read_at(5, r.symbols["wOBPals2"][1] + 8 * palette + 2 * n, 2)
    open_party(r)
    expected = [color(2 + 2, n) for n in (1, 2, 3)]
    for _ in range(2):
        r.press("b")
        r.wait(60)
    r.write("wCurPartyMon", [2])
    bank, address = r.symbols["FlyFunction.FlyScript"]
    talk.script(command("farsjump"), bank, address & 0xFF, address >> 8)
    r.press("a")
    palettes = lambda tile: {r.oam()[4 * i + 3] & 7 for i in range(40) if r.oam()[4 * i + 2] == tile}
    until(r, lambda: any([color(p, n) for n in (1, 2, 3)] == expected for p in palettes(0x64))
          and any(color(p, 3) == b"\xff\xff" for p in palettes(0x04)))


@pytest.mark.parametrize("caller, name, job", [(4, "空木博士", ""), (15, "五郎", "短裤小子")])
def test_incoming_call(talk, caller, name, job):
    r = talk.r
    r.write("wCurCaller", [caller])
    call(talk, "RingTwice_StartCall")
    until(r, lambda: same(r, 3, 2, name, 6))
    r.wait(4)
    assert_text(r, 10, 2, job, 9)


def test_call_leaves_tiles_for_the_talk(talk):
    r = talk.r
    r.write("wCurCaller", [4])
    talk.prepare("我的助手在桔梗市的宝可梦\n中心。你能去找他谈谈吗？", 3)
    bank, address = r.symbols["RingTwice_StartCall"]
    talk.script(command("reanchormap"), command("callasm"), bank, address & 0xFF, address >> 8,
                WRITETEXT, "TEXT", WAITBUTTON, CLOSETEXT, END)
    r.press("a")
    until(r, lambda: same(r, 1, 16, "中心。你能去找他谈谈吗？", 18))
    assert_text(r, 3, 2, "空木博士", 6)
    assert_text(r, 10, 2, "", 9)


def test_mail(talk):
    r = talk.r
    talk.give(CYNDAQUIL, 12)
    bank, routine = r.symbols["ReadPartyMonMail"]
    _, data = r.symbols["OaksPkmnTalk1"]  # in the same bank, and not needed here; the runner cannot write to locked SRAM
    letters = lambda s: bytes(0x80 + ord(c) - ord("A") if c.isupper() else 0xA0 + ord(c) - ord("a") for c in s)
    message = letters("ABCDEFGHIJKLMNOP") + b"\x56" + letters("abcdefghijklmno") + b"\x53"
    r.write_at(bank, data, message + letters("Chris").ljust(8, b"\x53") + bytes([0, 0, 0, 0, 155, item("FLOWER_MAIL")]))
    skip = r.symbols["ReadAnyMail"][1] - routine - 5
    r.write_at(bank, routine, bytes([0x11, data & 0xFF, data >> 8, 0x18, skip]))  # ld de, data / jr ReadAnyMail
    call(talk, "ReadPartyMonMail")
    r.wait(200)
    assert_line(r, 5, 13 * 8 + 4, "克里斯", 6)


@pytest.mark.parametrize("gift, author, shown, signed", [
    ("GiftSpearowMail", "Randy", "黑暗穴通往\n另一条路", "兰迪"),
    ("EcruteakPokeCenter1FBillScript.GiftEeveeMail", "Prof.Oak", "请好好照顾\n这只宝可梦！", "大木博士"),
])
def test_the_gift_mail_is_shown_in_chinese(talk, gift, author, shown, signed):
    """In the save it stays English: Route 31 compares it."""
    r = talk.r
    talk.give(CYNDAQUIL, 12)
    bank, routine = r.symbols["ReadPartyMonMail"]
    _, data = r.symbols["OaksPkmnTalk1"]
    message = r.read_at(*r.symbols[gift], 34)[1:].split(b"\x53")[0]
    signature = encode(author).ljust(8, b"\x53")
    r.write_at(bank, data, message.ljust(33, b"\x53") + signature + bytes([0, 0, 0, 0, 21, item("FLOWER_MAIL")]))
    skip = r.symbols["ReadAnyMail"][1] - routine - 5
    r.write_at(bank, routine, bytes([0x11, data & 0xFF, data >> 8, 0x18, skip]))
    call(talk, "ReadPartyMonMail")
    r.wait(200)
    assert_text(r, 2, 7, shown, 14)
    assert_line(r, 5, 13 * 8 + 4, signed, 7)


def test_trainer_card(talk):
    r = talk.r
    r.write("wStatusFlags", [r.read("wStatusFlags")[0] | 1])
    r.write("wBattlePoints", [0, 12])
    open_menu(r, 2)
    assert_line(r, 2, 12, "名字/", 5)  # below the border
    for y, label in ((6, "金钱"), (10, "图鉴"), (12, "游戏时间"), (14, "对战点数")):
        assert_text(r, 2, y, label, 6)
    assert_text(r, 15, 16, "徽章▶", 4)
    dex_press(r, "right")
    assert_text(r, 2, 6, "金钱", 5)
    dex_press(r, "left")
    assert_text(r, 2, 12, "游戏时间", 6)
    dex_press(r, "b")
    assert_text(r, 12, 2, "图鉴", 7)
    assert_text(r, 12, 4, "包包", 7)


def test_every_pokemon_of_the_first_stage_has_an_entry():
    rows = {r["key"]: r["zh"] for r in dex.read(ROOT)}
    wild = (ROOT / "data/wild/johto_grass.asm").read_text().split("def_grass_wildmons ")
    maps = {"ROUTE_29", "ROUTE_30", "ROUTE_31", "ROUTE_32", "ROUTE_36", "ROUTE_46", "DARK_CAVE_VIOLET_ENTRANCE",
            "SPROUT_TOWER_2F", "SPROUT_TOWER_3F", "VIOLET_OUTSKIRTS", "CHERRYGROVE_BAY"}
    names = {m for part in wild if part.split()[0] in maps for m in re.findall(r"wildmon \d+, (\w+)", part)}
    assert len(names) > 20
    missing = [n for n in names if not (rows.get(n.title()) or rows.get(n.title() + "Plain"))]
    assert not missing


def call_and_stay(talk, routine):
    """The same for a routine that draws and returns."""
    bank, address = talk.r.symbols[routine]
    talk.script(command("reanchormap"), command("callasm"), bank, address & 0xFF, address >> 8, WAITBUTTON, END)
    talk.r.press("a")
    talk.r.wait(200)


def test_buena_asks_in_a_box_that_fits(talk):
    call(talk, "AskRememberPassword")
    until(talk.r, lambda: same(talk.r, 16, 8, "是", 3))
    assert_text(talk.r, 16, 10, "否", 3)


def test_link_record(talk):
    call(talk, "DisplayLinkRecord")
    talk.r.wait(200)
    for column, text in ((0, "总计"), (8, "胜"), (13, "负"), (18, "平")):
        assert_text(talk.r, column, 3, text, 2 if len(text) == 1 else 3)


def test_contest_choice(talk):
    r = talk.r
    r.write("wContestMonSpecies", [WEEDLE, 1])
    r.write("wContestMonMaxHP", [0, 35])
    r.write("wEnemyMonMaxHP", [0, 40])
    call(talk, "DisplayCaughtContestMonStats")
    r.wait(200)
    assert_text(r, 1, 2, "独角虫", 5)
    assert_text(r, 1, 4, "原有", 3)
    assert_text(r, 1, 10, "这次", 3)


def test_contest_winners(talk):
    r = talk.r
    chinese = {row[1]: row[2] for row in (line.split("\t") for line in (ROOT / "zh/text/names.tsv").read_text().split("\n"))
               if row[0] in ("class", "person")}
    source = (ROOT / "data/events/bug_contest_winners.asm").read_text()
    contestants = re.findall(r"db (\w+), (\w+)\n", source)
    classes = {"BUG_CATCHER": "Bug Catcher", "CAMPER": "Camper", "PICNICKER": "Picnicker", "SCHOOLBOY": "Schoolboy",
               "COOLTRAINERM": "Ace Trainer", "POKEFANM": "#fan"}
    names = {f"{chinese[classes[kind]]} {chinese[name.title()]}" for kind, name in contestants}
    call(talk, "Special_SelectRandomBugContestContestants")
    r.wait(100)
    call(talk, "_BugContestJudging")
    for _ in range(3):  # the player has caught nothing
        until(r, lambda: any(same(r, 1, 16, name + "！") for name in names), "a", 100)
        until(r, lambda: not any(same(r, 1, 16, name + "！") for name in names), "a", 100)


def test_safari_menu(talk):
    r = talk.r
    r.write("wSafariBallsRemaining", [30])
    call(talk, "SafariBattleMenu")
    r.wait(100)
    for column, row, text in ((6, 14, "球"), (14, 14, "诱饵"), (6, 16, "石头"), (14, 16, "逃走")):
        assert_text(r, column, row, text, 3)


def test_pokedex_area_labels(talk):
    """What the map shows, up to the number."""
    r = talk.r
    lead(talk, 5, TACKLE)
    open_dex(r)
    dex_press(r, "a", "left")
    seen = set()
    for _ in range(11):
        r.write("wDexAreaRegionLocations", [0xFF] * 11)  # else only those where it lives
        dex_press(r, "a")
        kind = r.read("hPokedexAreaMode")[0] & 15
        label = ("早上", "白天", "夜晚", "冲浪", "破旧钓竿", "好钓竿", "厉害钓竿", "头锤", "劈瓦", "捕虫大赛", "游走")[kind]
        cols = -(-len(label) * 3 // 2)
        dex_line(r, 17 - cols, 2, label, cols)
        seen.add(kind)
    assert len(seen) == 11


def test_trade_shows_whole_names(talk):
    r = talk.r
    talk.give(ABRA, 20)
    talk.script(OPENTEXT, command("trade"), 0, WAITBUTTON, CLOSETEXT, END)
    r.press("a")
    until(r, lambda: r.read("hSCY")[0], "a")
    until(r, lambda: r.read("hSCY")[0] == 0x70)
    assert_line(r, 10, 20 * 8 - 4 - 0x70, "麦克", 5)


def test_print_the_diploma(talk):
    r = talk.r
    r.printed()
    talk.special("PrintDiploma")
    until(r, lambda: r.printed().height == 288, tries=200)
    paper = r.printed()
    for x, y, line in ((2, 5, "玩家"), (2, 8, "你已经完成了"), (2, 10, "全国图鉴！"), (2, 19, "水晶之声"), (3, 33, "游戏时间")):
        cols = -(-len(line) * 3 // 2)
        ink = paper.crop((x * 8, y * 8 - 8, (x + cols) * 8, y * 8 + 8)).point(lambda v: 255 * (v < 100), "1")
        assert ImageChops.logical_xor(ink, render(line, cols)).getbbox() is None, line


def test_printer_error(talk):
    talk.special("PrintDiploma")
    talk.r.wait(500)
    for y, line in ((7, "打印机错误2"), (11, "通信电缆"), (13, "没有接好。"), (15, "按B键取消。")):
        assert_text(talk.r, 2 if y == 15 else 1, y, line, 12)


def test_trade_list_is_in_letters(talk):
    """Six names in six rows: no room for characters."""
    give_six(talk)
    call_and_stay(talk, "InitTradeSpeciesList")
    tiles = talk.r.read("wTilemap", 7 * 20)
    for row, name in ((1, "Cyndaquil"), (3, "Magneton"), (6, "Bulbasaur")):
        assert [0x80 <= t < 0xD4 for t in tiles[row * 20 + 7:row * 20 + 17]] == [i < len(name) for i in range(10)]


def test_lift(talk):
    call_and_stay(talk, "Elevator_GetCurrentFloorText")
    assert_text(talk.r, 1, 2, "现在楼层", 6)


def test_hall_of_fame(talk):
    """A Heracross whose data stands before the routine, with code that points hl at it."""
    r = talk.r
    bank, address = r.symbols["DisplayHOFMon"]
    data = bytes([HERACROSS, 1, 2, 0xFF, 1, 45]) + encode("Heracross") + b"\x53"
    r.write_at(bank, address - 19, data + bytes([0x21, (address - 19) & 0xFF, address - 19 >> 8]))
    r.symbols["stub"] = bank, address - 3
    call_and_stay(talk, "stub")
    assert_text(r, 10, 14, "赫拉克罗斯", 8)
    assert_text(r, 11, 16, "赫拉克罗斯", 8)


def test_apricorn_box(talk):
    r = talk.r
    r.write("wApricorns", [1, 2, 3, 40, 5, 6, 99])
    call(talk, "ApricornBox")
    r.wait(100)
    assert_text(r, 7, 4, "红×\n黄×\n白×\n粉×", 3)
    assert_text(r, 13, 4, "蓝×\n绿×\n黑×", 3)
    assert_text(r, 16, 6, "40", 2)


def test_credits(talk):
    call(talk, "Credits")
    until(talk.r, lambda: same(talk.r, 0, 8, "        总监", 20, white=True), tries=200)
    assert_text(talk.r, 0, 10, "   Satoshi Tajiri", 20, white=True)


def test_credits_name_who_made_the_chinese_version(talk):
    r = talk.r
    call(talk, "Credits")
    until(r, lambda: same(r, 0, 8, "        总监", 20, white=True), tries=200)
    names = (ROOT / "constants/credits_constants.asm").read_text().split("; CreditsScript")[0]
    names = re.findall(r"const ([A-Z_]+)", names)
    page = bytes([names.index("CHINESE_VERSION"), 1, names.index("HAMBER"), 2])
    bank, address = r.symbols["CreditsScript"]
    script = bytes(r.rom_byte(bank, address + i) for i in range(500))
    assert script.count(page) == 1
    r.write("wCreditsPos", script.index(page).to_bytes(2, "little"))
    until(r, lambda: same(r, 0, 8, "      中文配音版", 20, white=True), tries=200)
    assert_text(r, 0, 10, "       Hamber", 20, white=True)
    r.shot("build/shots/credits_zh.png")


def test_hamber_is_in_the_office(talk):
    r = talk.r
    talk.script(WARP, *map_ids()["GOLDENROD_POKECOM_CENTER_OFFICE"], 3, 7, END)
    r.press("a")
    r.wait(240)
    r.press("up")
    assert (r.read("wXCoord")[0], r.read("wYCoord")[0]) == (3, 7), "nobody in the way"
    for page in ("Hamber：小时候玩这个\n游戏，看不懂字，", "全靠乱按。", "所以我让城都的每个人，\n都开口说中文了！", "小茜哭的那段，你听了吗？"):
        r.press("a")
        r.wait(200)
        assert_text(r, 1, 14, page)
    r.shot("build/shots/office.png")
    r.press("a")
    r.wait(60)
    assert not r.read("wScriptRunning")[0]


def test_choose_three_for_the_battle_tower(talk):
    r = talk.r
    give_six(talk)
    call_and_stay(talk, "BT_PartySelect")
    assert_text(r, 1, 16, "请选择3只出战的宝可梦", 18)
    for i in range(3):
        r.press("a")
        r.wait(40)
        assert_text(r, 12, 12, "参加", 3)  # the frame is beside it
        assert_text(r, 12, 14, "查看能力\n取消", 7)
        r.press("a")
        r.wait(100)
        r.press("down")
        r.wait(20)
    assert_text(r, 1, 16, "要参加对战吗？", 13)
    assert_text(r, 16, 14, "是", 2)
    assert_text(r, 16, 16, "否", 3)
