import pytest

from conftest import DATA, continue_game
from gbrun import Runner
from oracle import assert_text, same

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
    assert_text(saved, 2, 2, "继续游戏\n新的游戏\n设置\n音乐播放器", 14)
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
    assert_text(saved, 2, 2, "继续游戏\n新的游戏\n设置\n音乐播放器", 14)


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
    assert_text(r, 2, 2, "新的游戏\n设置\n音乐播放器", 14)
    r.press("a")
    r.wait(60)
    until(r, lambda: same(r, 2, 1, "性格", 8), "a")
    assert_text(r, 2, 1, "性格\n特性\n物理特殊区分\n努力值\n经验值", 9)
    r.press("down", 11)
    r.wait(60)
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
