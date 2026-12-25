"""The player's bedroom with its journal made to say any text, or run any script."""
from conftest import DATA, continue_game
from gbrun import Runner
from oracle import DONE, encode

SLOW, INSTANT = 0, 3
TEXT = (0xFF, 0x4100)
OPENTEXT, CLOSETEXT, WRITETEXT, YESORNO, WAITBUTTON, WARP, END = 0x48, 0x4A, 0x4C, 0x4E, 0x54, 0x3D, 0x8F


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
        self.far = bytes([0x08, TEXT[1] >> 8 | 0x80, TEXT[1] & 0xFF, TEXT[0]])  # text_farend
        r.write_at(bank, addr, self.far)

    def script(self, *commands):
        """Replaces the journal's script; "TEXT" stands for the pointer to what prepare() was given."""
        bank, addr = self.r.symbols["PokemonJournalProfElmScript"]
        text = addr + len(commands) + commands.count("TEXT")
        code = b"".join(text.to_bytes(2, "little") if c == "TEXT" else bytes([c]) for c in commands)
        self.r.write_at(bank, addr, code + self.far)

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
