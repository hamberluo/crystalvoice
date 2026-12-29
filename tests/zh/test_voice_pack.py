import array
import json
import wave
import zipfile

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


def test_a_quiet_take_is_raised_without_clipping(tmp_path):
    quiet = array.array("h", [500, -500] * 24000)
    spiky = array.array("h", [500, -500] * 12000 + [20000, -20000] * 20 + [500, -500] * 12000)
    assert voice_pack.gain(quiet) == (pytest.approx(voice_pack.LEVEL + 36.3, abs=0.2), False)
    db, peaks = voice_pack.gain(spiky)
    assert peaks
    with wave.open(str(tmp_path / "in.wav"), "wb") as w:
        w.setparams((1, 2, voice_pack.record.RATE, 0, "NONE", None))
        w.writeframes(spiky.tobytes())
    voice_pack.limit(tmp_path / "in.wav", db, tmp_path / "out.wav")
    with wave.open(str(tmp_path / "out.wav")) as w:
        held = array.array("h", w.readframes(w.getnframes()))
    assert len(held) == len(spiky)
    assert 26000 < max(held) <= 28000
    assert held[4000] == pytest.approx(500 * 10 ** (db / 20), rel=0.05)


def test_every_page_of_the_script_has_a_number():
    voice_pack.check()


def test_an_old_packs_tracks_are_taken_as_they_are(tmp_path):
    with zipfile.ZipFile(tmp_path / "old.gxa", "w") as z:
        z.writestr("manifest.json", json.dumps({"tracks": {"1000": {"file": "1000.ogg", "gain": 3}}}))
        z.writestr("1000.ogg", b"sound")
    assert voice_pack.kept(tmp_path / "old.gxa", tmp_path) == {"1000": {"file": "1000.ogg", "gain": 3}}
    assert (tmp_path / "1000.ogg").read_bytes() == b"sound"
