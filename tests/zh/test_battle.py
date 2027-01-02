import pytest
from PIL import Image, ImageChops

from gallery import number, play
from gbrun import Runner
from oracle import assert_text, codes, encode, render, same
from talk import END, Talk, command
from test_menus import fill_bag, item, tile, until
from test_pool import CHARS

CYNDAQUIL, RATTATA, PIDGEY, EKANS, HERACROSS, MAGNETON, POLITOED = 155, 19, 16, 23, 214, 82, 186
TACKLE, LEER, SMOKESCREEN, EMBER, SPLASH, ROAR = 33, 43, 108, 52, 150, 46
FALKNER, YOUNGSTER, TUTORIAL = 5, 33, 2
SCHOOLGIRL, IMOGEN = 58, 6
CAMPER, GRANT = 35, 17
XATU, HIDDEN_ABILITY = 178, 0x60
INTIMIDATE, BASE_ABILITIES, BASE_DATA_SIZE = 0x15, 13, 34
LINE_1, LINE_2 = 14, 16  # of the box at the bottom
OUR_NAME, FOE_NAME = (11, 8), (1, 1)  # three characters, right-aligned; left-aligned


@pytest.fixture
def battle(rom_zh):
    t = Talk(rom_zh)
    with t.r as r:
        fill_bag(r)
        t.prepare("我认输了。", 3)
        yield t
        assert r.read("wZhPoolFail")[0] == 0
        assert r.read("hCrashCode")[0] == 0


def lead(t, level, *moves):
    """Cyndaquil, first and strong, and Rattata."""
    t.give(CYNDAQUIL, level)
    t.give(RATTATA, 9)
    t.r.write("wPartyMon1Moves", list(moves) + [0] * (4 - len(moves)))
    t.r.write("wPartyMon1PP", [30] * len(moves))
    t.r.write("wPartyMon1Attack", [0, 99])
    t.r.write("wPartyMon1Speed", [0, 99])


