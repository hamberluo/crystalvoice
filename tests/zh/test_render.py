import pytest

from conftest import DATA, continue_game
from gbrun import Runner
from oracle import DONE, assert_text, encode, same

SLOW, INSTANT = 0, 3
TEXT = (0xFF, 0x4100)
TWELVE = "你好欢迎来到宝可梦世界！"
OTHER = "的世界，可梦来到好你欢迎"


class Talk:
    """The bedroom's journal, made to say any text."""

    def __init__(self, rom):
        self.r = r = Runner(rom, DATA / "en-3.3.0.sav")
        continue_game(r)
        for button, symbol, target in (("right", "wXCoord", 5), ("up", "wYCoord", 2)):
            for _ in range(12):
                if r.read(symbol)[0] == target:
                    break
                r.press(button)
            assert r.read(symbol)[0] == target
        r.press("up")
        bank, addr = r.symbols["PokemonJournalProfElmScript"]
        addr += r.read_at(bank, addr, 16).index(0x5D)  # the text's first byte, <CTXT>
        r.write_at(bank, addr, bytes([0x08, TEXT[1] >> 8 | 0x80, TEXT[1] & 0xFF, TEXT[0]]))  # text_farend

    def prepare(self, text, speed):
        self.r.write("wOptions1", [self.r.read("wOptions1")[0] & ~0x2F | speed])
        self.r.write_at(*TEXT, encode(text) + bytes([DONE]))

    def say(self, text, speed=INSTANT, wait=60):
        self.prepare(text, speed)
        self.r.press("a")
        self.r.wait(wait)

    def close(self):
        self.r.press("b", 2)  # B does not open it again
        self.r.wait(40)


@pytest.fixture(scope="module")
def talk(rom_zh):
    t = Talk(rom_zh)
    with t.r:
        yield t
        assert t.r.read("wZhPoolFail")[0] == 0


@pytest.mark.parametrize("text", [
    f"{TWELVE}\n{OTHER}", "你", "你好", "你好梦", "你好AB12", "A你B好", "你A好\nCD宝可Z", "“你，好！”"])
def test_page(talk, text):
    talk.say(text)
    assert_text(talk.r, 1, 14, text if "\n" in text else text + "\n")
    talk.close()


def test_scroll(talk):
    talk.say("你好\n欢迎\v世界")
    talk.r.press("a")
    talk.r.wait(60)
    assert_text(talk.r, 1, 14, "欢迎\n世界")
    talk.close()


def test_next_page(talk):
    talk.say(f"{TWELVE}\n{OTHER}\f你")
    talk.r.press("a")
    talk.r.wait(90)
    assert_text(talk.r, 1, 14, "你\n")
    talk.close()


def test_slow_speed(talk):
    talk.say(f"{TWELVE}\n{OTHER}", speed=SLOW, wait=20)
    assert not same(talk.r, 1, 14, TWELVE)
    talk.r.wait(24 * 6 + 20)
    assert_text(talk.r, 1, 14, f"{TWELVE}\n{OTHER}")
    talk.close()


def test_holding_b(talk):
    """B hurries slow text; no page may lose a character."""
    talk.say(f"{TWELVE}\n{OTHER}\f{OTHER}\n{TWELVE}", speed=SLOW, wait=0)
    talk.r.hold("b")
    talk.r.wait(70)
    assert_text(talk.r, 1, 14, f"{TWELVE}\n{OTHER}")
    talk.r.press("b")
    talk.r.hold("b")
    talk.r.wait(90)
    assert_text(talk.r, 1, 14, f"{OTHER}\n{TWELVE}")
    talk.r.hold()
    talk.close()


def test_instant_page_is_fast(talk):
    """At most 10 frames from the first character in the tilemap to the whole page on the screen."""
    text = f"{TWELVE}\n{OTHER}"
    talk.prepare(text, INSTANT)
    talk.r.hold("a")
    start = None
    for frame in range(100):
        talk.r.wait(1)
        rows = talk.r.read("wTilemap", 360)[13 * 20:17 * 20]
        if start is None and rows[0] == 0xFB and any(b != 0x7F for b in rows[1:19]):  # the box's side is there
            start = frame
        if start is not None and same(talk.r, 1, 14, TWELVE) and same(talk.r, 1, 16, OTHER):
            break
    talk.r.hold()
    assert_text(talk.r, 1, 14, text)
    print("frames:", frame - start)
    assert 0 < frame - start <= 10
    talk.close()
