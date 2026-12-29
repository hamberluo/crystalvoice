"""Plays the game by itself: walks to places, talks, fights with the first move, and watches the screen."""
import re
from collections import deque

import scan_latin
from conftest import ROOT
from oracle import encode, same

EMBER = 0x34
STEPS = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}
LEDGES = {0xA0: "right", 0xA1: "left", 0xA2: "up", 0xA3: "down",  # where one stands before jumping
          0xA4: "down right", 0xA5: "down left", 0xA6: "up right", 0xA7: "up left"}
SIDES = {0xB0: "right", 0xB1: "left", 0xB2: "up", 0xB3: "down"}  # the edge that is closed
WARPS, CARPETS = 0x70, {0x70: "down", 0x76: "left", 0x78: "up", 0x7E: "right"}  # these want one more step
OPPOSITE = {"down": "up", "up": "down", "left": "right", "right": "left"}


def map_ids():
    ids, group, number = {}, 0, 0
    for line in (ROOT / "constants/map_constants.asm").read_text().split("\n"):
        if re.match(r"\s*newgroup", line):
            group, number = group + 1, 0
        elif m := re.match(r"\s*map_const (\w+),", line):
            number += 1
            ids[m[1]] = (group, number)
    return ids


class Tour:
    def __init__(self, r):
        self.r, self.ids, self.english = r, map_ids(), {}
        self.no = set()  # which of the next questions to answer with no, counted from 0
        self.asked = 0
        self.names = {v: k for k, v in self.ids.items()}
        bank, addr = r.symbols["CollisionPermissionTable"]
        self.walls = [r.rom_byte(bank, addr + i) & 3 for i in range(256)]

    def where(self):
        r = self.r
        return self.names.get((r.read("wMapGroup")[0], r.read("wMapNumber")[0])), r.read("wXCoord")[0], r.read("wYCoord")[0]

    def look(self):
        """Notes English words, and stops at text without tiles."""
        for word, _, _ in scan_latin.words(self.r.image()):
            if word not in self.english:
                self.english[word] = self.where()
                self.r.shot(ROOT / f"build/shots/english-{word}.png")
        assert self.r.read("wZhPoolFail")[0] == 0, self.where()

    def busy(self):
        r = self.r
        return r.read("wScriptRunning")[0] or r.read("wBattleMode")[0]

    def naming(self):
        return any(word == "Shift" for word, _, _ in scan_latin.words(self.r.image(), ()))

    def still(self):
        """Waits for the text to end, or A would answer a question that opens just then, uncounted."""
        for _ in range(40):
            before = self.r.image().tobytes()
            self.r.wait(10)
            if self.r.image().tobytes() == before:
                return

    def asking(self):
        """Whether the box with yes and no is open, with the arrow at yes."""
        r = self.r
        return same(r, 16, 10, "否", 2) and r.read_at(0, r.symbols["wTilemap"][1] + 20 * 8 + 15)[0] == encode("▶")[0]

    def strong(self):
        """No battle is lost: one hit is enough."""
        r = self.r
        if r.read("wBattleMode")[0]:
            if any(r.read("wEnemyMonHP", 2)):
                r.write("wEnemyMonHP", [0, 1])
            if any(r.read("wBattleMonHP", 2)):
                r.write("wBattleMonHP", r.read("wBattleMonMaxHP", 2))
            if r.read("wBattleMonMoves")[0]:  # it may have been forgotten for a new one
                for mon in "Battle", "Party":
                    n = "" if mon == "Battle" else "1"
                    r.write(f"w{mon}Mon{n}Moves", [EMBER])
                    r.write(f"w{mon}Mon{n}PP", [25])
        elif r.read("wPartyCount")[0]:
            r.write("wPartyMon1Moves", [EMBER])  # Tackle does nothing to ghosts
            r.write("wPartyMon1PP", [25] + [30] * 3)

    def settle(self, tries=1200):
        """Reads and fights until the player can walk."""
        calm = 0
        for i in range(tries):
            if self.busy():
                calm = 0
                self.strong()
                if i % 3 == 0:
                    self.look()
                if self.naming():
                    self.r.press("start")  # on to End
                if self.no:
                    self.still()
                if self.asking():
                    if self.asked in self.no:
                        self.r.press("down")
                        self.r.wait(6)
                    self.asked += 1
                self.r.press("a")
                self.r.wait(12)
            else:
                calm += 1
                if calm == 3:
                    return
                self.r.wait(6)
        self.r.shot(ROOT / "build/shots/tour.png")
        raise AssertionError(f"never ends: {self.where()}, build/shots/tour.png")

    def grid(self):
        r = self.r
        width, height = r.read("wMapWidth")[0], r.read("wMapHeight")[0]
        blocks = r.read("wOverworldMapBlocks", (width + 6) * (height + 6))
        shapes = r.read("wDecompressedCollisions", 0x400)

        def cell(x, y):
            block = blocks[(y // 2 + 3) * (width + 6) + x // 2 + 3]
            return shapes[block * 4 + y % 2 * 2 + x % 2]
        return width * 2, height * 2, cell

    def path(self, goals, shut):
        width, height, cell = self.grid()
        _, x, y = self.where()
        came, todo = {(x, y): None}, deque([(x, y)])
        while todo:
            at = todo.popleft()
            if at in goals:
                way = []
                while came[at]:
                    at, button = came[at]
                    way.append(button)
                return way[::-1]
            here = cell(*at)
            for button, (dx, dy) in STEPS.items():
                to = at[0] + dx, at[1] + dy
                if not (0 <= to[0] < width and 0 <= to[1] < height):
                    continue
                kind = cell(*to)
                if SIDES.get(here) == button or SIDES.get(kind) == OPPOSITE[button]:
                    continue
                if button in LEDGES.get(here, ""):
                    to = to[0] + dx, to[1] + dy
                    kind = cell(*to)
                if to in came or to in shut:
                    continue
                if self.walls[kind] or kind & 0xF0 == WARPS and to not in goals:
                    continue
                came[to] = at, button
                todo.append(to)
        return None

    def step(self, button):
        """Whether the player got anywhere."""
        before = self.where()
        self.r.hold(button)
        self.r.wait(11)  # time to turn; longer would be two steps
        self.r.hold()
        for i in range(10):
            self.r.wait(3)
            if self.where() != before or i > 3 and self.busy():  # turning is a script too
                break
        moved = self.where() != before
        return moved or bool(self.busy())

    def go(self, *goals, to=None):
        """Walks to one of the cells; `to`: until the map is that one. Follows whatever happens on the way."""
        shut, start = {}, self.where()[0]
        for turn in range(400):
            self.settle()
            name, x, y = self.where()
            if to and name == to or not to and (x, y) in goals:
                return
            if to and name != start:
                raise AssertionError(f"came to {name}, not {to}")
            shut = {k: v for k, v in shut.items() if v > turn}
            way = self.path(set(goals), shut)
            if way is None:
                assert shut, f"no way from {self.where()} to {goals}"
                shut = {}
                self.r.wait(60)
                continue
            if not way:  # on a warp or at an edge that wants one more step
                width, height, cell = self.grid()
                way = [CARPETS.get(cell(x, y)) or (
                    "left" if x == 0 else "right" if x == width - 1 else "up" if y == 0 else "down")]
            if not self.step(way[0]):
                if not self.step(way[0]):
                    dx, dy = STEPS[way[0]]
                    shut[x + dx, y + dy] = turn + 40  # somebody stands there
                    self.r.press("a")
                    self.r.wait(20)
            if turn % 20 == 0:
                self.look()
        self.r.shot(ROOT / "build/shots/tour.png")
        raise AssertionError(f"{self.where()} is as far as it got to {goals} {to}")

    def edge(self, side, to):
        width, height, cell = self.grid()
        cells = {"left": [(0, y) for y in range(height)], "right": [(width - 1, y) for y in range(height)],
                 "up": [(x, 0) for x in range(width)], "down": [(x, height - 1) for x in range(width)]}[side]
        self.go(*[c for c in cells if not self.walls[cell(*c)]], to=to)

    def talk(self, button, times=1):
        """Turns to a side and presses A."""
        for _ in range(times):
            self.r.press(button)
            self.r.wait(20)
            self.r.press("a")
            self.r.wait(20)
            self.settle()

    def at(self, number):
        """Where the map's object of this number, from 1 on, is."""
        r = self.r
        for i in range(1, 13):
            if r.read(f"wObject{i}Sprite")[0] and r.read(f"wObject{i}MapObjectIndex")[0] == number:
                return r.read(f"wObject{i}MapX")[0] - 4, r.read(f"wObject{i}MapY")[0] - 4
        return r.read(f"wMap{number}ObjectXCoord")[0] - 4, r.read(f"wMap{number}ObjectYCoord")[0] - 4

    def visit(self, x, y, near=((0, 1), (0, -1), (-1, 0), (1, 0))):
        """Walks up to somebody and talks."""
        width, height, cell = self.grid()
        sides = {(x + dx, y + dy): (dx, dy) for dx, dy in near if 0 <= x + dx < width and 0 <= y + dy < height}
        self.go(*[s for s in sides if not self.walls[cell(*s)] and self.path({s}, {(x, y): 0}) is not None])
        _, *at = self.where()
        dx, dy = sides[tuple(at)]
        self.talk({(0, 1): "up", (0, -1): "down", (-1, 0): "right", (1, 0): "left"}[dx, dy])

    def save(self):
        """Returns the cartridge's RAM, saved from the menu."""
        r = self.r
        r.press("start")
        r.wait(40)
        rows = [y for y in range(1, 17) if same(r, 12, y, "记录", 3)]
        assert rows, "no 记录 in the menu"
        for _ in range(12):
            if r.read_at(0, r.symbols["wTilemap"][1] + 20 * rows[0] + 11)[0] == encode("▶")[0]:
                break
            r.press("down")
            r.wait(6)
        r.press("a")
        r.wait(60)
        for _ in range(4):
            r.press("a")
            r.wait(120)
        self.settle()
        return r.save()
