import array

import pytest
import voice_pack


def test_a_page_keeps_its_number_and_new_ones_come_last():
    old = {("a", "1"): 1000, ("b", "1"): 1001}
    assert voice_pack.numbers(old, [("a", "1"), ("a", "2")]) == {("a", "1"): 1000, ("b", "1"): 1001, ("a", "2"): 1002}
    assert voice_pack.numbers({}, [("a", "1")]) == {("a", "1"): voice_pack.FIRST}


def test_a_quiet_take_is_raised_without_clipping():
    quiet = array.array("h", [500, -500] * 24000)
    spiky = array.array("h", [500, -500] * 24000 + [30000])
    assert voice_pack.gain(quiet) == pytest.approx(voice_pack.LEVEL + 36.3, abs=0.2)
    assert voice_pack.gain(spiky) < 0


def test_every_page_of_the_script_has_a_number():
    voice_pack.check()
