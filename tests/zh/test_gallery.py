"""Every scene of the gallery, without a fault on any picture. See docs/zh/checks.md."""
import pytest
import scan_latin

from gallery import SCENES, ZH, walk

MEANT = {"storage": {"Box", "HELLO", "LYRA", "Party"}, "mailbox": {"HELLO", "KRIS", "LYRA", "GOLD"},
         "party mail": {"HELLO", "LYRA"}, "trend": {"Aaa"}, "options": {"ABCDEF", "QWERTY", "Start"}}
STAFF = {"champion"}  # the names in the credits


@pytest.mark.parametrize("name", SCENES)
def test_no_fault_shows(rom_zh, name):
    found = {}
    for i, (image, faults) in enumerate(walk(ZH, name)):
        english = set() if name in STAFF else {word for word, _, _ in scan_latin.words(image)} - MEANT.get(name, set())
        if faults or english:
            found[i] = faults, english
    assert not found
