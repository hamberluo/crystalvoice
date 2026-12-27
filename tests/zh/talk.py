"""The player's bedroom with its journal made to say any text, or run any script."""
from conftest import DATA, ROOT, continue_game
from gbrun import Runner
from oracle import DONE, encode

SLOW, INSTANT = 0, 3
TEXT = (0xFF, 0x4100)
OPENTEXT, CLOSETEXT, WRITETEXT, YESORNO, WAITBUTTON, WARP, END = 0x48, 0x4A, 0x4C, 0x4E, 0x54, 0x3D, 0x8F


class Talk:
    """The bedroom's journal, made to say any text."""

    def __init__(self, rom):
        self.rom = rom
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
        addr += 4  # past setflag and jumpthistext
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

    def special(self, name):
        """Presses A on a journal that calls a special."""
        index = (self.r.symbols[f"{name}Special"][1] - self.r.symbols["SpecialsPointers"][1]) // 3
        self.script(OPENTEXT, command("special"), index, CLOSETEXT, END)
        self.r.press("a")

    def give(self, species, level=10):
        """Puts a Pokémon in the party, without a nickname."""
        self.script(OPENTEXT, command("givepoke"), species, 1, level, 0, 1, 0, 0, CLOSETEXT, END)
        had = self.r.read("wPartyCount")[0]
        self.r.press("a")
        for _ in range(30):
            self.r.wait(30)
            if self.r.read("wPartyCount")[0] > had and not self.r.read("wScriptRunning")[0]:
                break
            self.r.press("b")
        assert self.r.read("wPartyCount")[0] == had + 1
        self.r.wait(40)

    def wild(self, species, level):
        """Presses A on a journal that starts a battle with a wild Pokémon."""
        self.script(command("loadwildmon"), species, 1, level, command("startbattle"), command("reloadmapafterbattle"), END)
        self.r.press("a")

    def trainer(self, group, number):
        """The same with a trainer, whose words before and after are the prepared text."""
        self.script(command("winlosstext"), "TEXT", "TEXT", command("loadtrainer"), group, number,
                    command("startbattle"), command("reloadmapafterbattle"), END)
        self.r.press("a")


def command(name):
    """A script command's number, from the macros in their order."""
    lines = (ROOT / "macros/scripts/events.asm").read_text().split("\n")
    names = [line.split()[1] for line in lines if line.split()[:1] == ["const"]]
    return names.index(f"{name}_command")