def almost_next_level(r, level):
    n = level + 1  # medium slow growth
    r.write("wPartyMon1Exp", list((6 * n**3 // 5 - 15 * n * n + 100 * n - 140 - 1).to_bytes(3, "big")))


def box(r, *lines):
    return lambda: all(same(r, 1, y, line, 17) for y, line in zip((LINE_1, LINE_2), lines))


def menu(r):
    until(r, lambda: same(r, 8, LINE_1, "战斗", 3), "a")
    r.wait(30)


def names(r, ours="火球鼠", foe=None):
    assert_text(r, *OUR_NAME, ours, 5)
    if foe:
        assert_text(r, *FOE_NAME, foe, 6)


def test_wild(battle):
    r = battle.r
    lead(battle, 14, TACKLE, LEER, SMOKESCREEN, EMBER)
    battle.wild(PIDGEY, 6)
    menu(r)
    names(r, foe="波波")
    assert_text(r, 14, LINE_1, "宝可梦\n逃走", 5)
    assert_text(r, 8, LINE_1, "战斗\n包包", 3)

    r.press("a")
    r.wait(90)
    assert_text(r, 2, LINE_1, "撞击\n烟幕", 7)
    assert_text(r, 11, LINE_1, "瞪眼\n火花", 7)
    # the cursor goes round the grid
    places = [(1, LINE_1), (10, LINE_1), (1, LINE_2), (10, LINE_2)]
    for button, place in (("right", (10, LINE_1)), ("down", (10, LINE_2)), ("left", (1, LINE_2)), ("up", (1, LINE_1))):
        r.press(button)
        r.wait(20)
        assert [p for p in places if tile(r, *p) == codes()["▶"][0]] == [place]
    r.press("start")
    r.wait(60)
    assert_text(r, 1, LINE_1, "用整个身体撞向对手。", 17)
    r.press("b")
    r.wait(60)
    assert_text(r, 2, LINE_1, "撞击\n烟幕", 7)
    # swap the first two
    r.press("select")
    r.wait(30)
    r.press("right")
    r.wait(20)
    r.press("select")
    r.wait(60)
    assert_text(r, 2, LINE_1, "瞪眼\n烟幕", 7)
    assert_text(r, 11, LINE_1, "撞击\n火花", 7)
    assert list(r.read("wBattleMonMoves", 4)) == [LEER, TACKLE, SMOKESCREEN, EMBER]
    names(r, foe="波波")


@pytest.mark.parametrize("weather", [1, 2, 3, 4])
def test_the_weather_leaves_the_moves_alone(battle, weather):
    """The icon's place beside the menu is where the moves are."""
    r = battle.r

    def icon():
        """The rows of the screen its four sprites are on."""
        return sorted(r.oam()[i * 4] - 16 for i in range(4))

    def moves():
        assert_text(r, 2, LINE_1, "撞击\n烟幕", 7)
        assert_text(r, 11, LINE_1, "瞪眼\n火花", 7)
        assert icon() == [32, 32, 40, 40]

    lead(battle, 14, TACKLE, LEER, SMOKESCREEN, EMBER)
    battle.wild(PIDGEY, 6)
    menu(r)
    r.write("wBattleWeather", [weather])
    r.write("wWeatherCount", [5])
    for _ in range(2):
        r.press("a")
        r.wait(90)
        r.press("b")
        r.wait(90)
        assert icon() == [112, 112, 120, 120]
    r.press("a")
    r.wait(90)
    moves()
    r.press("start")  # what the move does
    r.wait(60)
    assert all(y < 0 or y >= 144 for y in icon())
    r.press("b")
    r.wait(60)
    moves()
    for button in "select", "right", "select":
        r.press(button)
        r.wait(40)
    assert icon() == [32, 32, 40, 40]


def test_few_moves(battle):
    r = battle.r
    lead(battle, 12, TACKLE)
    battle.wild(PIDGEY, 3)
    menu(r)
    r.press("a")
    r.wait(90)
    assert_text(r, 2, LINE_1, "撞击\n-", 7)
    assert_text(r, 11, LINE_1, "-\n-", 7)


def test_switch(battle):
    r = battle.r
    lead(battle, 12, TACKLE)
    battle.wild(PIDGEY, 3)
    menu(r)
    r.press("right")
    r.wait(20)
    r.press("a")
    r.wait(150)
    r.press("down")
    r.wait(30)
    r.press("a")
    r.wait(60)
    assert_text(r, 12, 12, "替换\n查看能力\n取消", 6)
    r.press("a")
    until(r, box(r, "上吧！小拉达！"))
    menu(r)
    names(r, "小拉达", "波波")


def test_roar_leaves_no_status_plate(battle):
    """The plate beside the picture was pulled along to the left edge, blank until the next Pokémon was poisoned."""
    r = battle.r
    lead(battle, 30, SPLASH)
    battle.trainer(YOUNGSTER, 1)
    menu(r)
    r.write("wEnemyMonMoves", [ROAR, 0, 0, 0])
    r.write("wEnemyMonPP", [30])
    r.press("a")
    r.wait(60)
    r.press("a")
    until(r, box(r, "小拉达被拖了", "出来！"), "a")
    menu(r)
    plate = tile(r, 9, 9)
    assert [(x, y) for y in range(5, 12) for x in range(10) if tile(r, x, y) == plate] == [(9, 9)]


def test_item(battle):
    r = battle.r
    lead(battle, 12, TACKLE)
    battle.wild(PIDGEY, 3)
    menu(r)
    r.press("down")
    r.wait(20)
    r.press("a")
    r.wait(150)
    r.press("b")
    r.wait(150)
    names(r, foe="波波")  # the bag had the screen's other tiles
    assert_text(r, 8, LINE_1, "战斗\n包包", 3)


def test_level_and_new_move(battle):
    r = battle.r
    lead(battle, 12, TACKLE, LEER, SMOKESCREEN, EMBER)
    almost_next_level(r, 12)
    battle.wild(RATTATA, 2)
    menu(r)
    r.press("a")
    r.wait(90)
    r.press("a")
    until(r, box(r, "火球鼠的等级"), "a")
    until(r, lambda: same(r, 1, 8, "攻击", 3), "a")
    assert_text(r, 1, 8, "攻击\n防御", 3)
    assert_text(r, 10, 6, "特攻\n特防\n速度", 3)
    until(r, box(r, "火球鼠想学习", "电光一闪！"), "a")
    names(r)  # it was under the box
    until(r, box(r, "要忘记哪个招式？"), "a")
    r.press("a")
    until(r, lambda: same(r, 1, LINE_1, "用整个身体撞向对手。", 17))
    r.press("a")
    until(r, box(r, "火球鼠忘记了", "撞击。"), "a")
    names(r)
    until(r, box(r, "火球鼠学会了", "电光一闪！"), "a")
    names(r)


def test_ability(battle):
    r = battle.r
    lead(battle, 12, TACKLE)
    bank, addr = r.symbols["BaseData"]
    r.write_at(bank, addr + BASE_DATA_SIZE * (EKANS - 1) + BASE_ABILITIES, [INTIMIDATE] * 3)
    battle.wild(EKANS, 5)
    until(r, box(r, "上吧！火球鼠！"), "a")
    until(r, box(r, "火球鼠的", "攻击降低了！"))
    name = render("威吓", 3)
    name = name.crop(name.getbbox())
    band = r.image().crop((80, 24, 160, 40)).convert("L").point(lambda v: 255 * (v > 240), "1")
    assert any(band.crop((x, y, x + name.width, y + name.height)).tobytes() == name.tobytes()
               for x in range(80 - name.width) for y in range(16 - name.height))
    menu(r)
    names(r, foe="阿柏蛇")


def with_ability(t, name, ours):
    """One side has the ability, and one that works when touched always does. Yields each frame until the next turn.
    The foe's move is given, not left to chance: one that touches our ability, or one that leaves the screen still."""
    r = t.r
    lead(t, 12, TACKLE)
    r.write("wPartyMon1Attack", [0, 5])
    bank, addr = r.symbols["_AfflictStatusAbility.enemy_ability"]
    r.write_at(bank, addr + bytes(r.read_at(bank, addr, 12)).index(b"\xfe\x03\xd0") + 1, [11])  # cp 3, ret nc: of 10
    t.wild(RATTATA, 4)
    menu(r)
    ability = number("constants/ability_constants.asm", name)
    r.write("wPlayerAbility", [ability if ours else 0])
    r.write("wEnemyAbility", [0 if ours else ability])
    move = TACKLE if ours else SPLASH
    r.write("wEnemyMonMoves", [move, 0, 0, 0])
    r.write("wCurEnemyMove", [move])  # chosen before the menu
    r.write("wCurEnemyMoveNum", [0])
    r.write("wEnemyMonHP", [0, 200, 0, 200])
    r.press("a")
    r.wait(60)
    r.press("a")
    for i in range(1000):
        r.wait(1)
        yield r.image()
        if i % 60 in (55, 59):
            r.hold("b" if i % 60 == 55 else "")  # not press(), whose frames nobody sees


@pytest.mark.parametrize("ability, shown", (("FLAME_BODY", "火焰之躯"), ("SPEED_BOOST", "加速")))
def test_the_hud_leaves_the_ability_alone(battle, ability, shown):
    """While our ability is on the screen the HUD, which shares cells with it, is drawn again with the foe's new status, or
    goes for an animation of ours and comes back."""
    r = battle.r
    bands = []
    for image in with_ability(battle, ability, True):
        band = image.crop((0, 64, 88, 80)).tobytes()
        if r.read("wInAbility")[0] and band not in bands[-1:]:
            bands.append(band)
    assert len(bands) > 10  # it slid in
    assert len(set(bands)) == len(bands)  # and never came back to an earlier state
    last = Image.frombytes("RGB", (88, 16), bands[-1])
    name = render(shown, 6)
    name = name.crop(name.getbbox())
    white = last.convert("L").point(lambda v: 255 * (v > 240), "1")
    assert any(white.crop((x, y, x + name.width, y + name.height)).tobytes() == name.tobytes()
               for x in range(88 - name.width) for y in range(16 - name.height))
    assert last.crop((72, 7, 84, 9)).convert("L").getextrema()[1] < 40  # black up to its point


def test_the_point_of_our_ability_keeps_nothing_of_a_long_name(battle):
    """Four characters begin in the cell where our ability ends, whose corners show what was there."""
    r = battle.r
    battle.give(POLITOED, 30)
    bank, addr = r.symbols["BaseData"]
    drizzle = number("constants/ability_constants.asm", "DRIZZLE")
    r.write_at(bank, addr + BASE_DATA_SIZE * (POLITOED - 1) + BASE_ABILITIES, [drizzle] * 3)
    battle.wild(PIDGEY, 6)
    until(r, box(r, "上吧！蚊香蛙皇！"), "a")
    sliding, alone = [], []
    for i in range(500):
        r.wait(1)
        if i % 60 in (55, 59):
            r.hold("b" if i % 60 == 55 else "")
        if not r.read("wInAbility")[0]:
            continue
        image = r.image().convert("L")
        point = image.crop((80, 64, 88, 80))
        away = image.crop((88, 64, 128, 72)).getextrema()[0] > 240  # the HUD
        there = image.getpixel((79, 71)) < 40  # the ability, all the way
        if away and there:
            alone.append(point)
        elif not away and not there:
            sliding.append(point.crop((0, 0, 8, 8)).tobytes())
    menu(r)
    assert set(sliding) == {r.image().convert("L").crop((80, 64, 88, 72)).tobytes()}  # the name is whole until then
    seen = alone[0]
    for point in alone:  # rain falls over it
        seen = ImageChops.lighter(seen, point)
    assert len(alone) > 10
    assert all((seen.getpixel((x, y)) < 40) == (x <= min(y, 15 - y)) for x in range(8) for y in range(16))


def test_our_new_status_keeps_its_colors_when_the_ability_goes(battle):
    r = battle.r
    icons = []
    for image in with_ability(battle, "STATIC", False):
        icon = image.crop((72, 72, 88, 80)).tobytes()
        if r.read("wBattleMonStatus")[0] and icon not in icons[-1:]:
            icons.append(icon)
    assert r.read("wInAbility")[0] == 0
    assert len(set(icons[-1])) > 2  # it is there
    assert icons.count(icons[-1]) == 1  # and kept its colors


def test_text_does_not_wait_for_the_screen_before(battle):
    """The copy of the screen from before the battle, such as the party when a move was learned, had taken the tiles."""
    r = battle.r
    lead(battle, 5, TACKLE)
    r.write("wTempTileMap", [0x80 + i % 0x54 for i in range(12 * 20)])
    battle.trainer(CAMPER, GRANT)
    until(r, box(r, "露营少年 格兰特", "派出了向日花怪！"), "a")


def test_magic_bounce(battle):
    r = battle.r
    battle.give(XATU, 26)
    r.write("wPartyMon1Personality", [r.read("wPartyMon1Personality")[0] | HIDDEN_ABILITY])
    r.write("wPartyMon1Moves", [SPLASH, 0, 0, 0])
    r.write("wPartyMon1PP", [30, 0, 0, 0])
    battle.wild(RATTATA, 26)
    menu(r)
    r.write("wEnemyMonMoves", [LEER, 0, 0, 0])
    r.write("wEnemyMonPP", [30, 0, 0, 0])
    r.write("wEnemyMonSpeed", [1, 0])
    r.write("wCurEnemyMove", [LEER])
    r.press("a")
    r.wait(60)
    menu(r)
    assert (r.read("wEnemyMonPP")[0], r.read("wBattleMonPP")[0]) == (29, 29)
    assert (r.read("wEnemyDefLevel")[0], r.read("wPlayerDefLevel")[0]) == (6, 7)


def test_trainer(battle):
    r = battle.r
    lead(battle, 14, TACKLE)
    battle.trainer(YOUNGSTER, 1)
    until(r, box(r, "短裤小子 五郎", "派出了小拉达！"), "a")
    menu(r)
    names(r, foe="小拉达")
    for button in ("right", "down", "a"):  # give up, but not really
        r.press(button)
        r.wait(20)
    until(r, box(r, "真的要认输吗？"))
    r.wait(20)
    assert_text(r, 16, 8, "否\n是", 3)
    r.press("b")
    menu(r)
    r.press("up")
    r.press("left")
    r.press("a")
    r.wait(90)
    until(r, box(r, "对手的小拉达", "倒下了！"), "a")
    until(r, box(r, "短裤小子 五郎", "被打败了！"), "a")
    until(r, box(r, "我认输了。"), "a")
    until(r, lambda: not r.read("wBattleMode")[0], "a")


def test_catch(battle):
    from test_keyboard import Keyboard, kept  # which imports this file
    r = battle.r
    lead(battle, 14, TACKLE)
    r.write("wNumBalls", bytes([1, item("MASTER_BALL"), 1, 0xFF]))
    battle.wild(PIDGEY, 3)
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
    until(r, box(r, "要给波波取", "昵称吗？"), "a")
    assert_text(r, *FOE_NAME, "波波", 6)
    r.press("a")
    until(r, lambda: same(r, 5, 2, "波波", 6))
    r.wait(60)
    keys = Keyboard(r)
    keys.choose("bo", "波")
    r.press("start")
    r.wait(20)
    r.press("a")
    until(r, lambda: not r.read("wBattleMode")[0])
    bank, first = r.symbols["wPartyMonNicknames"]
    assert r.read_at(bank, first + 22, 4) == kept("波")


def test_catching_lesson(battle):
    """Lyra's on Route 29, which opens the bag and throws the ball by itself."""
    r = battle.r
    lead(battle, 5, TACKLE)
    battle.script(command("loadwildmon"), PIDGEY, 1, 5, command("catchtutorial"), TUTORIAL, command("reloadmapafterbattle"), END)
    r.press("a")
    until(r, lambda: same(r, 8, LINE_1, "战斗", 3), "a")
    until(r, lambda: same(r, 1, LINE_1, "用来捕捉宝可梦的球。", 18))
    until(r, lambda: r.read("wBattleMode")[0] and same(r, *FOE_NAME, "波波", 6))
    until(r, box(r, "太好了！捉到了", "波波！"))
    assert_text(r, *FOE_NAME, "波波", 6)


def test_two_long_names_and_a_full_box(battle):
    """The text of Leer replaced by two lines of 24 different characters."""
    r = battle.r
    battle.give(HERACROSS, 40)
    r.write("wPartyMon1Moves", [LEER, 0, 0, 0])
    r.write("wPartyMon1Speed", [0, 99])
    battle.wild(MAGNETON, 5)
    menu(r)
    assert_text(r, 8, 8, "赫拉克罗斯", 8)
    assert_text(r, 0, 1, "三合一磁怪", 8)
    lines = CHARS[:12], CHARS[12:24]
    bank, far = r.symbols["StatFellText"]
    pointer = [r.rom_byte(bank, far + i) for i in range(1, 4)]
    r.write_at(pointer[2], (pointer[0] & 0x7F) << 8 | pointer[1], encode("\n".join(lines)) + b"\x54")
    r.press("a")
    r.wait(60)
    r.press("a")
    until(r, lambda: same(r, 1, LINE_1, lines[0], 18) and same(r, 1, LINE_2, lines[1], 18), "a")
    assert_text(r, 8, 8, "赫拉克罗斯", 8)
    assert_text(r, 0, 1, "三合一磁怪", 8)


def test_no_half_character_beside_the_balls(battle):
    """What a text before left half drawn is not for the first name in battle to finish."""
    r = battle.r
    lead(battle, 14, TACKLE)
    assert r.read("wZhHalfChar")[0]
    battle.trainer(YOUNGSTER, 1)
    until(r, lambda: same(r, 1, LINE_1, "短裤小子 五郎", 17))
    assert {tile(r, x, y) for x in range(9, 20) for y in range(8, 11)} == set(encode(" "))


def test_a_trainers_nickname(battle):
    r = battle.r
    lead(battle, 14, TACKLE)
    battle.trainer(SCHOOLGIRL, IMOGEN)
    menu(r)
    names(r, foe="蒜头")


def test_words_before_the_last_pokemon(battle):
    """Falkner speaks when it comes out: there are tiles for two full lines, and his Pokémon's gender stays where it is."""
    r = battle.r
    lead(battle, 40, TACKLE)
    battle.trainer(FALKNER, 1)
    lines = CHARS[:12], CHARS[12:24]
    r.write_at(*r.symbols["FalknerFinalPkmnText"], encode("\n".join(lines)) + b"\x54")

    def speaks():
        if r.read("wBattleMode")[0] and any(r.read("wEnemyMonHP", 2)):
            r.write("wEnemyMonHP", [0, 1])
            r.write("wBattleMonHP", r.read("wBattleMonMaxHP", 2))
        return same(r, 1, LINE_1, lines[0], 18) and same(r, 1, LINE_2, lines[1], 18)
    until(r, speaks, "a", 200)
    assert tile(r, 12, 0) == encode(" ")[0]


@pytest.mark.parametrize("species, form", [(0x4B, 2), (0x0E, 0x21)])  # Alolan Graveler has the most tiles, then Magmortar
def test_a_long_animation_borrows_the_names_tiles(battle, species, form):
    """The trainer's second Pokémon comes out while our name is there."""
    r = battle.r
    lead(battle, 40, TACKLE)
    battle.trainer(FALKNER, 1)
    menu(r)
    r.write("wOTPartyCount", [2])
    r.write("wOTPartyMon2Species", [species])
    r.write("wOTPartyMon2Form", [form])
    r.write("wEnemyMonHP", [0, 1])
    until(r, lambda: r.read("wEnemyMonSpecies")[0] == species, "a", 20)
    r.wait(60)
    seen, ours = set(), set()
    for _ in range(300):
        r.wait(1)
        seen.add(r.image().crop((96, 0, 152, 56)).tobytes())
        ours.add(r.image().crop((64, 57, 104, 71)).tobytes())
    assert len(seen) > 8
    menu(r)
    names(r, foe="咕咕")
    ours.discard(r.image().crop((64, 57, 104, 71)).tobytes())
    assert len(ours) == 1  # without the name


@pytest.mark.parametrize("ours, foe, move", [(133, 152, TACKLE), (133, PIDGEY, 16), (1, 152, TACKLE)])
def test_a_hit_leaves_our_name_alone(battle, ours, foe, move):
    """The name is drawn again with the new HP, on the screen."""
    r = battle.r
    battle.give(ours, 14)
    r.write("wPartyMon1Moves", [LEER, 0, 0, 0])
    r.write("wPartyMon1PP", [30])
    r.write("wPartyMon1Speed", [0, 99])
    battle.wild(foe, 7)
    menu(r)
    r.write("wEnemyMonMoves", [move, 0, 0, 0])
    r.write("wCurEnemyMove", [move])  # it has chosen already
    r.press("a")
    r.wait(61)
    r.press("a")
    r.wait(200)
    before = r.read("wBattleMonHP", 2)
    seen = []
    for i in range(420):
        r.hold("a" if 5 <= i % 40 < 9 else "")
        r.wait(1)
        seen.append(r.image().crop((64, 56, 128, 72)).tobytes())
    assert r.read("wBattleMonHP", 2) != before
    assert [i for i in range(2, 419) if seen[i - 2] == seen[i - 1] == seen[i + 1] != seen[i]] == []


def test_the_icons_of_a_move_have_colors(battle):
    r = battle.r
    lead(battle, 12, TACKLE, EMBER)
    battle.wild(RATTATA, 3)
    menu(r)
    seen = []
    for button in ("a", "down", "up", "right"):
        r.press(button)
        r.wait(60)
        seen.append({c for _, c in r.image().convert("RGB").crop((8, 64, 56, 72)).getcolors() if max(c) - min(c) > 40})
    assert all(seen)
    assert seen[0] != seen[3]


def test_the_names_are_right_all_the_way_back_from_the_party(battle):
    """The party's text takes the tiles of the names."""
    r = battle.r
    lead(battle, 12, TACKLE)
    battle.wild(PIDGEY, 3)
    menu(r)
    shown = lambda: [r.image().crop(area).tobytes() for area in ((8, 16, 72, 24), (0, 0, 48, 16))]  # the foe's bar, and name
    bar, name = shown()
    r.press("right")
    r.wait(20)
    r.press("a")
    r.wait(150)
    for _ in play(battle, "down:30 a:60 a", 0):
        pass
    seen = []
    for _ in range(200):
        r.wait(1)
        seen.append(shown())
    assert {n for b, n in seen if b == bar} == {name}


@pytest.mark.parametrize("button", ("a", "b"))
def test_the_move_box_comes_and_goes_with_its_colors(battle, button):
    """Its icons have colors of their own, in cells that show our Pokémon without it."""
    r = battle.r
    lead(battle, 12, EMBER)
    battle.wild(PIDGEY, 3)
    menu(r)
    seen = []
    for pressed in ("a", button):
        r.hold(pressed)
        for _ in range(25):
            back = r.image().crop((0, 56, 64, 96)).tobytes()
            if back not in seen[-1:]:
                seen.append(back)
            r.wait(1)
        r.hold()
        r.wait(20)
    assert len(seen) == 3  # without it, with it, without it
    assert seen[0] == seen[2]
