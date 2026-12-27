"""Screens that no walk through the game reaches quickly, opened from the bedroom, for either ROM.

usage: gallery.py OUT.png [REGEX]   the Chinese and the English screens in pairs, with the faults look.py finds
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from conftest import ROOT
from look import faults
from talk import CLOSETEXT, END, OPENTEXT, Talk, command

ZH, EN = (ROOT / f"{name}-3.3.0.gbc" for name in ("crystalvoice", "polishedcrystal"))


def script_menus():
    """The labels of the menus that scripts open."""
    out = []
    for path in sorted([*(ROOT / "maps").glob("*.asm"), ROOT / "engine/events/std_scripts.asm", ROOT / "engine/events/fossils.asm"]):
        scope = ""
        for line in path.read_text(encoding="utf-8").split("\n"):
            if m := re.match(r"(\w+):", line):
                scope = m[1]
            elif m := re.match(r"\s*loadmenu (\S+)", line):
                out.append(scope + m[1] if m[1].startswith(".") else m[1])
    return list(dict.fromkeys(out))


def open_script_menu(t, label):
    """Runs the script from the question before the menu on."""
    r = t.r
    bank, at = r.symbols[label]
    texts = {a for b, a in r.symbols.values() if b == bank}
    rom = lambda a, n: r.read_at(bank, a, n)
    whole = rom(0x4000, 0x4000)
    start = whole.index(bytes([command("loadmenu"), at & 0xFF, at >> 8]))
    menu = start
    for back in range(3, 40):
        code = whole[menu - back:menu - back + 4]
        if code[0] == command("writetext") and code[1] | code[2] << 8 in texts or code[0] == command("farwritetext") and back > 3 and code[1] < 0x90:
            start = menu - back
            break
    pointer = whole[at - 0x4000 + 5:at - 0x4000 + 7]
    r.write("wMoney", [1, 0x86, 0xA0])
    r.write("wCoins", [0x10, 0x00])
    for begin in (start, menu):  # without its question if the way there leads elsewhere
        t.script(OPENTEXT, command("farsjump"), bank, begin + 0x4000 & 0xFF, begin + 0x4000 >> 8)
        r.press("a")
        for _ in range(12):
            r.wait(60)
            if r.read("wMenuDataPointer", 2) == pointer:
                return r.wait(30)
            r.press("a")
        t.r.__exit__()
        t.__init__(t.rom)
        r = t.r
        r.write("wMoney", [1, 0x86, 0xA0])
        r.write("wCoins", [0x10, 0x00])
        t.prepare("", 3)
    raise AssertionError("the menu never opened")


CYNDAQUIL, RATTATA = 155, 19


def number(path, name):
    """A constant that is numbered by const after the last const_def."""
    value = 0
    for line in (ROOT / path).read_text(encoding="utf-8").split("\n"):
        word = line.split(";")[0].split()
        if word[:1] == ["const_def"]:
            value = 0
        elif word[:2] == ["const", name]:
            return value
        elif word[:1] in (["const"], ["const_skip"]):
            value += 1
    raise KeyError(name)


def item(name):
    m = re.search(rf"const {name}\s*; (\w+)", (ROOT / "constants/item_constants.asm").read_text())
    return int(m[1], 16)


def play(t, keys, wait=60):
    """Presses keys ("a down*3 b:200", with how long to wait), and a picture after each."""
    for key in keys.split():
        key, _, pause = key.partition(":")
        button, _, times = key.partition("*")
        for _ in range(int(times or 1) if button != "-" else 0):
            t.r.press(button)
            t.r.wait(6)
        t.r.wait(int(pause or wait))
        yield


def fill(t):
    pocket = lambda *names: bytes([len(names)]) + b"".join(bytes([item(n), 12]) for n in names) + b"\xff"
    r = t.r
    r.write("wNumItems", pocket("REPEL", "PP_UP", "NUGGET", "X_ATTACK", "ESCAPE_ROPE", "RARE_CANDY", "SILK_SCARF"))
    r.write("wNumMedicine", pocket("POTION", "ANTIDOTE", "FULL_RESTORE", "MAX_REVIVE", "PARALYZEHEAL", "AWAKENING"))
    r.write("wNumBalls", pocket("POKE_BALL", "GREAT_BALL", "ULTRA_BALL"))
    r.write("wNumBerries", pocket("ORAN_BERRY", "PECHA_BERRY", "RAWST_BERRY", "LEPPA_BERRY"))
    r.write("wKeyItems", [item(n) for n in ("BICYCLE", "S_S_TICKET", "TYPE_CHART", "OLD_ROD", "COIN_CASE", "CANDY_JAR", "WING_CASE")] + [0])
    r.write("wTMsHMs", [0xFF] * 9)
    r.write("wMoney", [1, 0x86, 0xA0])
    r.write("wCoins", [0x10, 0x00])


def call(t, *routines, value=0):
    asm = [b for bank, at in map(t.r.symbols.get, routines) for b in (command("callasm"), bank, at & 0xFF, at >> 8)]
    t.script(OPENTEXT, command("setval"), value, *asm, CLOSETEXT, END)
    t.r.press("a")


def mart(kind, stock):
    def scene(t):
        fill(t)
        t.r.write("wBattlePoints", [0x03, 0xE7])
        t.r.write("wBlueCardBalance", [30])
        path = "constants/mart_constants.asm"
        t.script(OPENTEXT, command("pokemart"), number(path, kind), number(path, stock) if stock else 0, CLOSETEXT, END)
        t.r.press("a")
        yield from play(t, "-:90 a:150 down a:60 up a:90 a:90 a:60 b:120 b:120 b")
    return scene


def sell(t):
    fill(t)
    path = "constants/mart_constants.asm"
    t.script(OPENTEXT, command("pokemart"), 0, number(path, "MART_VIOLET"), CLOSETEXT, END)
    t.r.press("a")
    t.r.wait(90)
    yield from play(t, "down a:150 a:60 up*2 a:90 a:90 a:90 b:90 " + "right:60 a:60 b:60 a:60 a:90 a:90 a:90 b:90 " * 2 + "right:60 a:90 b right:60 a:60 a:90 a:90 a:90 b:90 right:60 a:90 b")


def special(name, keys, value=0, party=(), before=None):
    def scene(t):
        fill(t)
        for species, level in party:
            t.give(species, level)
        if before:
            before(t)
        table = t.r.symbols["SpecialsPointers"][1]
        index = (t.r.symbols[f"{name}Special"][1] - table) // 3
        t.script(OPENTEXT, command("setval"), value, command("special"), index, CLOSETEXT, END)
        t.r.press("a")
        yield from play(t, keys)
    return scene


def options(t):
    """Every value of every row."""
    yield from play(t, "start:60 down*3 a:150 " + ("right " * 6 + "down ") * 9)


def lures(t):
    call(t, "SetUpLureMenu", value=7)
    yield from play(t, "-:60 down down")


def gift(t):
    """What the hero gets: an item, a machine."""
    t.script(OPENTEXT, command("verbosegiveitem"), item("NUGGET"), 1, command("verbosegivetmhm"), 30, CLOSETEXT, END)
    t.r.press("a")
    yield from play(t, "-:90 a:120 a:120 a:120 a:120 a:120 a:120")


def found(t):
    """A machine on the ground."""
    t.r.write("wItemBallItemID", [30])
    bank, at = t.r.symbols["FindTMHMInBallScript"]
    t.script(command("farsjump"), bank, at & 0xFF, at >> 8)
    t.r.press("a")
    yield from play(t, "-:90 a:120 a:120 a:120")


def prize(t):
    open_script_menu(t, "GoldenrodGameCornerTMVendorMenuData")
    yield from play(t, "a:120 a:120 a:120 a:120")


def park(kind, balls, keys):
    def scene(t):
        t.give(CYNDAQUIL, 12)
        t.r.write(balls, [20])
        t.script(command("loadvar"), number("constants/script_constants.asm", "VAR_BATTLETYPE"), number("constants/battle_constants.asm", kind),
                 command("loadwildmon"), 10, 1, 7, command("startbattle"), command("reloadmapafterbattle"), END)
        t.r.press("a")
        yield from play(t, keys)
    return scene


def storage(t):
    """The PC over a Pokémon with an item, one with mail, and one without either."""
    r = t.r
    fill(t)
    for n in range(4):
        t.give(CYNDAQUIL, 10 + n)
    r.write("wPartyMon1Item", [item("ORAN_BERRY")])
    r.write("wPartyMon2Item", [item("FLOWER_MAIL")])
    bank, at = r.symbols["sPartyMail"]
    r.write_at(bank, at + len(letter("LYRA")), letter("LYRA"))
    t.special("PokemonCenterPC")
    r.wait(200)
    yield from play(t, "a:100 a:100 a:150 a:150")
    at = lambda place: r.write("wBillsPC_CursorPos", [place])
    for place, keys in ((0x30, "a:60 down*3 a:90 down a:90 a:60"), (0x31, "a:60 down*3 a:90 down*2 a:250 b:200"), (0x31, "a:60 down*3 a:90 down a:90 a:90 a:120"),
                        (0x40, "a:60 down*3 a:90 a:250 b:200"), (0x40, "a:60 down a:250 b:200"), (0x40, "a:60 down*4 a:90 a:90 a:90 a:90"),
                        (0x31, "a:60 a:120"), (0x12, "a:60 down a:250 b:200"), (0x12, "a:60 down*3 a:120 b:120"), (0x12, "a:60 a:120"),
                        (0x02, "a:60 a:90 down*7 b:120"), (0x02, "a:60 down a:250 start a:250"), (0x02, "a:60 down*2 a:90 down*3 down*6 b:120"),
                        (0x02, "a:60 down*3 a:90 a:90 a:90"), (0x30, "select:60 a:90 b:90 select:60 a:90 b:90 b:90 down a:150")):
        at(place)
        r.wait(30)
        yield from play(t, keys)


def letter(who):
    text = lambda s, n: (encode_plain(s) + b"\x53" * n)[:n]
    return text("HELLO", 33) + text(who, 8) + bytes([0, 0, 1, 2, CYNDAQUIL, item("FLOWER_MAIL")])


def mailbox(t):
    r = t.r
    fill(t)
    for n in range(2):
        t.give(CYNDAQUIL, 10 + n)
    bank, at = r.symbols["sMailboxCount"]
    r.write_at(bank, at, bytes([3]) + letter("KRIS") + letter("LYRA") + letter("GOLD"))
    t.special("Special_PlayersHousePC")
    yield from play(t, "-:200 a:60 down*3 a:120 a:60 a:250 b:200 a:60 down a:90 a:90 a:90 a:60 down*2 a:250 a:120 a:120 b:120")


def encode_plain(s):
    return bytes(0x80 + ord(c) - 65 for c in s)


def party(t):
    r = t.r
    fill(t)
    for n in range(2):
        t.give(CYNDAQUIL, 10 + n)
    r.write("wPartyMon1Item", [item("ORAN_BERRY")])
    r.write("wPartyMon2Item", [item("FLOWER_MAIL")])
    yield from play(t, "start:60 a:150 a:60 down*3 up a:60 a:60 b:60 b:60 down a:60 down*2 a:60 a:90 b:60 b b")


def mail(t):
    """The menu of a Pokémon that holds mail."""
    t.give(RATTATA, 10)
    t.r.write("wPartyMon1Item", [item("FLOWER_MAIL")])
    bank, at = t.r.symbols["sPartyMail"]
    t.r.write_at(bank, at, letter("LYRA"))
    yield from play(t, "start:60 a:150 a:60 down*2 a:60 a:250 b:200 a:60 down*2 a:60 down a:60 a:90 a:90")


def bag(t):
    fill(t)
    t.give(CYNDAQUIL, 10)
    r = t.r
    r.press("start")
    r.wait(60)

    yield from play(t, "down a:100 a:60 b start:60 b select:60 b right:60 a:60 b right:60 a:60 b right:60 a:60 b start:60 b right:60 a:60 b start:60 b right:60 a:60 b down*2 a:60 down a:60")


def ornaments(t):
    r = t.r
    bank, attributes = r.symbols["DecorationAttributes"]
    bed = int.from_bytes(r.read_at(bank, attributes + 2 * 6 + 3, 2), "little")
    bank, flags = r.symbols["wEventFlags"]
    r.write_at(bank, flags + bed // 8, [0xFF] * 7)
    t.special("Special_PlayersHousePC")
    yield from play(t, "-:200 a:60 up*2 a:60 up*2 a:60" + " down*5" * 7 + " b:60 a:60 a:60 down a:90 a:60 a:60 a:60 up a:60 a:60")


MARTS = {"STANDARD": "MART_VIOLET", "BITTER": "MART_UNDERGROUND", "BARGAIN": None, "PHARMACY": "MART_CIANWOOD", "ROOFTOP": None,
         "SILPH": "MART_SILPH_CO", "ADVENTURER": "MART_GOLDENROD_HARBOR", "INFORMAL": "MART_GOLDENROD_HARBOR", "BAZAAR": "MART_SHAMOUTI_1",
         "TM": "MART_CELADON_3F_TM", "BLUECARD": None, "BP": "MART_BATTLETOWER_1", "EXP_CANDY": None}
def egg(steps):
    def scene(t):
        t.give(CYNDAQUIL, 5)
        t.r.write("wPartyMon1IsEgg", [0x40])
        t.r.write("wPartyMon1Happiness", [steps])
        yield from play(t, "start:60 a:150 a:60 a:250")
    return scene


def film(routine, shots, pause, team=()):
    def scene(t):
        for species, level in team:
            t.give(species, level)
        call(t, routine)
        yield from play(t, " ".join([f"-:{pause}"] * shots))
    return scene


def elevator(t):
    t.r.write("wBackupMapGroup", [11])
    t.r.write("wBackupMapNumber", [15])
    bank, at = t.r.symbols["GoldenrodDeptStoreElevatorButton"]
    t.script(command("farsjump"), bank, at & 0xFF, at >> 8)
    t.r.press("a")
    yield from play(t, "-:90 down*2 down*5 a:200")


def tower(t):
    """The choice of three, with one Pokémon that may not enter."""
    for species, level in ((CYNDAQUIL, 12), (150, 70), (214, 100), (81, 45), (RATTATA, 9), (1, 33)):
        t.give(species, level)
    call(t, "BT_PartySelect")
    yield from play(t, "-:200 a b:60 down a:60 b:60 down a a:100 down a a:100 down a a:100 a:100 down a:60")


def card(t):
    t.r.write("wBadges", [0xFF] * 3)
    t.r.write("wMoney", [1, 0x86, 0xA0])
    t.r.write("wBattlePoints", [0x03, 0xE7])
    yield from play(t, "start:60 down a:150 right:100 right:100 right:100 a:100")


def champion(t):
    for species, level in ((CYNDAQUIL, 50), (RATTATA, 60)):
        t.give(species, level)
    call(t, "HallOfFame")
    yield from play(t, "-:200 -:200 -:200 -:200 -:200 -:200 a:100 a:100 a:100" + " -:100" * 170)


def champions(times):
    def scene(t):
        t.give(CYNDAQUIL, 50)
        t.give(214, 100)
        t.r.write("wHallOfFameCount", [times, 0])
        call(t, "GetHallOfFameParty", "AddHallOfFameEntry", "_HallOfFamePC")
        yield from play(t, "-:300 a:200 a:200")
    return scene


def met(t):
    """Where a Pokémon was met, for each way to get one."""
    for place, level in ((255, 5), (1, 0), (1, 255), (1, 100)):
        t.give(CYNDAQUIL, 5)
        n = t.r.read("wPartyCount")[0]
        t.r.write(f"wPartyMon{n}CaughtLocation", [place])
        t.r.write(f"wPartyMon{n}CaughtLevel", [level])
    yield from play(t, "start:60 a:150 a:60 a:250 right:60 right:60 right:60 down:150 down:150 down:150")


def jar(name):
    def scene(t):
        fill(t)
        t.give(CYNDAQUIL, 10)
        t.r.write("wCandyAmounts", [9, 8, 7, 6, 5])
        t.r.write("wWingAmounts", [9, 0] * 7)
        call(t, name)
        yield from play(t, "-:150 a:120 a:60 up:60 a:120 a:120 b:60")
    return scene


def swap(t):
    for species in (CYNDAQUIL, RATTATA, 1):
        t.give(species, 50)
    r = t.r
    bank, at = r.symbols["wPartyCount"]
    r.write("wOTPartyCount", r.read("wPartyCount", r.symbols["wPartyMonNicknamesEnd"][1] - at))
    call(t, "BT_SwapRentals")
    yield from play(t, "-:200 a:90 b:90 a:90 a:90 down a:120")


SCENES = {label: (lambda t, label=label: open_script_menu(t, label)) for label in script_menus()}
SCENES |= {f"mart {k}": mart(f"MARTTYPE_{k}", v) for k, v in MARTS.items()}
SCENES |= {
    "sell": sell,
    "lures": lures,
    "options": options,
    "trend": special("SpecialTrendyPhrase", "-:120 a*3"),
    "item maniac": special("ItemManiac_SelectQuantity", "-:90 up", item("NUGGET")),
    "contest": park("BATTLETYPE_CONTEST", "wParkBallsRemaining", "-:500 a:150 a:150 a:200 right down a:300"),
    "safari": park("BATTLETYPE_SAFARI", "wSafariBallsRemaining", "-:500 a:150 a:150 right a:200 a:200 a:150 left down a:200 a:200 a:150 a:200 a:200"),
    "storage": storage,
    "mailbox": mailbox,
    "party": party,
    "party mail": mail,
    "bag": bag,
    "egg 5": egg(5), "egg 10": egg(10), "egg 40": egg(40), "egg 90": egg(90),
    "champion": champion,
    "champions 1": champions(1), "champions 200": champions(200),
    "diploma": film("Diploma", 1, 200),
    "elevator": elevator,
    "gift": gift,
    "found": found,
    "prize": prize,
    "tower": tower,
    "card": card,
    "met": met,
    "candy jar": jar("CandyJar"),
    "wing case": jar("WingCase"),
    "rental swap": swap,
    "ornaments": ornaments,
    "slots": special("Special_SlotMachine", "-:200 a:60 a:60 a:60 a:60 a:200 b:200"),
    "card flip": special("Special_CardFlip", "-:200 a:60 a:200 a:60 a:60 a:200 a:100"),
    "kurt": special("Special_SelectApricornForKurt", "-:90 down a:60 up a:60", before=lambda t: t.r.write("wApricorns", [5, 1, 99, 3, 4, 0, 7])),
    "buena password": special("SpecialBuenasPassword", "-:90 down"),
    "hyper training": special("Special_HyperTrain", "-:150 a:90 a:60 down right a:90 a:90 a:90", party=[(CYNDAQUIL, 100), (RATTATA, 5)]),
    "move tutor": special("Special_MoveTutor", "-:200 a:90 a:90 a:90 a:90 a:90 b:90", 7, party=[(CYNDAQUIL, 40), (RATTATA, 5)]),
    "move relearner": special("Special_MoveTutor", "-:200 a:90 a:90 a:90 a:90 a:90 b:90", 0, party=[(CYNDAQUIL, 40), (RATTATA, 5)]),
}


def walk(rom, name):
    """The (picture, faults) of a scene, one by one."""
    t = Talk(rom)
    t.prepare("", 3)
    last = None
    for _ in SCENES[name](t) or [None]:
        image = t.r.image()
        if image.tobytes() != last:
            yield image, faults(t.r) if rom == ZH else []
        last = image.tobytes()
        assert rom != ZH or not t.r.read("wZhPoolFail")[0], "no tile left"


def shoot(job):
    out = []
    try:
        for shot in walk(*job):
            out.append(shot)
    except Exception as e:
        print(job[1], job[0].name, repr(e)[:150])
    return out


def main():
    from PIL import Image, ImageDraw
    only = re.compile(sys.argv[2] if len(sys.argv) > 2 else "")
    names = [n for n in SCENES if only.search(n)]
    with ProcessPoolExecutor(5) as pool:
        got = list(pool.map(shoot, [(rom, n) for n in names for rom in (ZH, EN)]))
    tiles = []
    for n, zh, en in zip(names, got[::2], got[1::2]):
        for i in range(max(len(zh), len(en))):
            pair = Image.new("RGB", (322, 156))
            draw = ImageDraw.Draw(pair)
            if i < len(en):
                pair.paste(en[i][0], (161, 12))
            if i < len(zh):
                pair.paste(zh[i][0], (0, 12))
                if zh[i][1]:
                    print(n, i, zh[i][1])
                for _, x, y in zh[i][1]:
                    draw.rectangle((x * 8, y * 8 + 12, x * 8 + 7, y * 8 + 19), outline="red")
            draw.text((0, 0), f"{n[-46:]} {i}", fill="yellow")
            tiles.append(pair)
    for page in range(0, len(tiles), 24):
        part = tiles[page:page + 24]
        sheet = Image.new("RGB", (4 * 326, (len(part) + 3) // 4 * 158), "gray")
        for i, tile in enumerate(part):
            sheet.paste(tile, (i % 4 * 326, i // 4 * 158))
        sheet.resize((sheet.width * 3 // 2, sheet.height * 3 // 2), 0).save(sys.argv[1].replace(".png", f"-{page // 24}.png"))
    print(len(names), "scenes", len(tiles), "pairs")


if __name__ == "__main__":
    sys.path[:0] = [str(ROOT / "tools/zh"), str(ROOT / "tools/zh/runner")]
    main()
