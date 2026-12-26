import array

import pytest
import voice_pack


def test_a_page_keeps_its_number_and_new_ones_come_last():
    old = {("a", "1", "x"): 1000, ("b", "1", "y"): 1001}
    assert voice_pack.numbers(old, [("a", "1", "x"), ("a", "2", "z")]) == {**old, ("a", "2", "z"): 1002}
    assert voice_pack.numbers({}, [("a", "1", "x")]) == {("a", "1", "x"): voice_pack.FIRST}


def test_a_page_with_other_words_takes_a_new_number():
    """Or a pack made before would say the old ones."""
    old = {("a", "1", "x"): 1000, ("a", "2", "y"): 1001}
    assert voice_pack.numbers(old, [("a", "1", "x"), ("a", "2", "new"), ("a", "3", "y")]) == {
        **old, ("a", "2", "new"): 1002, ("a", "3", "y"): 1003}


def test_a_quiet_take_is_raised_without_clipping():
    quiet = array.array("h", [500, -500] * 24000)
    spiky = array.array("h", [500, -500] * 24000 + [30000])
    assert voice_pack.gain(quiet) == pytest.approx(voice_pack.LEVEL + 36.3, abs=0.2)
    assert voice_pack.gain(spiky) < 0


def test_every_page_of_the_script_has_a_number():
    voice_pack.check()
