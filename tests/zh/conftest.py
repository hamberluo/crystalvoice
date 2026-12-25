import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/zh/runner"), str(ROOT / "tools/zh")]

DATA = Path(__file__).with_name("data")
BEDROOM = (24, 5)  # PLAYERS_HOUSE_2F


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
    return rom("polishedcrystal-zh-3.3.0.gbc")


def to_bedroom(r):
    """New game with the default rules and a made-up name, until the player stands in the bedroom."""
    r.wait(600)
    r.press("start")
    r.wait(200)
    r.press("start", 2)
    r.wait(200)
    r.press("a", 6)
    r.wait(100)
    r.press("start")  # leaves the rules screen
    for i in range(60):
        r.wait(60)
        if (r.read("wMapGroup")[0], r.read("wMapNumber")[0]) == BEDROOM:
            r.press("b", 4)
            r.wait(60)
            return
        r.press("a", 3)
        if i % 4 == 3:
            r.press("start")  # the naming screen's End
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
