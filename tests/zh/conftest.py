import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/zh/runner"), str(ROOT / "tools/zh")]

DATA = Path(__file__).with_name("data")
BEDROOM = (24, 5)  # PLAYERS_HOUSE_2F


if os.environ.get("ZH_LOOK"):
    import gbrun
    import look
    look.watch(gbrun.Runner, os.environ["ZH_LOOK"])


def rom(name):
    path = ROOT / name
    if not path.exists():
        pytest.fail(f"{name} is missing: build it first")
    return path


@pytest.fixture(scope="session")
def rom_en():
    return rom("polishedcrystal-3.3.0.gbc")


@pytest.fixture(scope="session")
def rom_zh():
    return rom("crystalvoice-3.3.0.gbc")


def to_naming(r):
    """New game with the default rules, until the player's name is asked for."""
    r.wait(600)
    r.press("start")
    r.wait(200)
    r.press("start", 2)
    r.wait(200)
    r.press("a", 6)
    r.wait(100)
    player = r.symbols["wPlayerName"][1].to_bytes(2, "little")
    for i in range(300):
        if r.read("wNamingScreenDestinationPointer", 2) == player:
            r.wait(120)
            return
        r.press("start" if i % 12 == 0 else "a")  # Start leaves the rules screen
        r.wait(20)
    raise AssertionError("never asked for a name")


def to_bedroom(r):
    """New game with the default rules and name, until the player stands in the bedroom. Returns their name."""
    to_naming(r)
    r.press("start")  # to the end of the naming screen
    r.wait(10)
    for _ in range(60):
        r.press("a")
        r.wait(60)
        if (r.read("wMapGroup")[0], r.read("wMapNumber")[0]) == BEDROOM:
            r.press("b", 4)
            r.wait(60)
            return r.read("wPlayerName", 11).split(b"\x53")[0] + b"\x53"
    raise AssertionError("never reached the bedroom")


def save_in_game(r):
    """From the map, with the menu's cursor on its first row (no Pokedex, Pokemon or Pokegear yet)."""
    r.press("start")
    r.wait(40)
    r.press("down", 2)
    r.press("a")
    r.wait(60)
    r.press("a")
    r.wait(240)


def continue_game(r):
    r.wait(600)
    for button in ("start", "start", "a", "a"):
        r.press(button)
        r.wait(200)
